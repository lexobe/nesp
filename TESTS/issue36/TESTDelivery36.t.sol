// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test, Vm } from "forge-std/Test.sol";
import { TESTNESP36 as Core } from "../../CONTRACTS/issue36/TESTNESP36.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";

/// Local transfer behavior controls. Never use these assets in a live order.
contract TESTAsset36 is MockERC20 {
    enum Behavior {
        Exact,
        Refusal,
        FalseAfterMove,
        ShortReturn,
        ExtraReturn,
        NoReturn,
        SilentNoMove,
        ShortCredit,
        ExtraDebit,
        ReadFailure,
        BadBalance,
        Exhaust,
        Reenter,
        LargeError,
        BadWord,
        PostRead
    }
    Behavior public mode;
    address internal constant SINK = 0x000000000000000000000000000000000000dEaD;
    uint256 public moves;
    uint256 public specific;
    bool public blocked;
    bool public observedClosed;
    uint256 public current;

    constructor() MockERC20("TEST behavior", "T36") { }

    function setup(Behavior m, uint256 id, uint256 amount) external {
        mode = m;
        current = id;
        specific = amount;
    }

    function balanceOf(address user) public view override returns (uint256) {
        if (user == SINK) {
            if (mode == Behavior.ReadFailure || (mode == Behavior.PostRead && moves != 0)) revert();
            if (mode == Behavior.BadBalance) {
                assembly { return(0, 1) }
            }
        }
        return super.balanceOf(user);
    }

    function transfer(address to, uint256 amount) public override returns (bool) {
        if (to != SINK) return super.transfer(to, amount);
        Behavior m = specific == 0 || specific == amount ? mode : Behavior.Exact;
        if (m == Behavior.Refusal) revert();
        if (m == Behavior.Exhaust) {
            assembly { invalid() }
        }
        if (m == Behavior.LargeError) {
            assembly { revert(0, 65536) }
        }
        if (m == Behavior.Reenter) {
            Core core = Core(payable(msg.sender));
            observedClosed = core.getOrder(current).state == 5;
            (bool ok,) = msg.sender.call(abi.encodeCall(Core.retryBurn, (current, address(this), false)));
            blocked = !ok;
        }
        if (m == Behavior.SilentNoMove) {
            assembly { return(0, 0) }
        }
        ++moves;
        if (m == Behavior.ExtraDebit) _burn(msg.sender, 1);
        if (m == Behavior.ShortCredit) {
            _burn(msg.sender, 1);
            super.transfer(to, amount - 1);
        } else {
            super.transfer(to, amount);
        }
        if (m == Behavior.FalseAfterMove) return false;
        if (m == Behavior.ShortReturn) {
            assembly { return(0, 1) }
        }
        if (m == Behavior.ExtraReturn) {
            assembly {
                mstore(0, 1)
                return(0, 64)
            }
        }
        if (m == Behavior.NoReturn) {
            assembly { return(0, 0) }
        }
        if (m == Behavior.BadWord) {
            assembly {
                mstore(0, 2)
                return(0, 32)
            }
        }
        return true;
    }
}

contract TESTRefusingSink36 {
    receive() external payable {
        revert();
    }
}

contract TESTReturningSink36 {
    receive() external payable {
        (bool ok,) = msg.sender.call{ value: 1 }("");
        require(ok);
    }
}

contract TESTDelivery36 is Test {
    address internal constant SINK = 0x000000000000000000000000000000000000dEaD;
    address internal constant B = address(0x360b);
    address internal constant S = address(0x360c);
    address internal constant O = address(0x360d);
    address internal constant ETH = address(0);
    Core internal core;
    TESTAsset36 internal a;
    TESTAsset36 internal b;
    event BurnPending(uint256 indexed orderId, address indexed asset, bool indexed fromBond, uint256 amount);
    event BurnDelivered(uint256 indexed orderId, address indexed asset, bool indexed fromBond, uint256 amount);

    function setUp() public {
        vm.warp(1_900_000_000);
        vm.deal(B, 1000 ether);
        vm.deal(S, 1000 ether);
        core = new Core(address(this));
        a = new TESTAsset36();
        b = new TESTAsset36();
        for (uint256 i; i < 2; i++) {
            TESTAsset36 asset = i == 0 ? a : b;
            asset.mint(B, type(uint128).max);
            asset.mint(S, type(uint128).max);
            vm.prank(B);
            asset.approve(address(core), type(uint256).max);
            vm.prank(S);
            asset.approve(address(core), type(uint256).max);
        }
        assertEq(core.BURN_SINK(), SINK);
        assertEq(core.VERSION(), 36);
    }

    function _open(address price, address bond, uint256 e, uint256 q, bool dispute) private returns (uint256 id) {
        Core.Terms memory t;
        t.contractor = S;
        t.tokenAddr = price;
        t.bondToken = bond;
        t.bondRequired = q;
        t.consent = 1;
        t.dueSec = 10;
        t.revSec = 10;
        t.disSec = 10;
        vm.prank(B);
        id = core.createAndDeposit{ value: price == ETH ? e : 0 }(t, e);
        bytes32 hash = core.termsHash(id);
        vm.prank(S);
        core.acceptOrder{ value: bond == ETH ? q : 0 }(id, hash);
        hash = core.termsHash(id);
        vm.prank(S);
        core.setBurn(id, hash);
        if (dispute) {
            vm.prank(S);
            core.markReady(id);
            vm.prank(B);
            core.raiseDispute(id);
        }
        vm.warp(block.timestamp + 10);
    }

    function _leg(uint256 id, address token, bool bond, uint256 pending, uint256 sent) private view {
        assertEq(core.pendingBurn(id, token, bond), pending);
        assertEq(core.sentBurn(id, token, bond), sent);
        assertEq(core.donationBalance(token), 0);
    }

    function _refuse(uint256 id, address token, bool bond) private {
        vm.expectRevert(Core.Invalid.selector);
        core.retryBurn(id, token, bond);
    }

    function test_TESTMissedDeliveryPreservesRefundAndPermissionlessRetry() public {
        uint256 id = _open(ETH, address(a), 100 ether, 20, false);
        a.setup(TESTAsset36.Behavior.Refusal, id, 0);
        vm.expectEmit(true, true, true, true, address(core));
        emit BurnPending(id, address(a), true, 20);
        vm.prank(B);
        core.lateRefund(id, 100 ether);
        assertEq(core.getOrder(id).state, 8);
        assertEq(core.withdrawableOf(ETH, B), 100 ether);
        _leg(id, address(a), true, 20, 0);
        _leg(id, ETH, false, 0, 0);
        bytes32 closed = core.termsHash(id);
        _refuse(id, address(b), true);
        _refuse(id, address(a), false);
        _refuse(id + 1, address(a), true);
        vm.expectRevert(Core.Invalid.selector);
        core.deliverBurn(id, address(a), false);
        vm.expectRevert(Core.Invalid.selector);
        core.deliverBurn(id, address(a), true);
        vm.expectRevert(Core.Invalid.selector);
        core.withdrawDonation(address(a), O, 1);
        vm.prank(O);
        assertFalse(core.retryBurn(id, address(a), true));
        _leg(id, address(a), true, 20, 0);
        core.schedulePause(true);
        vm.warp(block.timestamp + 1 days);
        core.executePause();
        a.setup(TESTAsset36.Behavior.Exact, id, 0);
        vm.expectEmit(true, true, true, true, address(core));
        emit BurnDelivered(id, address(a), true, 20);
        vm.prank(O);
        assertTrue(core.retryBurn(id, address(a), true));
        _refuse(id, address(a), true);
        _leg(id, address(a), true, 0, 20);
        assertEq(core.termsHash(id), closed);
        assertEq(a.balanceOf(SINK), 20);
        assertEq(core.withdrawableOf(ETH, B), 100 ether);
        uint256 before = B.balance;
        vm.prank(B);
        core.withdraw(ETH);
        assertEq(B.balance, before + 100 ether);
    }

    function test_TESTPostTransferVerificationRollsBackAllEffects() public {
        for (uint256 i = 1; i <= uint256(TESTAsset36.Behavior.PostRead); ++i) {
            if (i == uint256(TESTAsset36.Behavior.NoReturn) || i == uint256(TESTAsset36.Behavior.Reenter)) continue;
            uint256 id = _open(address(a), address(b), 100, 20, true);
            a.mint(address(core), 1);
            uint256 before = a.balanceOf(address(core));
            uint256 hits = a.moves();
            a.setup(TESTAsset36.Behavior(i), id, 0);
            core.timeoutForfeit{ gas: 800_000 }(id);
            _leg(id, address(a), false, 100, 0);
            _leg(id, address(b), true, 0, 20);
            assertEq(a.moves(), hits);
            assertEq(core.getOrder(id).state, 5);
            a.setup(TESTAsset36.Behavior.Exact, id, 0);
            assertEq(a.balanceOf(address(core)), before);
            assertEq(a.balanceOf(SINK), 0);
        }
    }

    function test_TESTEmptyReturnAndExactDelivery() public {
        uint256 id = _open(address(a), address(a), 100, 20, true);
        a.setup(TESTAsset36.Behavior.NoReturn, id, 0);
        core.timeoutForfeit(id);
        _leg(id, address(a), false, 0, 100);
        _leg(id, address(a), true, 0, 20);
        assertEq(a.balanceOf(SINK), 120);
        assertEq(a.moves(), 2);
    }

    function test_TESTCallbackCannotEnterAndObservesClosure() public {
        uint256 id = _open(address(a), address(b), 100, 20, true);
        a.setup(TESTAsset36.Behavior.Reenter, id, 0);
        core.timeoutForfeit(id);
        assertTrue(a.blocked());
        assertTrue(a.observedClosed());
        _leg(id, address(a), false, 0, 100);
        assertEq(a.moves(), 1);
        _refuse(id, address(a), false);
    }

    function test_TESTTwoExhaustedChildrenDoNotRevertParent() public {
        uint256 id = _open(address(a), address(b), 100, 20, true);
        a.setup(TESTAsset36.Behavior.Exhaust, id, 0);
        b.setup(TESTAsset36.Behavior.Exhaust, id, 0);
        vm.expectRevert(Core.Invalid.selector);
        core.timeoutForfeit{ gas: 250_000 }(id);
        assertEq(core.getOrder(id).state, 3);
        core.timeoutForfeit{ gas: 740_000 }(id);
        _leg(id, address(a), false, 100, 0);
        _leg(id, address(b), true, 20, 0);
        assertEq(core.getOrder(id).state, 5);
        vm.expectRevert(Core.Invalid.selector);
        core.retryBurn{ gas: 100_000 }(id, address(a), false);
        assertFalse(core.retryBurn{ gas: 360_000 }(id, address(a), false));
        b.setup(TESTAsset36.Behavior.Exact, id, 0);
        assertTrue(core.retryBurn(id, address(b), true));
        _leg(id, address(a), false, 100, 0);
        _leg(id, address(b), true, 0, 20);
        assertEq(b.balanceOf(SINK), 20);
        _refuse(id, address(b), true);
    }

    function test_TESTNativeRecipientFailureAndMismatch() public {
        for (uint256 i = 0; i < 2; ++i) {
            uint256 id = _open(ETH, ETH, 100, 20, true);
            vm.etch(SINK, i == 0 ? type(TESTRefusingSink36).runtimeCode : type(TESTReturningSink36).runtimeCode);
            core.timeoutForfeit(id);
            _leg(id, ETH, false, 100, 0);
            _leg(id, ETH, true, 20, 0);
            assertEq(address(core).balance, 120);
            assertEq(SINK.balance, 0);
            vm.etch(SINK, "");
            assertTrue(core.retryBurn(id, ETH, true));
            assertTrue(core.retryBurn(id, ETH, false));
            _leg(id, ETH, false, 0, 100);
            _leg(id, ETH, true, 0, 20);
            assertEq(address(core).balance, 0);
            assertEq(SINK.balance, 120);
            vm.deal(SINK, 0);
        }
    }

    function testFuzz_TESTSameAssetPartialFailure(uint96 amount, uint96 collateral, bool bondFails) public {
        uint256 e = uint256(amount) + 1;
        uint256 q = uint256(collateral) + 1;
        if (e == q) ++q;
        uint256 id = _open(address(a), address(a), e, q, true);
        a.setup(TESTAsset36.Behavior.FalseAfterMove, id, bondFails ? q : e);
        core.timeoutForfeit(id);
        _leg(id, address(a), false, bondFails ? 0 : e, bondFails ? e : 0);
        _leg(id, address(a), true, bondFails ? q : 0, bondFails ? 0 : q);
        assertEq(a.balanceOf(SINK), bondFails ? e : q);
        assertEq(a.balanceOf(address(core)), bondFails ? q : e);
        bytes32 frozen = core.termsHash(id);
        a.setup(TESTAsset36.Behavior.Exact, id, 0);
        vm.prank(O);
        assertTrue(core.retryBurn(id, address(a), bondFails));
        assertEq(core.termsHash(id), frozen);
        _refuse(id, address(a), bondFails);
        _refuse(id, address(a), !bondFails);
        assertEq(a.balanceOf(SINK), e + q);
        assertEq(a.moves(), 2);
        assertEq(a.balanceOf(address(core)), 0);
    }
}
