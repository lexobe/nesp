// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { BaseTest } from "../BaseTest.t.sol";
import { Vm } from "forge-std/Vm.sol";
import { NESPCore } from "../../CONTRACTS/core/NESPCore.sol";
import { Order, OrderState, BalanceKind, SettleActor } from "../../CONTRACTS/core/Types.sol";
import { INESPEvents } from "../../CONTRACTS/interfaces/INESPEvents.sol";

/// @notice #25. Every amount is in base units. Tests keep the two asset ledgers disjoint.
contract Issue25Test is BaseTest {
    function setUp() public override {
        super.setUp();
        vm.prank(client);
        token.approve(address(core), type(uint256).max);
    }

    function _create(address asset, address recipient, uint16 rate, uint256 amount) internal returns (uint256) {
        vm.prank(client);
        if (amount == 0) return core.createOrder(asset, contractor, 0, 0, 0, recipient, rate);
        return core.createAndDeposit{ value: asset == address(0) ? amount : 0 }(
            asset, contractor, 0, 0, 0, recipient, rate, amount
        );
    }

    function _increase(uint256 id, address asset, uint256 expected, uint256 delta) internal {
        vm.prank(client);
        core.depositEscrow{ value: asset == address(0) ? delta : 0 }(id, expected, delta);
    }

    function _invalidRate(address asset, address recipient, uint16 rate) internal {
        uint256 next = core.nextOrderId();
        uint256 beforeETH = client.balance;
        uint256 beforeToken = token.balanceOf(client);
        uint256 beforeAllowance = token.allowance(client, address(core));
        vm.recordLogs();
        vm.startPrank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(asset, contractor, 0, 0, 0, recipient, rate);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createAndDeposit{ value: asset == address(0) ? 1 : 0 }(asset, contractor, 0, 0, 0, recipient, rate, 1);
        vm.stopPrank();
        assertEq(vm.getRecordedLogs().length, 0);
        assertEq(core.nextOrderId(), next);
        assertEq(core.getOrder(next).client, address(0));
        assertEq(client.balance, beforeETH);
        assertEq(token.balanceOf(client), beforeToken);
        assertEq(token.allowance(client, address(core)), beforeAllowance);
        assertEq(token.balanceOf(address(core)), 0);
        assertEq(address(core).balance, 0);
    }

    function test_BothCreationEntriesRejectExcessRatesAndRequireValidationAtCap() public {
        address[2] memory assets = [address(0), address(token)];
        address[4] memory recipients = [address(0), provider, client, contractor];
        for (uint256 i; i < assets.length; ++i) {
            for (uint256 j; j < recipients.length; ++j) {
                _invalidRate(assets[i], recipients[j], 10_001);
                _invalidRate(assets[i], recipients[j], type(uint16).max);
            }
        }
        vm.prank(governance);
        core.setFeeValidator(address(0));
        _invalidRate(address(0), provider, 10_000);
        _invalidRate(address(token), provider, 10_000);
    }

    function test_PositiveTradeAtCapStillHasGrossAmount() public {
        address[2] memory assets = [address(0), address(token)];
        address[4] memory recipients = [address(0), provider, client, contractor];
        for (uint256 i; i < assets.length; ++i) {
            for (uint256 j; j < recipients.length; ++j) {
                uint256 snapshot = vm.snapshotState();
                address asset = assets[i];
                address recipient = recipients[j];
                uint256 plain = _create(asset, recipient, 10_000, 0);
                assertEq(core.getOrder(plain).feeBps, 10_000);
                uint256 id = _create(asset, recipient, 10_000, 1);
                assertEq(core.getOrder(id).feeBps, 10_000);
                _toExecuting(id);
                vm.recordLogs();
                vm.prank(client);
                core.settle(id, 1);
                Vm.Log[] memory logs = vm.getRecordedLogs();
                assertEq(logs.length, 2);
                address credited = recipient == address(0) ? contractor : recipient;
                BalanceKind kind = recipient == address(0) ? BalanceKind.Payout : BalanceKind.Fee;
                assertEq(logs[0].topics[0], INESPEvents.BalanceCredited.selector);
                assertEq(logs[0].topics[2], bytes32(uint256(uint160(credited))));
                assertEq(logs[0].data, abi.encode(asset, uint256(1), kind));
                assertEq(logs[1].topics[0], INESPEvents.Settled.selector);
                assertEq(logs[1].data, abi.encode(uint256(1), uint256(1), SettleActor.Client));
                _assertWithdrawable(asset, credited, 1);
                _assertWithdrawable(asset, contractor, credited == contractor ? 1 : 0);
                _assertState(id, OrderState.Settled);
                _assertEscrow(id, 0);
                assertTrue(vm.revertToStateAndDelete(snapshot));
            }
        }
    }

    function _trade(address asset) internal {
        uint256 id = _create(asset, provider, 500, 100);
        _toExecuting(id);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        _assertWithdrawable(asset, client, 40);
        _increase(id, asset, 60, 20);
        vm.prank(contractor);
        core.settle(id, 80);
        _assertWithdrawable(asset, contractor, 76);
        _assertWithdrawable(asset, provider, 4);
        _assertWithdrawable(asset, client, 40);
        // Rounding is per order. Each of the two 19-unit orders pays zero fee.
        for (uint256 i; i < 2; ++i) {
            uint256 small = _create(asset, provider, 500, 19);
            _toExecuting(small);
            vm.prank(client);
            core.settle(small, 19);
            _assertWithdrawable(asset, provider, 4);
            _assertWithdrawable(asset, contractor, 76 + (i + 1) * 19);
        }
        _assertWithdrawable(asset, client, 40);
    }

    function test_PerOrderRoundingAndCrossAssetWithdrawals() public {
        _trade(address(0));
        _trade(address(token));
        assertEq(address(core).balance, 158);
        assertEq(token.balanceOf(address(core)), 158);
        vm.prank(contractor);
        core.withdraw(address(token));
        assertEq(token.balanceOf(contractor), INITIAL_BALANCE + 114);
        _assertWithdrawable(address(token), contractor, 0);
        _assertWithdrawable(address(0), contractor, 114);
        vm.prank(client);
        core.withdraw(address(0));
        _assertWithdrawable(address(token), client, 40);
        _assertWithdrawable(address(0), client, 0);
        assertEq(address(core).balance, 118);
        assertEq(token.balanceOf(address(core)), 44);
        _assertWithdrawable(address(0), provider, 4);
        _assertWithdrawable(address(token), provider, 4);
    }

    function _restored(address asset) internal {
        uint256 id = _create(asset, provider, 500, 100);
        _toExecuting(id);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.cancelOrder(id, 100);
        _increase(id, asset, 60, 40);
        assertTrue(core.contractorCanSettle(id));
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        uint256 checkpoint = vm.snapshotState();
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(id, 100);
        vm.prank(contractor);
        core.cancelOrder(id, 100);
        _assertState(id, OrderState.Cancelled);
        _assertWithdrawable(asset, client, 140);
        _assertWithdrawable(asset, provider, 0);
        assertFalse(core.contractorCanSettle(id));
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.decreaseAmount(id, 100, 0);
        _assertWithdrawable(asset, client, 140);

        assertTrue(vm.revertToState(checkpoint));
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 0);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.cancelOrder(id, 100);
        _assertWithdrawable(asset, client, 140);
        assertTrue(vm.revertToStateAndDelete(checkpoint));
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.cancelOrder(id, 100);
        core.timeoutForfeit(id);
        _assertState(id, OrderState.Forfeited);
        _assertWithdrawable(asset, client, 40);
        assertEq(core.donationBalance(asset), 100);
    }

    function test_RestoredAmountRechecksActorWindowAndSingleAllocation() public {
        _restored(address(0));
        _restored(address(token));
    }

    function test_RetiredOneArgumentCancelUnavailable() public {
        uint256 id = _createAndDepositETH(1);
        vm.recordLogs();
        vm.prank(client);
        (bool ok,) = address(core).call(abi.encodeWithSignature("cancelOrder(uint256)", id));
        assertFalse(ok);
        assertEq(vm.getRecordedLogs().length, 0);
        _assertState(id, OrderState.Initialized);
        _assertEscrow(id, 1);
        _assertWithdrawable(address(0), client, 0);
    }

    function test_SuccessiveExtensionsAndGrantAcrossPhases() public {
        uint256 id = _create(address(token), provider, 500, 100);
        _toExecuting(id);
        _increase(id, address(token), 100, 20);
        Order memory expected = core.getOrder(id);
        for (uint48 i = 1; i <= 2; ++i) {
            vm.warp(uint256(expected.startTime) + expected.dueSec - 1);
            vm.prank(client);
            core.extendDue(id, expected.dueSec + i);
            expected.dueSec += i;
            vm.prank(contractor);
            core.extendReview(id, expected.revSec + i);
            expected.revSec += i;
            assertEq(abi.encode(core.getOrder(id)), abi.encode(expected));
            assertTrue(core.contractorCanSettle(id));
        }
        vm.prank(contractor);
        core.markReady(id);
        expected.state = OrderState.Reviewing;
        expected.readyAt = uint48(block.timestamp);
        for (uint48 i = 1; i <= 2; ++i) {
            vm.warp(uint256(expected.readyAt) + expected.revSec - 1);
            vm.prank(contractor);
            core.extendReview(id, expected.revSec + i);
            expected.revSec += i;
            assertEq(abi.encode(core.getOrder(id)), abi.encode(expected));
            assertTrue(core.contractorCanSettle(id));
        }
        vm.prank(client);
        core.raiseDispute(id);
        expected.state = OrderState.Disputing;
        expected.disputeStart = uint48(block.timestamp);
        assertEq(abi.encode(core.getOrder(id)), abi.encode(expected));
        assertTrue(core.contractorCanSettle(id));
        vm.prank(contractor);
        core.settle(id, 120);
        _assertWithdrawable(address(token), contractor, 114);
        _assertWithdrawable(address(token), provider, 6);
    }
}
