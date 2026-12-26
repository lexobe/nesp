// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test, Vm } from "forge-std/Test.sol";
import { NESPCore } from "../../CONTRACTS/core/NESPCore.sol";
import { TESTNESP29 } from "../../CONTRACTS/issue29/TESTNESP29.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";
import { AlwaysYesValidator } from "../../CONTRACTS/mocks/AlwaysYesValidator.sol";

/// TEST local business flows. A fresh deployment per test makes each asset's
/// custody directly comparable with the sum of deposits and final withdrawals.
abstract contract TESTFlow29Base is Test {
    TESTNESP29 internal core;
    address internal a;
    address internal b;
    address internal constant ETH = address(0);
    address internal constant BUYER = address(0xB001);
    address internal constant SELLER = address(0x5001);
    address internal constant OTHER = address(0xA001);
    address internal constant FEE = address(0xF001);
    uint256 internal constant START = 1_800_000_000;
    uint8 internal constant INIT = 0;
    uint8 internal constant ACTIVE = 1;
    uint8 internal constant REVIEW = 2;
    uint8 internal constant DISPUTE = 3;
    uint8 internal constant SOLD = 4;
    uint8 internal constant FORFEIT = 5;
    uint8 internal constant CANCELLED = 6;
    uint8 internal constant WAITING = 7;
    uint8 internal constant MISSED = 8;

    function setUp() public {
        vm.warp(START);
        core = new TESTNESP29(address(this));
        core.setFeeValidator(address(new AlwaysYesValidator()));
        a = address(new MockERC20("TEST Price", "TESTP"));
        b = address(new MockERC20("TEST Bond", "TESTG"));
        address[3] memory parties = [BUYER, SELLER, OTHER];
        for (uint256 i; i < parties.length; ++i) {
            address who = parties[i];
            vm.deal(who, 1 << 128);
            MockERC20(a).mint(who, 1 << 128);
            MockERC20(b).mint(who, 1 << 128);
            vm.startPrank(who);
            MockERC20(a).approve(address(core), type(uint256).max);
            MockERC20(b).approve(address(core), type(uint256).max);
            vm.stopPrank();
        }
    }

    function _terms(address p, address g, uint256 q) internal pure returns (TESTNESP29.Terms memory) {
        return TESTNESP29.Terms({
            tokenAddr: p,
            contractor: SELLER,
            dueSec: 100,
            revSec: 30,
            disSec: 60,
            feeRecipient: FEE,
            feeBps: 250,
            bondToken: g,
            bondRequired: q,
            maxDueSec: 150,
            maxRevSec: 90
        });
    }

    function _state(uint256 id, uint8 phase, uint256 e, uint256 q, bool granted) internal view {
        TESTNESP29.Order memory order = core.getOrder(id);
        assertEq(order.state, phase, "phase");
        assertEq(order.escrow, e, "price");
        assertEq(order.bond, q, "bond");
        assertEq(core.contractorCanSettle(id), granted, "collection right");
    }

    function _cash(address asset, address who) internal view returns (uint256) {
        return asset == ETH ? who.balance : MockERC20(asset).balanceOf(who);
    }

    function _create(TESTNESP29.Terms memory t, uint256 e) internal returns (uint256 id) {
        uint256 beforePrice = _cash(t.tokenAddr, BUYER);
        vm.prank(BUYER);
        if (e == 0) id = core.createOrder(t);
        else id = core.createAndDeposit{ value: t.tokenAddr == ETH ? e : 0 }(t, e);
        _state(id, INIT, e, 0, false);
        assertEq(core.getOrder(id).bondRequired, t.bondRequired);
        assertEq(_cash(t.tokenAddr, BUYER), beforePrice - e);
    }

    function _accept(uint256 id) internal {
        TESTNESP29.Order memory o = core.getOrder(id);
        bytes32 terms = core.termsHash(id);
        assertEq(terms, keccak256(abi.encode(block.chainid, address(core), id, o)));
        uint256 beforeBond = _cash(o.bondToken, SELLER);
        uint256 custody = _cash(o.bondToken, address(core));
        vm.prank(SELLER);
        core.acceptOrder{ value: o.bondToken == ETH ? o.bondRequired : 0 }(id, terms);
        _state(id, ACTIVE, o.escrow, o.bondRequired, false);
        assertEq(_cash(o.bondToken, SELLER), beforeBond - o.bondRequired);
        assertEq(_cash(o.bondToken, address(core)), custody + o.bondRequired);
    }

    function _pull(address asset, address who, uint256 expected) internal {
        assertEq(core.withdrawableOf(asset, who), expected, "credit");
        if (expected == 0) return;
        uint256 beforeCash = _cash(asset, who);
        uint256 beforeCore = _cash(asset, address(core));
        vm.prank(who);
        core.withdraw(asset);
        assertEq(_cash(asset, who), beforeCash + expected);
        assertEq(_cash(asset, address(core)), beforeCore - expected);
        assertEq(core.withdrawableOf(asset, who), 0);
        _reject(who);
        core.withdraw(asset);
    }

    function _reject(address who) internal {
        vm.expectRevert(TESTNESP29.Invalid.selector);
        vm.prank(who);
    }

    function _ready(uint256 id) internal {
        vm.prank(SELLER);
        core.markReady(id);
    }

    function _dispute(uint256 id) internal {
        vm.prank(BUYER);
        core.raiseDispute(id);
    }

    function _release(uint256 id, uint256 q, uint256 u) internal {
        vm.prank(BUYER);
        core.releaseBond(id, q, u);
    }
}

contract TESTFlow29Settlement is TESTFlow29Base {
    function _sale(TESTNESP29.Terms memory t, uint256 e) internal {
        uint256 id = _create(t, e);
        _accept(id);
        address p = t.tokenAddr;
        address g = t.bondToken;
        uint256 q = t.bondRequired;
        uint256 fee = t.feeRecipient == ETH ? 0 : e * t.feeBps / 10_000;
        vm.prank(BUYER);
        core.settle(id, e);
        _state(id, SOLD, 0, 0, false);
        assertEq(_cash(p, address(core)), e + (p == g ? q : 0));
        _pull(p, SELLER, e - fee + (p == g ? q : 0) + (t.feeRecipient == SELLER ? fee : 0));
        _pull(p, BUYER, t.feeRecipient == BUYER ? fee : 0);
        _pull(p, FEE, t.feeRecipient == FEE ? fee : 0);
        if (p != g) _pull(g, SELLER, q);
        assertEq(_cash(p, address(core)), 0);
        assertEq(_cash(g, address(core)), 0);
        _reject(BUYER);
        core.settle(id, 0);
    }

    function test_TESTAssetPairsAndCoincidentBeneficiaries() public {
        address[5] memory prices = [ETH, ETH, a, a, a];
        address[5] memory bonds = [ETH, a, ETH, a, b];
        address[3] memory recipients = [FEE, SELLER, BUYER];
        for (uint256 i; i < prices.length; ++i) {
            TESTNESP29.Terms memory t = _terms(prices[i], bonds[i], 83);
            for (uint256 j; j < recipients.length; ++j) {
                t.feeRecipient = recipients[j];
                _sale(t, 1019);
            }
        }
    }

    function test_TESTFuzzSale(uint96 e, uint96 q, uint16 bps, uint8 pair, uint8 recipient) public {
        address[3] memory assets = [ETH, a, b];
        address[4] memory recipients = [FEE, SELLER, BUYER, address(0)];
        TESTNESP29.Terms memory t = _terms(assets[pair % 3], assets[(pair / 3) % 3], q);
        t.feeBps = bps % 10_001;
        t.feeRecipient = recipients[recipient % 4];
        _sale(t, e);
    }

    function test_TESTMaxPriceUsesExactFloorAndLeavesBondUntaxed() public {
        MockERC20 token = new MockERC20("TEST Max", "TESTMAX");
        uint256 e = type(uint256).max;
        token.mint(BUYER, e);
        vm.prank(BUYER);
        token.approve(address(core), e);
        TESTNESP29.Terms memory t = _terms(address(token), ETH, 29);
        t.feeBps = 9999;
        uint256 id = _create(t, e);
        _accept(id);
        vm.prank(BUYER);
        core.settle(id, e);
        uint256 net = e / 10_000 + 1; // ceil(e / 10000) for 2^256 - 1
        _pull(address(token), SELLER, net);
        _pull(address(token), FEE, e - net);
        _pull(ETH, SELLER, 29);
    }

    function test_TESTFreeToPaidAcrossStagesAndGrantRevocation() public {
        uint256 id = _create(_terms(ETH, ETH, 0), 0);
        _accept(id);
        _reject(SELLER);
        core.settle(id, 0);
        vm.prank(BUYER);
        core.depositEscrow{ value: 100 }(id, 0, 100);
        _state(id, ACTIVE, 100, 0, true);
        vm.prank(SELLER);
        core.decreaseAmount(id, 100, 41);
        _state(id, ACTIVE, 41, 0, false);
        _ready(id);
        _reject(SELLER);
        core.settle(id, 41);
        vm.prank(BUYER);
        core.depositEscrow{ value: 50 }(id, 41, 50);
        _dispute(id);
        _state(id, DISPUTE, 91, 0, true);
        _reject(SELLER);
        core.settle(id, 41);
        vm.prank(SELLER);
        core.settle(id, 91);
        _state(id, SOLD, 0, 0, false);
        _pull(ETH, BUYER, 59);
        _pull(ETH, SELLER, 89);
        _pull(ETH, FEE, 2);
    }

    function test_TESTTwoOrdersAggregateOnlyOnWithdrawal() public {
        uint256 x = _create(_terms(a, a, 47), 85);
        uint256 y = _create(_terms(b, a, 28), 121);
        _accept(x);
        _accept(y);
        _release(y, 28, 11);
        vm.prank(BUYER);
        core.settle(x, 85);
        _state(y, ACTIVE, 121, 17, false);
        _pull(a, SELLER, 83 + 47 + 11);
        _pull(a, FEE, 2);
        assertEq(_cash(a, address(core)), 17);
        assertEq(_cash(b, address(core)), 121);
        vm.prank(SELLER);
        core.cancelOrder(y, 121);
        _release(y, 17, 17);
        _state(y, CANCELLED, 0, 0, false);
        _pull(a, SELLER, 17);
        _pull(b, BUYER, 121);
    }
}

contract TESTFlow29Refunds is TESTFlow29Base {
    /// Both orders run under the same clock and use identical pre-refund amounts.
    function test_TESTFuzzMutualRefunds(uint96 e, uint96 rawBond, uint8 stage, bool viaDecrease) public {
        uint256 q = uint256(rawBond) + 2;
        uint256 u = q / 2;
        for (uint256 first; first < 2; ++first) {
            uint256 id = _create(_terms(a, ETH, q), e);
            _accept(id);
            if (stage % 3 >= 1) _ready(id);
            if (stage % 3 == 2) _dispute(id);
            _release(id, q, u);
            _pull(ETH, SELLER, u);
            if (first == 0) _release(id, q - u, q - u);
            vm.prank(SELLER);
            if (viaDecrease && e > 0) core.decreaseAmount(id, e, 0);
            else core.cancelOrder(id, e);
            _pull(a, BUYER, e);
            if (first == 1) {
                _state(id, WAITING, 0, q - u, false);
                _release(id, q - u, q - u);
            }
            _state(id, CANCELLED, 0, 0, false);
            _pull(ETH, SELLER, q - u);
            assertEq(_cash(a, address(core)), 0);
            assertEq(_cash(ETH, address(core)), 0);
        }
    }

    function test_TESTWaitingFreezesEachExtendedDeadlineAndClosesWithoutChoice() public {
        uint256[3] memory ends = [uint256(150), 97, 79];
        for (uint256 i; i < 3; ++i) {
            uint256 start = START + i * 200;
            vm.warp(start);
            uint256 id = _create(_terms(ETH, a, 32), 81);
            _accept(id);
            vm.startPrank(BUYER);
            core.extendDue(id, 150);
            core.depositEscrow{ value: 19 }(id, 81, 19);
            vm.stopPrank();
            if (i >= 1) {
                vm.warp(start + 7);
                _ready(id);
                vm.prank(SELLER);
                core.extendReview(id, 90);
            }
            if (i == 2) {
                vm.warp(start + 19);
                _dispute(id);
            }
            vm.warp(start + 21);
            vm.prank(SELLER);
            core.decreaseAmount(id, 100, 0);
            _state(id, WAITING, 0, 32, false);
            _pull(ETH, BUYER, 100);
            _reject(BUYER);
            core.depositEscrow{ value: 1 }(id, 0, 1);
            _reject(BUYER);
            core.settle(id, 0);
            vm.warp(start + ends[i] - 1);
            _release(id, 32, 7);
            assertEq(core.getOrder(id).releaseAt, start + ends[i]);
            _reject(OTHER);
            core.timeoutRelease(id);
            vm.warp(start + ends[i]);
            _reject(BUYER);
            core.releaseBond(id, 25, 25);
            _reject(OTHER);
            core.timeoutDelivery(id);
            vm.prank(OTHER);
            core.timeoutRelease(id);
            _state(id, CANCELLED, 0, 0, false);
            _pull(a, SELLER, 32);
            _reject(OTHER);
            core.timeoutRelease(id);
        }
    }

    function test_TESTSaleRightSurvivesBondChangesAndReviewExtension() public {
        uint256 id = _create(_terms(a, b, 17), 70);
        _accept(id);
        vm.prank(BUYER);
        core.depositEscrow(id, 70, 30);
        _release(id, 17, 5);
        _state(id, ACTIVE, 100, 12, true);
        vm.prank(SELLER);
        core.extendReview(id, 60);
        _ready(id);
        vm.warp(START + 59);
        vm.prank(SELLER);
        core.extendReview(id, 90);
        vm.warp(START + 89);
        _dispute(id);
        _release(id, 12, 12);
        _state(id, DISPUTE, 100, 0, true);
        _pull(b, SELLER, 17);
        vm.warp(START + 148);
        vm.prank(SELLER);
        core.settle(id, 100);
        _state(id, SOLD, 0, 0, false);
        _pull(a, SELLER, 98);
        _pull(a, FEE, 2);
    }

    function test_TESTFuzzDisputeTakesOnlyResidualAmounts(uint96 price, uint96 bond, bool lock, bool same) public {
        address g = same ? a : ETH;
        uint256 e = uint256(price) + 2;
        uint256 q = uint256(bond) + 2;
        uint256 eLeft = e / 2;
        uint256 qLeft = q / 2;
        uint256 id = _create(_terms(a, g, q), e);
        if (lock) {
            vm.prank(BUYER);
            core.setForfeitPolicy(id, 2);
        }
        _accept(id);
        _ready(id);
        _dispute(id);
        vm.warp(START + 59);
        vm.prank(SELLER);
        core.decreaseAmount(id, e, eLeft);
        _release(id, q, q - qLeft);
        _pull(a, BUYER, e - eLeft);
        _pull(g, SELLER, q - qLeft);
        _state(id, DISPUTE, eLeft, qLeft, false);
        _reject(OTHER);
        core.timeoutForfeit(id);
        vm.warp(START + 60);
        _reject(BUYER);
        core.releaseBond(id, qLeft, qLeft);
        _reject(SELLER);
        core.cancelOrder(id, eLeft);
        vm.prank(OTHER);
        core.timeoutForfeit(id);
        _state(id, FORFEIT, 0, 0, false);
        _pool(a, eLeft + (same ? qLeft : 0), lock);
        if (!same) _pool(g, qLeft, lock);
    }

    function _pool(address token, uint256 amount, bool lock) private {
        assertEq(core.donationBalance(token), lock ? 0 : amount);
        assertEq(core.lockedForfeitBalance(token), lock ? amount : 0);
        assertEq(core.withdrawableOf(token, FEE), 0);
        assertEq(core.withdrawableOf(token, OTHER), 0);
        assertEq(_cash(token, address(core)), amount);
        if (lock) {
            _reject(address(this));
            core.withdrawDonation(token, OTHER, 1);
        } else {
            _reject(OTHER);
            core.withdrawDonation(token, OTHER, amount);
            uint256 before = _cash(token, OTHER);
            core.withdrawDonation(token, OTHER, amount);
            assertEq(_cash(token, OTHER), before + amount);
            assertEq(core.donationBalance(token), 0);
        }
    }
}

contract TESTFlow29Clocks is TESTFlow29Base {
    function test_TESTChoiceIncludesDueAndExcludesHardDeadline() public {
        uint256[3] memory ids;
        for (uint256 i; i < 3; ++i) {
            uint256 id = _create(_terms(ETH, a, 22), 99);
            ids[i] = id;
            _accept(id);
            vm.prank(BUYER);
            core.depositEscrow{ value: 1 }(id, 99, 1);
            vm.prank(SELLER);
            core.extendReview(id, 90);
            vm.prank(BUYER);
            core.extendDue(id, 120);
            _release(id, 22, 3);
        }
        vm.warp(START + 119);
        vm.prank(BUYER);
        core.extendDue(ids[2], 150);
        _reject(BUYER);
        core.extendDue(ids[2], 151);
        _reject(SELLER);
        core.extendReview(ids[2], 91);
        _reject(BUYER);
        core.cancelOrder(ids[0], 100);
        vm.warp(START + 120);
        _state(ids[0], ACTIVE, 100, 19, false);
        _state(ids[2], ACTIVE, 100, 19, true);
        _reject(SELLER);
        core.settle(ids[0], 100);
        _reject(SELLER);
        core.cancelOrder(ids[0], 100);
        _reject(BUYER);
        core.releaseBond(ids[0], 19, 2);
        _reject(BUYER);
        core.extendDue(ids[0], 150);
        vm.prank(BUYER);
        core.cancelOrder(ids[0], 100);
        _state(ids[0], MISSED, 0, 0, false);
        assertEq(core.donationBalance(a), 19);
        vm.warp(START + 149);
        _reject(OTHER);
        core.timeoutDelivery(ids[1]);
        vm.prank(BUYER);
        core.settle(ids[1], 100);
        _state(ids[1], SOLD, 0, 0, false);
        assertEq(core.getOrder(ids[2]).choiceSec, 30);
        vm.warp(START + 179);
        _reject(OTHER);
        core.timeoutDelivery(ids[2]);
        vm.warp(START + 180);
        _reject(BUYER);
        core.settle(ids[2], 100);
        _reject(BUYER);
        core.cancelOrder(ids[2], 100);
        vm.prank(OTHER);
        core.timeoutDelivery(ids[2]);
        _state(ids[2], MISSED, 0, 0, false);
        assertEq(core.donationBalance(a), 38);
        _pull(a, SELLER, 3 * 3 + 19);
        _pull(ETH, BUYER, 200);
        _pull(ETH, SELLER, 98);
        _pull(ETH, FEE, 2);
    }

    function test_TESTReviewExpiryOnlySettlesAndDisputeExpiryOnlyForfeits() public {
        uint256 v = _create(_terms(a, a, 17), 40);
        uint256 d = _create(_terms(a, a, 22), 80);
        _accept(v);
        _accept(d);
        vm.warp(START + 5);
        _ready(v);
        _ready(d);
        vm.warp(START + 34);
        _reject(OTHER);
        core.timeoutSettle(v);
        _dispute(d);
        vm.prank(BUYER);
        core.depositEscrow(v, 40, 1);
        _state(v, REVIEW, 41, 17, true);
        vm.warp(START + 35);
        _state(v, REVIEW, 41, 17, false);
        _reject(BUYER);
        core.raiseDispute(v);
        _reject(SELLER);
        core.extendReview(v, 80);
        _reject(BUYER);
        core.settle(v, 41);
        vm.prank(OTHER);
        core.timeoutSettle(v);
        _state(v, SOLD, 0, 0, false);
        _pull(a, SELLER, 40 + 17);
        _pull(a, FEE, 1);
        vm.warp(START + 93);
        vm.prank(BUYER);
        core.depositEscrow(d, 80, 1);
        _state(d, DISPUTE, 81, 22, true);
        vm.warp(START + 94);
        _state(d, DISPUTE, 81, 22, false);
        _reject(SELLER);
        core.settle(d, 81);
        vm.prank(OTHER);
        core.timeoutForfeit(d);
        _state(d, FORFEIT, 0, 0, false);
        assertEq(core.donationBalance(a), 103);
    }

    function test_TESTZeroAmountsRetainTerminalCause() public {
        uint256[4] memory ids;
        for (uint256 i; i < 4; ++i) {
            ids[i] = _create(_terms(ETH, ETH, 0), 0);
            _accept(ids[i]);
        }
        _ready(ids[0]);
        _dispute(ids[0]);
        _ready(ids[1]);
        vm.prank(SELLER);
        core.cancelOrder(ids[2], 0);
        _state(ids[2], CANCELLED, 0, 0, false);
        vm.warp(START + 130);
        core.timeoutForfeit(ids[0]);
        core.timeoutSettle(ids[1]);
        core.timeoutDelivery(ids[3]);
        _state(ids[0], FORFEIT, 0, 0, false);
        _state(ids[1], SOLD, 0, 0, false);
        _state(ids[3], MISSED, 0, 0, false);
        assertEq(core.donationBalance(ETH), 0);
    }
}

contract TESTFlow29Acceptance is TESTFlow29Base {
    function test_TESTUnassignedOrderNeedsBuyerSelectionAndCurrentTerms() public {
        TESTNESP29.Terms memory t = _terms(ETH, ETH, 0);
        t.contractor = address(0);
        uint256 id = _create(t, 0);
        bytes32 quote = core.termsHash(id);
        _reject(SELLER);
        core.acceptOrder(id, quote);
        _reject(OTHER);
        core.setContractor(id, SELLER);
        _reject(BUYER);
        core.setContractor(id, BUYER);
        vm.prank(BUYER);
        core.setContractor(id, SELLER);
        _reject(SELLER);
        core.acceptOrder(id, quote);
        _accept(id);
        _reject(BUYER);
        core.setContractor(id, OTHER);
    }

    function test_TESTCancelPauseWithoutScheduleMatchesLegacy() public {
        NESPCore legacy = new NESPCore(address(this));
        assertEq(legacy.pauseEta(), 0);
        assertEq(core.pauseEta(), 0);
        vm.recordLogs();
        legacy.cancelPause();
        core.cancelPause();
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 2);
        assertEq(logs[0].emitter, address(legacy));
        assertEq(logs[1].emitter, address(core));
        for (uint256 i; i < 2; ++i) {
            assertEq(logs[i].topics.length, 1);
            assertEq(logs[i].topics[0], keccak256("PauseCancelled(address)"));
            assertEq(logs[i].data, abi.encode(address(this)));
        }
        assertEq(core.pauseEta(), legacy.pauseEta());
        assertEq(core.pendingPause(), legacy.pendingPause());
        assertEq(core.paused(), legacy.paused());
    }

    function test_TESTGovernanceChangesOnlyAfterNomineeAccepts() public {
        core.setGovernance(OTHER);
        _reject(OTHER);
        core.schedulePause(true);
        _reject(BUYER);
        core.acceptGovernance();
        assertEq(core.governance(), address(this));
        vm.prank(OTHER);
        core.acceptGovernance();
        assertEq(core.governance(), OTHER);
        assertEq(core.pendingGovernance(), address(0));
        _reject(address(this));
        core.schedulePause(true);
        vm.startPrank(OTHER);
        core.schedulePause(true);
        core.cancelPause();
        vm.stopPrank();
        vm.warp(START + 1 days);
        _reject(SELLER);
        core.executePause();
        assertFalse(core.paused());
    }

    function test_TESTSnapshotRepricingPolicyAndReplacement() public {
        TESTNESP29.Terms memory t = _terms(a, ETH, 30);
        t.contractor = OTHER;
        uint256 id = _create(t, 8);
        bytes32 initial = core.termsHash(id);
        vm.prank(BUYER);
        core.setContractor(id, SELLER);
        bytes32 newSeller = core.termsHash(id);
        assertNotEq(initial, newSeller);
        vm.prank(OTHER);
        core.depositEscrow(id, 42);
        bytes32 newPrice = core.termsHash(id);
        assertNotEq(newSeller, newPrice);
        _reject(SELLER);
        core.acceptOrder{ value: 30 }(id, newSeller);
        vm.prank(BUYER);
        core.setForfeitPolicy(id, 2);
        bytes32 current = core.termsHash(id);
        assertNotEq(newPrice, current);
        _reject(SELLER);
        core.acceptOrder{ value: 30 }(id, newPrice);
        _reject(OTHER);
        core.acceptOrder{ value: 30 }(id, current);
        _reject(SELLER);
        core.acceptOrder{ value: 29 }(id, current);
        _state(id, INIT, 50, 0, false);
        assertEq(address(core).balance, 0);
        assertEq(_cash(a, address(core)), 50);
        _accept(id);
        _reject(BUYER);
        core.setForfeitPolicy(id, 1);
        _reject(OTHER);
        core.cancelOrder(id, 50);
        vm.warp(START + 130);
        core.timeoutDelivery(id);
        _pull(a, BUYER, 50);
        _pull(a, OTHER, 0);
        assertEq(core.lockedForfeitBalance(ETH), 30);
        assertEq(core.donationBalance(ETH), 0);
    }

    function test_TESTPauseBlocksOnlyNewReceipts() public {
        uint256 paid = _create(_terms(a, ETH, 3), 2);
        // A zero quote must not call the bond asset, even at a non-token address.
        uint256 free = _create(_terms(a, OTHER, 0), 0);
        core.schedulePause(true);
        vm.warp(START + 1 days - 1);
        _reject(OTHER);
        core.executePause();
        uint256 live = _create(_terms(a, ETH, 10), 29);
        _accept(live);
        vm.warp(START + 1 days);
        vm.prank(OTHER);
        core.executePause();
        assertTrue(core.paused());
        bytes32 h = core.termsHash(paid);
        _reject(SELLER);
        core.acceptOrder{ value: 3 }(paid, h);
        _reject(OTHER);
        core.depositEscrow(paid, 10);
        _reject(BUYER);
        core.depositEscrow(live, 29, 1);
        _state(live, ACTIVE, 29, 10, false);
        bytes32 zero = core.termsHash(free);
        vm.prank(SELLER);
        core.acceptOrder(free, zero);
        _state(free, ACTIVE, 0, 0, false);
        _release(live, 10, 7);
        vm.prank(SELLER);
        core.cancelOrder(live, 29);
        _release(live, 3, 3);
        _pull(a, BUYER, 29);
        _pull(ETH, SELLER, 10);
        core.schedulePause(false);
        vm.warp(START + 2 days);
        core.executePause();
        assertFalse(core.paused());
        _accept(paid);
    }

    function test_TESTStaleAmountsAndIncorrectAssetsDoNotChangeOrder() public {
        uint256 id = _create(_terms(ETH, a, 33), 70);
        bytes32 h = core.termsHash(id);
        _reject(SELLER);
        core.acceptOrder{ value: 33 }(id, h);
        _state(id, INIT, 70, 0, false);
        _accept(id);
        _release(id, 33, 13);
        _reject(BUYER);
        core.releaseBond(id, 33, 10);
        _reject(BUYER);
        core.releaseBond(id, 20, 0);
        _reject(BUYER);
        core.releaseBond(id, 20, 21);
        _reject(SELLER);
        core.releaseBond(id, 20, 20);
        _reject(BUYER);
        core.depositEscrow{ value: 5 }(id, 68, 5);
        _reject(SELLER);
        core.decreaseAmount(id, 68, 40);
        _reject(SELLER);
        core.cancelOrder(id, 68);
        _state(id, ACTIVE, 70, 20, false);
        assertEq(address(core).balance, 70);
        assertEq(_cash(a, address(core)), 33);
        _pull(a, SELLER, 13);
        vm.prank(SELLER);
        core.cancelOrder(id, 70);
        _release(id, 20, 20);
        _pull(a, SELLER, 20);
        _pull(ETH, BUYER, 70);
    }

    function test_TESTDefaultWindowsAndNoUnquotedExtensions() public {
        TESTNESP29.Terms memory t = _terms(a, b, 100);
        t.dueSec = 0;
        t.revSec = 0;
        t.disSec = 0;
        t.maxDueSec = 0;
        t.maxRevSec = 0;
        uint256 id = _create(t, 7);
        TESTNESP29.Order memory o = core.getOrder(id);
        assertEq(o.dueSec, 1 days);
        assertEq(o.revSec, 1 days);
        assertEq(o.disSec, 7 days);
        assertEq(o.maxDueSec, 1 days);
        assertEq(o.maxRevSec, 1 days);
        _accept(id);
        assertEq(core.getOrder(id).choiceSec, 1 days);
        _reject(BUYER);
        core.extendDue(id, 1 days + 1);
        _reject(SELLER);
        core.extendReview(id, 1 days + 1);
    }

    function test_TESTCreationGuardsAndUnacceptedQuoteIsNotALiability() public {
        TESTNESP29.Terms memory t = _terms(ETH, a, 57);
        t.maxDueSec = 99;
        _reject(BUYER);
        core.createOrder(t);
        t.maxDueSec = 100;
        t.maxRevSec = 29;
        _reject(BUYER);
        core.createOrder(t);
        t.maxRevSec = 30;
        t.feeBps = 10_001;
        _reject(BUYER);
        core.createOrder(t);
        t.feeBps = 10_000;
        core.setFeeValidator(address(0));
        _reject(BUYER);
        core.createOrder(t);
        t.feeRecipient = address(0);
        uint256 id = _create(t, 15);
        vm.prank(SELLER);
        core.cancelOrder(id, 15);
        _state(id, CANCELLED, 0, 0, false);
        _pull(a, SELLER, 0);
        _pull(ETH, BUYER, 15);
    }
}

/// A merged balance must remain decomposable by source in the event stream.
contract TESTFlow29Events is TESTFlow29Base {
    function _entry(
        Vm.Log memory log_,
        uint256 id,
        bytes32 signature,
        address indexedParty,
        bytes memory data
    )
        private
        view
    {
        assertEq(log_.emitter, address(core));
        assertEq(log_.topics.length, 3);
        assertEq(log_.topics[0], signature);
        assertEq(log_.topics[1], bytes32(id));
        assertEq(log_.topics[2], bytes32(uint256(uint160(indexedParty))));
        assertEq(log_.data, data);
    }

    function _closed(Vm.Log memory log_, uint256 id, uint8 terminal, uint8 action, address actor) private view {
        assertEq(log_.emitter, address(core));
        assertEq(log_.topics.length, 2);
        assertEq(log_.topics[0], TESTNESP29.Closed.selector);
        assertEq(log_.topics[1], bytes32(id));
        assertEq(log_.data, abi.encode(terminal, action, actor));
    }

    function test_TESTSeparateNetFeeAndBondBeforeSingleClose() public {
        TESTNESP29.Terms memory t = _terms(ETH, ETH, 41);
        t.feeRecipient = SELLER;
        uint256 id = _create(t, 100);
        _accept(id);
        vm.recordLogs();
        vm.prank(BUYER);
        core.settle(id, 100);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 4);
        bytes32 credit = TESTNESP29.BalanceCredited.selector;
        _entry(logs[0], id, credit, SELLER, abi.encode(ETH, 98, 0));
        _entry(logs[1], id, credit, SELLER, abi.encode(ETH, 2, 2));
        _entry(logs[2], id, credit, SELLER, abi.encode(ETH, 41, 3));
        _closed(logs[3], id, SOLD, 12, BUYER);
        _pull(ETH, SELLER, 141);
    }

    function test_TESTSeparatePriceAndBondPoolEntries() public {
        uint256 id = _create(_terms(a, a, 55), 100);
        _accept(id);
        _ready(id);
        _dispute(id);
        vm.warp(START + 60);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutForfeit(id);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 3);
        bytes32 pool = TESTNESP29.PoolCredited.selector;
        _entry(logs[0], id, pool, a, abi.encode(100, 1, false));
        _entry(logs[1], id, pool, a, abi.encode(55, 1, true));
        _closed(logs[2], id, FORFEIT, 15, OTHER);
        assertEq(core.donationBalance(a), 155);
    }

    function test_TESTWaitingIsNotClosedUntilAuthorizedRelease() public {
        uint256 id = _create(_terms(a, ETH, 40), 97);
        _accept(id);
        vm.recordLogs();
        vm.prank(SELLER);
        core.cancelOrder(id, 97);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 2);
        assertEq(logs[0].topics[0], TESTNESP29.ExitStarted.selector);
        assertEq(logs[0].data, abi.encode(ACTIVE, 11, START + 100));
        _entry(logs[1], id, TESTNESP29.BalanceCredited.selector, BUYER, abi.encode(a, 97, 1));
        vm.warp(START + 100);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutRelease(id);
        logs = vm.getRecordedLogs();
        assertEq(logs.length, 2);
        _entry(logs[0], id, TESTNESP29.BalanceCredited.selector, SELLER, abi.encode(ETH, 40, 3));
        _closed(logs[1], id, CANCELLED, 19, OTHER);
    }

    function test_TESTNoFictitiousEntriesForZeroBothSides() public {
        uint256 id = _create(_terms(a, b, 0), 0);
        _accept(id);
        vm.warp(START + 130);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutDelivery(id);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 1);
        _closed(logs[0], id, MISSED, 18, OTHER);
    }
}
