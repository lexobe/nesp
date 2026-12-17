// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, SettleActor, BalanceKind} from "core/Types.sol";
import {INESPEvents} from "interfaces/INESPEvents.sol";

/// @notice Allowed transitions (SPEC/zh/spec-full §3), terminal freeze, and one-shot anchors.
contract StateMachineSkillTest is NESPHarness, INESPEvents {
    function _snap(uint256 id) internal view returns (Order memory) {
        return core.getOrder(id);
    }

    function _requireRevert(address who, bytes memory data, bytes4 selector) internal {
        vm.prank(who);
        (bool ok, bytes memory ret) = address(core).call(data);
        assertFalse(ok, "call succeeded");
        assertGe(ret.length, 4);
        assertEq(bytes4(ret), selector);
    }

    function test_E1_accept_sets_executing_and_start_once() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        uint256 ts = block.timestamp;
        vm.expectEmit(true, false, false, true, address(core));
        emit Accepted(id, ONE);
        _accept(id);
        Order memory order = _snap(id);
        assertEq(uint256(order.state), uint256(OrderState.Executing));
        assertEq(order.startTime, uint48(ts));
        assertEq(order.readyAt, 0);
        assertEq(order.disputeStart, 0);
        assertEq(order.escrow, ONE);
        _requireRevert(contractor, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
        assertEq(_snap(id).startTime, uint48(ts));
    }

    function test_E2_cancel_initialized_clears_escrow() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        vm.expectEmit(true, false, false, true, address(core));
        emit Cancelled(id, client, OrderState.Initialized, ONE, false);
        vm.prank(client);
        core.cancelOrder(id, ONE);
        Order memory order = _snap(id);
        assertEq(uint256(order.state), uint256(OrderState.Cancelled));
        assertEq(order.escrow, 0);
        assertEq(core.withdrawableOf(address(0), client), ONE);
    }

    function test_E3_E8_E4_review_and_executing_pay() public {
        uint256 direct = _ethOrder();
        _depositEth(direct, ONE);
        _accept(direct);
        vm.prank(client);
        core.settle(direct, ONE);
        assertEq(uint256(_snap(direct).state), uint256(OrderState.Settled));
        assertEq(_snap(direct).escrow, 0);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);

        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        uint256 ts = block.timestamp;
        vm.expectEmit(true, false, false, true, address(core));
        emit ReadyMarked(id, uint48(ts));
        _ready(id);
        assertEq(_snap(id).readyAt, uint48(ts));
        assertEq(uint256(_snap(id).state), uint256(OrderState.Reviewing));
        vm.prank(client);
        core.settle(id, ONE);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Settled));
        assertEq(_snap(id).escrow, 0);
    }

    function test_E10_only_client_after_delivery_writes_dispute_start_once() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        bytes memory raise = abi.encodeCall(core.raiseDispute, id);
        _requireRevert(client, raise, NESPCore.ErrInvalidState.selector);
        _requireRevert(contractor, raise, NESPCore.ErrInvalidState.selector);
        _ready(id);
        _requireRevert(contractor, raise, NESPCore.ErrUnauthorized.selector);
        assertEq(_snap(id).disputeStart, 0);
        vm.expectEmit(true, true, false, true, address(core));
        emit DisputeRaised(id, client);
        _dispute(id);
        uint48 ts = _snap(id).disputeStart;
        assertEq(ts, block.timestamp);
        vm.warp(block.timestamp + 1);
        _requireRevert(client, raise, NESPCore.ErrInvalidState.selector);
        assertEq(_snap(id).disputeStart, ts);
    }

    function test_E6_E7_cancel_from_executing() public {
        uint256 byClient = _ethOrder();
        _depositEth(byClient, ONE);
        _accept(byClient);
        vm.warp(_snap(byClient).startTime + DUE);
        vm.prank(client);
        core.cancelOrder(byClient, ONE);
        assertEq(uint256(_snap(byClient).state), uint256(OrderState.Cancelled));
        assertEq(_snap(byClient).escrow, 0);

        uint256 byContractor = _ethOrder();
        _depositEth(byContractor, ONE);
        _accept(byContractor);
        vm.prank(contractor);
        core.cancelOrder(byContractor, ONE);
        assertEq(uint256(_snap(byContractor).state), uint256(OrderState.Cancelled));
        assertEq(_snap(byContractor).escrow, 0);
        assertEq(core.withdrawableOf(address(0), client), ONE * 2);
    }

    function test_E9_timeout_settle_and_E11_review_cancel() public {
        uint256 settleId = _ethOrder();
        _depositEth(settleId, ONE);
        _toReviewing(settleId);
        vm.warp(_snap(settleId).readyAt + REV);
        vm.prank(stranger);
        core.timeoutSettle(settleId);
        assertEq(uint256(_snap(settleId).state), uint256(OrderState.Settled));
        assertEq(_snap(settleId).escrow, 0);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);

        uint256 cancelId = _ethOrder();
        _depositEth(cancelId, ONE);
        _toReviewing(cancelId);
        vm.prank(contractor);
        core.cancelOrder(cancelId, ONE);
        assertEq(uint256(_snap(cancelId).state), uint256(OrderState.Cancelled));
        assertEq(_snap(cancelId).escrow, 0);
    }

    function test_funding_order_and_early_full_collection() public {
        uint256 id = _ethOrder();
        _depositEth(id, 100);
        uint256 beforeAcceptance = vm.snapshotState();
        _depositEth(id, 20);
        _accept(id);
        assertEq(_snap(id).escrow, 120);
        assertFalse(core.contractorCanSettle(id));
        _requireRevert(contractor, abi.encodeCall(core.settle, (id, 120)), NESPCore.ErrUnauthorized.selector);
        assertTrue(vm.revertToStateAndDelete(beforeAcceptance));
        _accept(id);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrFrozen.selector);
        core.depositEscrow{value: 20}(id, 20);
        assertEq(_snap(id).escrow, 100);
        assertFalse(core.contractorCanSettle(id));
        vm.prank(client);
        core.depositEscrow{value: 20}(id, 100, 20);
        assertTrue(core.contractorCanSettle(id));
        vm.prank(contractor);
        core.settle(id, 120);
        assertEq(core.withdrawableOf(address(0), contractor), 120);
        assertEq(_snap(id).readyAt, 0);
    }

    function test_E12_client_pays_original_amount_or_seller_collects_a_grant() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        _requireRevert(contractor, abi.encodeCall(core.settle, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        vm.expectEmit(true, false, false, true, address(core));
        emit Settled(id, ONE, ONE, SettleActor.Client);
        vm.prank(client);
        core.settle(id, ONE);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);

        id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        vm.prank(client);
        core.depositEscrow{value: 1}(id, ONE, 1);
        assertTrue(core.contractorCanSettle(id));
        _ready(id);
        assertTrue(core.contractorCanSettle(id));
        _dispute(id);
        assertTrue(core.contractorCanSettle(id));
        vm.expectEmit(true, false, false, true, address(core));
        emit Settled(id, ONE + 1, ONE + 1, SettleActor.Contractor);
        vm.prank(contractor);
        core.settle(id, ONE + 1);
        assertFalse(core.contractorCanSettle(id));
        assertEq(core.withdrawableOf(address(0), contractor), 2 * ONE + 1);
    }

    function test_E14_reduction_to_zero_refunds_remaining_and_terminates() public {
        uint256 id = _ethOrderWithFee(10_000);
        _depositEth(id, ONE);
        _toDisputing(id);
        vm.prank(contractor);
        core.decreaseAmount(id, ONE, ONE / 2);
        vm.expectEmit(true, false, false, true, address(core));
        emit Cancelled(id, contractor, OrderState.Disputing, ONE / 2, true);
        vm.prank(contractor);
        core.decreaseAmount(id, ONE / 2, 0);
        assertEq(core.withdrawableOf(address(0), client), ONE);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
        assertEq(core.withdrawableOf(address(0), feeTo), 0);
        assertEq(_snap(id).escrow, 0);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Cancelled));
        _requireRevert(client, abi.encodeCall(core.settle, (id, 0)), NESPCore.ErrInvalidState.selector);
        _requireRevert(contractor, abi.encodeCall(core.decreaseAmount, (id, 0, 0)), NESPCore.ErrInvalidState.selector);
        vm.warp(_snap(id).disputeStart + DIS);
        _requireRevert(stranger, abi.encodeCall(core.timeoutForfeit, id), NESPCore.ErrInvalidState.selector);
    }

    function test_E13_timeout_forfeit_clears_escrow_into_pool() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        vm.warp(_snap(id).disputeStart + DIS);
        vm.expectEmit(true, false, false, true, address(core));
        emit Forfeited(id, address(0), ONE);
        vm.prank(stranger);
        core.timeoutForfeit(id);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Forfeited));
        assertEq(_snap(id).escrow, 0);
        assertEq(core.donationBalance(address(0)), ONE);
        assertEq(core.withdrawableOf(address(0), client), 0);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
    }

    function test_forbidden_transitions_revert() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _requireRevert(contractor, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(client, abi.encodeCall(core.settle, (id, 0)), NESPCore.ErrInvalidState.selector);
        _requireRevert(client, abi.encodeWithSignature("raiseDispute(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutSettle(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutForfeit(uint256)", id), NESPCore.ErrInvalidState.selector);
        _accept(id);
        _requireRevert(contractor, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        _ready(id);
        _requireRevert(client, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        _dispute(id);
        _requireRevert(client, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        _requireRevert(contractor, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(client, abi.encodeCall(core.settle, (id, 0)), NESPCore.ErrInvalidAmount.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutSettle(uint256)", id), NESPCore.ErrInvalidState.selector);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Disputing));
        assertEq(_snap(id).escrow, ONE);
    }

    function test_terminal_states_stay_frozen() public {
        uint256 settled = _ethOrder();
        _depositEth(settled, ONE);
        _accept(settled);
        vm.prank(client);
        core.settle(settled, ONE);

        uint256 forfeited = _ethOrder();
        _depositEth(forfeited, ONE);
        _toDisputing(forfeited);
        vm.warp(_snap(forfeited).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(forfeited);

        uint256 cancelled = _ethOrder();
        _depositEth(cancelled, ONE);
        vm.prank(contractor);
        core.cancelOrder(cancelled, ONE);

        uint256[3] memory ids = [settled, forfeited, cancelled];
        for (uint256 i; i < ids.length; i++) {
            uint256 id = ids[i];
            Order memory before = _snap(id);
            _requireRevert(contractor, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(client, abi.encodeCall(core.cancelOrder, (id, 0)), NESPCore.ErrInvalidState.selector);
            _requireRevert(contractor, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(client, abi.encodeCall(core.settle, (id, 0)), NESPCore.ErrInvalidState.selector);
            _requireRevert(client, abi.encodeWithSignature("raiseDispute(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(stranger, abi.encodeWithSignature("timeoutSettle(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(stranger, abi.encodeWithSignature("timeoutForfeit(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(
                client, abi.encodeWithSignature("extendDue(uint256,uint48)", id, uint48(DUE + 1)), NESPCore.ErrInvalidState.selector
            );
            _requireRevert(
                contractor,
                abi.encodeWithSignature("extendReview(uint256,uint48)", id, uint48(REV + 1)),
                NESPCore.ErrInvalidState.selector
            );
            vm.prank(stranger);
            (bool deposited,) = address(core).call{value: 1}(abi.encodeWithSignature("depositEscrow(uint256,uint256)", id, 1));
            assertFalse(deposited);
            _requireRevert(client, abi.encodeWithSignature("depositEscrow(uint256,uint256,uint256)", id, 0, 1),
                NESPCore.ErrInvalidState.selector);
            _requireRevert(contractor, abi.encodeCall(core.decreaseAmount, (id, 0, 0)), NESPCore.ErrInvalidState.selector);
            assertFalse(core.contractorCanSettle(id));
            Order memory frozen = _snap(id);
            assertEq(uint256(frozen.state), uint256(before.state));
            assertEq(frozen.escrow, before.escrow);
            assertEq(frozen.escrow, 0);
            assertEq(frozen.startTime, before.startTime);
            assertEq(frozen.readyAt, before.readyAt);
            assertEq(frozen.disputeStart, before.disputeStart);
            assertEq(frozen.dueSec, before.dueSec);
            assertEq(frozen.revSec, before.revSec);
            assertEq(frozen.disSec, before.disSec);
        }
    }

    function test_anchors_are_written_once_and_never_decrease() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        assertEq(_snap(id).startTime, 0);
        assertEq(_snap(id).readyAt, 0);
        assertEq(_snap(id).disputeStart, 0);
        uint256 t0 = 1_000_000;
        vm.warp(t0);
        _accept(id);
        assertEq(_snap(id).startTime, uint48(t0));
        vm.warp(t0 + 10);
        vm.prank(client);
        core.extendDue(id, DUE + 5);
        assertEq(_snap(id).startTime, uint48(t0));
        assertEq(_snap(id).readyAt, 0);
        _ready(id);
        assertEq(_snap(id).readyAt, uint48(t0 + 10));
        assertEq(_snap(id).startTime, uint48(t0));
        vm.warp(t0 + 12);
        vm.prank(contractor);
        core.extendReview(id, REV + 5);
        assertEq(_snap(id).readyAt, uint48(t0 + 10));
        _dispute(id);
        assertEq(_snap(id).disputeStart, uint48(t0 + 12));
        assertEq(_snap(id).startTime, uint48(t0));
        assertEq(_snap(id).readyAt, uint48(t0 + 10));
        vm.warp(t0 + 20);
        _requireRevert(
            client, abi.encodeWithSignature("extendDue(uint256,uint48)", id, uint48(DUE + 9)), NESPCore.ErrInvalidState.selector
        );
        _requireRevert(
            contractor,
            abi.encodeWithSignature("extendReview(uint256,uint48)", id, uint48(REV + 9)),
            NESPCore.ErrInvalidState.selector
        );
        Order memory order = _snap(id);
        assertEq(order.startTime, uint48(t0));
        assertEq(order.readyAt, uint48(t0 + 10));
        assertEq(order.disputeStart, uint48(t0 + 12));
        assertEq(order.disSec, DIS);
        assertTrue(order.readyAt >= order.startTime);
        assertTrue(order.disputeStart >= order.readyAt);
    }

    function test_settled_actor_matches_path() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toReviewing(id);
        vm.warp(_snap(id).readyAt + REV);
        vm.expectEmit(true, false, false, true, address(core));
        emit Settled(id, ONE, ONE, SettleActor.Timeout);
        vm.prank(stranger);
        core.timeoutSettle(id);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Settled));
    }

    function test_full_refund_has_one_credit_then_one_cancellation() public {
        uint256 id = _ethOrderWithFee(10_000);
        _depositEth(id, 100);
        _toDisputing(id);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        vm.prank(client);
        core.withdraw(address(0));
        uint256 snapshot = vm.snapshotState();
        _checkFullRefund(id, false);
        assertTrue(vm.revertToStateAndDelete(snapshot));
        _checkFullRefund(id, true);
    }

    function _checkFullRefund(uint256 id, bool viaDecrease) internal {
        vm.recordLogs();
        vm.prank(contractor);
        if (viaDecrease) core.decreaseAmount(id, 60, 0);
        else core.cancelOrder(id, 60);
        Vm.Log[] memory entries = vm.getRecordedLogs();
        assertEq(entries.length, 2);
        assertEq(entries[0].emitter, address(core));
        assertEq(entries[0].topics[0], INESPEvents.BalanceCredited.selector);
        assertEq(entries[0].topics[1], bytes32(id));
        assertEq(entries[0].topics[2], bytes32(uint256(uint160(client))));
        assertEq(entries[0].data, abi.encode(address(0), uint256(60), BalanceKind.Refund));
        assertEq(entries[1].emitter, address(core));
        assertEq(entries[1].topics[0], INESPEvents.Cancelled.selector);
        assertEq(entries[1].topics[1], bytes32(id));
        assertEq(entries[1].data, abi.encode(contractor, OrderState.Disputing, uint256(60), viaDecrease));
        assertEq(uint256(_snap(id).state), uint256(OrderState.Cancelled));
        assertEq(_snap(id).escrow, 0);
        assertFalse(core.contractorCanSettle(id));
        assertEq(core.withdrawableOf(address(0), client), 60);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
        assertEq(core.withdrawableOf(address(0), feeTo), 0);
    }

    function test_free_completion_cancellation_and_forfeit_have_distinct_receipts() public {
        uint256 id = _ethOrderWithFee(10_000);
        _toReviewing(id);
        uint256 beforeDispute = vm.snapshotState();
        vm.warp(_snap(id).readyAt + REV);
        vm.recordLogs();
        core.timeoutSettle(id);
        _checkZero(id, OrderState.Settled, INESPEvents.Settled.selector, abi.encode(0, 0, SettleActor.Timeout));
        assertTrue(vm.revertToStateAndDelete(beforeDispute));
        _dispute(id);
        uint256 beforeClose = vm.snapshotState();
        vm.recordLogs();
        vm.prank(client);
        core.settle(id, 0);
        _checkZero(id, OrderState.Settled, INESPEvents.Settled.selector, abi.encode(0, 0, SettleActor.Client));
        assertTrue(vm.revertToState(beforeClose));
        _requireRevert(contractor, abi.encodeCall(core.decreaseAmount, (id, 0, 0)), NESPCore.ErrInvalidAmount.selector);
        vm.recordLogs();
        vm.prank(contractor);
        core.cancelOrder(id, 0);
        _checkZero(id, OrderState.Cancelled, INESPEvents.Cancelled.selector,
            abi.encode(contractor, OrderState.Disputing, uint256(0), false));
        assertTrue(vm.revertToStateAndDelete(beforeClose));
        vm.warp(_snap(id).disputeStart + DIS);
        vm.recordLogs();
        core.timeoutForfeit(id);
        _checkZero(id, OrderState.Forfeited, INESPEvents.Forfeited.selector, abi.encode(address(0), uint256(0)));
    }

    function _checkZero(uint256 id, OrderState expected, bytes32 topic, bytes memory data) internal {
        Vm.Log[] memory entries = vm.getRecordedLogs();
        assertEq(entries.length, 1);
        assertEq(entries[0].emitter, address(core));
        assertEq(entries[0].topics[0], topic);
        assertEq(entries[0].topics[1], bytes32(id));
        assertEq(entries[0].data, data);
        assertEq(uint256(_snap(id).state), uint256(expected));
        assertEq(_snap(id).escrow, 0);
        assertFalse(core.contractorCanSettle(id));
        assertEq(core.withdrawableOf(address(0), client), 0);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
        assertEq(core.withdrawableOf(address(0), feeTo), 0);
        assertEq(core.donationBalance(address(0)), 0);
        assertEq(core.lockedForfeitBalance(address(0)), 0);
    }
}
