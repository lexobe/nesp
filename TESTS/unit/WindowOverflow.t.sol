// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";

/// 白皮书 §3.3：截止时间是时间锚点与窗口的数学和。窗口取到 uint48 上限、截止时间超出 uint48 时，
/// 订单仍按守卫退出，不因相加溢出而回滚。
contract WindowOverflowTest is BaseTest {
    uint48 internal constant MAX = type(uint48).max;
    uint256 internal constant AMOUNT = 1 ether;

    function _funded(uint48 due, uint48 rev, uint48 dis) internal returns (uint256 id) {
        vm.prank(client);
        id = core.createAndDeposit{value: AMOUNT}(address(0), contractor, due, rev, dis, address(0), 0, AMOUNT);
        vm.prank(contractor);
        core.acceptOrder(id);
    }

    function _ready(uint256 id) internal {
        vm.prank(contractor);
        core.markReady(id);
    }

    function _assertState(uint256 id, OrderState want, string memory what) internal view {
        assertEq(uint8(core.getOrder(id).state), uint8(want), what);
    }

    function _agree(uint256 id, uint256 amount) internal {
        vm.prank(contractor);
        core.decreaseAmount(id, AMOUNT, amount);
        vm.prank(client);
        core.settle(id, amount);
    }

    function _approveSettles(uint256 id) internal {
        uint256 snap = vm.snapshotState();
        uint256 expectedE1 = core.getOrder(id).escrow;
        vm.prank(client);
        core.settle(id, expectedE1);
        _assertState(id, OrderState.Settled, "client approves");
        assertEq(core.withdrawableOf(address(0), contractor), AMOUNT, "contractor is paid");
        vm.revertToState(snap);
    }

    function _contractorCancelRefunds(uint256 id) internal {
        uint256 snap = vm.snapshotState();
        vm.prank(contractor);
        core.cancelOrder(id, AMOUNT);
        _assertState(id, OrderState.Cancelled, "contractor cancels");
        assertEq(core.withdrawableOf(address(0), client), AMOUNT, "client is refunded");
        vm.revertToState(snap);
    }

    function _disputeOpens(uint256 id, address by) internal {
        uint256 snap = vm.snapshotState();
        vm.prank(by);
        core.raiseDispute(id);
        _assertState(id, OrderState.Disputing, "dispute opens");
        vm.revertToState(snap);
    }

    /// 评审中：委托方可验收，买方可争议，承接方可取消；评审期未到，timeoutSettle 回滚 ErrInvalidState
    function _assertReviewingExitsOpen(uint256 id) internal {
        _approveSettles(id);
        _disputeOpens(id, client);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.raiseDispute(id);
        _contractorCancelRefunds(id);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutSettle(id);
    }

    /// 场景 1：承接方单方面把评审期延到相加超出 uint48 的值，评审中的出口仍然可用，100 年后依旧可用
    function test_ExtendReviewPastUint48_ReviewingExitsStayOpen() public {
        uint256 id = _funded(0, 0, 0);
        _ready(id);
        uint48 firstOverflow = MAX - core.getOrder(id).readyAt + 1;
        vm.prank(contractor);
        core.extendReview(id, firstOverflow);
        _assertReviewingExitsOpen(id);

        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(id, firstOverflow - 1);

        vm.warp(block.timestamp + 100 * 365 days);
        _assertReviewingExitsOpen(id);
    }

    /// 场景 2（对照）：相加刚好等于 uint48 上限，修复前后都能验收
    function test_ExtendReviewToExactUint48Max_ClientApproves() public {
        uint256 id = _funded(0, 0, 0);
        _ready(id);
        uint48 exactMax = MAX - core.getOrder(id).readyAt;
        vm.prank(contractor);
        core.extendReview(id, exactMax);
        _approveSettles(id);
    }

    /// 场景 3：执行中把评审期延到 uint48 上限，交付后评审中的出口仍然可用
    function test_ExtendReviewToMaxWhileExecuting_ReviewingExitsStayOpen() public {
        uint256 id = _funded(0, 0, 0);
        vm.prank(contractor);
        core.extendReview(id, MAX);
        _ready(id);
        _assertReviewingExitsOpen(id);
    }

    /// 场景 4：委托方把履约期延到 uint48 上限，承接方仍可交付，承接方仍可取消，委托方仍可验收；
    /// 履约期未到，委托方取消回滚 ErrInvalidState
    function test_ExtendDueToMax_ExecutingExitsStayOpen() public {
        uint256 id = _funded(0, 0, 0);
        vm.prank(client);
        core.extendDue(id, MAX);

        uint256 snap = vm.snapshotState();
        _ready(id);
        _assertState(id, OrderState.Reviewing, "contractor delivers");
        vm.revertToState(snap);

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.raiseDispute(id);
        _contractorCancelRefunds(id);
        _approveSettles(id);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.cancelOrder(id, AMOUNT);
    }

    /// 场景 5：创建时 disSec 取 uint48 上限，争议 100 年后仍未到期，timeoutForfeit 回滚 ErrInvalidState，双方仍可调价结清
    function test_MaxDisSec_DisputeStillSettlesByHundredYears() public {
        uint256 id = _funded(0, 0, MAX);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        vm.warp(block.timestamp + 100 * 365 days);

        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(id);

        _agree(id, 0.25 ether);
        _assertState(id, OrderState.Settled, "accepted amount");
        assertEq(core.withdrawableOf(address(0), contractor), 0.25 ether);
        assertEq(core.withdrawableOf(address(0), client), 0.75 ether);
    }

    /// 场景 6：创建时 disSec 取 uint48 上限，争议中双方的有效调价立即结清
    function test_MaxDisSec_ConcessionsSettle() public {
        uint256 id = _funded(0, 0, MAX);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        _agree(id, 0.5 ether);
        _assertState(id, OrderState.Settled, "accepted amount");
        assertEq(core.withdrawableOf(address(0), contractor), 0.5 ether);
        assertEq(core.withdrawableOf(address(0), client), 0.5 ether);
    }

    /// 场景 7（对照）：默认 disSec 下同样的调价结清成功，修复前后一致
    function test_DefaultDisSec_ConcessionsSettle() public {
        uint256 id = _funded(0, 0, 0);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        _agree(id, 0.5 ether);
        _assertState(id, OrderState.Settled, "accepted amount");
    }

    /// 场景 8：创建时 revSec 取 uint48 上限，交付后评审中的出口仍然可用
    function test_MaxRevSec_ReviewingExitsStayOpen() public {
        uint256 id = _funded(0, MAX, 0);
        _ready(id);
        _assertReviewingExitsOpen(id);
    }

    /// 履约截止时间超出 uint48：前一秒委托方取消回滚 ErrInvalidState，验收与承接方取消可用；
    /// 到点时交付与争议回滚 ErrExpired，委托方取消成功（白皮书 §3.3 等号边界）
    function test_DueDeadlinePastUint48_ClientCancelsAtExactSecond() public {
        uint256 id = _funded(MAX, 0, 0);
        uint256 deadline = uint256(core.getOrder(id).startTime) + MAX;
        assertGt(deadline, MAX);

        vm.warp(deadline - 1);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.cancelOrder(id, AMOUNT);
        _approveSettles(id);
        _contractorCancelRefunds(id);

        vm.warp(deadline);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.markReady(id);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.raiseDispute(id);
        vm.prank(client);
        core.cancelOrder(id, AMOUNT);
        _assertState(id, OrderState.Cancelled, "client cancels at the deadline");
        assertEq(core.withdrawableOf(address(0), client), AMOUNT);
    }

    /// 评审截止时间超出 uint48：前一秒 timeoutSettle 回滚 ErrInvalidState，验收与承接方取消可用；
    /// 到点时验收、争议、取消回滚 ErrExpired，timeoutSettle 成功
    function test_ReviewDeadlinePastUint48_TimeoutSettlesAtExactSecond() public {
        uint256 id = _funded(0, MAX, 0);
        _ready(id);
        uint256 deadline = uint256(core.getOrder(id).readyAt) + MAX;
        assertGt(deadline, MAX);

        vm.warp(deadline - 1);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutSettle(id);
        _approveSettles(id);
        _contractorCancelRefunds(id);

        vm.warp(deadline);
        uint256 expectedE2 = core.getOrder(id).escrow;
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settle(id, expectedE2);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.raiseDispute(id);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.cancelOrder(id, AMOUNT);
        core.timeoutSettle(id);
        _assertState(id, OrderState.Settled, "timeout settles at the deadline");
        assertEq(core.withdrawableOf(address(0), contractor), AMOUNT);
    }

    /// 争议截止时间超出 uint48：前一秒 timeoutForfeit 回滚 ErrInvalidState，调价结清可用；
    /// 到点时调价结清回滚 ErrExpired，timeoutForfeit 成功
    function test_DisputeDeadlinePastUint48_ForfeitsAtExactSecond() public {
        uint256 id = _funded(0, 0, MAX);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        uint256 deadline = uint256(core.getOrder(id).disputeStart) + MAX;
        assertGt(deadline, MAX);

        vm.warp(deadline - 1);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(id);
        uint256 snap = vm.snapshotState();
        _agree(id, 0.5 ether);
        _assertState(id, OrderState.Settled, "accepted amount one second before");
        vm.revertToState(snap);

        vm.warp(deadline);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.decreaseAmount(id, AMOUNT, 0.5 ether);
        core.timeoutForfeit(id);
        _assertState(id, OrderState.Forfeited, "forfeit at the deadline");
        assertEq(core.donationBalance(address(0)), AMOUNT);
    }
}
