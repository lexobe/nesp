// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { SkimToken } from "../helpers/Fixtures.sol";
import { BaseTest } from "../BaseTest.t.sol";
import { NESPCore } from "../../CONTRACTS/core/NESPCore.sol";
import { OrderState, ForfeitPolicy, BalanceKind } from "../../CONTRACTS/core/Types.sol";
import { INESPEvents } from "../../CONTRACTS/interfaces/INESPEvents.sol";

/// @notice Each snapshot contains one order. Quantities are asset base units, including wei.
contract RepricingAmountsTest is BaseTest, INESPEvents {
    enum Outcome {
        Paid,
        Donate,
        Lock,
        ViaDecrease,
        DisputeCancel,
        Cancelled,
        ReviewTimeout
    }

    function _balance(address asset, address who) internal view returns (uint256) {
        return asset == address(0) ? who.balance : token.balanceOf(who);
    }

    function _order(address asset, bool lock) internal returns (uint256 id) {
        id = asset == address(0) ? _createETHOrderWithFee() : _createERC20OrderWithFee();
        if (lock) {
            vm.prank(client);
            core.setForfeitPolicy(id, ForfeitPolicy.Lock);
        }
        if (asset == address(0)) _depositETH(id, 100, thirdParty);
        else _depositERC20(id, 100, thirdParty);
        vm.prank(client);
        token.approve(address(core), type(uint256).max);
        _toExecuting(id);
        assertFalse(core.contractorCanSettle(id));
        assertEq(_balance(asset, thirdParty), INITIAL_BALANCE - 100);
        _ledger(id, asset, 100, 0);
    }

    function _ledger(uint256 id, address asset, uint256 received, uint256 withdrawn) internal view {
        uint256 accounted = core.getOrder(id).escrow + core.donationBalance(asset) + core.lockedForfeitBalance(asset)
            + core.withdrawableOf(asset, client) + core.withdrawableOf(asset, contractor)
            + core.withdrawableOf(asset, provider);
        assertEq(accounted + withdrawn, received, "cumulative receipts");
        assertEq(_balance(asset, address(core)), accounted, "current custody");
        assertEq(core.withdrawableOf(asset, thirdParty), 0);
        address other = asset == address(0) ? address(token) : address(0);
        assertEq(_balance(other, address(core)), 0);
        assertEq(core.donationBalance(other) + core.lockedForfeitBalance(other), 0);
    }

    function _increase(uint256 id, address asset, uint256 oldE, uint256 amount) internal {
        uint256 before = _balance(asset, client);
        vm.expectEmit(true, true, false, true, address(core));
        emit EscrowDeposited(id, client, amount, oldE + amount, address(0));
        vm.expectEmit(true, true, false, true, address(core));
        emit AmountAdjusted(id, client, oldE, oldE + amount);
        vm.prank(client);
        core.depositEscrow{ value: asset == address(0) ? amount : 0 }(id, oldE, amount);
        assertEq(_balance(asset, client), before - amount);
        assertTrue(core.contractorCanSettle(id));
        _assertEscrow(id, oldE + amount);
    }

    function _decrease(uint256 id, address asset, uint256 oldE, uint256 target) internal {
        uint256 credit = core.withdrawableOf(asset, client);
        OrderState previous = core.getOrder(id).state;
        if (target > 0) {
            vm.expectEmit(true, true, false, true, address(core));
            emit AmountAdjusted(id, contractor, oldE, target);
        }
        vm.expectEmit(true, true, false, true, address(core));
        emit BalanceCredited(id, client, asset, oldE - target, BalanceKind.Refund);
        if (target == 0) {
            vm.expectEmit(true, false, false, true, address(core));
            emit Cancelled(id, contractor, previous, oldE, true);
        }
        vm.prank(contractor);
        core.decreaseAmount(id, oldE, target);
        _assertWithdrawable(asset, client, credit + oldE - target);
        _assertEscrow(id, target);
        assertFalse(core.contractorCanSettle(id));
    }

    function test_WithdrawFortyThenDisposeSixty_ETH() public {
        _branches(address(0));
    }

    function test_WithdrawFortyThenDisposeSixty_ERC20() public {
        _branches(address(token));
    }

    function _branches(address asset) internal {
        for (uint256 i; i <= uint256(type(Outcome).max); ++i) {
            uint256 checkpoint = vm.snapshotState();
            Outcome outcome = Outcome(i);
            uint256 id = _order(asset, outcome == Outcome.Lock);
            _decrease(id, asset, 100, 60);
            _ledger(id, asset, 100, 0);
            vm.prank(client);
            core.withdraw(asset);
            assertEq(_balance(asset, client), INITIAL_BALANCE + 40);
            _assertWithdrawable(asset, client, 0);
            _ledger(id, asset, 100, 40);
            vm.prank(contractor);
            core.markReady(id);
            if (outcome == Outcome.Cancelled) {
                vm.prank(contractor);
                core.cancelOrder(id, 60);
                _assertState(id, OrderState.Cancelled);
            } else if (outcome == Outcome.ReviewTimeout) {
                vm.warp(block.timestamp + REV_SEC);
                core.timeoutSettle(id);
                _assertState(id, OrderState.Settled);
            } else {
                vm.prank(client);
                core.raiseDispute(id);
                if (outcome == Outcome.Paid) {
                    vm.prank(client);
                    core.settle(id, 60);
                    _assertState(id, OrderState.Settled);
                } else if (outcome == Outcome.ViaDecrease || outcome == Outcome.DisputeCancel) {
                    if (outcome == Outcome.ViaDecrease) {
                        _decrease(id, asset, 60, 0);
                    } else {
                        vm.prank(contractor);
                        core.cancelOrder(id, 60);
                    }
                    _assertState(id, OrderState.Cancelled);
                } else {
                    vm.warp(block.timestamp + DIS_SEC);
                    vm.expectEmit(true, false, false, true, address(core));
                    emit Forfeited(id, asset, 60);
                    core.timeoutForfeit(id);
                    _assertState(id, OrderState.Forfeited);
                }
            }
            bool paid = outcome == Outcome.Paid || outcome == Outcome.ReviewTimeout;
            _assertWithdrawable(asset, contractor, paid ? 59 : 0);
            _assertWithdrawable(asset, provider, paid ? 1 : 0);
            _assertWithdrawable(
                asset,
                client,
                outcome == Outcome.Cancelled || outcome == Outcome.ViaDecrease || outcome == Outcome.DisputeCancel
                    ? 60
                    : 0
            );
            assertEq(core.donationBalance(asset), outcome == Outcome.Donate ? 60 : 0);
            assertEq(core.lockedForfeitBalance(asset), outcome == Outcome.Lock ? 60 : 0);
            _assertEscrow(id, 0);
            _ledger(id, asset, 100, 40);
            assertTrue(vm.revertToStateAndDelete(checkpoint));
        }
    }

    function test_RepeatedAlternatingAndStale_ETH() public {
        _alternate(address(0));
    }

    function test_RepeatedAlternatingAndStale_ERC20() public {
        _alternate(address(token));
    }

    function _alternate(address asset) internal {
        uint256 id = _order(asset, false);
        _decrease(id, asset, 100, 60);
        _ledger(id, asset, 100, 0);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.depositEscrow{ value: asset == address(0) ? 20 : 0 }(id, 100, 20);
        _increase(id, asset, 60, 20);
        _ledger(id, asset, 120, 0);
        uint256 checkpoint = vm.snapshotState();
        vm.prank(contractor);
        core.settle(id, 80);
        _assertWithdrawable(asset, client, 40);
        _assertWithdrawable(asset, contractor, 78);
        _assertWithdrawable(asset, provider, 2);
        _ledger(id, asset, 120, 0);
        assertTrue(vm.revertToStateAndDelete(checkpoint));

        _decrease(id, asset, 80, 70);
        _ledger(id, asset, 120, 0);
        _decrease(id, asset, 70, 60);
        _ledger(id, asset, 120, 0);
        _increase(id, asset, 60, 10);
        _ledger(id, asset, 130, 0);
        _increase(id, asset, 70, 20);
        _ledger(id, asset, 150, 0);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.settle(id, 80);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.decreaseAmount(id, 80, 50);
        _decrease(id, asset, 90, 80);
        _ledger(id, asset, 150, 0);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.settle(id, 80);
        _decrease(id, asset, 80, 79);
        _ledger(id, asset, 150, 0);
        _increase(id, asset, 79, 1);
        _ledger(id, asset, 151, 0);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        vm.prank(contractor);
        core.settle(id, 80);
        _assertWithdrawable(asset, client, 71);
        _assertWithdrawable(asset, contractor, 78);
        _assertWithdrawable(asset, provider, 2);
        _ledger(id, asset, 151, 0);
    }

    function test_ExactDeltaAndStrictTargets() public {
        uint256 id = _order(address(0), false);
        vm.startPrank(client);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.depositEscrow(id, 100, 0);
        vm.expectRevert(bytes("ETH mismatch"));
        core.depositEscrow{ value: 19 }(id, 100, 20);
        vm.expectRevert(bytes("ETH mismatch"));
        core.depositEscrow{ value: 21 }(id, 100, 20);
        vm.stopPrank();
        vm.startPrank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.decreaseAmount(id, 100, 100);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.decreaseAmount(id, 100, 101);
        vm.stopPrank();
        assertFalse(core.contractorCanSettle(id));
        _ledger(id, address(0), 100, 0);
        uint256 ercId = _createAndDepositERC20(100);
        _toExecuting(ercId);
        vm.prank(client);
        vm.expectRevert(bytes("No ETH for ERC20"));
        core.depositEscrow{ value: 1 }(ercId, 100, 20);
        assertFalse(core.contractorCanSettle(ercId));
        _assertEscrow(ercId, 100);
    }

    function test_ZeroHasNoGrantAndDisputeCanEndAtOriginalAmount() public {
        uint256 id = _createETHOrder();
        _toDisputing(id);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrInvalidAmount.selector);
        core.decreaseAmount(id, 0, 0);
        vm.prank(contractor);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.settle(id, 0);
        vm.prank(client);
        core.settle(id, 0);
        _assertState(id, OrderState.Settled);
        _ledger(id, address(0), 0, 0);
        id = _order(address(0), false);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        vm.prank(client);
        core.settle(id, 100);
        _assertWithdrawable(address(0), contractor, 98);
        _assertWithdrawable(address(0), provider, 2);
        _ledger(id, address(0), 100, 0);
    }

    function test_ERC20IncreaseRequiresExactReceipt() public {
        SkimToken asset = new SkimToken();
        asset.mint(client, 200);
        vm.startPrank(client);
        asset.approve(address(core), 200);
        uint256 id = core.createAndDeposit(address(asset), contractor, 0, 0, 0, address(0), 0, 100);
        vm.stopPrank();
        _toExecuting(id);
        asset.configure(address(core), true, false);
        vm.prank(client);
        vm.expectRevert(bytes("Transfer amount mismatch"));
        core.depositEscrow(id, 100, 100);
        assertEq(asset.balanceOf(client), 100);
        assertEq(asset.balanceOf(address(core)), 100);
        _assertEscrow(id, 100);
        assertFalse(core.contractorCanSettle(id));
    }

    function test_FeeAtUint256Limit() public {
        uint256 e = type(uint256).max;
        uint16[3] memory rates = [uint16(0), 5000, 10_000];
        for (uint256 i; i < rates.length; ++i) {
            uint256 checkpoint = vm.snapshotState();
            vm.deal(client, e);
            vm.prank(client);
            uint256 id = core.createOrder(address(0), contractor, 0, 0, 0, provider, rates[i]);
            _toExecuting(id);
            _increase(id, address(0), 0, e);
            vm.prank(contractor);
            core.settle(id, e);
            uint256 fee = i == 0 ? 0 : i == 1 ? e / 2 : e;
            _assertWithdrawable(address(0), provider, fee);
            _assertWithdrawable(address(0), contractor, e - fee);
            _ledger(id, address(0), e, 0);
            assertTrue(vm.revertToStateAndDelete(checkpoint));
        }
    }

    function testFuzz_RepricedFeeAndAliasedRecipient(
        uint96 initial,
        uint96 delta,
        uint16 rate,
        bool erc20,
        bool payBuyer
    )
        public
    {
        uint256 base = uint256(initial) + 2;
        uint256 amount = uint256(delta) + 1;
        uint16 bps = uint16(bound(uint256(rate), 0, 10_000));
        address asset = erc20 ? address(token) : address(0);
        address recipient = payBuyer ? client : contractor;
        if (erc20) token.mint(client, base + amount);
        else vm.deal(client, base + amount);
        vm.prank(client);
        uint256 id = core.createOrder(asset, contractor, 0, 0, 0, recipient, bps);
        if (erc20) _depositERC20(id, base, client);
        else _depositETH(id, base, client);
        _toExecuting(id);
        _decrease(id, asset, base, base - 1);
        if (erc20) {
            vm.prank(client);
            token.approve(address(core), amount);
        }
        _increase(id, asset, base - 1, amount);
        uint256 e = base - 1 + amount;
        uint256 fee = e * bps / 10_000;
        vm.prank(contractor);
        core.settle(id, e);
        _assertWithdrawable(asset, client, 1 + (payBuyer ? fee : 0));
        _assertWithdrawable(asset, contractor, payBuyer ? e - fee : e);
        _ledger(id, asset, base + amount, 0);
    }
}
