// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {RejectAllValidator, EthRejectingCaller, SkimToken, ReentryProbeToken} from "../helpers/Fixtures.sol";

/**
 * @title GuardCoverageTest
 * @notice 补齐 forge coverage 报告里没有测试跑到的路径：评审期延长、冻结订单拒绝充值、
 *         创建时手续费守卫、转账数额不符、ETH 转账失败、罚没池余额不足、治理权限、直接转入 ETH 与重入
 */
contract GuardCoverageTest is BaseTest {
    // ============================================
    // 窗口延长
    // ============================================

    /// @notice 承包方在 Executing 中延长评审期，新值生效并发出 ReviewExtended
    function test_ExtendReview_InExecuting() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.ReviewExtended(orderId, REV_SEC, REV_SEC * 2, contractor);
        vm.prank(contractor);
        core.extendReview(orderId, REV_SEC * 2);

        assertEq(core.getOrder(orderId).revSec, REV_SEC * 2);
    }

    /// @notice Reviewing 中延长后，原评审期到点不能超时结清，客户仍可验收；新评审期到点才可超时结清
    function test_ExtendReview_InReviewing_PostponesTimeoutSettle() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toReviewing(orderId);
        uint256 readyAt = core.getOrder(orderId).readyAt;

        vm.prank(contractor);
        core.extendReview(orderId, REV_SEC * 2);

        vm.warp(readyAt + REV_SEC);
        vm.prank(thirdParty);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutSettle(orderId);
        _assertState(orderId, OrderState.Reviewing);

        vm.warp(readyAt + REV_SEC * 2);
        vm.prank(thirdParty);
        core.timeoutSettle(orderId);
        _assertState(orderId, OrderState.Settled);
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
    }

    /// @notice 延长值不大于当前评审期时拒绝
    function test_ExtendReview_RevertWhen_NotLater() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.startPrank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(orderId, REV_SEC);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(orderId, REV_SEC - 1);
        vm.stopPrank();

        assertEq(core.getOrder(orderId).revSec, REV_SEC);
    }

    /// @notice 争议中不能延长评审期
    function test_ExtendReview_RevertWhen_Disputing() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendReview(orderId, REV_SEC * 2);
    }

    /// @notice 履约期只能在 Executing 中延长，且只能往后延
    function test_ExtendDue_RevertWhen_NotExecutingOrNotLater() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendDue(orderId, DUE_SEC);

        vm.prank(contractor);
        core.markReady(orderId);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.extendDue(orderId, DUE_SEC * 2);

        assertEq(core.getOrder(orderId).dueSec, DUE_SEC);
    }

    // ============================================
    // 冻结订单拒绝充值
    // ============================================

    /// @notice 争议中、已结清、已罚没、已取消的订单都拒绝充值，托管额不变
    function test_Deposit_RevertWhen_Frozen() public {
        uint256 disputing = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(disputing);

        uint256 settled = _executeHappyPath();

        uint256 forfeited = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(forfeited);

        uint256 cancelled = _createAndDepositETH(ESCROW_AMOUNT);
        vm.prank(client);
        core.cancelOrder(cancelled);

        vm.warp(block.timestamp + DIS_SEC);
        vm.prank(thirdParty);
        core.timeoutForfeit(forfeited);

        uint256[4] memory ids = [disputing, settled, forfeited, cancelled];
        for (uint256 i = 0; i < ids.length; i++) {
            uint256 escrowBefore = core.getOrder(ids[i]).escrow;
            vm.prank(thirdParty);
            vm.expectRevert(NESPCore.ErrFrozen.selector);
            core.depositEscrow{value: 1 ether}(ids[i], 1 ether);
            assertEq(core.getOrder(ids[i]).escrow, escrowBefore);
        }
        _assertState(disputing, OrderState.Disputing);
        _assertState(settled, OrderState.Settled);
        _assertState(forfeited, OrderState.Forfeited);
        _assertState(cancelled, OrderState.Cancelled);
    }

    // ============================================
    // 创建时的手续费守卫
    // ============================================

    /// @notice 手续费率超过 100% 时拒绝下单
    function test_Create_RevertWhen_FeeBpsAbove10000() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, provider, 10_001, ForfeitPolicy.Default);
        assertEq(core.nextOrderId(), 1);
    }

    /// @notice 手续费校验器拒绝时不能下单
    function test_Create_RevertWhen_ValidatorRejects() public {
        RejectAllValidator v = new RejectAllValidator();
        vm.prank(governance);
        core.setFeeValidator(address(v));

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, provider, uint16(FEE_BPS), ForfeitPolicy.Default);
        assertEq(core.nextOrderId(), 1);
    }

    // ============================================
    // 实际到账与记账不符的代币
    // ============================================

    /// @notice 转入时少到账的代币不能充值，订单托管额为 0
    function test_Deposit_RevertWhen_TokenDeliversLess() public {
        SkimToken skim = new SkimToken();
        skim.configure(address(core), true, false);
        skim.mint(client, ESCROW_AMOUNT);

        vm.startPrank(client);
        uint256 orderId = core.createOrder(address(skim), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        skim.approve(address(core), ESCROW_AMOUNT);
        vm.expectRevert(bytes("Transfer amount mismatch"));
        core.depositEscrow(orderId, ESCROW_AMOUNT);
        vm.stopPrank();

        _assertEscrow(orderId, 0);
        assertEq(skim.balanceOf(client), ESCROW_AMOUNT);
    }

    /// @notice 转出时多扣合约余额的代币不能提现，可提余额保留
    function test_Withdraw_RevertWhen_TokenTakesExtra() public {
        SkimToken skim = new SkimToken();
        skim.configure(address(core), false, false);
        skim.mint(client, ESCROW_AMOUNT);
        skim.mint(address(core), 1 ether);

        vm.startPrank(client);
        uint256 orderId = core.createOrder(address(skim), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        skim.approve(address(core), ESCROW_AMOUNT);
        core.depositEscrow(orderId, ESCROW_AMOUNT);
        vm.stopPrank();
        _toReviewing(orderId);
        vm.prank(client);
        core.approveReceipt(orderId);

        skim.configure(address(core), false, true);
        vm.prank(contractor);
        vm.expectRevert(bytes("Fee-on-transfer not supported"));
        core.withdraw(address(skim));

        _assertWithdrawable(address(skim), contractor, ESCROW_AMOUNT);
        assertEq(skim.balanceOf(contractor), 0);
    }

    // ============================================
    // ETH 转账失败
    // ============================================

    /// @notice 收不了 ETH 的承包方提现失败，可提余额保留
    function test_Withdraw_RevertWhen_RecipientRejectsETH() public {
        address sink = address(new EthRejectingCaller());
        vm.prank(client);
        uint256 orderId = core.createAndDeposit{value: ESCROW_AMOUNT}(
            address(0), sink, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        vm.startPrank(sink);
        core.acceptOrder(orderId);
        core.markReady(orderId);
        vm.stopPrank();
        vm.prank(client);
        core.approveReceipt(orderId);

        vm.prank(sink);
        vm.expectRevert(bytes("ETH transfer failed"));
        core.withdraw(address(0));

        _assertWithdrawable(address(0), sink, ESCROW_AMOUNT);
    }

    /// @notice 罚没池提给收不了 ETH 的地址时失败，罚没池余额不变
    function test_WithdrawForfeit_RevertWhen_RecipientRejectsETH() public {
        _forfeitOneETHOrder();
        address sink = address(new EthRejectingCaller());

        vm.prank(governance);
        vm.expectRevert(bytes("ETH transfer failed"));
        core.withdrawDonation(address(0), sink, ESCROW_AMOUNT);

        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
    }

    /// @notice 提取金额超过罚没池余额时拒绝
    function test_WithdrawForfeit_RevertWhen_AmountAboveBalance() public {
        _forfeitOneETHOrder();

        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrInsufficientDonation.selector);
        core.withdrawDonation(address(0), governance, ESCROW_AMOUNT + 1);

        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
    }

    // ============================================
    // 治理权限
    // ============================================

    /// @notice 非治理地址不能发起治理转移、排期或取消暂停、更换手续费校验器
    function test_GovernanceOnly_RevertWhen_NotGovernance() public {
        vm.startPrank(thirdParty);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.setGovernance(thirdParty);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.schedulePause(true);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelPause();
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.setFeeValidator(address(0));
        vm.stopPrank();

        assertEq(core.governance(), governance);
        assertEq(core.pendingGovernance(), address(0));
        assertEq(core.pauseEta(), 0);
    }

    /// @notice 治理不能把待接任地址设为零地址
    function test_SetGovernance_RevertWhen_ZeroAddress() public {
        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.setGovernance(address(0));
        assertEq(core.pendingGovernance(), address(0));
    }

    // ============================================
    // 直接转入的 ETH
    // ============================================

    /// @notice 直接转给合约的 ETH 会被接收，但不记到任何人名下，也不进罚没池
    function test_Receive_AcceptsETHWithoutCrediting() public {
        uint256 before = address(core).balance;
        vm.prank(thirdParty);
        (bool ok,) = address(core).call{value: 1 ether}("");
        assertTrue(ok);

        assertEq(address(core).balance, before + 1 ether);
        _assertWithdrawable(address(0), thirdParty, 0);
        assertEq(core.donationBalance(address(0)), 0);
    }

    // ============================================
    // 重入
    // ============================================

    /// @notice 充值进行中，代币回调重入 13 个带 nonReentrant 的入口，全部被 ErrReentrant 拒绝；外层充值照常完成
    function test_Reentry_EveryGuardedEntryRejected() public {
        ReentryProbeToken probe = new ReentryProbeToken();
        probe.mint(client, ESCROW_AMOUNT);
        vm.prank(client);
        uint256 orderId = core.createOrder(address(probe), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);

        bytes[] memory calls = new bytes[](13);
        calls[0] = abi.encodeCall(NESPCore.createAndDeposit, (address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 1));
        calls[1] = abi.encodeCall(NESPCore.createAndDepositFor, (client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 1));
        calls[2] = abi.encodeCall(NESPCore.depositEscrow, (orderId, 1));
        calls[3] = abi.encodeCall(NESPCore.acceptOrder, (orderId));
        calls[4] = abi.encodeCall(NESPCore.cancelOrder, (orderId));
        calls[5] = abi.encodeCall(NESPCore.markReady, (orderId));
        calls[6] = abi.encodeCall(NESPCore.approveReceipt, (orderId));
        calls[7] = abi.encodeCall(NESPCore.raiseDispute, (orderId));
        calls[8] = abi.encodeCall(NESPCore.timeoutSettle, (orderId));
        calls[9] = abi.encodeCall(NESPCore.settleWithSigs, (orderId, 0, client, contractor, 0, 0, "", ""));
        calls[10] = abi.encodeCall(NESPCore.timeoutForfeit, (orderId));
        calls[11] = abi.encodeCall(NESPCore.withdraw, (address(0)));
        calls[12] = abi.encodeCall(NESPCore.withdrawDonation, (address(0), governance, 1));
        probe.arm(address(core), calls);

        vm.startPrank(client);
        probe.approve(address(core), ESCROW_AMOUNT);
        core.depositEscrow(orderId, ESCROW_AMOUNT);
        vm.stopPrank();

        assertEq(probe.succeeded(), 0);
        assertEq(probe.errorCount(), 13);
        for (uint256 i = 0; i < 13; i++) {
            assertEq(probe.errors(i), abi.encodeWithSelector(NESPCore.ErrReentrant.selector));
        }
        _assertEscrow(orderId, ESCROW_AMOUNT);
        _assertState(orderId, OrderState.Initialized);
    }

    function _forfeitOneETHOrder() internal {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);
        vm.warp(block.timestamp + DIS_SEC);
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
    }
}
