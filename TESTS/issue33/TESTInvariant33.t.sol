// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test } from "forge-std/Test.sol";
import { TESTNESP33 as Core } from "../../CONTRACTS/issue33/TESTNESP33.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";

/// TEST Local. Track the six orders from user inputs, independently of event decoding.
contract TESTBook33 is Test {
    struct Item {
        address price;
        address bond;
        uint256 e;
        uint256 q;
        uint256 rev;
        uint256 due;
        uint8 phase;
        address maker;
        uint256 x;
        uint256 y;
    }

    address private constant B = address(0xB033);
    address private constant S = address(0x5033);
    address private constant R = address(0xF033);
    address[3] private assets;
    address[3] private people = [B, S, R];
    Core private c;
    mapping(uint256 => Item) private items;
    mapping(address => mapping(address => uint256)) private credit;
    mapping(address => mapping(address => uint256)) private wallet;
    mapping(address => uint256) private donated;
    mapping(address => uint256) private locked;
    uint256 private constant ENDOWMENT = 1e30;

    function validate(address who, uint16 bps) external pure returns (bool) {
        return (who == R || who == S) && bps == 10;
    }

    function initialize() external {
        c = new Core(address(this));
        c.setFeeValidator(address(this));
        assets[1] = address(new MockERC20("TEST P33", "TP"));
        assets[2] = address(new MockERC20("TEST Q33", "TQ"));
        for (uint256 a; a < 3; a++) {
            address token = assets[a];
            for (uint256 i; i < 3; i++) {
                address who = people[i];
                if (a == 0) {
                    vm.deal(who, ENDOWMENT);
                } else {
                    MockERC20(token).mint(who, ENDOWMENT);
                    vm.prank(who);
                    MockERC20(token).approve(address(c), type(uint256).max);
                }
                wallet[token][who] = ENDOWMENT;
            }
        }
        for (uint256 id = 1; id <= 6; id++) {
            Item storage o = items[id];
            o.price = assets[id % 3];
            o.bond = assets[(id + (id <= 3 ? 1 : 0)) % 3];
            o.e = id == 1 ? 0 : id * 2001;
            o.q = id == 6 ? 0 : id * 101;
            Core.Terms memory terms = Core.Terms(o.price, S, 30, 20, 10, id <= 3 ? R : S, 10, o.bond, o.q, 0, 0, 1);
            vm.prank(B);
            if (o.e == 0) c.createOrder(terms);
            else c.createAndDeposit{ value: _eth(o.price, o.e) }(terms, o.e);
            o.rev = o.e == 0 ? 1 : 2;
            if (id % 2 == 0) {
                vm.prank(B);
                c.setForfeitPolicy(id, 2);
                o.rev++;
            }
            bytes32 ref = c.termsHash(id);
            vm.prank(S);
            c.acceptOrder{ value: _eth(o.bond, o.q) }(id, ref);
            o.rev++;
            o.phase = 1;
            o.due = vm.getBlockTimestamp() + 30;
            wallet[o.price][B] -= o.e;
            wallet[o.bond][S] -= o.q;
        }
    }

    function _eth(address token, uint256 amount) private pure returns (uint256) {
        return token == address(0) ? amount : 0;
    }

    function _cash(address token, address who) private view returns (uint256) {
        return token == address(0) ? who.balance : MockERC20(token).balanceOf(who);
    }

    function _phase(Item storage o) private view returns (uint8) {
        uint256 t = vm.getBlockTimestamp();
        if (o.phase >= 4 || t < o.due) return o.phase;
        if (o.phase == 1) return t < o.due + 20 ? 9 : 10;
        return o.phase == 2 ? 11 : 12;
    }

    function _pay(uint256 id, uint256 x, uint256 y) private {
        Item storage o = items[id];
        uint256 f = x / 1000;
        credit[o.price][B] += o.e - x;
        credit[o.bond][B] += y;
        credit[o.price][S] += x - f;
        credit[o.price][id <= 3 ? R : S] += f;
        credit[o.bond][S] += o.q - y;
        o.phase = 4;
        o.e = 0;
        o.q = 0;
    }

    function _timeout(uint256 id, uint8 p) private {
        Item storage o = items[id];
        if (p == 11) {
            c.timeoutSettle(id);
            _pay(id, o.e, 0);
            return;
        }
        if (p == 12) {
            c.timeoutForfeit(id);
            o.phase = 5;
            if (id % 2 == 0) locked[o.price] += o.e;
            else donated[o.price] += o.e;
        } else {
            if (p == 9) {
                vm.prank(B);
                c.lateRefund(id, o.e);
            } else {
                c.timeoutDelivery(id);
            }
            credit[o.price][B] += o.e;
            o.phase = 8;
        }
        if (id % 2 == 0) locked[o.bond] += o.q;
        else donated[o.bond] += o.q;
        o.q = 0;
        o.e = 0;
    }

    function step(uint8 slot, uint8 action, uint64 input) external {
        uint256 id = slot % 6 + 1;
        uint256 u = uint256(input) + 1;
        uint256 code = action % 16;
        Item storage o = items[id];
        uint8 p = _phase(o);
        if (code == 15) {
            vm.warp(vm.getBlockTimestamp() + u % 31);
            return;
        }
        if (code == 14 || o.phase >= 4) {
            address who = people[u % 3];
            address token = assets[slot % 3];
            uint256 amount = credit[token][who];
            if (amount != 0) {
                vm.prank(who);
                c.withdraw(token);
                wallet[token][who] += amount;
                credit[token][who] = 0;
            }
            return;
        }
        bytes32 prior = c.termsHash(id);
        if (p >= 10 || (p == 9 && code % 2 == 0)) {
            _timeout(id, p);
        } else if (p == 9 || code == 13) {
            vm.prank(B);
            c.settle(id, p, o.e);
            _pay(id, o.e, 0);
        } else if (code == 0 || code == 1) {
            bool bond = code == 1;
            bytes32 snapshot = c.exposureHash(id, bond);
            if (bond) {
                vm.prank(S);
                c.increaseBond{ value: _eth(o.bond, u) }(id, snapshot, u);
                o.q += u;
                wallet[o.bond][S] -= u;
            } else {
                vm.prank(B);
                c.increasePrice{ value: _eth(o.price, u) }(id, snapshot, u);
                o.e += u;
                wallet[o.price][B] -= u;
            }
        } else if (code == 2 && o.e != 0) {
            u = 1 + input % o.e;
            vm.prank(S);
            c.returnPrice(id, o.e, u);
            credit[o.price][B] += u;
            o.e -= u;
        } else if (code == 3 && o.q != 0) {
            u = 1 + input % o.q;
            vm.prank(B);
            c.releaseBond(id, o.q, u);
            credit[o.bond][S] += u;
            o.q -= u;
        } else if (code == 4 && p == 1) {
            vm.prank(S);
            c.markReady(id);
            o.phase = 2;
            o.due = vm.getBlockTimestamp() + 20;
        } else if (code == 5 && p == 2) {
            vm.prank(B);
            c.raiseDispute(id);
            o.phase = 3;
            o.due = vm.getBlockTimestamp() + 10;
        } else if (code == 6 && o.maker != address(0)) {
            vm.prank(o.maker);
            c.withdrawProposal(id, prior);
        } else if (code >= 7 && code <= 9 && o.maker != address(0)) {
            vm.prank(o.maker == B ? S : B);
            c.acceptProposal(id, prior);
            _pay(id, o.x, o.y);
        } else {
            o.maker = code % 2 == 0 ? B : S;
            o.x = input % (o.e + 1);
            o.y = (u / 13) % (o.q + 1);
            vm.prank(o.maker);
            c.propose(id, prior, o.x, o.y);
            o.rev++;
            return;
        }
        o.rev++;
        o.maker = address(0);
        o.x = 0;
        o.y = 0;
    }

    function check() external view {
        for (uint256 id = 1; id <= 6; id++) {
            Item storage o = items[id];
            Core.Order memory actual = c.getOrder(id);
            assertEq(actual.state, o.phase);
            assertEq(actual.escrow, o.e);
            assertEq(actual.bond, o.q);
            assertEq(actual.revision, o.rev);
            assertEq(c.phaseOf(id), _phase(o));
            if (o.phase == 1) assertEq(actual.startTime + actual.dueSec, o.due);
            if (o.phase == 2) assertEq(actual.readyAt + actual.revSec, o.due);
            if (o.phase == 3) assertEq(actual.disputeStart + actual.disSec, o.due);
            Core.Proposal memory live = c.getProposal(id);
            bool valid = _phase(o) <= 3;
            assertEq(live.maker, valid ? o.maker : address(0));
            assertEq(live.x, valid ? o.x : 0);
            assertEq(live.y, valid ? o.y : 0);
        }
        for (uint256 a; a < 3; a++) {
            address token = assets[a];
            uint256 accounted = donated[token] + locked[token];
            assertEq(c.donationBalance(token), donated[token]);
            assertEq(c.lockedForfeitBalance(token), locked[token]);
            for (uint256 i; i < 3; i++) {
                address who = people[i];
                assertEq(c.withdrawableOf(token, who), credit[token][who]);
                assertEq(_cash(token, who), wallet[token][who]);
                accounted += credit[token][who];
            }
            for (uint256 id = 1; id <= 6; id++) {
                Item storage o = items[id];
                if (o.price == token) accounted += o.e;
                if (o.bond == token) accounted += o.q;
            }
            assertEq(_cash(token, address(c)), accounted);
        }
    }
}

contract TESTInvariant33 is Test {
    TESTBook33 internal book;

    function setUp() public {
        book = new TESTBook33();
        book.initialize();
        bytes4[] memory actions = new bytes4[](1);
        actions[0] = book.step.selector;
        targetSelector(FuzzSelector(address(book), actions));
        targetContract(address(book));
    }

    /// forge-config: default.invariant.fail-on-revert = true
    function invariant_TESTSixOrdersTwoDenominationsAndNative() public view {
        book.check();
    }
}
