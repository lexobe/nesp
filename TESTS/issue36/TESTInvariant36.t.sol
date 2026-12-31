// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test } from "forge-std/Test.sol";
import { TESTNESP36 as Core } from "../../CONTRACTS/issue36/TESTNESP36.sol";
import { TESTFixedFeeValidator } from "../../CONTRACTS/issue29/TESTFixedFeeValidator.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";

/// A local exact-transfer token can refuse only deliveries to the sink.
contract TESTLedgerToken36 is MockERC20 {
    bool private blocked = true;

    constructor() MockERC20("TEST Ledger P", "TESTP") { }

    function setBlocked(bool value) external {
        blocked = value;
    }

    function transfer(address to, uint256 value) public override returns (bool) {
        if (blocked && to == 0x000000000000000000000000000000000000dEaD) return false;
        return super.transfer(to, value);
    }
}

/// Model order balances and transfers from inputs, independently of core logs and output values.
contract TESTLedger36 is Test {
    struct Item {
        address price;
        address collateral;
        uint256 e;
        uint256 q;
        uint256 revision;
        uint256 start;
        uint8 stage;
        bool burn;
        uint256[2] pending;
        uint256[2] sent;
    }

    uint256 private constant INITIAL = 1e28;
    address private constant SINK = 0x000000000000000000000000000000000000dEaD;
    address private constant B = address(0x3631);
    address private constant S = address(0x3632);
    address private constant F = address(0x3633);
    address[3] private parties = [B, S, F];
    address[3] private assets;
    Core private core;
    mapping(uint256 => Item) private book;
    mapping(address => mapping(address => uint256)) private credit;
    mapping(address => mapping(address => uint256)) private wallet;
    mapping(address => uint256) private donations;
    mapping(address => uint256) private received;
    mapping(address => uint256) private withdrawn;
    bool private blocked = true;

    function initialize() external {
        core = new Core(address(this));
        core.setFeeValidator(address(new TESTFixedFeeValidator(F)));
        assets[1] = address(new TESTLedgerToken36());
        assets[2] = address(new MockERC20("TEST Ledger Q", "TESTQ"));
        for (uint256 a; a < 3; ++a) {
            address token = assets[a];
            for (uint256 i; i < 3; ++i) {
                address who = parties[i];
                wallet[token][who] = INITIAL;
                if (a == 0) {
                    vm.deal(who, INITIAL);
                } else {
                    MockERC20(token).mint(who, INITIAL);
                    vm.prank(who);
                    MockERC20(token).approve(address(core), type(uint256).max);
                }
            }
        }
        // Every run starts with both pending legs on #1, an independent successful
        // price leg on #2, plus four open orders sharing the very same assets.
        _seed(1, 1, 1, true, true);
        _seed(2, 2, 1, true, true);
        vm.warp(vm.getBlockTimestamp() + 10);
        _expire(1);
        _expire(2);
        _seed(3, 0, 0, true, false);
        _seed(4, 0, 1, false, true);
        _seed(5, 1, 2, true, false);
        _seed(6, 2, 0, false, true);
    }

    function _in(address token, address payer, uint256 amount) private returns (uint256) {
        received[token] += amount;
        wallet[token][payer] -= amount;
        return token == address(0) ? amount : 0;
    }

    function _seed(uint256 id, uint256 p, uint256 q, bool dispute, bool burn) private {
        Item storage o = book[id];
        o.price = assets[p];
        o.collateral = assets[q];
        o.e = id * 2001;
        o.q = id * 101;
        o.start = vm.getBlockTimestamp();
        o.stage = dispute ? 3 : 1;
        o.revision = dispute ? 5 : 3;
        Core.Terms memory terms = Core.Terms(o.price, S, 30, 20, 10, F, 10, o.collateral, o.q, 0, 0, 1);
        uint256 value = _in(o.price, B, o.e);
        vm.prank(B);
        assertEq(core.createAndDeposit{ value: value }(terms, o.e), id);
        bytes32 snapshot = core.termsHash(id);
        value = _in(o.collateral, S, o.q);
        vm.prank(S);
        core.acceptOrder{ value: value }(id, snapshot);
        if (dispute) {
            vm.prank(S);
            core.markReady(id);
            vm.prank(B);
            core.raiseDispute(id);
        }
        if (burn) _switch(id);
    }

    function _switch(uint256 id) private {
        bytes32 snapshot = core.termsHash(id);
        vm.prank(S);
        core.setBurn(id, snapshot);
        book[id].burn = true;
        book[id].revision++;
    }

    function _forfeit(Item storage o, uint256 leg, address token, uint256 amount) private {
        if (!o.burn) donations[token] += amount;
        else if (token == assets[1] && blocked) o.pending[leg] = amount;
        else o.sent[leg] = amount;
    }

    function _expire(uint256 id) private {
        Item storage o = book[id];
        if (o.stage == 3) {
            core.timeoutForfeit(id);
            _forfeit(o, 0, o.price, o.e);
            o.stage = 5;
        } else {
            core.timeoutDelivery(id);
            credit[o.price][B] += o.e;
            o.stage = 8;
        }
        _forfeit(o, 1, o.collateral, o.q);
        o.e = 0;
        o.q = 0;
        o.revision++;
    }

    function _retry(uint256 id, uint256 leg) private {
        Item storage o = book[id];
        if (o.pending[leg] == 0) return;
        bool ok = core.retryBurn(id, assets[1], leg == 1);
        assertEq(ok, !blocked);
        if (ok) {
            o.sent[leg] = o.pending[leg];
            o.pending[leg] = 0;
        }
    }

    function _withdraw(address token, address who, bool pool) private {
        uint256 amount = pool ? donations[token] : credit[token][who];
        if (amount == 0) return;
        if (pool) {
            core.withdrawDonation(token, who, amount);
            donations[token] = 0;
        } else {
            vm.prank(who);
            core.withdraw(token);
            credit[token][who] = 0;
        }
        withdrawn[token] += amount;
        wallet[token][who] += amount;
    }

    function _open(uint256 id, uint256 op, uint256 n) private {
        Item storage o = book[id];
        if (op == 5 && !o.burn) {
            _switch(id);
            return;
        }
        uint256 elapsed = vm.getBlockTimestamp() - o.start;
        if (elapsed >= (o.stage == 3 ? 10 : 50)) {
            _expire(id);
            return;
        }
        if (o.stage == 1 && elapsed >= 30) {
            vm.prank(B);
            core.lateRefund(id, o.e);
            credit[o.price][B] += o.e;
            _forfeit(o, 1, o.collateral, o.q);
            o.stage = 8;
            o.e = 0;
            o.q = 0;
        } else if (op == 6 && o.e > 0) {
            n = 1 + n % o.e;
            vm.prank(S);
            core.returnPrice(id, o.e, n);
            credit[o.price][B] += n;
            o.e -= n;
        } else if (op == 7 && o.q > 0) {
            n = 1 + n % o.q;
            vm.prank(B);
            core.releaseBond(id, o.q, n);
            credit[o.collateral][S] += n;
            o.q -= n;
        } else if (op == 8 || op == 9) {
            bool bond = op == 9;
            bytes32 hash = core.exposureHash(id, bond);
            uint256 value = _in(bond ? o.collateral : o.price, bond ? S : B, n);
            if (bond) {
                vm.prank(S);
                core.increaseBond{ value: value }(id, hash, n);
                o.q += n;
            } else {
                vm.prank(B);
                core.increasePrice{ value: value }(id, hash, n);
                o.e += n;
            }
        } else {
            uint256 fee = o.e / 1000;
            vm.prank(B);
            core.settle(id, o.stage, o.e);
            credit[o.price][S] += o.e - fee;
            credit[o.price][F] += fee;
            credit[o.collateral][S] += o.q;
            o.stage = 4;
            o.e = 0;
            o.q = 0;
        }
        o.revision++;
    }

    function step(uint8 slot, uint8 action, uint64 input) external {
        uint256 id = slot % 6 + 1;
        uint256 op = action % 12;
        if (op == 0) {
            vm.warp(vm.getBlockTimestamp() + 1 + input % 51);
        } else if (op == 1) {
            blocked = !blocked;
            TESTLedgerToken36(assets[1]).setBlocked(blocked);
        } else if (op == 2 || op == 3) {
            _withdraw(assets[slot % 3], parties[input % 3], op == 3);
        } else if (op == 4 || book[id].stage >= 4) {
            _retry(id, input % 2);
        } else {
            _open(id, op, uint256(input) + 1);
        }
    }

    function _cash(address token, address who) private view returns (uint256) {
        return token == address(0) ? who.balance : MockERC20(token).balanceOf(who);
    }

    function _auditAsset(address token) private view {
        uint256 held = donations[token];
        uint256 delivered;
        assertEq(core.donationBalance(token), donations[token]);
        for (uint256 id = 1; id <= 6; ++id) {
            Item storage o = book[id];
            if (o.price == token) held += o.e;
            if (o.collateral == token) held += o.q;
            for (uint256 leg; leg < 2; ++leg) {
                bool matches = (leg == 0 ? o.price : o.collateral) == token;
                uint256 pending = matches ? o.pending[leg] : 0;
                uint256 sent = matches ? o.sent[leg] : 0;
                assertEq(core.pendingBurn(id, token, leg == 1), pending);
                assertEq(core.sentBurn(id, token, leg == 1), sent);
                assertTrue(pending == 0 || sent == 0);
                held += pending;
                delivered += sent;
            }
        }
        for (uint256 i; i < 3; ++i) {
            address who = parties[i];
            assertEq(core.withdrawableOf(token, who), credit[token][who]);
            assertEq(_cash(token, who), wallet[token][who]);
            held += credit[token][who];
        }
        assertEq(_cash(token, address(core)), held);
        assertEq(_cash(token, SINK), delivered);
        assertEq(received[token], held + delivered + withdrawn[token]);
    }

    function check() external view {
        assertEq(core.nextOrderId(), 7);
        for (uint256 id = 1; id <= 6; ++id) {
            Item storage o = book[id];
            Core.Order memory actual = core.getOrder(id);
            assertEq(actual.escrow, o.e);
            assertEq(actual.bond, o.q);
            assertEq(actual.revision, o.revision);
            assertEq(actual.state, o.stage);
            assertEq(actual.forfeitPolicy, o.burn ? 2 : 1);
            assertEq(actual.startTime, o.start);
            assertEq(actual.disputeStart, o.stage == 3 || o.stage == 5 || id == 3 || id == 5 ? o.start : 0);
        }
        for (uint256 i; i < 3; ++i) _auditAsset(assets[i]);
    }
}

contract TESTInvariant36 is Test {
    TESTLedger36 private book;

    function setUp() public {
        vm.warp(1_800_000_000);
        book = new TESTLedger36();
        book.initialize();
        bytes4[] memory selectors = new bytes4[](1);
        selectors[0] = book.step.selector;
        targetSelector(FuzzSelector(address(book), selectors));
        targetContract(address(book));
    }

    /// forge-config: default.invariant.fail-on-revert = true
    function invariant_TESTSixOrdersAndIndependentBurnLegs() public view {
        book.check();
    }

    function test_TESTLedgerWitness() public {
        book.check();
        book.step(0, 4, 0); // failed retry, P still blocked
        book.check();
        book.step(0, 1, 0); // allow P
        book.step(0, 4, 1); // order 1 Q paid, E still pending
        book.check();
        book.step(1, 4, 1); // order 2 Q paid, E was already sent
        book.step(0, 4, 0);
        book.step(3, 8, 99); // top up ETH
        book.step(3, 6, 19); // credit part of the price
        book.step(3, 7, 1); // return part of the P bond
        book.step(4, 11, 0); // pay order 5, including fees
        book.check();
        book.step(0, 0, 50);
        book.step(2, 11, 0); // donate both ETH legs
        book.step(3, 11, 0); // refund ETH and send P
        book.step(5, 11, 0); // refund Q and send ETH
        book.check();
        book.step(0, 3, 2);
        for (uint8 asset; asset < 3; ++asset) {
            for (uint64 party; party < 3; ++party) book.step(asset, 2, party);
        }
        book.check();
    }
}
