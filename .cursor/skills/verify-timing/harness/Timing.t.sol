// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order} from "core/Types.sol";

/// @notice Complementary timeout boundaries from SPEC/zh §3.3 and INV.6 / INV.12 / G1.
contract TimingSkillTest is NESPHarness {
    function test_due_boundary_is_complementary() public {
        uint256 early = _ethOrder();
        _depositEth(early, ONE);
        _accept(early);
        Order memory order = core.getOrder(early);
        vm.warp(order.startTime + order.dueSec - 1);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.cancelOrder(early);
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
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.raiseDispute(atDue);
        vm.prank(client);
        core.cancelOrder(atDue);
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
        core.cancelOrder(id);

        uint256 expired = _ethOrder();
        _depositEth(expired, ONE);
        _toReviewing(expired);
        order = core.getOrder(expired);
        vm.warp(order.readyAt + order.revSec);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.approveReceipt(expired);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.raiseDispute(expired);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.cancelOrder(expired);
        vm.prank(stranger);
        core.timeoutSettle(expired);
        assertEq(uint256(core.getOrder(expired).state), 4);
        assertEq(core.getOrder(expired).escrow, 0);
    }

    /// @dev SPEC/zh §3.3: at disputeStart + D_dis only timeoutForfeit is allowed.
    ///     settleWithSigs must revert even when the signature deadline is still in the future.
    function test_dispute_boundary_blocks_signature_settle() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        Order memory order = core.getOrder(id);
        uint256 deadline = order.disputeStart + order.disSec + 1 days;
        bytes memory clientSig = _sign(CLIENT_PK, id, address(0), ONE / 2, client, contractor, 0, deadline);
        bytes memory contractorSig = _sign(CONTRACTOR_PK, id, address(0), ONE / 2, client, contractor, 0, deadline);
        vm.warp(order.disputeStart + order.disSec);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settleWithSigs(id, ONE / 2, client, contractor, 0, deadline, clientSig, contractorSig);
        vm.prank(stranger);
        core.timeoutForfeit(id);
        assertEq(uint256(core.getOrder(id).state), 5);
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
}
