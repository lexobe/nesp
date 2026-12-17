// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { NESPCore } from "../../CONTRACTS/core/NESPCore.sol";
import { Vm } from "forge-std/Vm.sol";
import { INESPEvents } from "../../CONTRACTS/interfaces/INESPEvents.sol";
import { BaseTest } from "../BaseTest.t.sol";
import { Order, OrderState, ForfeitPolicy, BalanceKind, SettleActor } from "../../CONTRACTS/core/Types.sol";

/// @notice #25. The two roles use one settle selector. The caller determines the payment path.
/// Positive amounts are held constant across matched rows with and without a prior grant.
/// Every action starts from the same snapshot, including token approvals, balances and time.
contract RepricingMatrixTest is BaseTest {
    enum Action {
        Fund,
        Grant,
        Reduce,
        ReduceToZero,
        Pay,
        Accept,
        Cancel,
        Ready,
        Dispute,
        Due,
        Review,
        Timeout,
        Forfeit,
        Assign,
        Policy
    }

    struct Row {
        OrderState state;
        bool assigned;
        bool granted;
        bool expired;
        bool paused;
        address asset;
        uint256 id;
        uint256 escrow;
    }

    function test_Matrix_ETH() public {
        _matrix(address(0), false);
    }

    function test_Matrix_ERC20() public {
        _matrix(address(token), false);
    }

    function test_Matrix_PausedETH() public {
        _matrix(address(0), true);
    }

    function test_Matrix_PausedERC20() public {
        _matrix(address(token), true);
    }

    function _matrix(address asset, bool paused) internal {
        address[3] memory actors = [client, contractor, thirdParty];
        for (uint256 i; i < actors.length; ++i) {
            vm.prank(actors[i]);
            token.approve(address(core), type(uint256).max);
        }
        // Compare the eligible calls in the design table with actual successes. The additional
        // unassigned, post-deadline and expired-with-prior-grant rows are checked separately.
        uint256 successes;
        uint256[3] memory amounts = [uint256(0), 1, 100];
        for (uint256 n; n < amounts.length; ++n) {
            Row memory row = Row(OrderState.Initialized, true, false, false, paused, asset, 0, amounts[n]);
            successes += this.checkRow(row, actors, 0);
            row.assigned = false;
            this.checkRow(row, actors, 0);
            row.assigned = true;
            for (uint256 s = uint256(OrderState.Executing); s <= uint256(OrderState.Disputing); ++s) {
                row.state = OrderState(s);
                for (uint256 r; r < (amounts[n] == 0 ? 1 : 2); ++r) {
                    row.granted = r == 1;
                    for (uint256 t; t < 3; ++t) {
                        uint256 accepted = this.checkRow(row, actors, t);
                        if (t == 0 || (t == 1 && !row.granted)) successes += accepted;
                    }
                }
            }
        }
        for (uint256 s = uint256(OrderState.Settled); s <= uint256(type(OrderState).max); ++s) {
            successes += this.checkRow(Row(OrderState(s), true, false, false, paused, asset, 0, 100), actors, 0);
        }
        assertEq(successes, paused ? 121 : 145, "representative permissions");
    }

    /// One call frame per fixture releases all log and ABI buffers before building the next row.
    function checkRow(Row memory row, address[3] memory actors, uint256 t) external returns (uint256 accepted) {
        uint256 base = vm.snapshotState();
        row.expired = t > 0;
        bool active =
            row.state == OrderState.Executing || row.state == OrderState.Reviewing || row.state == OrderState.Disputing;
        _prepare(row, t, active);
        assertEq(core.contractorCanSettle(row.id), row.granted && !row.expired);
        _assertState(row.id, row.state);
        _assertEscrow(row.id, row.escrow);
        for (uint256 i; i < actors.length; ++i) {
            for (uint256 a; a <= uint256(type(Action).max); ++a) {
                if (_attempt(row, actors[i], Action(a))) accepted++;
            }
        }
        assertTrue(vm.revertToStateAndDelete(base));
    }

    function _prepare(Row memory row, uint256 t, bool active) internal {
        if (row.paused) {
            vm.prank(governance);
            core.schedulePause(true);
            vm.warp(core.pauseEta());
        }
        uint256 gift = row.granted ? row.escrow - 1 : row.escrow;
        vm.prank(client);
        uint256 id = core.createOrder(row.asset, row.assigned ? contractor : address(0), 13, 17, 19, provider, 500);
        row.id = id;
        if (gift > 0) {
            vm.prank(thirdParty);
            core.depositEscrow{ value: row.asset == address(0) ? gift : 0 }(id, gift);
        }
        if (row.state != OrderState.Initialized) _toExecuting(id);
        if (row.granted) {
            vm.prank(client);
            core.depositEscrow{ value: row.asset == address(0) ? 1 : 0 }(id, gift, 1);
        }
        if (row.state == OrderState.Reviewing || row.state == OrderState.Disputing || row.state == OrderState.Forfeited)
        {
            vm.warp(block.timestamp + 2);
            vm.prank(contractor);
            core.markReady(id);
            if (row.state != OrderState.Reviewing) {
                vm.warp(block.timestamp + 3);
                vm.prank(client);
                core.raiseDispute(id);
            }
        }
        if (active) {
            uint256 duration = row.state == OrderState.Executing ? 13 : row.state == OrderState.Reviewing ? 17 : 19;
            vm.warp(block.timestamp + duration - 1 + t);
        } else if (row.state != OrderState.Initialized) {
            row.escrow = 0;
            if (row.state == OrderState.Settled) {
                vm.prank(client);
                core.settle(id, 100);
            } else if (row.state == OrderState.Cancelled) {
                vm.prank(contractor);
                core.cancelOrder(id, 100);
            } else {
                vm.warp(block.timestamp + 19);
                core.timeoutForfeit(id);
            }
        }
        if (row.paused) core.executePause();
        assertEq(core.paused(), row.paused);
    }

    // Literal transition table. Inputs to this oracle are fixture choices, not values read from NESPCore.
    function _allowed(Row memory row, address actor, Action a) internal view returns (bool) {
        bool buyer = actor == client;
        bool seller = row.assigned && actor == contractor;
        if (row.state == OrderState.Initialized) {
            return (a == Action.Fund && !row.paused) || (seller && a == Action.Accept)
                || ((buyer || seller) && a == Action.Cancel) || (buyer && (a == Action.Assign || a == Action.Policy));
        }
        bool executing = row.state == OrderState.Executing;
        bool reviewing = row.state == OrderState.Reviewing;
        if (!executing && !reviewing && row.state != OrderState.Disputing) return false;
        if (row.expired) {
            if (executing) return (buyer && a == Action.Pay) || ((buyer || seller) && a == Action.Cancel);
            return a == (reviewing ? Action.Timeout : Action.Forfeit);
        }
        if (a == Action.Pay) return buyer || (seller && row.granted);
        if (a == Action.Grant) return buyer && !row.paused;
        if (a == Action.Reduce) return seller && row.escrow > 60;
        if (a == Action.ReduceToZero) return seller && row.escrow > 0;
        if (a == Action.Cancel) return seller;
        if (a == Action.Review) return seller && (executing || reviewing);
        if (executing) return (seller && a == Action.Ready) || (buyer && a == Action.Due);
        return reviewing && buyer && a == Action.Dispute;
    }

    function _data(uint256 id, uint256 e, Action a) internal view returns (bytes memory) {
        if (a == Action.Fund) return abi.encodeWithSignature("depositEscrow(uint256,uint256)", id, 1);
        if (a == Action.Grant) return abi.encodeWithSignature("depositEscrow(uint256,uint256,uint256)", id, e, 1);
        if (a == Action.Reduce) return abi.encodeCall(core.decreaseAmount, (id, e, 60));
        if (a == Action.ReduceToZero) return abi.encodeCall(core.decreaseAmount, (id, e, 0));
        if (a == Action.Pay) return abi.encodeCall(core.settle, (id, e));
        if (a == Action.Accept) return abi.encodeCall(core.acceptOrder, id);
        if (a == Action.Cancel) return abi.encodeCall(core.cancelOrder, (id, e));
        if (a == Action.Ready) return abi.encodeCall(core.markReady, id);
        if (a == Action.Dispute) return abi.encodeCall(core.raiseDispute, id);
        if (a == Action.Due) return abi.encodeCall(core.extendDue, (id, 23));
        if (a == Action.Review) return abi.encodeCall(core.extendReview, (id, 29));
        if (a == Action.Timeout) return abi.encodeCall(core.timeoutSettle, id);
        if (a == Action.Forfeit) return abi.encodeCall(core.timeoutForfeit, id);
        if (a == Action.Assign) return abi.encodeCall(core.setContractor, (id, thirdParty));
        return abi.encodeCall(core.setForfeitPolicy, (id, ForfeitPolicy.Lock));
    }

    function _funds(address asset) internal view returns (bytes32) {
        bytes32 custody = keccak256(
            abi.encode(
                address(core).balance,
                token.balanceOf(address(core)),
                client.balance,
                token.balanceOf(client),
                contractor.balance,
                token.balanceOf(contractor),
                thirdParty.balance,
                token.balanceOf(thirdParty)
            )
        );
        return keccak256(
            abi.encode(
                custody,
                core.withdrawableOf(asset, client),
                core.withdrawableOf(asset, contractor),
                core.withdrawableOf(asset, provider),
                core.withdrawableOf(asset, thirdParty),
                core.donationBalance(asset),
                core.lockedForfeitBalance(asset)
            )
        );
    }

    function _wrongAmount(Row memory row, address actor, Action a) internal {
        bytes memory data = _data(row.id, row.escrow + 1, a);
        uint256 value = row.asset == address(0) && a == Action.Grant ? 1 : 0;
        bytes32 funds = _funds(row.asset);
        bytes memory beforeOrder = abi.encode(core.getOrder(row.id));
        vm.recordLogs();
        vm.prank(actor);
        (bool ok, bytes memory reason) = address(core).call{ value: value }(data);
        assertFalse(ok);
        assertEq(reason, abi.encodeWithSelector(NESPCore.ErrInvalidAmount.selector));
        assertEq(vm.getRecordedLogs().length, 0);
        assertEq(abi.encode(core.getOrder(row.id)), beforeOrder);
        assertEq(core.contractorCanSettle(row.id), row.granted && !row.expired);
        assertEq(_funds(row.asset), funds);
    }

    function _checkCancellation(Row memory row, address actor, bool viaDecrease, Vm.Log[] memory logs) internal view {
        // Require the complete event sequence. In particular, no Settled or AmountAdjusted on a full refund.
        assertEq(logs.length, row.escrow == 0 ? 1 : 2);
        if (row.escrow > 0) {
            assertEq(logs[0].emitter, address(core));
            assertEq(logs[0].topics.length, 3);
            assertEq(logs[0].topics[0], INESPEvents.BalanceCredited.selector);
            assertEq(logs[0].topics[1], bytes32(row.id));
            assertEq(logs[0].topics[2], bytes32(uint256(uint160(client))));
            assertEq(logs[0].data, abi.encode(row.asset, row.escrow, BalanceKind.Refund));
        }
        Vm.Log memory last = logs[logs.length - 1];
        assertEq(last.emitter, address(core));
        assertEq(last.topics.length, 2);
        assertEq(last.topics[0], INESPEvents.Cancelled.selector);
        assertEq(last.topics[1], bytes32(row.id));
        assertEq(last.data, abi.encode(actor, row.state, row.escrow, viaDecrease));
        _checkBalances(row.asset, row.escrow, 0, 0, 0);
    }

    function _checkBalances(address asset, uint256 refund, uint256 payout, uint256 fee, uint256 donated) internal view {
        assertEq(core.withdrawableOf(asset, client), refund);
        assertEq(core.withdrawableOf(asset, contractor), payout);
        assertEq(core.withdrawableOf(asset, provider), fee);
        assertEq(core.withdrawableOf(asset, thirdParty), 0);
        assertEq(core.donationBalance(asset), donated);
        assertEq(core.lockedForfeitBalance(asset), 0);
    }

    function _checkOutcome(Row memory row, address actor, Action a, Vm.Log[] memory logs) internal view {
        if (a == Action.Cancel || a == Action.ReduceToZero) {
            _checkCancellation(row, actor, a == Action.ReduceToZero, logs);
        } else if (a == Action.Pay || a == Action.Timeout) {
            uint256 fee = row.escrow * 500 / 10_000;
            _checkBalances(row.asset, 0, row.escrow - fee, fee, 0);
            SettleActor who = a == Action.Timeout
                ? SettleActor.Timeout
                : actor == client ? SettleActor.Client : SettleActor.Contractor;
            assertEq(logs.length, 1 + (row.escrow > 0 ? uint256(1) : 0) + (fee > 0 ? uint256(1) : 0));
            Vm.Log memory last = logs[logs.length - 1];
            assertEq(last.emitter, address(core));
            assertEq(last.topics[0], INESPEvents.Settled.selector);
            assertEq(last.topics[1], bytes32(row.id));
            assertEq(last.data, abi.encode(row.escrow, row.escrow, who));
        } else if (a == Action.Forfeit) {
            _checkBalances(row.asset, 0, 0, 0, row.escrow);
            assertEq(logs.length, 1);
            assertEq(logs[0].emitter, address(core));
            assertEq(logs[0].topics[0], INESPEvents.Forfeited.selector);
            assertEq(logs[0].topics[1], bytes32(row.id));
            assertEq(logs[0].data, abi.encode(row.asset, row.escrow));
        } else {
            _checkBalances(row.asset, a == Action.Reduce ? row.escrow - 60 : 0, 0, 0, 0);
        }
        uint256 custody = row.asset == address(0) ? address(core).balance : token.balanceOf(address(core));
        assertEq(custody, a == Action.Grant || a == Action.Fund ? row.escrow + 1 : row.escrow);
    }

    function _invoke(Row memory row, address actor, Action a) internal returns (bool) {
        bool allowed = _allowed(row, actor, a);
        if (
            allowed
                && (a == Action.Cancel
                    || a == Action.Reduce
                    || a == Action.ReduceToZero
                    || a == Action.Pay
                    || a == Action.Grant)
        ) {
            _wrongAmount(row, actor, a);
        }
        bytes memory data = _data(row.id, row.escrow, a);
        uint256 value = row.asset == address(0) && (a == Action.Fund || a == Action.Grant) ? 1 : 0;
        bytes32 funds = _funds(row.asset);
        vm.recordLogs();
        vm.prank(actor);
        (bool ok, bytes memory reason) = address(core).call{ value: value }(data);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(ok, allowed, "unexpected permission");
        if (ok) {
            _checkOutcome(row, actor, a, logs);
        } else {
            assertGe(reason.length, 4, "missing revert selector");
            assertEq(logs.length, 0, "rejected action logged an event");
            assertEq(_funds(row.asset), funds, "rejected action changed funds");
        }
        return ok;
    }

    function _attempt(Row memory row, address actor, Action a) internal returns (bool) {
        uint256 checkpoint = vm.snapshotState();
        Order memory expected = core.getOrder(row.id);
        bool ok = _invoke(row, actor, a);
        bool granted = row.granted && !row.expired;
        if (ok) {
            granted = _postState(expected, a, granted);
        }
        assertEq(abi.encode(core.getOrder(row.id)), abi.encode(expected), "unexpected post-state");
        assertEq(core.contractorCanSettle(row.id), granted, "unexpected right");
        assertTrue(vm.revertToStateAndDelete(checkpoint));
        return ok;
    }

    function _postState(Order memory expected, Action a, bool granted) internal view returns (bool) {
        if (a == Action.Fund || a == Action.Grant) {
            expected.escrow += 1;
            granted = a == Action.Grant;
        } else if (a == Action.Reduce) {
            expected.escrow = 60;
            granted = false;
        } else if (
            a == Action.Pay || a == Action.Timeout || a == Action.Forfeit || a == Action.Cancel
                || a == Action.ReduceToZero
        ) {
            expected.state = a == Action.Cancel || a == Action.ReduceToZero
                ? OrderState.Cancelled
                : a == Action.Forfeit ? OrderState.Forfeited : OrderState.Settled;
            expected.escrow = 0;
            granted = false;
        } else if (a == Action.Accept) {
            expected.state = OrderState.Executing;
            expected.startTime = uint48(block.timestamp);
        } else if (a == Action.Ready) {
            expected.state = OrderState.Reviewing;
            expected.readyAt = uint48(block.timestamp);
        } else if (a == Action.Dispute) {
            expected.state = OrderState.Disputing;
            expected.disputeStart = uint48(block.timestamp);
        } else if (a == Action.Assign) {
            expected.contractor = thirdParty;
        } else if (a == Action.Policy) {
            expected.forfeitPolicy = ForfeitPolicy.Lock;
        } else if (a == Action.Due) {
            expected.dueSec = 23;
        } else if (a == Action.Review) {
            expected.revSec = 29;
        }
        return granted;
    }
}
