// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "core/Types.sol";
import {AlwaysYesValidator} from "mocks/AlwaysYesValidator.sol";

contract FeeOnTransferToken {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        balanceOf[msg.sender] -= (amount - 1);
        balanceOf[to] += (amount - 1);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        allowance[from][msg.sender] -= amount;
        balanceOf[from] -= (amount - 1);
        balanceOf[to] += (amount - 1);
        return true;
    }
}

contract RejectEth {
    receive() external payable {
        revert("no eth");
    }
}

/// @notice Zero amounts, missing orders, overflow, fee-on-transfer, and ETH msg.value.
contract EdgeCaseSkillTest is NESPHarness {
    function test_zero_amounts_revert() public {
        uint256 id = _ethOrder();
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.depositEscrow{value: 0}(id, 0);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdrawDonation(address(0), governance, 0);
    }

    function test_missing_order_deposit_reverts_not_found() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrOrderNotFound.selector);
        core.depositEscrow{value: 1}(999, 1);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrOrderNotFound.selector);
        core.depositEscrow(999, 1);
        Order memory missing = core.getOrder(999);
        assertEq(missing.client, address(0));
        assertEq(missing.escrow, 0);
        assertEq(core.withdrawableOf(address(0), stranger), 0);
    }

    function test_deposit_rejects_terminal_and_disputing() public {
        uint256 cancelled = _ethOrder();
        vm.prank(client);
        core.cancelOrder(cancelled, 0);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrFrozen.selector);
        core.depositEscrow{value: 1}(cancelled, 1);

        uint256 disputed = _ethOrder();
        _depositEth(disputed, ONE);
        _toDisputing(disputed);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrFrozen.selector);
        core.depositEscrow{value: 1}(disputed, 1);
        assertEq(uint256(core.getOrder(disputed).state), uint256(OrderState.Disputing));
    }

    function test_eth_value_must_match_the_asset() public {
        uint256 ethId = _ethOrder();
        vm.prank(client);
        vm.expectRevert(bytes("ETH mismatch"));
        core.depositEscrow{value: 1}(ethId, 2);

        uint256 erc = _erc20Order();
        vm.startPrank(client);
        token.approve(address(core), ONE);
        vm.expectRevert(bytes("No ETH for ERC20"));
        core.depositEscrow{value: 1}(erc, ONE);
        vm.stopPrank();
        assertEq(core.getOrder(ethId).escrow, 0);
        assertEq(core.getOrder(erc).escrow, 0);
    }

    function test_fee_on_transfer_deposit_and_withdraw_revert() public {
        FeeOnTransferToken taxed = new FeeOnTransferToken();
        taxed.mint(client, 100 ether);
        vm.prank(client);
        uint256 id = core.createOrder(address(taxed), contractor, DUE, REV, DIS, address(0), 0);
        vm.startPrank(client);
        taxed.approve(address(core), 10 ether);
        vm.expectRevert(bytes("Transfer amount mismatch"));
        core.depositEscrow(id, 10 ether);
        vm.stopPrank();
        assertEq(core.getOrder(id).escrow, 0);

        uint256 plain = _erc20Order();
        _depositErc20(plain, 10 ether);
        _accept(plain);
        vm.prank(client);
        core.settle(plain, 10 ether);
        FeeOnTransferToken outFee = new FeeOnTransferToken();
        outFee.mint(address(core), 10 ether);
        bytes32 slot = keccak256(abi.encode(contractor, keccak256(abi.encode(address(outFee), uint256(7)))));
        vm.store(address(core), slot, bytes32(uint256(10 ether)));
        vm.prank(contractor);
        vm.expectRevert(bytes("Fee-on-transfer not supported"));
        core.withdraw(address(outFee));
        assertEq(core.withdrawableOf(address(outFee), contractor), 10 ether);
    }

    function test_escrow_addition_reverts_on_overflow() public {
        uint256 id = _ethOrder();
        uint256 half = type(uint256).max / 2 + 1;
        vm.deal(client, type(uint256).max);
        vm.prank(client);
        core.depositEscrow{value: half}(id, half);
        vm.deal(client, type(uint256).max);
        vm.prank(client);
        vm.expectRevert();
        core.depositEscrow{value: half}(id, half);
        assertEq(core.getOrder(id).escrow, half);
    }

    function test_fee_bps_and_missing_validator_revert() public {
        vm.prank(governance);
        core.setFeeValidator(address(0));
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, DUE, REV, DIS, feeTo, 1);
        AlwaysYesValidator yes = new AlwaysYesValidator();
        vm.prank(governance);
        core.setFeeValidator(address(yes));
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, DUE, REV, DIS, feeTo, 10_001);
    }

    function test_withdraw_eth_failure_restores_credit() public {
        RejectEth sink = new RejectEth();
        vm.deal(address(sink), 1);
        vm.prank(client);
        uint256 id = core.createOrder(address(0), address(sink), DUE, REV, DIS, address(0), 0);
        vm.prank(client);
        core.depositEscrow{value: ONE}(id, ONE);
        vm.prank(address(sink));
        core.acceptOrder(id);
        vm.prank(client);
        core.settle(id, ONE);
        assertEq(core.withdrawableOf(address(0), address(sink)), ONE);
        vm.prank(address(sink));
        vm.expectRevert(bytes("ETH transfer failed"));
        core.withdraw(address(0));
        assertEq(core.withdrawableOf(address(0), address(sink)), ONE);
        assertEq(address(core).balance, ONE);
    }

    function test_fee_cap_is_independent_of_recipient_and_asset() public {
        for (uint256 asset; asset < 2; ++asset) {
            address currency = asset == 0 ? address(0) : address(token);
            for (uint256 recipient; recipient < 2; ++recipient) {
                address payee = recipient == 0 ? address(0) : feeTo;
                vm.prank(client);
                uint256 id = core.createOrder(currency, contractor, DUE, REV, DIS, payee, 10_000);
                assertEq(core.getOrder(id).feeBps, 10_000);
                _rejectOverCap(currency, payee, 10_001);
                _rejectOverCap(currency, payee, type(uint16).max);
                uint256 value = currency == address(0) ? 1 : 0;
                vm.prank(client);
                uint256 paid = core.createAndDeposit{value: value}(
                    currency, contractor, DUE, REV, DIS, payee, 10_000, 1
                );
                assertEq(core.getOrder(paid).feeBps, 10_000);
                assertEq(core.getOrder(paid).escrow, 1);
            }
        }
    }

    function _rejectOverCap(address currency, address payee, uint16 bps) internal {
        uint256 next = core.nextOrderId();
        uint256 eth = client.balance;
        uint256 balance = token.balanceOf(client);
        if (currency != address(0)) {
            vm.prank(client);
            token.approve(address(core), 1);
        }
        vm.recordLogs();
        vm.startPrank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(currency, contractor, DUE, REV, DIS, payee, bps);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createAndDeposit{value: currency == address(0) ? 1 : 0}(
            currency, contractor, DUE, REV, DIS, payee, bps, 1
        );
        vm.stopPrank();
        assertEq(vm.getRecordedLogs().length, 0);
        assertEq(core.nextOrderId(), next);
        assertEq(core.getOrder(next).client, address(0));
        assertEq(client.balance, eth);
        assertEq(token.balanceOf(client), balance);
        if (currency != address(0)) assertEq(token.allowance(client, address(core)), 1);
    }
}
