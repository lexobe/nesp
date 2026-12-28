// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test, Vm } from "forge-std/Test.sol";
import { TESTNESP33 as Core } from "../../CONTRACTS/issue33/TESTNESP33.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";
import { AlwaysYesValidator } from "../../CONTRACTS/mocks/AlwaysYesValidator.sol";

/// TEST local settlement asset with a one-unit transfer fee, used only for exact-receipt checks.
contract TESTTransferAsset33 is MockERC20 {
    bool public shortReceipt;
    bool public extraDebit;

    constructor() MockERC20("TEST Adjusted", "TESTX") { }

    function configure(bool short_, bool extra_) external {
        shortReceipt = short_;
        extraDebit = extra_;
    }

    function _update(address from, address to, uint256 value) internal override {
        if (from != address(0) && to != address(0) && value != 0) {
            if (shortReceipt || extraDebit) super._update(from, address(0), 1);
            if (shortReceipt) --value;
        }
        super._update(from, to, value);
    }
}

abstract contract TESTBase33 is Test {
    Core internal core;
    address internal price;
    address internal bond;
    address internal constant ETH = address(0);
    address internal constant B = address(0xB330);
    address internal constant S = address(0x5330);
    address internal constant FEE = address(0xF330);
    address internal constant OTHER = address(0xA330);
    uint256 internal constant START = 1_800_000_000;
    uint8 internal constant X = 1;
    uint8 internal constant V = 2;
    uint8 internal constant D = 3;
    uint8 internal constant L = 4;
    uint8 internal constant F = 5;
    uint8 internal constant C = 6;
    uint8 internal constant M = 8;
    uint8 internal constant Y = 9;

    function setUp() public {
        vm.warp(START);
        core = new Core(address(this));
        core.setFeeValidator(address(new AlwaysYesValidator()));
        price = address(new MockERC20("TEST Price", "TESTP"));
        bond = address(new MockERC20("TEST Bond", "TESTQ"));
        address[3] memory parties = [B, S, OTHER];
        for (uint256 i; i < parties.length; ++i) {
            address who = parties[i];
            vm.deal(who, 1 << 192);
            MockERC20(price).mint(who, 1 << 192);
            MockERC20(bond).mint(who, 1 << 192);
            vm.startPrank(who);
            MockERC20(price).approve(address(core), type(uint256).max);
            MockERC20(bond).approve(address(core), type(uint256).max);
            vm.stopPrank();
        }
    }

    function _terms(address p, address g, uint256 q) internal pure returns (Core.Terms memory t) {
        t.contractor = S;
        t.tokenAddr = p;
        t.bondToken = g;
        t.bondRequired = q;
        t.dueSec = 100;
        t.revSec = 30;
        t.disSec = 60;
        t.consent = 1;
    }

    function _create(Core.Terms memory t, uint256 e) internal returns (uint256 id) {
        vm.prank(B);
        if (e == 0) return core.createOrder(t);
        return core.createAndDeposit{ value: t.tokenAddr == ETH ? e : 0 }(t, e);
    }

    function _accept(uint256 id) internal {
        Core.Order memory order = core.getOrder(id);
        bytes32 h = core.termsHash(id);
        vm.prank(order.contractor);
        core.acceptOrder{ value: order.bondToken == ETH ? order.bondRequired : 0 }(id, h);
        _state(id, X, order.escrow, order.bondRequired);
    }

    function _start(Core.Terms memory t, uint256 e) internal returns (uint256 id) {
        id = _create(t, e);
        _accept(id);
    }

    function _eth(uint256 e, uint256 q) internal returns (uint256) {
        return _start(_terms(ETH, ETH, q), e);
    }

    function _state(uint256 id, uint8 stage, uint256 e, uint256 q) internal view {
        Core.Order memory o = core.getOrder(id);
        assertEq(o.state, stage);
        assertEq(o.escrow, e);
        assertEq(o.bond, q);
        Core.Proposal memory p = core.getProposal(id);
        assertEq(p.maker, address(0));
        assertEq(p.x, 0);
        assertEq(p.y, 0);
    }

    function _offer(uint256 id, address maker, uint256 x, uint256 y) internal returns (bytes32) {
        bytes32 prior = core.termsHash(id);
        uint256 rev = core.getOrder(id).revision;
        vm.prank(maker);
        core.propose(id, prior, x, y);
        Core.Proposal memory p = core.getProposal(id);
        assertEq(p.maker, maker);
        assertEq(p.x, x);
        assertEq(p.y, y);
        assertEq(core.getOrder(id).revision, rev + 1);
        return core.termsHash(id);
    }

    function _confirm(uint256 id, address other, bytes32 h) internal {
        vm.prank(other);
        core.acceptProposal(id, h);
        _state(id, L, 0, 0);
    }

    function _increase(uint256 id, bool isBond, uint256 amount) internal {
        Core.Order memory o = core.getOrder(id);
        bytes32 h = core.exposureHash(id, isBond);
        if (isBond) {
            vm.prank(S);
            core.increaseBond{ value: o.bondToken == ETH ? amount : 0 }(id, h, amount);
        } else {
            vm.prank(B);
            core.increasePrice{ value: o.tokenAddr == ETH ? amount : 0 }(id, h, amount);
        }
    }

    function _checkCredit(address asset, address who, uint256 amount) internal view {
        assertEq(core.withdrawableOf(asset, who), amount);
    }

    function _cash(address asset, address who) internal view returns (uint256) {
        return asset == ETH ? who.balance : MockERC20(asset).balanceOf(who);
    }

    function _pull(address asset, address who, uint256 amount) internal {
        uint256 before = _cash(asset, who);
        _checkCredit(asset, who, amount);
        vm.prank(who);
        core.withdraw(asset);
        assertEq(_cash(asset, who), before + amount);
        _checkCredit(asset, who, 0);
        vm.expectRevert(Core.Invalid.selector);
        vm.prank(who);
        core.withdraw(asset);
    }

    function _ready(uint256 id) internal {
        vm.prank(S);
        core.markReady(id);
    }

    function _dispute(uint256 id) internal {
        vm.prank(B);
        core.raiseDispute(id);
    }

    function _standard(uint256 id, uint8 phase, uint256 e) internal {
        vm.prank(B);
        core.settle(id, phase, e);
        _state(id, L, 0, 0);
    }

    function _deny(address actor) internal {
        vm.expectRevert(Core.Invalid.selector);
        vm.prank(actor);
    }
}

/// TEST histories 1 to 4. Work quality is an off-chain assumption, never an input.
contract TESTHistories33 is TESTBase33 {
    function test_TEST1AbsentSellerNoDeclaration() public {
        uint256 id = _eth(1000, 10);
        vm.warp(START + 130);
        _deny(OTHER);
        core.timeoutForfeit(id);
        vm.prank(OTHER);
        core.timeoutDelivery(id);
        _state(id, M, 0, 0);
        _checkCredit(ETH, B, 1000);
        _checkCredit(ETH, S, 0);
        assertEq(core.donationBalance(ETH), 10);
    }

    function test_TEST2FalseReadinessDisputedBothAbsent() public {
        uint256 id = _eth(1000, 10);
        _ready(id);
        _dispute(id);
        _offer(id, B, 0, 10);
        vm.warp(START + 60);
        vm.prank(OTHER);
        core.timeoutForfeit(id);
        _state(id, F, 0, 0);
        // Relative to mutual return, the buyer loses 1000 of principal and the seller 10.
        _checkCredit(ETH, B, 0);
        _checkCredit(ETH, S, 0);
        assertEq(core.donationBalance(ETH), 1010);
    }

    function test_TEST2FalseReadinessMissedReview() public {
        uint256 id = _eth(1000, 10);
        _ready(id);
        vm.warp(START + 30);
        vm.prank(OTHER);
        core.timeoutSettle(id);
        _state(id, L, 0, 0);
        _checkCredit(ETH, S, 1010);
        _checkCredit(ETH, B, 0);
    }

    function test_TEST3PartialDeliveryVoluntarySplit() public {
        uint256 id = _eth(1000, 10);
        _ready(id);
        _dispute(id);
        bytes32 h = _offer(id, S, 400, 3);
        _confirm(id, B, h);
        _pull(ETH, B, 603);
        _pull(ETH, S, 407);
        assertEq(address(core).balance, 0);
    }

    function test_TEST4UsefulWorkFullPaymentVersusDisputedDefault() public {
        uint256 id = _eth(1000, 10);
        uint256 disputed = _eth(1000, 10);
        _ready(id);
        _ready(disputed);
        _standard(id, V, 1000);
        _checkCredit(ETH, B, 0);
        _checkCredit(ETH, S, 1010);
        _dispute(disputed);
        vm.warp(START + 60);
        core.timeoutForfeit(disputed);
        _state(disputed, F, 0, 0);
        // The second order pays neither party. Both histories give the buyer zero back.
        _checkCredit(ETH, B, 0);
        _checkCredit(ETH, S, 1010);
        assertEq(core.donationBalance(ETH), 1010);
        _pull(ETH, S, 1010);
        assertEq(address(core).balance, 1010);
    }

    function test_TESTReverseExposureAndOneSidedRemainders() public {
        uint256 reverse = _eth(10, 1000);
        _eth(0, 20);
        _eth(100, 0);
        _eth(0, 0);
        uint256 split = _eth(100, 20);
        vm.prank(S);
        core.returnPrice(split, 100, 60);
        vm.prank(B);
        core.releaseBond(split, 20, 20);
        for (uint256 i = reverse; i <= split; ++i) {
            _ready(i);
            _dispute(i);
        }
        vm.warp(START + 60);
        uint256[5] memory losses = [uint256(1010), 20, 100, 0, 40];
        for (uint256 i; i < losses.length; ++i) {
            uint256 old = core.donationBalance(ETH);
            core.timeoutForfeit(reverse + i);
            _state(reverse + i, F, 0, 0);
            assertEq(core.donationBalance(ETH) - old, losses[i]);
        }
        _checkCredit(ETH, B, 60);
        _checkCredit(ETH, S, 20);
    }

    function test_TESTDisputeLocksOnlyRemaindersPerAsset() public {
        uint256 id = _create(_terms(price, bond, 10), 1000);
        vm.prank(B);
        core.setForfeitPolicy(id, 2);
        _accept(id);
        _ready(id);
        _dispute(id);
        _increase(id, true, 9);
        _increase(id, false, 30);
        vm.prank(S);
        core.returnPrice(id, 1030, 5);
        _pull(price, B, 5);
        vm.prank(B);
        core.releaseBond(id, 19, 2);
        _pull(bond, S, 2);
        vm.warp(START + 60);
        core.timeoutForfeit(id);
        _state(id, F, 0, 0);
        assertEq(core.lockedForfeitBalance(price), 1025);
        assertEq(core.lockedForfeitBalance(bond), 17);
        assertEq(core.donationBalance(price), 0);
        assertEq(core.donationBalance(bond), 0);
        _checkCredit(price, S, 0);
        _checkCredit(bond, B, 0);
    }
}

contract TESTOffers33 is TESTBase33 {
    function test_TESTReplacementAndSameTextReissued() public {
        uint256 id = _eth(100, 20);
        bytes32 empty = core.termsHash(id);
        bytes32 first = _offer(id, B, 60, 5);
        _deny(B);
        core.propose(id, empty, 40, 3);
        _deny(OTHER);
        core.propose(id, first, 40, 3);
        _deny(B);
        core.acceptProposal(id, first);
        _deny(OTHER);
        core.acceptProposal(id, first);
        _deny(OTHER);
        core.withdrawProposal(id, first);
        _deny(S);
        core.withdrawProposal(id, first);
        bytes32 second = _offer(id, B, 70, 5);
        _deny(B);
        core.withdrawProposal(id, first);
        _deny(S);
        core.acceptProposal(id, first);
        _deny(S);
        core.propose(id, first, 80, 0);
        bytes32 third = _offer(id, B, 60, 5);
        assertNotEq(first, third);
        _deny(S);
        core.acceptProposal(id, first);
        _deny(S);
        core.acceptProposal(id, second);
        _confirm(id, S, third);
        _checkCredit(ETH, B, 45);
        _checkCredit(ETH, S, 75);
    }

    function test_TESTCounterofferChangesMakerAndNeedsOtherParty() public {
        uint256 id = _eth(100, 20);
        bytes32 first = _offer(id, B, 60, 5);
        bytes32 second = _offer(id, S, 70, 0);
        _deny(S);
        core.acceptProposal(id, second);
        _deny(S);
        core.acceptProposal(id, first);
        _deny(B);
        core.withdrawProposal(id, second);
        _confirm(id, B, second);
        _checkCredit(ETH, B, 30);
        _checkCredit(ETH, S, 90);
    }

    function test_TESTFutureRevisionDifferentPackageRejected() public {
        uint256 id = _eth(100, 20);
        // Model a predicted next revision and its different proposal without using a wallet.
        uint256 saved = vm.snapshotState();
        bytes32 guess = _offer(id, B, 60, 5);
        uint256 version = core.getOrder(id).revision;
        assertTrue(vm.revertToState(saved));
        bytes32 real = _offer(id, B, 20, 5);
        assertEq(core.getOrder(id).revision, version);
        assertNotEq(real, guess);
        _deny(S);
        core.acceptProposal(id, guess);
        _deny(B);
        core.withdrawProposal(id, guess);
        _deny(B);
        core.propose(id, guess, 50, 5);
        _confirm(id, S, real);
    }

    function test_TESTOrderBindingAndNoCrossOrderInterference() public {
        uint256 id = _eth(100, 20);
        uint256 another = _eth(100, 20);
        bytes32 left = _offer(id, S, 50, 0);
        bytes32 right = _offer(another, S, 50, 0);
        assertNotEq(left, right);
        _deny(B);
        core.acceptProposal(another, left);
        _deny(S);
        core.withdrawProposal(id, right);
        _confirm(another, B, right);
        assertEq(core.termsHash(id), left);
        _confirm(id, B, left);
        _checkCredit(ETH, B, 100);
        _checkCredit(ETH, S, 140);
    }

    function test_TESTInvalidActionsDoNotClearCommitment() public {
        uint256 id = _eth(100, 20);
        bytes32 current = _offer(id, S, 60, 5);
        _deny(B);
        core.propose(id, current, 101, 0);
        _deny(S);
        core.propose(id, current, 0, 21);
        _deny(S);
        core.returnPrice(id, 100, 101);
        _deny(B);
        core.releaseBond(id, 20, 21);
        _deny(S);
        core.returnPrice(id, 99, 1);
        _deny(B);
        core.releaseBond(id, 19, 1);
        _deny(S);
        core.returnPrice(id, 100, 0);
        _deny(B);
        core.releaseBond(id, 20, 0);
        _deny(S);
        core.settle(id, X, 100);
        _deny(B);
        core.settle(id, X, 101);
        _deny(B);
        core.settle(id, V, 100);
        _deny(B);
        core.returnPrice(id, 100, 1);
        _deny(S);
        core.releaseBond(id, 20, 1);
        assertEq(core.termsHash(id), current);
        _checkCredit(ETH, B, 0);
        _checkCredit(ETH, S, 0);
        _confirm(id, B, current);
    }

    function test_TESTWithdrawalWinsThenReissue() public {
        uint256 id = _eth(100, 20);
        bytes32 h = _offer(id, S, 60, 5);
        uint256 rev = core.getOrder(id).revision;
        vm.prank(S);
        core.withdrawProposal(id, h);
        _state(id, X, 100, 20);
        assertEq(core.getOrder(id).revision, rev + 1);
        _deny(B);
        core.acceptProposal(id, h);
        bytes32 newer = _offer(id, S, 60, 5);
        _deny(B);
        core.acceptProposal(id, h);
        _confirm(id, B, newer);
        _deny(S);
        core.withdrawProposal(id, newer);
    }

    function test_TESTUnconditionalPriceReturnWins() public {
        uint256 id = _eth(100, 20);
        bytes32 h = _offer(id, B, 60, 5);
        vm.prank(S);
        core.returnPrice(id, 100, 50);
        _state(id, X, 50, 20);
        _checkCredit(ETH, B, 50);
        _deny(S);
        core.acceptProposal(id, h);
        _increase(id, false, 50);
        _state(id, X, 100, 20);
        bytes32 again = _offer(id, B, 60, 5);
        _deny(S);
        core.acceptProposal(id, h);
        _confirm(id, S, again);
        _checkCredit(ETH, B, 95);
        _checkCredit(ETH, S, 75);
    }

    function test_TESTConfirmationWinsAndFreezesAllOrderMutations() public {
        uint256 id = _eth(100, 20);
        bytes32 h = _offer(id, B, 60, 5);
        _confirm(id, S, h);
        bytes32 closed = core.termsHash(id);
        _deny(S);
        core.returnPrice(id, 100, 50);
        _deny(B);
        core.releaseBond(id, 20, 1);
        _deny(B);
        core.propose(id, closed, 0, 0);
        _deny(B);
        core.withdrawProposal(id, h);
        _deny(S);
        core.acceptProposal(id, h);
        _deny(B);
        core.settle(id, X, 0);
        _deny(B);
        core.cancelOrder(id, closed);
        _deny(S);
        core.markReady(id);
        _deny(B);
        core.raiseDispute(id);
        _deny(B);
        core.extendDue(id, 110);
        _deny(S);
        core.extendReview(id, 50);
        _deny(B);
        core.increasePrice{ value: 1 }(id, h, 1);
        _deny(S);
        core.increaseBond{ value: 1 }(id, h, 1);
        _deny(B);
        core.lateRefund(id, 0);
        _deny(OTHER);
        core.timeoutDelivery(id);
        _deny(OTHER);
        core.timeoutSettle(id);
        _deny(OTHER);
        core.timeoutForfeit(id);
        _pull(ETH, B, 45);
        _pull(ETH, S, 75);
        assertEq(core.termsHash(id), closed);
    }

    function test_TESTBothZeroWithdrawalAndFreeCompletion() public {
        uint256 id = _eth(0, 0);
        bytes32 h = _offer(id, B, 0, 0);
        vm.prank(B);
        core.withdrawProposal(id, h);
        _state(id, X, 0, 0);
        _deny(S);
        core.acceptProposal(id, h);
        _deny(S);
        core.cancelOrder(id, h);
        _standard(id, X, 0);
        assertEq(address(core).balance, 0);
    }

    function test_TESTFullReleaseAndPriceReturnDoNotCloseOrPrecludeNewFunding() public {
        uint256 id = _eth(100, 20);
        bytes32 offer = _offer(id, S, 70, 5);
        vm.prank(B);
        core.releaseBond(id, 20, 20);
        _state(id, X, 100, 0);
        _checkCredit(ETH, B, 0);
        _pull(ETH, S, 20);
        _deny(B);
        core.acceptProposal(id, offer);
        vm.prank(S);
        core.returnPrice(id, 100, 100);
        _pull(ETH, B, 100);
        _state(id, X, 0, 0);
        _increase(id, true, 20);
        _increase(id, false, 100);
        _deny(S);
        core.settle(id, X, 100);
        bytes32 restored = _offer(id, S, 70, 5);
        assertNotEq(restored, offer);
        _deny(B);
        core.acceptProposal(id, offer);
        _confirm(id, B, restored);
        _checkCredit(ETH, B, 35);
        _checkCredit(ETH, S, 85);
    }

    function test_TESTAllFourActionsEveryOpenPhase() public {
        uint256 id = _eth(100, 20);
        for (uint8 stage = X; stage <= D; ++stage) {
            if (stage == V) _ready(id);
            if (stage == D) _dispute(id);
            Core.Order memory initial = core.getOrder(id);
            bytes32 h = _offer(id, S, 60, 5);
            _increase(id, false, 4);
            _state(id, stage, 104, 20);
            _deny(B);
            core.acceptProposal(id, h);
            h = _offer(id, B, 60, 5);
            _increase(id, true, 2);
            _state(id, stage, 104, 22);
            _deny(S);
            core.acceptProposal(id, h);
            h = _offer(id, B, 60, 5);
            vm.prank(S);
            core.returnPrice(id, 104, 4);
            _state(id, stage, 100, 22);
            _deny(S);
            core.acceptProposal(id, h);
            h = _offer(id, S, 60, 5);
            vm.prank(B);
            core.releaseBond(id, 22, 2);
            _state(id, stage, 100, 20);
            _deny(B);
            core.acceptProposal(id, h);
            Core.Order memory afterActions = core.getOrder(id);
            assertEq(afterActions.revision, initial.revision + 8);
            afterActions.revision = initial.revision;
            assertEq(abi.encode(afterActions), abi.encode(initial));
        }
        _confirm(id, B, _offer(id, S, 0, 0));
        _pull(ETH, B, 112);
        _pull(ETH, S, 26);
    }
}

contract TESTClocks33 is TESTBase33 {
    function test_TESTWrongPhaseAndReplacementCannotBlockIndependentActions() public {
        uint256 id = _eth(100, 20);
        bytes32 first = _offer(id, B, 100, 0);
        _checkCredit(ETH, S, 0);
        _ready(id);
        _state(id, V, 100, 20);
        _deny(S);
        core.acceptProposal(id, first);
        bytes32 second = _offer(id, S, 50, 0);
        _deny(B);
        core.settle(id, X, 100);
        _dispute(id);
        _state(id, D, 100, 20);
        _deny(B);
        core.acceptProposal(id, second);
        _offer(id, S, 60, 5);
        _increase(id, true, 1);
        _offer(id, B, 100, 0);
        _offer(id, S, 0, 20);
        _standard(id, D, 100);
        _checkCredit(ETH, S, 121);
    }

    function test_TESTConsentAndBounds() public {
        Core.Terms memory t = _terms(ETH, ETH, 20);
        t.consent = 0;
        _deny(B);
        core.createOrder(t);
        t.consent = 1;
        t.maxDueSec = 101;
        _deny(B);
        core.createOrder(t);
        t.consent = 3;
        t.maxRevSec = 60;
        _deny(B);
        core.createOrder(t);
        t.consent = 7;
        t.maxDueSec = 99;
        _deny(B);
        core.createOrder(t);
        uint256 id = _eth(100, 20);
        _deny(B);
        core.extendDue(id, 101);
        _deny(S);
        core.extendReview(id, 31);
    }

    function _extendable() internal returns (uint256) {
        Core.Terms memory t = _terms(ETH, ETH, 20);
        t.maxDueSec = 120;
        t.maxRevSec = 60;
        t.consent = 7;
        return _start(t, 100);
    }

    function test_TESTExtensionsClearOnlyOnSuccessAndKeepOriginalChoiceLength() public {
        uint256 id = _extendable();
        vm.warp(START + 99);
        bytes32 h = _offer(id, S, 0, 0);
        _deny(S);
        core.extendDue(id, 120);
        _deny(B);
        core.extendDue(id, 121);
        _deny(B);
        core.extendDue(id, 100);
        assertEq(core.termsHash(id), h);
        vm.prank(B);
        core.extendDue(id, 120);
        _state(id, X, 100, 20);
        _deny(B);
        core.acceptProposal(id, h);
        vm.warp(START + 100);
        h = _offer(id, B, 60, 5);
        _deny(B);
        core.extendReview(id, 60);
        _deny(S);
        core.extendReview(id, 61);
        assertEq(core.termsHash(id), h);
        vm.prank(S);
        core.extendReview(id, 60);
        _state(id, X, 100, 20);
        assertEq(core.getOrder(id).startTime, START);
        assertEq(core.getOrder(id).choiceSec, 30);
        vm.warp(START + 119);
        assertEq(core.phaseOf(id), X);
        vm.warp(START + 120);
        assertEq(core.phaseOf(id), Y);
        vm.warp(START + 149);
        assertEq(core.phaseOf(id), Y);
        vm.warp(START + 150);
        assertEq(core.phaseOf(id), 10);
    }

    function test_TESTReviewExtensionInvalidatesButCannotExtendDispute() public {
        uint256 id = _extendable();
        _ready(id);
        bytes32 h = _offer(id, S, 60, 5);
        vm.warp(START + 29);
        vm.prank(S);
        core.extendReview(id, 60);
        _state(id, V, 100, 20);
        _deny(B);
        core.acceptProposal(id, h);
        assertEq(core.getOrder(id).readyAt, START);
        vm.warp(START + 59);
        assertEq(core.phaseOf(id), V);
        _dispute(id);
        _deny(S);
        core.extendReview(id, 61);
        _deny(B);
        core.extendDue(id, 111);
        vm.warp(START + 119);
        assertEq(core.phaseOf(id), 12);
    }

    function test_TESTTopUpIsExposureWithoutImmediateCollection() public {
        uint256 id = _eth(100, 20);
        _ready(id);
        vm.warp(START + 29);
        _offer(id, B, 100, 0);
        _increase(id, false, 30);
        _deny(S);
        core.settle(id, V, 130);
        _deny(B);
        core.settle(id, V, 100);
        _state(id, V, 130, 20);
        _offer(id, S, 80, 20);
        vm.warp(START + 30);
        vm.prank(OTHER);
        core.timeoutSettle(id);
        _state(id, L, 0, 0);
        _checkCredit(ETH, S, 150);
        _checkCredit(ETH, B, 0);
    }

    function _denyExpiredActions(uint256 id, bytes32 offer, uint8 oldPhase) internal {
        bytes32 e = core.exposureHash(id, false);
        bytes32 q = core.exposureHash(id, true);
        _deny(B);
        core.increasePrice{ value: 1 }(id, e, 1);
        _deny(S);
        core.increaseBond{ value: 1 }(id, q, 1);
        _deny(B);
        core.releaseBond(id, 20, 1);
        _deny(S);
        core.returnPrice(id, 100, 1);
        _deny(S);
        core.acceptProposal(id, offer);
        _deny(B);
        core.withdrawProposal(id, offer);
        _deny(B);
        core.propose(id, offer, 100, 0);
        _deny(B);
        core.settle(id, oldPhase, 100);
        assertEq(core.getProposal(id).maker, address(0));
    }

    function test_TESTDeliveryEqualityBeginsBuyerChoice() public {
        uint256 paid = _eth(100, 20);
        uint256 first = _eth(100, 20);
        uint256 next = _eth(100, 20);
        vm.warp(START + 99);
        _confirm(paid, S, _offer(paid, B, 100, 0));
        bytes32 h = _offer(first, B, 60, 5);
        _deny(B);
        core.lateRefund(first, 100);
        vm.warp(START + 100);
        assertEq(core.phaseOf(first), Y);
        _deny(S);
        core.markReady(first);
        _deny(B);
        core.extendDue(first, 110);
        _deny(S);
        core.lateRefund(first, 100);
        _deny(B);
        core.lateRefund(first, 99);
        _deny(OTHER);
        core.timeoutDelivery(first);
        _denyExpiredActions(first, h, X);
        vm.prank(B);
        core.lateRefund(first, 100);
        _state(first, M, 0, 0);
        _checkCredit(ETH, B, 100);
        assertEq(core.donationBalance(ETH), 20);
        vm.warp(START + 101);
        assertEq(core.phaseOf(next), Y);
        _standard(next, Y, 100);
        _checkCredit(ETH, S, 240);
    }

    function test_TESTChoiceExpiryPermissionless() public {
        uint256 last = _eth(100, 20);
        uint256 exact = _eth(100, 20);
        uint256 after_ = _eth(100, 20);
        vm.warp(START + 129);
        _deny(OTHER);
        core.timeoutDelivery(last);
        _standard(last, Y, 100);
        for (uint256 i; i < 2; ++i) {
            uint256 id = i == 0 ? exact : after_;
            vm.warp(START + 130 + i);
            assertEq(core.phaseOf(id), 10);
            _deny(B);
            core.lateRefund(id, 100);
            _deny(B);
            core.settle(id, Y, 100);
            vm.prank(OTHER);
            core.timeoutDelivery(id);
            _state(id, M, 0, 0);
            _deny(OTHER);
            core.timeoutDelivery(id);
        }
        _checkCredit(ETH, B, 200);
        _checkCredit(ETH, S, 120);
        assertEq(core.donationBalance(ETH), 40);
    }

    function _boundary(bool dispute) internal {
        uint256[3] memory ids;
        bytes32[3] memory offers;
        for (uint256 i; i < 3; ++i) {
            ids[i] = _eth(100, 20);
            _ready(ids[i]);
            if (dispute) _dispute(ids[i]);
            offers[i] = _offer(ids[i], B, 60, 5);
        }
        uint256 deadline = START + (dispute ? 60 : 30);
        vm.warp(deadline - 1);
        _deny(OTHER);
        if (dispute) core.timeoutForfeit(ids[0]);
        else core.timeoutSettle(ids[0]);
        _confirm(ids[0], S, offers[0]);
        for (uint256 i = 1; i <= 2; ++i) {
            uint256 id = ids[i];
            vm.warp(deadline + i - 1);
            assertEq(core.phaseOf(id), dispute ? 12 : 11);
            _denyExpiredActions(id, offers[i], dispute ? D : V);
            _deny(B);
            core.raiseDispute(id);
            _deny(S);
            core.extendReview(id, 35);
            if (dispute) {
                vm.prank(OTHER);
                core.timeoutForfeit(id);
                _state(id, F, 0, 0);
                _deny(OTHER);
                core.timeoutForfeit(id);
            } else {
                vm.prank(OTHER);
                core.timeoutSettle(id);
                _state(id, L, 0, 0);
                _deny(OTHER);
                core.timeoutSettle(id);
            }
        }
        _checkCredit(ETH, B, 45);
        _checkCredit(ETH, S, dispute ? 75 : 315);
        assertEq(core.donationBalance(ETH), dispute ? 240 : 0);
    }

    function test_TESTReviewBeforeAtAfter() public {
        _boundary(false);
    }

    function test_TESTDisputeBeforeAtAfter() public {
        _boundary(true);
    }
}

contract TESTAccounting33 is TESTBase33 {
    bytes32 constant CREDIT = keccak256("BalanceCredited(uint256,address,address,uint256,uint8)");
    bytes32 constant SETTLED = keccak256("Settlement(uint256,uint256,uint256,uint256)");
    bytes32 constant CLOSED = keccak256("Closed(uint256,uint8,uint8,address)");

    function _events(uint256 id, address payee, address p, address g, uint256 unit) internal view {
        Vm.Log[] memory logs = vm.getRecordedLogs();
        uint256 kinds;
        uint256 summaries;
        uint256 closed;
        uint256[5] memory amounts = [5994 * unit, 4000 * unit, 6 * unit, 1500 * unit, 500 * unit];
        for (uint256 i; i < logs.length; ++i) {
            Vm.Log memory r = logs[i];
            assertEq(r.emitter, address(core));
            assertEq(uint256(r.topics[1]), id);
            if (r.topics[0] == CREDIT) {
                (address asset, uint256 amount, uint8 kind) = abi.decode(r.data, (address, uint256, uint8));
                assertEq(amount, amounts[kind]);
                assertEq(asset, kind < 3 ? p : g);
                address to = kind == 2 ? payee : (kind == 0 || kind == 3 ? S : B);
                assertEq(address(uint160(uint256(r.topics[2]))), to);
                assertEq(kinds & (1 << kind), 0);
                kinds |= 1 << kind;
            } else if (r.topics[0] == SETTLED) {
                assertEq(r.data, abi.encode(6000 * unit, 500 * unit, 6 * unit));
                ++summaries;
            } else if (r.topics[0] == CLOSED) {
                assertEq(r.data, abi.encode(L, uint8(22), S));
                ++closed;
            }
        }
        assertEq(kinds, 31);
        assertEq(summaries, 1);
        assertEq(closed, 1);
    }

    function _split(address p, address g, address payee) internal returns (uint256) {
        Core.Terms memory t = _terms(p, g, 20 ether);
        t.feeBps = 10;
        t.feeRecipient = payee;
        uint256 id = _start(t, 100 ether);
        bytes32 h = _offer(id, B, 60 ether, 5 ether);
        vm.recordLogs();
        _confirm(id, S, h);
        _events(id, payee, p, g, 0.01 ether);
        return id;
    }

    function test_TESTSplitExactMixedAssets() public {
        uint256 id = _split(price, bond, FEE);
        _pull(price, B, 40 ether);
        _pull(bond, B, 5 ether);
        _pull(price, S, 59.94 ether);
        _pull(bond, S, 15 ether);
        _pull(price, FEE, 0.06 ether);
        _state(id, L, 0, 0);
        assertEq(_cash(price, address(core)), 0);
        assertEq(_cash(bond, address(core)), 0);
    }

    function test_TESTSplitETHAndToken() public {
        _split(ETH, bond, B);
        _pull(ETH, B, 40.06 ether);
        _pull(bond, B, 5 ether);
        _pull(ETH, S, 59.94 ether);
        _pull(bond, S, 15 ether);
    }

    function test_TESTSameTokenOverlappingSeller() public {
        _split(price, price, S);
        _pull(price, B, 45 ether);
        _pull(price, S, 75 ether);
        assertEq(_cash(price, address(core)), 0);
    }

    function test_TESTSameNativeOverlappingBuyer() public {
        _split(ETH, ETH, B);
        _pull(ETH, B, 45.06 ether);
        _pull(ETH, S, 74.94 ether);
        assertEq(address(core).balance, 0);
    }

    function test_TESTUnwindIsASettlement() public {
        Core.Terms memory t = _terms(price, ETH, 10);
        t.feeBps = 10_000;
        t.feeRecipient = FEE;
        uint256 id = _start(t, 100);
        _confirm(id, S, _offer(id, B, 0, 0));
        _pull(price, B, 100);
        _pull(ETH, S, 10);
        _checkCredit(price, FEE, 0);
        _checkCredit(price, S, 0);
        _checkCredit(ETH, B, 0);
    }

    function test_TESTNoFeeOnCompensationOrBondAndBaseUnitFloor() public {
        Core.Terms memory t = _terms(price, ETH, 20);
        t.feeBps = 10;
        t.feeRecipient = FEE;
        uint256 id = _start(t, 100);
        _confirm(id, B, _offer(id, S, 60, 5));
        _pull(price, B, 40);
        _pull(price, S, 60);
        _pull(ETH, S, 15);
        _pull(ETH, B, 5);
        _checkCredit(price, FEE, 0);
    }

    function testFuzz_TESTSplitIntegerUnits(uint128 e, uint128 q, uint128 a, uint128 b, uint16 rate) public {
        uint256 x = uint256(a) % (uint256(e) + 1);
        uint256 y = uint256(b) % (uint256(q) + 1);
        Core.Terms memory t = _terms(price, bond, q);
        t.feeBps = rate % 10_001;
        t.feeRecipient = FEE;
        uint256 id = _start(t, e);
        _confirm(id, B, _offer(id, S, x, y));
        uint256 f = x * t.feeBps / 10_000;
        _checkCredit(price, S, x - f);
        _checkCredit(price, B, e - x);
        _checkCredit(price, FEE, f);
        _checkCredit(bond, S, q - y);
        _checkCredit(bond, B, y);
        _checkCredit(bond, FEE, 0);
    }
}

contract TESTFunding33 is TESTBase33 {
    function test_TESTPreAcceptanceGiftsCancellationAndAssignment() public {
        Core.Terms memory t = _terms(ETH, ETH, 20);
        t.contractor = address(0);
        uint256 id = _create(t, 0);
        bytes32 empty = core.termsHash(id);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, empty);
        _deny(S);
        core.cancelOrder(id, empty);
        vm.prank(OTHER);
        core.depositEscrow{ value: 100 }(id, 100);
        _state(id, 0, 100, 0);
        _deny(B);
        core.cancelOrder(id, empty);
        _deny(B);
        core.setContractor(id, B);
        _deny(OTHER);
        core.setContractor(id, OTHER);
        vm.prank(B);
        core.setContractor(id, S);
        bytes32 stale = core.termsHash(id);
        vm.prank(B);
        core.setForfeitPolicy(id, 2);
        bytes32 current = core.termsHash(id);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, stale);
        _deny(OTHER);
        core.cancelOrder(id, current);
        _deny(S);
        core.cancelOrder(id, stale);
        vm.prank(S);
        core.cancelOrder(id, current);
        _state(id, C, 0, 0);
        _checkCredit(ETH, S, 0);
        _checkCredit(ETH, OTHER, 0);
        _pull(ETH, B, 100);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, current);
    }

    function test_TESTStaleTermsReassignmentAndExactBond() public {
        uint256 id = _create(_terms(ETH, ETH, 20), 100);
        bytes32 initial = core.termsHash(id);
        vm.prank(B);
        core.setContractor(id, OTHER);
        bytes32 reassigned = core.termsHash(id);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, reassigned);
        vm.prank(B);
        core.setContractor(id, S);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, initial);
        bytes32 beforeGift = core.termsHash(id);
        vm.prank(OTHER);
        core.depositEscrow{ value: 1 }(id, 1);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, beforeGift);
        bytes32 current = core.termsHash(id);
        _deny(S);
        core.acceptOrder{ value: 19 }(id, current);
        _deny(S);
        core.acceptOrder{ value: 21 }(id, current);
        assertEq(core.termsHash(id), current);
        assertEq(address(core).balance, 101);
        _accept(id);
        bytes32 h = core.termsHash(id);
        _deny(B);
        core.cancelOrder(id, h);
        _deny(S);
        core.cancelOrder(id, h);
        _deny(OTHER);
        core.depositEscrow{ value: 1 }(id, 1);
        _deny(B);
        core.setForfeitPolicy(id, 2);
        _deny(B);
        core.setContractor(id, OTHER);
        assertEq(address(core).balance, 121);
        _standard(id, X, 101);
    }

    function test_TESTExposureIsScopedAndIndependentOfOffers() public {
        uint256 id = _eth(100, 20);
        bytes32 e = core.exposureHash(id, false);
        bytes32 q = core.exposureHash(id, true);
        _offer(id, B, 50, 10);
        _offer(id, S, 70, 10);
        _deny(S);
        core.increaseBond{ value: 1 }(id, e, 1);
        _deny(B);
        core.increasePrice{ value: 1 }(id, q, 1);
        _deny(B);
        core.increaseBond{ value: 1 }(id, q, 1);
        _deny(S);
        core.increasePrice{ value: 1 }(id, e, 1);
        _deny(B);
        core.increasePrice(id, e, 0);
        _deny(S);
        core.increaseBond(id, q, 0);
        vm.prank(B);
        core.increasePrice{ value: 1 }(id, e, 1);
        vm.prank(S);
        core.increaseBond{ value: 1 }(id, q, 1);
        _state(id, X, 101, 21);
        _deny(B);
        core.increasePrice{ value: 1 }(id, e, 1);
        _deny(S);
        core.increaseBond{ value: 1 }(id, q, 1);
        e = core.exposureHash(id, false);
        q = core.exposureHash(id, true);
        _ready(id);
        _deny(B);
        core.increasePrice{ value: 1 }(id, e, 1);
        _deny(S);
        core.increaseBond{ value: 1 }(id, q, 1);
        _standard(id, V, 101);
    }

    function test_TESTPauseBlocksInflowsButNotReturnsOrSettlement() public {
        core.schedulePause(true);
        vm.warp(START + 86_400);
        uint256 id = _eth(100, 20);
        uint256 another = _create(_terms(ETH, ETH, 0), 0);
        uint256 positive = _create(_terms(ETH, ETH, 1), 0);
        bytes32 h = _offer(id, B, 50, 3);
        bytes32 e = core.exposureHash(id, false);
        bytes32 q = core.exposureHash(id, true);
        bytes32 accept = core.termsHash(positive);
        core.executePause();
        _deny(S);
        core.acceptOrder{ value: 1 }(positive, accept);
        _deny(B);
        core.depositEscrow{ value: 1 }(another, 1);
        _accept(another);
        _deny(B);
        core.increasePrice{ value: 1 }(id, e, 1);
        _deny(S);
        core.increaseBond{ value: 1 }(id, q, 1);
        assertEq(core.termsHash(id), h);
        vm.prank(S);
        core.returnPrice(id, 100, 50);
        vm.prank(B);
        core.releaseBond(id, 20, 10);
        _confirm(id, B, _offer(id, S, 20, 4));
        _pull(ETH, B, 84);
        _pull(ETH, S, 36);
        _standard(another, X, 0);
    }

    function test_TESTWrongAssetAndInexactTransferPreserveProposal() public {
        TESTTransferAsset33 asset = new TESTTransferAsset33();
        asset.mint(S, 100);
        vm.prank(S);
        asset.approve(address(core), 100);
        uint256 id = _create(_terms(ETH, address(asset), 20), 100);
        bytes32 acceptance = core.termsHash(id);
        _deny(S);
        core.acceptOrder{ value: 20 }(id, acceptance);
        asset.configure(true, false);
        _deny(S);
        core.acceptOrder(id, acceptance);
        _state(id, 0, 100, 0);
        assertEq(asset.balanceOf(S), 100);
        asset.configure(false, false);
        _accept(id);
        bytes32 h = _offer(id, B, 20, 1);
        bytes32 q = core.exposureHash(id, true);
        asset.configure(true, false);
        _deny(S);
        core.increaseBond(id, q, 5);
        assertEq(core.termsHash(id), h);
        assertEq(asset.balanceOf(S), 80);
        assertEq(asset.balanceOf(address(core)), 20);
        _confirm(id, S, h);
        _checkCredit(address(asset), S, 19);
        asset.configure(false, true);
        _deny(S);
        core.withdraw(address(asset));
        _checkCredit(address(asset), S, 19);
        assertEq(asset.balanceOf(address(core)), 20);
        asset.configure(false, false);
        _pull(address(asset), S, 19);
        _pull(address(asset), B, 1);
    }

    function test_TESTMaxPriceNoFeeOverflowOrAddition() public {
        uint256 max = type(uint256).max;
        MockERC20 huge = new MockERC20("TEST Max", "TESTMAX");
        huge.mint(B, max);
        vm.prank(B);
        huge.approve(address(core), max);
        Core.Terms memory t = _terms(address(huge), ETH, 0);
        t.feeBps = 9999;
        t.feeRecipient = FEE;
        uint256 id = _start(t, max);
        bytes32 exposure = core.exposureHash(id, false);
        _deny(B);
        core.increasePrice(id, exposure, 1);
        _standard(id, X, max);
        uint256 sellerNet = max / 10_000 + 1;
        _pull(address(huge), S, sellerNet);
        _pull(address(huge), FEE, max - sellerNet);
        assertEq(huge.balanceOf(address(core)), 0);
    }

    function test_TESTMaxBondCannotIncrease() public {
        uint256 max = type(uint256).max;
        MockERC20 huge = new MockERC20("TEST Max", "TESTMAX");
        huge.mint(S, max);
        vm.prank(S);
        huge.approve(address(core), max);
        uint256 id = _start(_terms(ETH, address(huge), max), 0);
        bytes32 q = core.exposureHash(id, true);
        _deny(S);
        core.increaseBond(id, q, 1);
        _confirm(id, S, _offer(id, B, 0, max));
        _pull(address(huge), B, max);
    }
}

/// TEST Even with no remaining principal, indexers need the exact end reason.
contract TESTReasons33 is TESTBase33 {
    function _closedOnce(uint256 id, uint8 state, uint8 reason, address actor) private view {
        Vm.Log[] memory entries = vm.getRecordedLogs();
        uint256 closes;
        uint256 settlements;
        for (uint256 i; i < entries.length; ++i) {
            Vm.Log memory r = entries[i];
            assertEq(r.emitter, address(core));
            assertEq(uint256(r.topics[1]), id);
            bytes32 topic = r.topics[0];
            if (topic == keccak256("Closed(uint256,uint8,uint8,address)")) {
                assertEq(r.data, abi.encode(state, reason, actor));
                ++closes;
            } else if (topic == keccak256("Settlement(uint256,uint256,uint256,uint256)")) {
                assertEq(r.data, abi.encode(uint256(0), uint256(0), uint256(0)));
                ++settlements;
            } else {
                assertTrue(
                    topic == keccak256("Revised(uint256,uint256,uint8,address)")
                        || topic == keccak256("ProposalCleared(uint256,uint256,uint8)"),
                    "Unexpected posting for an empty order"
                );
            }
        }
        assertEq(closes, 1);
        assertEq(settlements, state == L ? 1 : 0);
        _state(id, state, 0, 0);
    }

    function test_TESTExplicitZeroBalanceCauses() public {
        uint256 id = _create(_terms(ETH, ETH, 20), 0);
        bytes32 h = core.termsHash(id);
        vm.recordLogs();
        vm.prank(B);
        core.cancelOrder(id, h);
        _closedOnce(id, C, 11, B);
        id = _eth(0, 0);
        _offer(id, S, 0, 0);
        vm.recordLogs();
        _standard(id, X, 0);
        _closedOnce(id, L, 12, B);
        id = _eth(0, 0);
        h = _offer(id, B, 0, 0);
        vm.recordLogs();
        _confirm(id, S, h);
        _closedOnce(id, L, 22, S);
    }

    function test_TESTTimedZeroBalanceCauses() public {
        uint256 review = _eth(0, 0);
        uint256 dispute = _eth(0, 0);
        uint256 choice = _eth(0, 0);
        uint256 missed = _eth(0, 0);
        _ready(review);
        _ready(dispute);
        _dispute(dispute);
        vm.warp(START + 30);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutSettle(review);
        _closedOnce(review, L, 14, OTHER);
        vm.warp(START + 60);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutForfeit(dispute);
        _closedOnce(dispute, F, 15, OTHER);
        vm.warp(START + 100);
        vm.recordLogs();
        vm.prank(B);
        core.lateRefund(choice, 0);
        _closedOnce(choice, M, 24, B);
        vm.warp(START + 130);
        vm.recordLogs();
        vm.prank(OTHER);
        core.timeoutDelivery(missed);
        _closedOnce(missed, M, 18, OTHER);
    }

    function test_TESTNoRevivalAfterRoundTripOnEitherSide() public {
        uint256 id = _eth(100, 20);
        bytes32 beforeProposal = core.termsHash(id);
        bytes32 first = _offer(id, B, 60, 5);
        _increase(id, true, 1);
        vm.prank(B);
        core.releaseBond(id, 21, 1);
        _state(id, X, 100, 20);
        _deny(B);
        core.propose(id, beforeProposal, 60, 5);
        _deny(S);
        core.acceptProposal(id, first);
        _increase(id, false, 1);
        vm.prank(S);
        core.returnPrice(id, 101, 1);
        _state(id, X, 100, 20);
        _deny(B);
        core.propose(id, beforeProposal, 60, 5);
        bytes32 newOffer = _offer(id, B, 60, 5);
        _deny(S);
        core.acceptProposal(id, first);
        _confirm(id, S, newOffer);
    }

    function test_TESTUnrelatedChangesCannotBlockIndependentDecisions() public {
        uint256 id = _eth(100, 20);
        vm.warp(START + 99);
        _increase(id, false, 1);
        _offer(id, B, 0, 0);
        _ready(id);
        _state(id, V, 101, 20);
        vm.warp(START + 128);
        _increase(id, true, 1);
        _offer(id, S, 101, 0);
        _dispute(id);
        _state(id, D, 101, 21);
        vm.warp(START + 187);
        _offer(id, B, 30, 10);
        _increase(id, true, 2);
        _standard(id, D, 101);
        _checkCredit(ETH, S, 124);
        _checkCredit(ETH, B, 0);
    }
}
