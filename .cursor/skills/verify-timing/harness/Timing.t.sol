// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order} from "core/Types.sol";

/// @notice Complementary timeout boundaries from SPEC/zh/spec-full.md §§2.1, 3.0.
contract TimingSkillTest is NESPHarness {
    function test_due_boundary_is_complementary() public {
        uint256 early = _ethOrder();
        _depositEth(early, ONE);
        _accept(early);
        Order memory order = core.getOrder(early);
        vm.warp(order.startTime + order.dueSec - 1);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.cancelOrder(early, ONE);
        vm.prank(contractor);
        core.markReady(early);

        uint256 atDue = _ethOrder();
        _depositEth(atDue, ONE);
        _accept(atDue);
        order = core.getOrder(atDue);
        vm.warp(order.startTime + order.dueSec);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.markReady(atDue);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.raiseDispute(atDue);
        vm.prank(client);
        core.cancelOrder(atDue, ONE);
        assertEq(uint256(core.getOrder(atDue).state), 6);
    }

    function test_review_boundary_allows_only_timeout_settle() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toReviewing(id);
        Order memory order = core.getOrder(id);
        vm.warp(order.readyAt + order.revSec - 1);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutSettle(id);
        vm.prank(contractor);
        core.cancelOrder(id, ONE);

        uint256 expired = _ethOrder();
        _depositEth(expired, ONE);
        _toReviewing(expired);
        order = core.getOrder(expired);
        vm.warp(order.readyAt + order.revSec);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settle(expired, ONE);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.raiseDispute(expired);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.cancelOrder(expired, ONE);
        vm.prank(stranger);
        core.timeoutSettle(expired);
        assertEq(uint256(core.getOrder(expired).state), 4);
        assertEq(core.getOrder(expired).escrow, 0);
    }

    function test_dispute_boundary_blocks_direct_payment_and_collection() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        Order memory order = core.getOrder(id);
        vm.warp(order.disputeStart + order.disSec - 1);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(id);
        vm.prank(client);
        core.depositEscrow{value: 1}(id, ONE, 1);
        assertTrue(core.contractorCanSettle(id));
        vm.warp(order.disputeStart + order.disSec);
        assertFalse(core.contractorCanSettle(id));
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settle(id, ONE + 1);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settle(id, ONE + 1);
        vm.prank(stranger);
        core.timeoutForfeit(id);
        assertEq(uint256(core.getOrder(id).state), 5);
        assertEq(core.donationBalance(address(0)), ONE + 1);
    }

    function test_grant_survives_timely_extensions_but_expiry_cannot_be_reversed() public {
        uint256 id = _ethOrder();
        _accept(id);
        vm.prank(client);
        core.depositEscrow{value: ONE}(id, 0, ONE);
        uint256 due = core.getOrder(id).startTime + DUE;
        vm.warp(due - 1);
        vm.prank(client);
        core.extendDue(id, DUE + 2);
        vm.warp(due);
        assertTrue(core.contractorCanSettle(id));
        _ready(id);
        uint256 review = core.getOrder(id).readyAt + REV;
        vm.warp(review - 1);
        vm.prank(contractor);
        core.extendReview(id, REV + 2);
        vm.warp(review);
        assertTrue(core.contractorCanSettle(id));
        vm.warp(review + 2);
        assertFalse(core.contractorCanSettle(id));
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.extendReview(id, REV + 4);
        core.timeoutSettle(id);
        assertEq(core.withdrawableOf(address(0), contractor), ONE);
    }

    function test_windows_extend_only_forward_and_dis_is_fixed() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        uint48 due = core.getOrder(id).dueSec;
        uint48 rev = core.getOrder(id).revSec;
        uint48 dis = core.getOrder(id).disSec;
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendDue(id, due);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(id, rev);
        vm.prank(client);
        core.extendDue(id, due + 3);
        vm.prank(contractor);
        core.extendReview(id, rev + 4);
        assertEq(core.getOrder(id).dueSec, due + 3);
        assertEq(core.getOrder(id).revSec, rev + 4);
        assertEq(core.getOrder(id).disSec, dis);
        _ready(id);
        _dispute(id);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendDue(id, due + 9);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(id, rev + 9);
        assertEq(core.getOrder(id).disSec, dis);
        assertEq(core.getOrder(id).dueSec, due + 3);
    }

    function test_preextend_then_repeat_in_each_phase_without_resetting_the_grant() public {
        uint256 id = _ethOrder();
        _accept(id);
        vm.prank(client);
        core.depositEscrow{value: ONE}(id, 0, ONE);
        uint256 start = core.getOrder(id).startTime;
        for (uint48 step = 1; step <= 2; ++step) {
            vm.warp(start + DUE + step - 2);
            vm.prank(contractor);
            core.extendReview(id, REV + step);
            vm.prank(client);
            core.extendDue(id, DUE + step);
            Order memory x = core.getOrder(id);
            assertEq(x.startTime, start);
            assertEq(x.readyAt, 0);
            assertEq(x.dueSec, DUE + step);
            assertEq(x.revSec, REV + step);
            assertTrue(core.contractorCanSettle(id));
        }
        uint256 ready = start + DUE + 1;
        vm.warp(ready);
        _ready(id);
        for (uint48 step = 3; step <= 4; ++step) {
            vm.warp(ready + REV + step - 2);
            vm.prank(contractor);
            core.extendReview(id, REV + step);
            Order memory v = core.getOrder(id);
            assertEq(v.startTime, start);
            assertEq(v.readyAt, ready);
            assertEq(v.revSec, REV + step);
            assertEq(v.escrow, ONE);
            assertTrue(core.contractorCanSettle(id));
        }
        uint256 dispute = ready + REV + 3;
        vm.warp(dispute);
        _dispute(id);
        assertEq(core.getOrder(id).disputeStart, dispute);
        assertTrue(core.contractorCanSettle(id));
        vm.warp(dispute + DIS - 1);
        uint256 beforeExpiry = vm.snapshotState();
        vm.prank(contractor);
        core.cancelOrder(id, ONE);
        assertEq(core.withdrawableOf(address(0), client), ONE);
        assertTrue(vm.revertToStateAndDelete(beforeExpiry));
        for (uint256 delta; delta <= 1; ++delta) {
            vm.warp(dispute + DIS + delta);
            assertFalse(core.contractorCanSettle(id));
            vm.prank(contractor);
            vm.expectRevert(NESPCore.ErrExpired.selector);
            core.cancelOrder(id, ONE);
            vm.prank(contractor);
            vm.expectRevert(NESPCore.ErrExpired.selector);
            core.decreaseAmount(id, ONE, 0);
            assertEq(core.getOrder(id).escrow, ONE);
        }
        core.timeoutForfeit(id);
        assertEq(core.donationBalance(address(0)), ONE);
        assertEq(core.withdrawableOf(address(0), client), 0);
    }

    function test_no_preextension_after_execution_expires() public {
        uint256 id = _ethOrder();
        _accept(id);
        uint256 due = core.getOrder(id).startTime + DUE;
        for (uint256 delta; delta <= 1; ++delta) {
            vm.warp(due + delta);
            vm.prank(contractor);
            vm.expectRevert(NESPCore.ErrExpired.selector);
            core.extendReview(id, REV + 1);
            vm.prank(client);
            vm.expectRevert(NESPCore.ErrExpired.selector);
            core.extendDue(id, DUE + 1);
        }
        assertEq(core.getOrder(id).revSec, REV);
        assertEq(core.getOrder(id).dueSec, DUE);
        vm.prank(client);
        core.settle(id, 0);
        assertEq(uint256(core.getOrder(id).state), 4);
    }
}
