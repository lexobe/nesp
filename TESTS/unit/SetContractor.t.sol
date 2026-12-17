// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {ReentryProbeToken} from "../helpers/Fixtures.sol";

contract AssignmentWallet {
    function execute(address target, bytes calldata data) external payable returns (bytes memory result) {
        (bool ok, bytes memory out) = target.call{value: msg.value}(data);
        if (!ok) assembly ("memory-safe") { revert(add(out, 32), mload(out)) }
        return out;
    }
    receive() external payable {}
}

contract SetContractorTest is BaseTest {
    function _open(bool erc20) internal returns (uint256 id) {
        vm.startPrank(client);
        if (erc20) token.approve(address(core), ESCROW_AMOUNT);
        id = core.createAndDeposit{value: erc20 ? 0 : ESCROW_AMOUNT}(
            erc20 ? address(token) : address(0), address(0), DUE_SEC, REV_SEC, DIS_SEC,
            address(0), 0, ESCROW_AMOUNT
        );
        vm.stopPrank();
    }

    function _set(uint256 id, address who) internal {
        vm.prank(client);
        core.setContractor(id, who);
    }

    function _assertOnlyContractorChanged(uint256 id, Order memory beforeOrder, address who) internal view {
        beforeOrder.contractor = who;
        assertEq(abi.encode(core.getOrder(id)), abi.encode(beforeOrder), "all other order fields unchanged");
    }

    function test_OpenETHCanBeFundedBeforeChoosingAndAcceptedAfterwards() public {
        uint256 id = _open(false);
        assertEq(core.getOrder(id).contractor, address(0));
        assertEq(core.getOrder(id).escrow, ESCROW_AMOUNT);
        for (uint256 i; i < 4; ++i) {
            address actor = i == 0 ? client : i == 1 ? contractor : i == 2 ? governance : thirdParty;
            vm.prank(actor);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.acceptOrder(id);
        }
        vm.prank(address(0));
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(id);
        _set(id, contractor);
        vm.prank(contractor);
        core.acceptOrder(id);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Executing));
        assertEq(core.getOrder(id).contractor, contractor);
        assertEq(core.getOrder(id).escrow, ESCROW_AMOUNT);
    }

    function test_OpenERC20FundingAndAssignmentMoveNoFundsOrOtherFields() public {
        uint256 id = _open(true);
        Order memory beforeOrder = core.getOrder(id);
        uint256 balance = token.balanceOf(address(core));
        uint256 clientBalance = token.balanceOf(client);
        uint256 nextId = core.nextOrderId();
        _set(id, contractor);
        _assertOnlyContractorChanged(id, beforeOrder, contractor);
        assertEq(core.nextOrderId(), nextId);
        assertEq(token.balanceOf(address(core)), balance);
        assertEq(token.balanceOf(client), clientBalance);
        assertEq(core.withdrawableOf(address(token), client), 0);
        assertEq(core.withdrawableOf(address(token), contractor), 0);
        assertEq(core.donationBalance(address(token)), 0);
        assertEq(core.lockedForfeitBalance(address(token)), 0);
        assertFalse(core.contractorCanSettle(id));
        vm.prank(contractor);
        core.acceptOrder(id);
    }

    function test_ABSwitchRemovesOldWalletAcceptAndCancelRights() public {
        uint256 id = _open(false);
        _set(id, contractor);
        _set(id, thirdParty);
        vm.startPrank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(id);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(id, ESCROW_AMOUNT);
        vm.stopPrank();
        vm.prank(thirdParty);
        core.acceptOrder(id);
        assertEq(core.getOrder(id).contractor, thirdParty);
    }

    function test_ABAReturnRestoresCurrentWalletWithoutNewRound() public {
        uint256 id = _open(false);
        _set(id, contractor);
        _set(id, thirdParty);
        _set(id, contractor);
        vm.prank(thirdParty);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(id);
        vm.prank(contractor);
        core.acceptOrder(id);
        assertFalse(core.contractorCanSettle(id));
    }

    function test_ClearToZeroAndSameValueAreAllowedAndTraceable() public {
        uint256 id = _open(false);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.ContractorSet(id, address(0), contractor);
        _set(id, contractor);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.ContractorSet(id, contractor, contractor);
        _set(id, contractor);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.ContractorSet(id, contractor, address(0));
        _set(id, address(0));
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(id);
    }

    function test_ReassignFirstAndAcceptFirstHaveDifferentAtomicOutcomes() public {
        uint256 a = _open(false);
        _set(a, contractor);
        _set(a, thirdParty);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(a);
        uint256 b = _open(false);
        _set(b, contractor);
        vm.prank(contractor);
        core.acceptOrder(b);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setContractor(b, thirdParty);
        assertEq(core.getOrder(b).contractor, contractor);
    }

    function test_OnlyClientCanAssignAndCannotAssignItself() public {
        uint256 id = _open(false);
        for (uint256 i; i < 3; ++i) {
            vm.prank(i == 0 ? contractor : i == 1 ? thirdParty : governance);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.setContractor(id, contractor);
        }
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.setContractor(id, client);
        uint256 unknown = core.nextOrderId() + 100;
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrOrderNotFound.selector);
        core.setContractor(unknown, contractor);
    }

    function test_GiftsToUnassignedOrderStillRefundOnlyClient() public {
        uint256 id = _open(false);
        vm.prank(thirdParty);
        core.depositEscrow{value: ESCROW_AMOUNT}(id, ESCROW_AMOUNT);
        vm.prank(client);
        core.cancelOrder(id, 2 * ESCROW_AMOUNT);
        assertEq(core.getOrder(id).escrow, 0);
        assertEq(core.withdrawableOf(address(0), client), 2 * ESCROW_AMOUNT);
        assertEq(core.withdrawableOf(address(0), thirdParty), 0);
        uint256 beforeBalance = client.balance;
        vm.prank(client);
        core.withdraw(address(0));
        assertEq(client.balance, beforeBalance + 2 * ESCROW_AMOUNT);
        assertEq(core.withdrawableOf(address(0), client), 0);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setContractor(id, contractor);
    }

    function test_ContractWalletClientAndContractorUseTheirOwnAddresses() public {
        AssignmentWallet buyer = new AssignmentWallet();
        AssignmentWallet seller = new AssignmentWallet();
        bytes memory out = buyer.execute{value: ESCROW_AMOUNT}(address(core), abi.encodeCall(
            core.createAndDeposit, (address(0), address(0), uint48(0), uint48(0), uint48(0), address(0), uint16(0), ESCROW_AMOUNT)
        ));
        uint256 id = abi.decode(out, (uint256));
        buyer.execute(address(core), abi.encodeCall(core.setContractor, (id, address(seller))));
        seller.execute(address(core), abi.encodeCall(core.acceptOrder, (id)));
        assertEq(core.getOrder(id).client, address(buyer));
        assertEq(core.getOrder(id).contractor, address(seller));
    }

    function testFuzz_AssignmentChangesOnlyContractor(address who, bool erc20) public {
        vm.assume(who != client);
        uint256 id = _open(erc20);
        Order memory beforeOrder = core.getOrder(id);
        _set(id, who);
        _assertOnlyContractorChanged(id, beforeOrder, who);
    }

    function test_AssignmentNeverChangesAnotherOrder() public {
        uint256 a = _open(false);
        uint256 b = _open(true);
        Order memory untouched = core.getOrder(b);
        _set(a, contractor);
        assertEq(abi.encode(core.getOrder(b)), abi.encode(untouched));
    }

    function test_TokenClientCannotReassignDuringItsDepositCallback() public {
        ReentryProbeToken probe = new ReentryProbeToken();
        vm.prank(address(probe));
        uint256 id = core.createOrder(address(probe), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0);
        probe.mint(client, ESCROW_AMOUNT);
        bytes[] memory calls = new bytes[](1);
        calls[0] = abi.encodeCall(core.setContractor, (id, thirdParty));
        probe.arm(address(core), calls);
        vm.startPrank(client);
        probe.approve(address(core), ESCROW_AMOUNT);
        core.depositEscrow(id, ESCROW_AMOUNT);
        vm.stopPrank();
        assertEq(probe.errorCount(), 1);
        assertEq(probe.errors(0), abi.encodeWithSelector(NESPCore.ErrReentrant.selector));
        assertEq(probe.succeeded(), 0);
        assertEq(core.getOrder(id).client, address(probe));
        assertEq(core.getOrder(id).contractor, contractor);
        assertEq(core.getOrder(id).escrow, ESCROW_AMOUNT);
    }

    function test_RestrictedPauseDoesNotBlockExistingOrderAssignment() public {
        uint256 id = _open(false);
        vm.prank(governance);
        core.schedulePause(true);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
        Order memory beforeOrder = core.getOrder(id);
        _set(id, contractor);
        _assertOnlyContractorChanged(id, beforeOrder, contractor);
    }

    function testFuzz_RejectAssignmentInEveryLaterLifecycleState(uint8 state) public {
        state = uint8(bound(state, uint8(OrderState.Executing), uint8(OrderState.Cancelled)));
        uint256 id = _open(false);
        _set(id, contractor);
        if (state == uint8(OrderState.Cancelled)) {
            vm.prank(client);
            core.cancelOrder(id, ESCROW_AMOUNT);
        } else {
            vm.prank(contractor);
            core.acceptOrder(id);
            if (state == uint8(OrderState.Reviewing)) {
                vm.prank(contractor); core.markReady(id);
            } else if (state == uint8(OrderState.Settled)) {
                uint256 expectedE1 = core.getOrder(id).escrow;
                vm.prank(client); core.settle(id, expectedE1);
            } else if (state == uint8(OrderState.Disputing) || state == uint8(OrderState.Forfeited)) {
                vm.prank(contractor);
                core.markReady(id);
                vm.prank(client); core.raiseDispute(id);
                if (state == uint8(OrderState.Forfeited)) {
                    vm.warp(block.timestamp + DIS_SEC); core.timeoutForfeit(id);
                }
            }
        }
        Order memory beforeOrder = core.getOrder(id);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setContractor(id, thirdParty);
        assertEq(abi.encode(core.getOrder(id)), abi.encode(beforeOrder));
    }
}
