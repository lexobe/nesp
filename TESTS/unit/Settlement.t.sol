// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, SettleActor} from "../../CONTRACTS/core/Types.sol";

/**
 * @title SettlementTest
 * @notice 测试结算逻辑（三笔记账、手续费、守恒式）
 * @dev 验证 Issue #3 (FeeHook), Issue #11 (守恒检查), Issue #9 (SettleActor)
 */
contract SettlementTest is BaseTest {
    // ============================================
    // Issue #11: 守恒式验证测试
    // ============================================

    /**
     * @notice 测试守恒式: payoutToContractor + refund + fee = escrow
     * @dev 无手续费场景（A = E）
     */
    function test_Conservation_NoFee_FullAmount() public {
        _executeHappyPath();

        // 验证守恒式
        uint256 contractorBalance = core.withdrawableOf(address(0), contractor);
        uint256 clientBalance = core.withdrawableOf(address(0), client);
        uint256 providerBalance = core.withdrawableOf(address(0), provider);

        // payoutToContractor + refund + fee = escrow
        // ESCROW_AMOUNT + 0 + 0 = ESCROW_AMOUNT
        assertEq(contractorBalance + clientBalance + providerBalance, ESCROW_AMOUNT, "Conservation violated");
        assertEq(contractorBalance, ESCROW_AMOUNT, "Contractor should receive full amount");
        assertEq(clientBalance, 0, "Client should receive no refund");
        assertEq(providerBalance, 0, "Provider should receive no fee");
    }

    /**
     * @notice 测试守恒式: 带手续费场景（A = E）
     */
    function test_Conservation_WithFee_FullAmount() public {
        uint256 orderId = _createETHOrderWithFee();
        _depositETH(orderId, ESCROW_AMOUNT, client);

        // 执行完整流程
        _toExecuting(orderId);
        vm.prank(contractor);
        core.markReady(orderId);
        uint256 expectedE1 = core.getOrder(orderId).escrow;
        vm.prank(client);
        core.settle(orderId, expectedE1);

        // 计算预期值
        uint256 expectedFee = (ESCROW_AMOUNT * FEE_BPS) / 10000; // 2.5%
        uint256 expectedPayout = ESCROW_AMOUNT - expectedFee;

        // 验证守恒式
        uint256 contractorBalance = core.withdrawableOf(address(0), contractor);
        uint256 clientBalance = core.withdrawableOf(address(0), client);
        uint256 providerBalance = core.withdrawableOf(address(0), provider);

        assertEq(contractorBalance + clientBalance + providerBalance, ESCROW_AMOUNT, "Conservation violated");
        assertEq(contractorBalance, expectedPayout, "Contractor payout incorrect");
        assertEq(providerBalance, expectedFee, "Provider fee incorrect");
        assertEq(clientBalance, 0, "Client should receive no refund");
    }

    /**
     * @notice 测试守恒式: 部分结清场景（A < E）
     */
    function test_Conservation_PartialSettlement() public {
        uint256 orderId = _createETHOrderWithFee();
        _depositETH(orderId, ESCROW_AMOUNT, client);

        // 执行到争议状态
        _toDisputing(orderId);

        // 协商部分结清（60%）
        uint256 amountToSeller = (ESCROW_AMOUNT * 60) / 100;

        vm.prank(contractor);
        core.decreaseAmount(orderId, ESCROW_AMOUNT, amountToSeller);
        uint256 refund = ESCROW_AMOUNT - amountToSeller;
        assertEq(core.withdrawableOf(address(0), client), refund);
        assertEq(core.withdrawableOf(address(0), provider), 0);
        vm.prank(client);
        core.withdraw(address(0));
        assertEq(address(core).balance, amountToSeller);

        vm.prank(client);
        core.settle(orderId, amountToSeller);
        uint256 expectedFee = amountToSeller * FEE_BPS / 10_000;
        assertEq(core.withdrawableOf(address(0), contractor), amountToSeller - expectedFee);
        assertEq(core.withdrawableOf(address(0), provider), expectedFee);
        assertEq(core.withdrawableOf(address(0), client), 0);
        assertEq(core.getOrder(orderId).escrow, 0);
        assertEq(refund + address(core).balance, ESCROW_AMOUNT);
    }

    /**
     * @notice 测试守恒式: 多个订单的聚合余额
     */
    function test_Conservation_MultipleOrders() public {
        // 创建 3 个订单
        uint256 orderId1 = _createETHOrderWithFee();
        uint256 orderId2 = _createETHOrderWithFee();
        uint256 orderId3 = _createETHOrderWithFee();

        uint256 amount1 = 10 ether;
        uint256 amount2 = 20 ether;
        uint256 amount3 = 15 ether;

        _depositETH(orderId1, amount1, client);
        _depositETH(orderId2, amount2, client);
        _depositETH(orderId3, amount3, client);

        // 全部结清
        _toExecuting(orderId1);
        uint256 expectedE3 = core.getOrder(orderId1).escrow;
        vm.prank(client);
        core.settle(orderId1, expectedE3);

        _toExecuting(orderId2);
        uint256 expectedE4 = core.getOrder(orderId2).escrow;
        vm.prank(client);
        core.settle(orderId2, expectedE4);

        _toExecuting(orderId3);
        uint256 expectedE5 = core.getOrder(orderId3).escrow;
        vm.prank(client);
        core.settle(orderId3, expectedE5);

        // 验证聚合守恒式
        uint256 totalEscrow = amount1 + amount2 + amount3;
        uint256 contractorBalance = core.withdrawableOf(address(0), contractor);
        uint256 providerBalance = core.withdrawableOf(address(0), provider);

        uint256 totalFee = (amount1 * FEE_BPS / 10_000) + (amount2 * FEE_BPS / 10_000) + (amount3 * FEE_BPS / 10_000);
        uint256 totalPayout = totalEscrow - totalFee;

        assertEq(contractorBalance + providerBalance, totalEscrow, "Multi-order conservation violated");
        assertEq(contractorBalance, totalPayout, "Contractor total payout incorrect");
        assertEq(providerBalance, totalFee, "Provider total fee incorrect");
    }

    // ============================================
    // Issue #3: 费用计算路径（BPS）
    // ============================================

    /**
     * @notice 测试 FeeHook 接收正确的 feeCtx
     * @dev SimpleFeeHook 不使用 feeCtx，但应该接收到非空值
     */
    function test_Fee_Bps_Computation() public {
        uint256 orderId = _createETHOrderWithFee();
        _depositETH(orderId, ESCROW_AMOUNT, client);

        // 执行结清
        _toExecuting(orderId);
        uint256 expectedE6 = core.getOrder(orderId).escrow;
        vm.prank(client);
        core.settle(orderId, expectedE6);

        // 验证手续费正确计算（内联 BPS）
        uint256 expectedFee = (ESCROW_AMOUNT * FEE_BPS) / 10000;
        uint256 providerBalance = core.withdrawableOf(address(0), provider);

        assertEq(providerBalance, expectedFee, "Fee calculation incorrect");
    }

    /**
     * @notice 测试 FeeHook 在不同结清路径中都被调用
     */
    function test_Fee_Applied_In_All_Settle_Paths() public {
        // E4: Executing → Settled (settle)
        uint256 orderId1 = _createETHOrderWithFee();
        _depositETH(orderId1, ESCROW_AMOUNT, client);
        _toExecuting(orderId1);
        uint256 expectedE7 = core.getOrder(orderId1).escrow;
        vm.prank(client);
        core.settle(orderId1, expectedE7);

        uint256 expectedFee = (ESCROW_AMOUNT * FEE_BPS) / 10000;
        assertEq(core.withdrawableOf(address(0), provider), expectedFee, "E4 fee incorrect");

        // E8: Reviewing → Settled (settle)
        uint256 orderId2 = _createETHOrderWithFee();
        _depositETH(orderId2, ESCROW_AMOUNT, client);
        _toReviewing(orderId2);
        uint256 expectedE8 = core.getOrder(orderId2).escrow;
        vm.prank(client);
        core.settle(orderId2, expectedE8);

        assertEq(core.withdrawableOf(address(0), provider), expectedFee * 2, "E8 fee incorrect");

        // E9: Reviewing → Settled (timeoutSettle)
        uint256 orderId3 = _createETHOrderWithFee();
        _depositETH(orderId3, ESCROW_AMOUNT, client);
        _toReviewing(orderId3);

        Order memory order3 = core.getOrder(orderId3);
        vm.warp(order3.readyAt + order3.revSec + 1);

        vm.prank(thirdParty);
        core.timeoutSettle(orderId3);

        assertEq(core.withdrawableOf(address(0), provider), expectedFee * 3, "E9 fee incorrect");
    }

    function test_Fee_NonzeroRecipientRejectsExcessRate() public {
        vm.startPrank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, provider, 10_001);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createAndDeposit{value: 1}(address(0), contractor, 0, 0, 0, provider, type(uint16).max, 1);
        vm.stopPrank();
        assertEq(address(core).balance, 0);
    }

    /// #25 retains the fee-free 10,000 bps order and rejects historical exceptions on either entry.
    function test_Fee_ZeroRecipientHardLimit() public {
        uint16[3] memory rates = [uint16(10_000), 10_001, type(uint16).max];
        for (uint256 i; i < rates.length; i++) {
            vm.startPrank(client);
            if (rates[i] > 10_000) {
                uint256 next = core.nextOrderId();
                vm.expectRevert(NESPCore.ErrUnauthorized.selector);
                core.createOrder(address(0), contractor, 0, 0, 0, address(0), rates[i]);
                vm.expectRevert(NESPCore.ErrUnauthorized.selector);
                core.createAndDeposit{value: 100}(address(0), contractor, 0, 0, 0, address(0), rates[i], 100);
                vm.stopPrank();
                assertEq(core.nextOrderId(), next);
                assertEq(address(core).balance, 200);
                continue;
            }
            uint256 id = core.createOrder(address(0), contractor, 0, 0, 0, address(0), rates[i]);
            core.depositEscrow{value: 100}(id, 100);
            uint256 other = core.createAndDeposit{value: 100}(address(0), contractor, 0, 0, 0, address(0), rates[i], 100);
            vm.stopPrank();
            assertEq(core.getOrder(id).feeBps, rates[i]);
            assertEq(core.getOrder(other).feeBps, rates[i]);
            _toDisputing(id);
            vm.prank(contractor);
            core.decreaseAmount(id, 100, 60);
            vm.prank(client);
            core.settle(id, 60);
            _toReviewing(other);
            Order memory o = core.getOrder(other);
            vm.warp(uint256(o.readyAt) + o.revSec);
            core.timeoutSettle(other);
            assertEq(core.withdrawableOf(address(0), contractor), 160);
            assertEq(core.withdrawableOf(address(0), client), 40);
            assertEq(core.withdrawableOf(address(0), address(0)), 0);
        }
    }

    /**
     * @notice 测试 FeeHook 为 address(0) 时不收取手续费
     */
    function test_NoFee_NoFeeCharged() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);

        // 执行结清（无 FeeHook）
        _toExecuting(orderId);
        uint256 expectedE9 = core.getOrder(orderId).escrow;
        vm.prank(client);
        core.settle(orderId, expectedE9);

        // 验证 provider 没有收到手续费
        assertEq(core.withdrawableOf(address(0), provider), 0, "Provider should not receive fee");

        // contractor 收到全额
        assertEq(core.withdrawableOf(address(0), contractor), ESCROW_AMOUNT, "Contractor should receive full amount");
    }

    // ============================================
    // Issue #9: SettleActor 测试
    // ============================================

    function test_SettleActor_Client() public {
        uint256 id = _createAndDepositETH(100);
        _toDisputing(id);
        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.Settled(id, 100, 100, SettleActor.Client);
        vm.prank(client);
        core.settle(id, 100);
    }

    function test_SettleActor_Timeout() public {
        uint256 id = _createAndDepositETH(100);
        _toReviewing(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.readyAt) + o.revSec);
        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.Settled(id, 100, 100, SettleActor.Timeout);
        core.timeoutSettle(id);
    }

    function test_SettleActor_ContractorAndRefund() public {
        uint256 id = _createAndDepositETH(100);
        _toExecuting(id);
        vm.prank(client);
        core.depositEscrow{value: 20}(id, 100, 20);
        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.Settled(id, 120, 120, SettleActor.Contractor);
        vm.prank(contractor);
        core.settle(id, 120);

        id = _createAndDepositETH(100);
        _toExecuting(id);
        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.Cancelled(id, contractor, OrderState.Executing, 100, true);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 0);
        _assertState(id, OrderState.Cancelled);
        _assertWithdrawable(address(0), client, 100);
    }

    // ============================================
    // Pull 模式提现测试
    // ============================================

    /**
     * @notice 测试 Pull 模式：结清后余额记账，用户主动提现
     */
    function test_PullPayment_Withdraw() public {
        uint256 orderId = _createETHOrderWithFee();
        _depositETH(orderId, ESCROW_AMOUNT, client);

        // 执行结清
        _toExecuting(orderId);
        uint256 expectedE10 = core.getOrder(orderId).escrow;
        vm.prank(client);
        core.settle(orderId, expectedE10);

        // 验证余额已记账
        uint256 expectedFee = (ESCROW_AMOUNT * FEE_BPS) / 10000;
        uint256 expectedPayout = ESCROW_AMOUNT - expectedFee;

        assertEq(core.withdrawableOf(address(0), contractor), expectedPayout, "Contractor balance incorrect");
        assertEq(core.withdrawableOf(address(0), provider), expectedFee, "Provider balance incorrect");

        // contractor 提现
        uint256 balanceBefore = contractor.balance;
        vm.prank(contractor);
        core.withdraw(address(0));

        assertEq(contractor.balance, balanceBefore + expectedPayout, "Contractor ETH balance incorrect");
        assertEq(core.withdrawableOf(address(0), contractor), 0, "Contractor balance should be zero after withdraw");

        // provider 提现
        balanceBefore = provider.balance;
        vm.prank(provider);
        core.withdraw(address(0));

        assertEq(provider.balance, balanceBefore + expectedFee, "Provider ETH balance incorrect");
        assertEq(core.withdrawableOf(address(0), provider), 0, "Provider balance should be zero after withdraw");
    }

    /**
     * @notice 测试幂等提现：重复提现无副作用
     */
    function test_PullPayment_IdempotentWithdraw() public {
        _executeHappyPath();

        // 第一次提现
        vm.prank(contractor);
        core.withdraw(address(0));

        // 第二次提现应该 revert（余额为 0）
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
    }

    /**
     * @notice 测试聚合余额：多个订单累积后一次提现
     */
    function test_PullPayment_AggregatedBalance() public {
        // 创建 3 个订单
        uint256 orderId1 = _createAndDepositETH(10 ether);
        uint256 orderId2 = _createAndDepositETH(20 ether);
        uint256 orderId3 = _createAndDepositETH(15 ether);

        // 全部结清
        _toExecuting(orderId1);
        uint256 expectedE11 = core.getOrder(orderId1).escrow;
        vm.prank(client);
        core.settle(orderId1, expectedE11);

        _toExecuting(orderId2);
        uint256 expectedE12 = core.getOrder(orderId2).escrow;
        vm.prank(client);
        core.settle(orderId2, expectedE12);

        _toExecuting(orderId3);
        uint256 expectedE13 = core.getOrder(orderId3).escrow;
        vm.prank(client);
        core.settle(orderId3, expectedE13);

        // 验证聚合余额
        uint256 totalAmount = 10 ether + 20 ether + 15 ether;
        assertEq(core.withdrawableOf(address(0), contractor), totalAmount, "Aggregated balance incorrect");

        // 一次提现全部
        uint256 balanceBefore = contractor.balance;
        vm.prank(contractor);
        core.withdraw(address(0));

        assertEq(contractor.balance, balanceBefore + totalAmount, "Withdraw amount incorrect");
        assertEq(core.withdrawableOf(address(0), contractor), 0, "Balance should be zero after withdraw");
    }
}
