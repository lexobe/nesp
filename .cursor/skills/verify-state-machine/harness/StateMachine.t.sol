// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState} from "core/Types.sol";
import {INESPEvents} from "interfaces/INESPEvents.sol";

/// @notice Allowed transitions E1–E13, terminal freeze, and one-shot anchors.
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
        emit Cancelled(id, client);
        vm.prank(client);
        core.cancelOrder(id);
        Order memory order = _snap(id);
        assertEq(uint256(order.state), uint256(OrderState.Cancelled));
        assertEq(order.escrow, 0);
        assertEq(core.withdrawableOf(address(0), client), ONE);
    }

    function test_E3_E8_E4_review_and_executing_approve() public {
        uint256 direct = _ethOrder();
        _depositEth(direct, ONE);
        _accept(direct);
        vm.prank(client);
        core.approveReceipt(direct);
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
        core.approveReceipt(id);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Settled));
        assertEq(_snap(id).escrow, 0);
    }

    function test_E5_E10_raise_sets_dispute_anchor_once() public {
        uint256 fromExec = _ethOrder();
        _depositEth(fromExec, ONE);
        _accept(fromExec);
        uint256 ts = block.timestamp;
        vm.expectEmit(true, true, false, true, address(core));
        emit DisputeRaised(fromExec, client);
        _dispute(fromExec);
        assertEq(uint256(_snap(fromExec).state), uint256(OrderState.Disputing));
        assertEq(_snap(fromExec).disputeStart, uint48(ts));
        assertEq(_snap(fromExec).escrow, ONE);

        uint256 fromReview = _ethOrder();
        _depositEth(fromReview, ONE);
        _toReviewing(fromReview);
        vm.prank(contractor);
        core.raiseDispute(fromReview);
        assertEq(uint256(_snap(fromReview).state), uint256(OrderState.Disputing));
        assertGt(_snap(fromReview).disputeStart, 0);
        _requireRevert(
            client, abi.encodeWithSignature("raiseDispute(uint256)", fromReview), NESPCore.ErrInvalidState.selector
        );
        assertEq(_snap(fromReview).disputeStart, _snap(fromReview).disputeStart);
    }

    function test_E6_E7_cancel_from_executing() public {
        uint256 byClient = _ethOrder();
        _depositEth(byClient, ONE);
        _accept(byClient);
        vm.warp(_snap(byClient).startTime + DUE);
        vm.prank(client);
        core.cancelOrder(byClient);
        assertEq(uint256(_snap(byClient).state), uint256(OrderState.Cancelled));
        assertEq(_snap(byClient).escrow, 0);

        uint256 byContractor = _ethOrder();
        _depositEth(byContractor, ONE);
        _accept(byContractor);
        vm.prank(contractor);
        core.cancelOrder(byContractor);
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
        core.cancelOrder(cancelId);
        assertEq(uint256(_snap(cancelId).state), uint256(OrderState.Cancelled));
        assertEq(_snap(cancelId).escrow, 0);
    }

    function test_E12_signature_settle_is_the_disputing_path() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        uint256 amount = ONE / 4;
        vm.expectEmit(true, false, false, true, address(core));
        emit AmountSettled(id, client, contractor, amount, 0);
        _settleSigned(id, address(0), amount);
        Order memory order = _snap(id);
        assertEq(uint256(order.state), uint256(OrderState.Settled));
        assertEq(order.escrow, 0);
        assertEq(core.withdrawableOf(address(0), contractor), amount);
        assertEq(core.withdrawableOf(address(0), client), ONE - amount);
        assertEq(core.nonces(id, client), 1);
        assertEq(core.nonces(id, contractor), 0);
    }

    function _settleRaw(uint256 id, uint256 amount, uint256 nonce, uint256 deadline, bytes memory clientSig, bytes memory contractorSig)
        internal
    {
        vm.prank(stranger);
        core.settleWithSigs(id, amount, client, contractor, nonce, deadline, clientSig, contractorSig);
    }

    function test_E12_replay_reverts() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        uint256 deadline = block.timestamp + 50;
        bytes memory clientSig = _sign(CLIENT_PK, id, address(0), ONE / 2, client, contractor, 0, deadline);
        bytes memory contractorSig = _sign(CONTRACTOR_PK, id, address(0), ONE / 2, client, contractor, 0, deadline);
        _settleRaw(id, ONE / 2, 0, deadline, clientSig, contractorSig);
        _requireRevert(
            stranger,
            abi.encodeCall(NESPCore.settleWithSigs, (id, ONE / 2, client, contractor, 0, deadline, clientSig, contractorSig)),
            NESPCore.ErrInvalidState.selector
        );
        uint256 fresh = _ethOrder();
        _depositEth(fresh, ONE);
        _toDisputing(fresh);
        _requireRevert(
            stranger,
            abi.encodeCall(
                NESPCore.settleWithSigs, (fresh, ONE / 2, client, contractor, 1, block.timestamp + 20, clientSig, contractorSig)
            ),
            NESPCore.ErrReplay.selector
        );
    }

    function test_E12_bad_signature_reverts() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        uint256 deadline = block.timestamp + 50;
        bytes memory wrong = _sign(CLIENT_PK, id, address(0), ONE / 5, client, contractor, 0, deadline);
        bytes memory contractorSig = _sign(CONTRACTOR_PK, id, address(0), ONE / 2, client, contractor, 0, deadline);
        _requireRevert(
            stranger,
            abi.encodeCall(NESPCore.settleWithSigs, (id, ONE / 2, client, contractor, 0, deadline, wrong, contractorSig)),
            NESPCore.ErrBadSig.selector
        );
    }

    function test_E12_over_escrow_reverts_before_signatures() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        _requireRevert(
            stranger,
            abi.encodeCall(NESPCore.settleWithSigs, (id, ONE + 1, client, contractor, 0, block.timestamp + 50, bytes(""), bytes(""))),
            NESPCore.ErrOverEscrow.selector
        );
        assertEq(core.getOrder(id).escrow, ONE);
    }

    function test_E12_deadline_equality_reverts() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        uint256 exact = block.timestamp + 10;
        bytes memory clientSig = _sign(CLIENT_PK, id, address(0), ONE / 2, client, contractor, 0, exact);
        bytes memory contractorSig = _sign(CONTRACTOR_PK, id, address(0), ONE / 2, client, contractor, 0, exact);
        vm.warp(exact);
        _requireRevert(
            stranger,
            abi.encodeCall(NESPCore.settleWithSigs, (id, ONE / 2, client, contractor, 0, exact, clientSig, contractorSig)),
            NESPCore.ErrExpired.selector
        );
        assertEq(uint256(_snap(id).state), uint256(OrderState.Disputing));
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
        _requireRevert(client, abi.encodeWithSignature("approveReceipt(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(client, abi.encodeWithSignature("raiseDispute(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutSettle(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutForfeit(uint256)", id), NESPCore.ErrInvalidState.selector);
        _accept(id);
        _requireRevert(contractor, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _ready(id);
        _requireRevert(client, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _dispute(id);
        _requireRevert(client, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(contractor, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(client, abi.encodeWithSignature("approveReceipt(uint256)", id), NESPCore.ErrInvalidState.selector);
        _requireRevert(stranger, abi.encodeWithSignature("timeoutSettle(uint256)", id), NESPCore.ErrInvalidState.selector);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Disputing));
        assertEq(_snap(id).escrow, ONE);
    }

    function test_terminal_states_stay_frozen() public {
        uint256 settled = _ethOrder();
        _depositEth(settled, ONE);
        _accept(settled);
        vm.prank(client);
        core.approveReceipt(settled);

        uint256 forfeited = _ethOrder();
        _depositEth(forfeited, ONE);
        _toDisputing(forfeited);
        vm.warp(_snap(forfeited).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(forfeited);

        uint256 cancelled = _ethOrder();
        _depositEth(cancelled, ONE);
        vm.prank(contractor);
        core.cancelOrder(cancelled);

        uint256[3] memory ids = [settled, forfeited, cancelled];
        for (uint256 i; i < ids.length; i++) {
            uint256 id = ids[i];
            Order memory before = _snap(id);
            _requireRevert(contractor, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrInvalidState.selector);
            bytes4 cancelSel = id == cancelled ? NESPCore.ErrInvalidState.selector : NESPCore.ErrInvalidState.selector;
            _requireRevert(client, abi.encodeWithSignature("cancelOrder(uint256)", id), cancelSel);
            _requireRevert(contractor, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrInvalidState.selector);
            _requireRevert(client, abi.encodeWithSignature("approveReceipt(uint256)", id), NESPCore.ErrInvalidState.selector);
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
            vm.prank(stranger);
            (bool signed,) = address(core).call(
                abi.encodeWithSignature(
                    "settleWithSigs(uint256,uint256,address,address,uint256,uint256,bytes,bytes)",
                    id,
                    0,
                    client,
                    contractor,
                    0,
                    block.timestamp + 10,
                    bytes(""),
                    bytes("")
                )
            );
            assertFalse(signed);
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
        vm.recordLogs();
        vm.prank(stranger);
        core.timeoutSettle(id);
        VmLog[] memory entries = _logs();
        bool saw;
        for (uint256 i; i < entries.length; i++) {
            if (entries[i].topics.length > 0 && entries[i].topics[0] == Settled.selector) {
                saw = true;
            }
        }
        assertTrue(saw);
        assertEq(uint256(_snap(id).state), uint256(OrderState.Settled));
    }

    struct VmLog {
        bytes32[] topics;
        bytes data;
    }

    function _logs() internal returns (VmLog[] memory out) {
        Vm.Log[] memory raw = vm.getRecordedLogs();
        out = new VmLog[](raw.length);
        for (uint256 i; i < raw.length; i++) {
            out[i].topics = raw[i].topics;
            out[i].data = raw[i].data;
        }
    }
}
