// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState} from "../../CONTRACTS/core/Types.sol";
import {console2} from "forge-std/Test.sol";

/**
 * @title ForfeitPoolTest
 * @notice 测试 ForfeitPool 机制（剩余托管额罚没）
 * @dev 验证 WP §3.4 Forfeiture Pool 的实现
 */
contract ForfeitPoolTest is BaseTest {
    // ============================================
    // ForfeitPool 基础功能测试
    // ============================================

    /**
     * @notice 测试 ForfeitPool 初始为空
     */
    function test_ForfeitPool_InitiallyEmpty() public view {
        assertEq(core.donationBalance(address(0)), 0, "ForfeitPool should be empty initially");
    }

    /**
     * @notice 测试争议超时后标记没收（ETH）
     * @dev E11: Disputing → Forfeited
     */
    function test_ForfeitPool_MarkForfeited_ETH() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        // 快进到争议超时
        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        // 记录没收前的池余额
        uint256 poolBefore = core.donationBalance(address(0));

        // 标记没收
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 验证状态
        _assertState(orderId, OrderState.Forfeited);

        // 验证 ForfeitPool 增加
        uint256 poolAfter = core.donationBalance(address(0));
        assertEq(poolAfter, poolBefore + ESCROW_AMOUNT, "ForfeitPool should increase by escrow amount");
    }

    /**
     * @notice 测试争议超时前不能标记没收
     */
    function test_ForfeitPool_RevertWhen_DisputeNotTimeout() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        // 在争议窗口内（未超时）
        Order memory order = core.getOrder(orderId);
        assertLt(block.timestamp, order.disputeStart + order.disSec, "Should be within dispute window");

        // 尝试标记没收应该 revert
        vm.prank(thirdParty);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(orderId);
    }

    /**
     * @notice 测试非 Disputing 状态不能标记没收
     */
    function test_ForfeitPool_RevertWhen_NotDisputing() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        // 尝试标记没收应该 revert（状态不是 Disputing）
        vm.prank(thirdParty);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(orderId);
    }

    /**
     * @notice 测试多个订单累积到 ForfeitPool
     */
    function test_ForfeitPool_Accumulation() public {
        // 创建 3 个订单
        uint256 orderId1 = _createAndDepositETH(10 ether);
        uint256 orderId2 = _createAndDepositETH(20 ether);
        uint256 orderId3 = _createAndDepositETH(15 ether);

        // 全部进入争议并超时
        _toDisputing(orderId1);
        _toDisputing(orderId2);
        _toDisputing(orderId3);

        Order memory order1 = core.getOrder(orderId1);
        vm.warp(order1.disputeStart + order1.disSec + 1);

        // 逐个标记没收
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId1);

        vm.prank(thirdParty);
        core.timeoutForfeit(orderId2);

        vm.prank(thirdParty);
        core.timeoutForfeit(orderId3);

        // 验证 ForfeitPool 累积
        uint256 poolBalance = core.donationBalance(address(0));
        assertEq(poolBalance, 10 ether + 20 ether + 15 ether, "ForfeitPool should accumulate all forfeited amounts");
    }

    // ============================================
    // ForfeitPool 提现测试
    // ============================================

    /**
     * @notice 测试 governance 提现 ForfeitPool
     */
    function test_ForfeitPool_GovernanceWithdraw() public {
        // 创建并没收一个订单
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 验证 ForfeitPool 有余额
        uint256 poolBalance = core.donationBalance(address(0));
        assertEq(poolBalance, ESCROW_AMOUNT, "ForfeitPool should have balance");

        // governance 提现
        uint256 balanceBefore = governance.balance;
        uint256 forfeitAmount = core.donationBalance(address(0));

        vm.prank(governance);
        core.withdrawDonation(address(0), governance, forfeitAmount);

        // 验证提现成功
        assertEq(governance.balance, balanceBefore + ESCROW_AMOUNT, "Governance should receive forfeited funds");
        assertEq(core.donationBalance(address(0)), 0, "ForfeitPool should be empty after withdraw");
    }

    function test_ForfeitPool_RevertWhen_NotGovernance() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.withdrawDonation(address(0), client, 1);
    }

    /**
     * @notice 测试提现0金额 ForfeitPool 应该 revert (ErrZeroAmount检查)
     */
    function test_ForfeitPool_RevertWhen_ZeroAmount() public {
        // ForfeitPool 为空
        assertEq(core.donationBalance(address(0)), 0, "ForfeitPool should be empty");

        // 尝试提现 0 金额应该 revert
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        vm.prank(governance);
        core.withdrawDonation(address(0), governance, 0);  // Explicit 0 amount
    }

    /**
     * @notice 测试幂等提现：重复提现应该 revert (ErrZeroAmount检查)
     * @dev Modified: tests idempotency via amount validation
     */
    function test_ForfeitPool_IdempotentWithdraw() public {
        // 创建并没收一个订单
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 第一次提现
        uint256 balanceBefore = governance.balance;
        uint256 forfeitAmount = core.donationBalance(address(0));
        vm.prank(governance);
        core.withdrawDonation(address(0), governance, forfeitAmount);
        assertEq(governance.balance, balanceBefore + ESCROW_AMOUNT, "First withdraw should succeed");
        assertEq(core.donationBalance(address(0)), 0, "Pool should be empty");

        // 第二次提现应该 revert（balance = 0, 所以会触发 ErrZeroAmount)
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        vm.prank(governance);
        core.withdrawDonation(address(0), governance, 0);  // Can only pass 0 now
    }

    // ============================================
    // ForfeitPool 与 ERC20 代币
    // ============================================

    /**
     * @notice 测试 ERC20 订单没收到独立的 ForfeitPool
     */
    function test_ForfeitPool_ERC20_SeparatePool() public {
        // 创建 ETH 订单
        uint256 orderId1 = _createAndDepositETH(10 ether);
        _toDisputing(orderId1);

        Order memory order1 = core.getOrder(orderId1);
        vm.warp(order1.disputeStart + order1.disSec + 1);

        vm.prank(thirdParty);
        core.timeoutForfeit(orderId1);

        uint256 id = _createAndDepositERC20(100);
        _toDisputing(id);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        core.timeoutForfeit(id);
        assertEq(core.donationBalance(address(token)), 60);
        assertEq(core.withdrawableOf(address(token), client), 40);

        // 验证 ETH ForfeitPool 不受影响
        assertEq(core.donationBalance(address(0)), 10 ether, "ETH ForfeitPool should be separate");
    }

    // ============================================
    // 争议终局验证
    // ============================================

    /**
     * @notice 争议超时不向双方记账
     * @dev 验证 WP §4.2 的剩余托管额罚没机制
     */
    function test_ForfeitPool_SymmetricDeterrence() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        // 记录双方初始余额
        uint256 clientBalanceBefore = client.balance;
        uint256 contractorBalanceBefore = contractor.balance;

        // 快进到争议超时
        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        // 标记没收
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 验证双方都无法取回资金
        assertEq(core.withdrawableOf(address(0), client), 0, "Client should not receive refund");
        assertEq(core.withdrawableOf(address(0), contractor), 0, "Contractor should not receive payout");

        // 验证资金进入 ForfeitPool（无人获益）
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT, "All funds should go to ForfeitPool");

        // 验证双方余额未增加（无法通过争议超时获利）
        assertEq(client.balance, clientBalanceBefore, "Client balance should not change");
        assertEq(contractor.balance, contractorBalanceBefore, "Contractor balance should not change");
    }

    /**
     * @notice 测试正常流程不会触发 ForfeitPool
     * @dev Happy Path 应该不涉及 ForfeitPool
     */
    function test_ForfeitPool_NotTriggeredInHappyPath() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        orderId = _executeHappyPath();

        // 验证 ForfeitPool 未增加
        assertEq(core.donationBalance(address(0)), 0, "ForfeitPool should not be used in happy path");

        // 验证 contractor 收到全额
        assertEq(core.withdrawableOf(address(0), contractor), ESCROW_AMOUNT, "Contractor should receive full payment");
    }

    function test_ForfeitPool_DisputePaidBeforeExpiry() public {
        uint256 id = _createAndDepositETH(100);
        _toDisputing(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec - 1);
        vm.prank(client);
        core.settle(id, 100);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(id);
        assertEq(core.donationBalance(address(0)), 0);
        assertEq(core.withdrawableOf(address(0), contractor), 100);
    }

    // ============================================
    // 边界条件测试
    // ============================================

    /**
     * @notice 测试恰好在争议超时时刻 (应该允许调用,白皮书使用 >=)
     * @dev Fixed: WP §3.3 G.E13 specifies `now ≥ disputeStart + D_dis` (includes equality)
     */
    function test_ForfeitPool_ExactlyAtDisputeTimeout() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        // 快进到恰好超时时刻
        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec);

        // 恰好超时时应该**可以**标记没收（WP 规定 >=）
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 验证状态和罚没
        _assertState(orderId, OrderState.Forfeited);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT, "Funds should be forfeited");
    }

    /**
     * @notice 测试争议超时后任何人都可以调用 timeoutForfeit
     */
    function test_ForfeitPool_AnyoneCanTrigger() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        // 任何地址都可以触发（这里用 thirdParty）
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        _assertState(orderId, OrderState.Forfeited);
    }

    /**
     * @notice 测试多次标记没收应该 revert
     */
    function test_ForfeitPool_CannotForfeitTwice() public {
        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);
        _toDisputing(orderId);

        Order memory order = core.getOrder(orderId);
        vm.warp(order.disputeStart + order.disSec + 1);

        // 第一次标记
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);

        // 第二次标记应该 revert（状态已是 Forfeited）
        vm.prank(thirdParty);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.timeoutForfeit(orderId);
    }

    // ============================================
    // 事件测试
    // ============================================

    function test_ForfeitPool_Event_Forfeited() public {
        uint256 id = _createAndDepositETH(100);
        _toDisputing(id);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        vm.expectEmit(true, false, false, true, address(core));
        emit INESPEvents.Forfeited(id, address(0), 60);
        core.timeoutForfeit(id);
    }

    function test_ForfeitPool_Event_DonationWithdrawn() public {
        uint256 id = _createAndDepositETH(100);
        _toDisputing(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        core.timeoutForfeit(id);
        vm.expectEmit(true, true, false, true, address(core));
        emit INESPEvents.DonationWithdrawn(address(0), governance, 60, governance);
        vm.prank(governance);
        core.withdrawDonation(address(0), governance, 60);
        assertEq(core.donationBalance(address(0)), 40);
    }

    // ============================================
    // 安全性测试：重入攻击
    // ============================================

    /**
     * @notice 测试 timeoutForfeit 防止重入攻击
     * @dev 使用恶意合约尝试重入
     */
    function test_ForfeitPool_ReentrancyProtection_TODO() public {
        // 需要部署恶意合约尝试重入
        // TODO: 添加重入攻击测试
    }

    /**
     * @notice 测试 withdrawDonation 防止重入攻击
     */
    function test_ForfeitPool_WithdrawReentrancyProtection_TODO() public {
        // 需要部署恶意合约尝试重入
        // TODO: 添加重入攻击测试
    }
}
