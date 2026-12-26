// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test, Vm } from "forge-std/Test.sol";
import { TESTFlow29Base } from "./TESTFlow29.t.sol";
import { TESTNESP29 } from "../../CONTRACTS/issue29/TESTNESP29.sol";
import { TESTFixedFeeValidator } from "../../CONTRACTS/issue29/TESTFixedFeeValidator.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";

/// TEST Local. The reference ledger uses action inputs, never the contract's
/// allocation events or the output of TESTRules29. Six orders share wallets.
contract TESTInvariantHandler29 is TESTFlow29Base {
    struct Position {
        uint256 e;
        uint256 q;
        uint8 state;
        bool grant;
    }

    mapping(uint256 => Position) private orders;
    mapping(uint256 => uint256) private deadline;
    mapping(address => mapping(address => uint256)) private credit;
    mapping(address => mapping(address => uint256)) private cash;
    mapping(address => uint256) private donation;
    mapping(address => uint256) private locked;
    address[3] private assets;
    address[4] private parties;

    constructor() {
        setUp();
        assets = [ETH, a, b];
        parties = [BUYER, SELLER, FEE, OTHER];
        for (uint256 i; i < 3; ++i) {
            address asset = assets[i];
            for (uint256 j; j < 4; ++j) {
                cash[asset][parties[j]] = _cash(asset, parties[j]);
            }
            // Independent surplus has neither a beneficiary nor a pool assignment.
            vm.prank(OTHER);
            if (asset == ETH) {
                (bool ok,) = address(core).call{ value: 11 }("");
                require(ok);
            } else {
                require(MockERC20(asset).transfer(address(core), 11));
            }
            cash[asset][OTHER] -= 11;
        }
        for (uint256 id = 1; id <= 6; ++id) {
            address p = assets[id % 3];
            address g = assets[(id + (id <= 3 ? 1 : 0)) % 3];
            uint256 e = id == 3 ? 0 : 101 * id;
            uint256 q = id == 4 ? 0 : 37 * id;
            TESTNESP29.Terms memory t = _terms(p, g, q);
            if (id > 3) t.feeRecipient = SELLER;
            assertEq(_create(t, e), id);
            if (id % 2 == 0) {
                vm.prank(BUYER);
                core.setForfeitPolicy(id, 2);
            }
            _accept(id);
            orders[id] = Position(e, q, ACTIVE, false);
            deadline[id] = START + 100;
            cash[p][BUYER] -= e;
            cash[g][SELLER] -= q;
        }
    }

    function step(uint8 slot, uint8 action, uint96 amount) external {
        uint256 id = slot % 6 + 1;
        uint256 u = uint256(amount) + 1;
        Position storage pos = orders[id];
        TESTNESP29.Order memory o = core.getOrder(id);
        uint8 code = action % 10;
        if (code == 0) {
            vm.warp(block.timestamp + u % 131);
        } else if (
            code == 1 || pos.state == SOLD || pos.state == MISSED || pos.state == FORFEIT || pos.state == CANCELLED
        ) {
            _withdraw(assets[u % 3], (u / 3) % 5);
        } else if (pos.state == WAITING) {
            if (block.timestamp >= deadline[id]) {
                core.timeoutRelease(id);
                credit[o.bondToken][SELLER] += pos.q;
                orders[id] = Position(0, 0, CANCELLED, false);
            } else {
                _returnBond(id, o, pos, u);
            }
        } else if (pos.state == ACTIVE && block.timestamp >= deadline[id]) {
            bool choice = block.timestamp < deadline[id] + 30;
            if (choice && code % 2 == 0) {
                vm.prank(BUYER);
                core.settle(id, pos.e);
                _sold(id, o, pos);
            } else {
                if (choice) {
                    vm.prank(BUYER);
                    core.cancelOrder(id, pos.e);
                } else {
                    core.timeoutDelivery(id);
                }
                credit[o.tokenAddr][BUYER] += pos.e;
                _pool(id, o.bondToken, pos.q);
                orders[id] = Position(0, 0, MISSED, false);
            }
        } else if (pos.state == REVIEW && block.timestamp >= deadline[id]) {
            core.timeoutSettle(id);
            _sold(id, o, pos);
        } else if (pos.state == DISPUTE && block.timestamp >= deadline[id]) {
            core.timeoutForfeit(id);
            _pool(id, o.tokenAddr, pos.e);
            _pool(id, o.bondToken, pos.q);
            orders[id] = Position(0, 0, FORFEIT, false);
        } else if (code == 2 && pos.q != 0) {
            _returnBond(id, o, pos, u);
        } else if (code == 3 && pos.e > 1) {
            uint256 cut = 1 + u % (pos.e - 1);
            vm.prank(SELLER);
            core.decreaseAmount(id, pos.e, pos.e - cut);
            credit[o.tokenAddr][BUYER] += cut;
            pos.e -= cut;
            pos.grant = false;
        } else if (code == 4 || code == 5) {
            vm.prank(BUYER);
            core.depositEscrow{ value: o.tokenAddr == ETH ? u : 0 }(id, pos.e, u);
            cash[o.tokenAddr][BUYER] -= u;
            pos.e += u;
            pos.grant = true;
        } else if (code == 6) {
            vm.prank(pos.grant ? SELLER : BUYER);
            core.settle(id, pos.e);
            _sold(id, o, pos);
        } else if (code == 7) {
            vm.prank(SELLER);
            core.cancelOrder(id, pos.e);
            credit[o.tokenAddr][BUYER] += pos.e;
            orders[id] = Position(0, pos.q, pos.q == 0 ? CANCELLED : WAITING, false);
        } else if (pos.state == ACTIVE) {
            _ready(id);
            pos.state = REVIEW;
            deadline[id] = block.timestamp + 30;
        } else if (pos.state == REVIEW) {
            _dispute(id);
            pos.state = DISPUTE;
            deadline[id] = block.timestamp + 60;
        } else {
            vm.warp(block.timestamp + 60);
        }
    }

    function _sold(uint256 id, TESTNESP29.Order memory o, Position storage pos) private {
        uint256 fee = pos.e * 250 / 10_000;
        credit[o.tokenAddr][SELLER] += pos.e - fee;
        credit[o.tokenAddr][id > 3 ? SELLER : FEE] += fee;
        credit[o.bondToken][SELLER] += pos.q;
        orders[id] = Position(0, 0, SOLD, false);
    }

    function _pool(uint256 id, address asset, uint256 amount) private {
        if (id % 2 == 0) locked[asset] += amount;
        else donation[asset] += amount;
    }

    function _returnBond(uint256 id, TESTNESP29.Order memory o, Position storage pos, uint256 u) private {
        uint256 release = u % 2 == 0 ? pos.q : 1 + u % pos.q;
        vm.prank(BUYER);
        core.releaseBond(id, pos.q, release);
        pos.q -= release;
        credit[o.bondToken][SELLER] += release;
        if (pos.state == WAITING && pos.q == 0) pos.state = CANCELLED;
    }

    function _withdraw(address asset, uint256 index) private {
        if (index == 4) {
            uint256 delta = (donation[asset] + 1) / 2;
            if (delta == 0) return;
            core.withdrawDonation(asset, OTHER, delta);
            donation[asset] -= delta;
            cash[asset][OTHER] += delta;
        } else {
            address who = parties[index];
            uint256 delta = credit[asset][who];
            if (delta == 0) return;
            vm.prank(who);
            core.withdraw(asset);
            credit[asset][who] = 0;
            cash[asset][who] += delta;
        }
    }

    function check() external view {
        assertEq(core.nextOrderId(), 7);
        uint256[3] memory held;
        for (uint256 id = 1; id <= 6; ++id) {
            Position storage pos = orders[id];
            TESTNESP29.Order memory o = core.getOrder(id);
            if (pos.state == ACTIVE) assertEq(deadline[id], uint256(o.startTime) + o.dueSec);
            if (pos.state == REVIEW) assertEq(deadline[id], uint256(o.readyAt) + o.revSec);
            if (pos.state == DISPUTE) assertEq(deadline[id], uint256(o.disputeStart) + o.disSec);
            if (pos.state == WAITING) assertEq(deadline[id], o.releaseAt);
            _state(id, pos.state, pos.e, pos.q, pos.grant && block.timestamp < deadline[id]);
            uint256 g = (id + (id <= 3 ? 1 : 0)) % 3;
            assertEq(o.tokenAddr, assets[id % 3]);
            assertEq(o.bondToken, assets[g]);
            held[id % 3] += pos.e;
            held[g] += pos.q;
        }
        for (uint256 i; i < 3; ++i) {
            address asset = assets[i];
            assertEq(core.lockedForfeitBalance(asset), locked[asset]);
            assertEq(core.donationBalance(asset), donation[asset]);
            uint256 total = held[i] + locked[asset] + donation[asset] + 11;
            for (uint256 j; j < 4; ++j) {
                address who = parties[j];
                assertEq(core.withdrawableOf(asset, who), credit[asset][who]);
                assertEq(_cash(asset, who), cash[asset][who]);
                total += credit[asset][who];
            }
            assertEq(_cash(asset, address(core)), total, "TEST asset custody");
        }
    }
}

contract TESTInvariant29 is Test {
    TESTInvariantHandler29 private handler;

    function setUp() public {
        handler = new TESTInvariantHandler29();
        bytes4[] memory actions = new bytes4[](1);
        actions[0] = handler.step.selector;
        targetSelector(FuzzSelector(address(handler), actions));
        targetContract(address(handler));
    }

    /// forge-config: default.invariant.fail-on-revert = true
    function invariant_TESTSixOrdersThreeAssets() public view {
        handler.check();
    }
}

/// TEST Local. Verify the complete log sequence for entry points that change
/// price, collateral, permissions or clocks. Use ETH to avoid token side logs.
contract TESTInvariantEvents29 is TESTFlow29Base {
    function _log(Vm.Log memory item, bytes32 sig, uint256 id, address indexedWho, bytes memory data) private view {
        assertEq(item.emitter, address(core));
        assertEq(item.topics.length, indexedWho == ETH ? 2 : 3);
        assertEq(item.topics[0], sig);
        assertEq(item.topics[1], bytes32(id));
        if (indexedWho != ETH) assertEq(item.topics[2], bytes32(uint256(uint160(indexedWho))));
        assertEq(item.data, data);
    }

    function test_TESTBeforeAndAfterDepositAndAcceptance() public {
        TESTNESP29.Terms memory t = _terms(ETH, ETH, 59);
        t.contractor = OTHER;
        vm.recordLogs();
        uint256 id = _create(t, 100);
        Vm.Log[] memory items = vm.getRecordedLogs();
        assertEq(items.length, 3);
        TESTNESP29.Order memory initial = core.getOrder(id);
        initial.escrow = 0;
        bytes32 quote = keccak256(abi.encode(block.chainid, address(core), id, initial));
        _log(items[0], TESTNESP29.OrderCreated.selector, id, BUYER, abi.encode(quote));
        _log(items[1], TESTNESP29.ForfeitPolicySet.selector, id, ETH, abi.encode(1));
        _log(items[2], TESTNESP29.EscrowDeposited.selector, id, BUYER, abi.encode(100, 100));
        assertNotEq(quote, core.termsHash(id));

        vm.recordLogs();
        vm.prank(BUYER);
        core.setContractor(id, SELLER);
        vm.prank(BUYER);
        core.setForfeitPolicy(id, 2);
        vm.prank(OTHER);
        core.depositEscrow{ value: 7 }(id, 7);
        quote = core.termsHash(id);
        _accept(id);
        items = vm.getRecordedLogs();
        assertEq(items.length, 6);
        _log(items[0], TESTNESP29.ContractorSet.selector, id, ETH, abi.encode(OTHER, SELLER));
        _log(items[1], TESTNESP29.ForfeitPolicySet.selector, id, ETH, abi.encode(2));
        _log(items[2], TESTNESP29.EscrowDeposited.selector, id, OTHER, abi.encode(7, 107));
        _log(items[3], TESTNESP29.BondDeposited.selector, id, SELLER, abi.encode(ETH, 59));
        _log(items[4], TESTNESP29.PhaseStarted.selector, id, ETH, abi.encode(ACTIVE, START + 100));
        _log(items[5], TESTNESP29.Accepted.selector, id, SELLER, abi.encode(quote, 107));
    }

    function test_TESTClocksAndAdjustmentsDoNotDoubleCount() public {
        uint256 id = _create(_terms(ETH, ETH, 0), 70);
        bytes32 quote = core.termsHash(id);
        vm.recordLogs();
        _accept(id);
        vm.prank(BUYER);
        core.extendDue(id, 150);
        vm.prank(SELLER);
        core.extendReview(id, 90);
        vm.warp(START + 15);
        _ready(id);
        vm.warp(START + 100);
        _dispute(id);
        Vm.Log[] memory items = vm.getRecordedLogs();
        assertEq(items.length, 6);
        _log(items[0], TESTNESP29.PhaseStarted.selector, id, ETH, abi.encode(ACTIVE, START + 100));
        _log(items[1], TESTNESP29.Accepted.selector, id, SELLER, abi.encode(quote, 70));
        _log(items[2], TESTNESP29.ClockExtended.selector, id, ETH, abi.encode(4, 100, 150));
        _log(items[3], TESTNESP29.ClockExtended.selector, id, ETH, abi.encode(5, 30, 90));
        _log(items[4], TESTNESP29.PhaseStarted.selector, id, ETH, abi.encode(REVIEW, START + 105));
        _log(items[5], TESTNESP29.PhaseStarted.selector, id, ETH, abi.encode(DISPUTE, START + 160));

        vm.recordLogs();
        vm.prank(BUYER);
        core.depositEscrow{ value: 30 }(id, 70, 30);
        vm.prank(SELLER);
        core.decreaseAmount(id, 100, 40);
        vm.prank(BUYER);
        core.withdraw(ETH);
        items = vm.getRecordedLogs();
        assertEq(items.length, 5);
        _log(items[0], TESTNESP29.EscrowDeposited.selector, id, BUYER, abi.encode(30, 100));
        _log(items[1], TESTNESP29.AmountAdjusted.selector, id, ETH, abi.encode(BUYER, 70, 100));
        _log(items[2], TESTNESP29.AmountAdjusted.selector, id, ETH, abi.encode(SELLER, 100, 40));
        _log(items[3], TESTNESP29.BalanceCredited.selector, id, BUYER, abi.encode(ETH, 60, 1));
        _log(items[4], TESTNESP29.BalanceWithdrawn.selector, uint160(BUYER), ETH, abi.encode(ETH, 60));
        assertEq(address(core).balance, 40);
    }
}

contract TESTInvariantFee29 is TESTFlow29Base {
    function test_TESTFeeValidationAndEvent() public {
        vm.expectRevert(TESTFixedFeeValidator.InvalidRecipient.selector);
        new TESTFixedFeeValidator(ETH);
        TESTFixedFeeValidator validator = new TESTFixedFeeValidator(FEE);
        assertEq(validator.recipient(), FEE);
        assertTrue(validator.validate(FEE, 10));
        assertFalse(validator.validate(OTHER, 10));
        assertFalse(validator.validate(FEE, 11));
        address previous = core.feeValidator();
        vm.recordLogs();
        core.setFeeValidator(address(validator));
        Vm.Log[] memory events = vm.getRecordedLogs();
        assertEq(events.length, 1);
        assertEq(events[0].emitter, address(core));
        assertEq(events[0].topics.length, 1);
        assertEq(events[0].topics[0], TESTNESP29.FeeValidatorUpdated.selector);
        assertEq(events[0].data, abi.encode(previous, address(validator)));
        TESTNESP29.Terms memory terms = _terms(ETH, b, 7);
        terms.feeBps = 11;
        _reject(BUYER);
        core.createOrder(terms);
        terms.feeBps = 10;
        uint256 id = _create(terms, 2001);
        _accept(id);
        vm.prank(BUYER);
        core.settle(id, 2001);
        _pull(ETH, FEE, 2);
        _pull(ETH, SELLER, 1999);
        _pull(b, SELLER, 7);
    }
}
