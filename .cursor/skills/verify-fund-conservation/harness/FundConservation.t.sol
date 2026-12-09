// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState} from "core/Types.sol";

/// @notice Charges 1 wei only when the core sends tokens out. Deposits deliver the full amount.
contract ExitFeeToken {
    address public immutable core;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    constructor(address core_) {
        core = core_;
    }

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        uint256 delivered = msg.sender == core ? amount - 1 : amount;
        balanceOf[msg.sender] -= delivered;
        balanceOf[to] += delivered;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        allowance[from][msg.sender] -= amount;
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}

/// @notice INV.4, INV.8, INV.10, INV.14, A ≤ E, escrow monotone until a terminal clear.
contract FundConservationSkillTest is NESPHarness {
    function _ids(uint256 a) internal pure returns (uint256[] memory ids) {
        ids = new uint256[](1);
        ids[0] = a;
    }

    function _ids2(uint256 a, uint256 b) internal pure returns (uint256[] memory ids) {
        ids = new uint256[](2);
        ids[0] = a;
        ids[1] = b;
    }

    function test_eth_identity_across_deposit_settle_and_pull() public {
        uint256 id = _ethOrder();
        assertEq(_holdings(address(0)), _accounted(address(0), _ids(id)));
        _depositEth(id, ONE);
        assertEq(core.getOrder(id).escrow, ONE);
        assertEq(_holdings(address(0)), _accounted(address(0), _ids(id)));
        _accept(id);
        vm.prank(client);
        core.approveReceipt(id);
        assertEq(core.getOrder(id).escrow, 0);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);
        assertEq(core.withdrawableOf(address(0), client), 0);
        assertEq(_holdings(address(0)), _accounted(address(0), _ids(id)));
        uint256 contractorBefore = contractor.balance;
        vm.prank(contractor);
        core.withdraw(address(0));
        assertEq(contractor.balance, contractorBefore + ONE);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
        assertEq(_holdings(address(0)), 0);
        assertEq(_holdings(address(0)), _accounted(address(0), _ids(id)));
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
    }

    function test_erc20_identity_and_forfeit_isolation() public {
        uint256 liveId = _erc20Order();
        _depositErc20(liveId, ONE);
        uint256 deadId = _erc20Order();
        _depositErc20(deadId, 3 ether);
        _toDisputing(deadId);
        vm.warp(core.getOrder(deadId).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(deadId);
        assertEq(core.getOrder(deadId).escrow, 0);
        assertEq(core.forfeitBalance(address(token)), 3 ether);
        assertEq(core.withdrawableOf(address(token), client), 0);
        assertEq(core.withdrawableOf(address(token), contractor), 0);
        assertEq(token.balanceOf(address(core)), _accounted(address(token), _ids2(liveId, deadId)));

        uint256 userBefore = token.balanceOf(client);
        vm.prank(governance);
        core.withdrawForfeit(address(token), governance, 1 ether);
        assertEq(core.forfeitBalance(address(token)), 2 ether);
        assertEq(token.balanceOf(governance), 1 ether);
        assertEq(token.balanceOf(client), userBefore);
        assertEq(core.withdrawableOf(address(token), client), 0);
        assertEq(token.balanceOf(address(core)), _accounted(address(token), _ids2(liveId, deadId)));
    }

    function test_fee_conservation_on_full_and_partial_settle() public {
        uint256 full = _ethOrderWithFee(250);
        _depositEth(full, 10_000);
        _accept(full);
        vm.prank(client);
        core.approveReceipt(full);
        uint256 fee = (10_000 * 250) / 10_000;
        assertEq(core.withdrawableOf(address(0), contractor), 10_000 - fee);
        assertEq(core.withdrawableOf(address(0), feeTo), fee);
        assertEq(core.withdrawableOf(address(0), client), 0);
        assertEq(
            core.withdrawableOf(address(0), contractor) + core.withdrawableOf(address(0), feeTo)
                + core.withdrawableOf(address(0), client),
            10_000
        );
        assertEq(core.getOrder(full).escrow, 0);

        uint256 partialId = _ethOrderWithFee(250);
        _depositEth(partialId, 10_000);
        _toDisputing(partialId);
        uint256 amount = 6_000;
        _settleSigned(partialId, address(0), amount);
        uint256 negotiatedFee = (amount * 250) / 10_000;
        uint256 payout = amount - negotiatedFee;
        uint256 refund = 10_000 - amount;
        assertEq(core.withdrawableOf(address(0), contractor), (10_000 - fee) + payout);
        assertEq(core.withdrawableOf(address(0), client), refund);
        assertEq(core.withdrawableOf(address(0), feeTo), fee + negotiatedFee);
        assertEq(payout + refund + negotiatedFee, 10_000);
        assertEq(core.getOrder(partialId).escrow, 0);
        assertEq(_holdings(address(0)), _accounted(address(0), _ids2(full, partialId)));
    }

    function test_single_credit_and_A_le_E() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        vm.prank(client);
        core.approveReceipt(id);
        uint256 once = core.withdrawableOf(address(0), contractor);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.approveReceipt(id);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutSettle(id);
        assertEq(core.withdrawableOf(address(0), contractor), once);
        assertEq(core.getOrder(id).escrow, 0);

        uint256 disputed = _ethOrder();
        _depositEth(disputed, ONE);
        _toDisputing(disputed);
        uint256 deadline = block.timestamp + 100;
        bytes memory clientSig = _sign(CLIENT_PK, disputed, address(0), ONE + 1, client, contractor, 0, deadline);
        bytes memory contractorSig =
            _sign(CONTRACTOR_PK, disputed, address(0), ONE + 1, client, contractor, 0, deadline);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrOverEscrow.selector);
        core.settleWithSigs(disputed, ONE + 1, client, contractor, 0, deadline, clientSig, contractorSig);
        assertEq(core.getOrder(disputed).escrow, ONE);
        assertEq(uint256(core.getOrder(disputed).state), uint256(OrderState.Disputing));
    }

    function test_escrow_grows_until_a_terminal_path_zeroes_it() public {
        uint256 id = _ethOrder();
        _depositEth(id, 5);
        uint256 mid = core.getOrder(id).escrow;
        vm.prank(stranger);
        core.depositEscrow{value: 7}(id, 7);
        assertGt(core.getOrder(id).escrow, mid);
        _accept(id);
        uint256 executing = core.getOrder(id).escrow;
        vm.prank(client);
        core.depositEscrow{value: 1}(id, 1);
        assertEq(core.getOrder(id).escrow, executing + 1);
        vm.prank(client);
        core.approveReceipt(id);
        assertEq(core.getOrder(id).escrow, 0);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
    }

    function test_pull_does_not_transfer_on_settle() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        uint256 contractorBefore = contractor.balance;
        uint256 coreBefore = address(core).balance;
        _accept(id);
        vm.prank(client);
        core.approveReceipt(id);
        assertEq(contractor.balance, contractorBefore);
        assertEq(address(core).balance, coreBefore);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);
    }

    function testFuzz_fee_identity(uint96 rawEscrow, uint16 bps, uint96 rawAmount) public {
        uint256 escrowAmt = uint256(rawEscrow % 1_000_000) + 1;
        uint16 feeBps = bps % 10_001;
        uint256 amount = uint256(rawAmount) % (escrowAmt + 1);
        uint256 id = _ethOrderWithFee(feeBps);
        _depositEth(id, escrowAmt);
        _toDisputing(id);
        _settleSigned(id, address(0), amount);
        uint256 fee = feeBps == 0 || amount == 0 ? 0 : (amount * uint256(feeBps)) / 10_000;
        uint256 payout = amount - fee;
        uint256 refund = escrowAmt - amount;
        assertEq(core.withdrawableOf(address(0), contractor), payout);
        assertEq(core.withdrawableOf(address(0), client), refund);
        assertEq(core.withdrawableOf(address(0), feeTo), fee);
        assertEq(payout + refund + fee, escrowAmt);
        assertLe(amount, escrowAmt);
        assertEq(core.getOrder(id).escrow, 0);
        assertEq(address(core).balance, _accounted(address(0), _ids(id)));
    }

    /// @dev SPEC/zh §4.3 INV.8. Direct ETH via receive() is audit M-2, accepted and unfixed.
    function test_receive_does_not_create_unaccounted_eth() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        (bool ok,) = address(core).call{value: ONE}("");
        assertTrue(ok);
        assertEq(address(core).balance, _accounted(address(0), _ids(id)));
    }

    /// @dev SPEC/zh §12.1 and INV.8: forfeitBalance decrease must equal tokens actually sent.
    function test_withdrawForfeit_matches_token_delta() public {
        ExitFeeToken exitFee = new ExitFeeToken(address(core));
        exitFee.mint(client, 100 ether);
        vm.prank(client);
        uint256 id = core.createOrder(address(exitFee), contractor, DUE, REV, DIS, address(0), 0);
        vm.startPrank(client);
        exitFee.approve(address(core), 10 ether);
        core.depositEscrow(id, 10 ether);
        vm.stopPrank();
        _accept(id);
        vm.prank(client);
        core.raiseDispute(id);
        vm.warp(core.getOrder(id).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(id);
        assertEq(core.forfeitBalance(address(exitFee)), 10 ether);
        uint256 before = exitFee.balanceOf(address(core));
        // dd0f798: a transfer that moves less than `amount` reverts, so the debit can never exceed what left.
        vm.prank(governance);
        vm.expectRevert(bytes("Fee-on-transfer not supported"));
        core.withdrawForfeit(address(exitFee), governance, 10 ether);
        assertEq(exitFee.balanceOf(address(core)), before);
        assertEq(core.forfeitBalance(address(exitFee)), 10 ether);
    }
}
