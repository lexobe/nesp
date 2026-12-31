// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test, Vm } from "forge-std/Test.sol";
import { TESTNESP36 as Core } from "../../CONTRACTS/issue36/TESTNESP36.sol";
import { AlwaysYesValidator } from "../../CONTRACTS/mocks/AlwaysYesValidator.sol";

/// A historical ABI call must not restore the old reversible setter.
interface TESTRetiredPolicy36 {
    function setForfeitPolicy(uint256 id, uint8 policy) external;
}

/// TEST local EVM only. No broadcast, fork, external account or public asset.
contract TESTPolicy36 is Test {
    address private constant B = address(0x3601);
    address private constant S = address(0x3602);
    address private constant O = address(0x3603);
    address private constant F = address(0x3604);
    address private constant ETH = address(0);
    address private constant SINK = 0x000000000000000000000000000000000000dEaD;
    uint256 private constant START = 1_790_000_000;
    Core private c;

    function setUp() public {
        vm.warp(START);
        c = new Core(address(this));
        c.setFeeValidator(address(new AlwaysYesValidator()));
        vm.deal(B, 1 ether);
        vm.deal(S, 1 ether);
        vm.deal(O, 1 ether);
    }

    function _terms(uint256 q) private pure returns (Core.Terms memory t) {
        t.contractor = S;
        t.bondRequired = q;
        t.dueSec = 100;
        t.revSec = 30;
        t.disSec = 50;
        t.maxDueSec = 200;
        t.maxRevSec = 60;
        t.consent = 7;
        t.feeRecipient = F;
        t.feeBps = 10;
    }

    function _pending(uint256 e, uint256 q) private returns (uint256 id) {
        Core.Terms memory t = _terms(q);
        vm.prank(B);
        id = e == 0 ? c.createOrder(t) : c.createAndDeposit{ value: e }(t, e);
        assertEq(c.getOrder(id).forfeitPolicy, 1);
        assertEq(c.getOrder(id).bond, 0);
    }

    function _accept(uint256 id, address seller) private {
        uint256 q = c.getOrder(id).bondRequired;
        bytes32 h = c.termsHash(id);
        vm.prank(seller);
        c.acceptOrder{ value: q }(id, h);
    }

    function _active(uint8 stage) private returns (uint256 id) {
        id = _pending(1000, 20);
        _accept(id, S);
        if (stage >= 2) {
            vm.prank(S);
            c.markReady(id);
        }
        if (stage == 3) {
            vm.prank(B);
            c.raiseDispute(id);
        }
        assertEq(c.phaseOf(id), stage);
    }

    function _deny(address actor) private {
        vm.prank(actor);
        vm.expectRevert(Core.Invalid.selector);
    }

    function _refuse(uint256 id, address actor, bytes32 expected) private {
        bytes32 unchanged = c.termsHash(id);
        _deny(actor);
        c.setBurn(id, expected);
        assertEq(c.termsHash(id), unchanged);
    }

    function _pots(uint256 id) private view returns (bytes32) {
        return keccak256(
            abi.encode(
                address(c).balance,
                SINK.balance,
                c.donationBalance(ETH),
                c.withdrawableOf(ETH, B),
                c.withdrawableOf(ETH, S),
                c.withdrawableOf(ETH, F),
                c.sentBurn(id, ETH, true),
                c.sentBurn(id, ETH, false),
                c.pendingBurn(id, ETH, true),
                c.pendingBurn(id, ETH, false)
            )
        );
    }

    function _switch(uint256 id, address actor, bool offerStored) private {
        Core.Order memory beforeOrder = c.getOrder(id);
        uint8 phase = c.phaseOf(id);
        bytes32 balancePin = _pots(id);
        bytes32 h = c.termsHash(id);
        assertEq(beforeOrder.forfeitPolicy, 1);
        vm.recordLogs();
        vm.prank(actor);
        c.setBurn(id, h);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, offerStored ? 3 : 2);
        uint256 j;
        if (offerStored) {
            assertEq(logs[0].topics[0], Core.ProposalCleared.selector);
            assertEq(logs[0].data, abi.encode(beforeOrder.revision, uint8(2)));
            j = 1;
        }
        for (uint256 k; k < logs.length; ++k) {
            assertEq(logs[k].emitter, address(c));
            assertEq(logs[k].topics.length, 2);
            assertEq(logs[k].topics[1], bytes32(id));
        }
        beforeOrder.forfeitPolicy = 2;
        beforeOrder.revision++;
        assertEq(logs[j].topics[0], Core.Revised.selector);
        assertEq(logs[j].data, abi.encode(beforeOrder.revision, uint8(2), actor));
        assertEq(logs[j + 1].topics[0], Core.ForfeitPolicySet.selector);
        assertEq(logs[j + 1].data, abi.encode(uint8(2)));
        // Every other field, including all clocks and the stored stage, must survive the switch.
        assertEq(abi.encode(c.getOrder(id)), abi.encode(beforeOrder));
        assertEq(c.phaseOf(id), phase);
        assertEq(_pots(id), balancePin);
        assertEq(abi.encode(c.getProposal(id)), abi.encode(Core.Proposal(address(0), 0, 0)));
        bytes32 nowHash = c.termsHash(id);
        assertNotEq(nowHash, h);
        assertEq(
            nowHash,
            keccak256(
                abi.encode(uint256(36), block.chainid, address(c), id, beforeOrder, Core.Proposal(address(0), 0, 0))
            )
        );
        _refuse(id, actor, nowHash);
    }

    function _frozen(uint256 id, uint8 terminal) private {
        assertEq(c.phaseOf(id), terminal);
        bytes32 h = c.termsHash(id);
        _refuse(id, B, h);
        _refuse(id, S, h);
        _refuse(id, O, h);
        _deny(B);
        c.propose(id, h, 0, 0);
        _deny(S);
        c.acceptProposal(id, h);
        _deny(B);
        c.cancelOrder(id, h);
        assertEq(c.termsHash(id), h);
    }

    function test_TESTDefaultPendingAssignmentAndNoOverride() public {
        assertEq(c.VERSION(), 36);
        assertEq(c.DONATE(), 1);
        assertEq(c.BURN(), 2);
        assertEq(c.BURN_SINK(), SINK);
        _refuse(99, B, c.termsHash(99));
        uint256 id = _pending(1000, 20);
        bytes32 h = c.termsHash(id);
        _refuse(id, S, h);
        _refuse(id, address(this), h);
        _refuse(id, O, h);
        vm.prank(B);
        c.setContractor(id, O);
        bytes32 current = c.termsHash(id);
        _refuse(id, B, h);
        _refuse(id, S, current);
        _refuse(id, O, current);
        _accept(id, O);
        _refuse(id, B, current);
        _refuse(id, O, current);
        _refuse(id, S, c.termsHash(id));
        _refuse(id, address(this), c.termsHash(id));
        _switch(id, O, false);
        _refuse(id, B, c.termsHash(id));
        vm.prank(B);
        vm.expectRevert();
        TESTRetiredPolicy36(address(c)).setForfeitPolicy(id, 1);
        assertEq(c.getOrder(id).forfeitPolicy, 2);
    }

    function test_TESTCancellationAndAcceptanceInvalidateEarlierSnapshots() public {
        uint256 id = _pending(1000, 20);
        uint256 other = _pending(1000, 20);
        bytes32 h = c.termsHash(id);
        _refuse(other, B, h);
        _switch(id, B, false);
        _deny(S);
        c.acceptOrder{ value: 20 }(id, h);
        _deny(B);
        c.cancelOrder(id, h);
        assertEq(c.getOrder(id).state, 0);
        bytes32 activeTerms = c.termsHash(id);
        vm.prank(S);
        c.cancelOrder(id, activeTerms);
        _frozen(id, 6);
        assertEq(c.withdrawableOf(ETH, B), 1000);
        assertEq(c.withdrawableOf(ETH, S), 0);
        assertEq(c.withdrawableOf(ETH, F), 0);
        assertEq(c.sentBurn(id, ETH, true), 0);
        assertEq(c.pendingBurn(id, ETH, true), 0);
        assertEq(c.getOrder(other).forfeitPolicy, 1);
        _switch(other, B, false);
        _accept(other, S);
        assertEq(c.getOrder(other).forfeitPolicy, 2);
        assertEq(c.getOrder(other).bond, 20);
        _refuse(other, S, c.termsHash(other));
        uint256 third = _pending(0, 0);
        bytes32 latest = c.termsHash(third);
        vm.prank(B);
        c.cancelOrder(third, latest);
        _frozen(third, 6);
    }

    function _propose(uint256 id, address maker) private returns (bytes32) {
        bytes32 h = c.termsHash(id);
        vm.prank(maker);
        c.propose(id, h, 600, 5);
        return c.termsHash(id);
    }

    function test_TESTProposalAndExposureAfterSwitch() public {
        uint256 id = _active(1);
        bytes32 prior = c.termsHash(id);
        bytes32 old = _propose(id, S);
        _refuse(id, S, prior);
        _refuse(id, O, old);
        bytes32 price = c.exposureHash(id, false);
        bytes32 bond = c.exposureHash(id, true);
        _switch(id, B, true);
        bytes32 latest = c.termsHash(id);
        assertNotEq(price, c.exposureHash(id, false));
        assertNotEq(bond, c.exposureHash(id, true));
        _deny(B);
        c.acceptProposal(id, old);
        _deny(B);
        c.acceptProposal(id, latest);
        _deny(S);
        c.withdrawProposal(id, latest);
        _deny(B);
        c.propose(id, old, 600, 5);
        _deny(B);
        c.increasePrice{ value: 1 }(id, price, 1);
        _deny(S);
        c.increaseBond{ value: 1 }(id, bond, 1);
        assertEq(c.termsHash(id), latest);
        bytes32 reissue = _propose(id, S);
        assertNotEq(reissue, old);
        _deny(B);
        c.acceptProposal(id, old);
        vm.prank(B);
        c.acceptProposal(id, reissue);
        assertEq(c.withdrawableOf(ETH, B), 405);
        assertEq(c.withdrawableOf(ETH, S), 615);
        _frozen(id, 4);
    }

    function test_TESTConfirmFirstAndStandardPaymentAfterSwitch() public {
        uint256 id = _active(1);
        bytes32 h = _propose(id, B);
        vm.prank(S);
        c.acceptProposal(id, h);
        _refuse(id, B, h);
        _frozen(id, 4);
        uint256 paid = _active(2);
        _switch(paid, S, false);
        vm.prank(B);
        c.settle(paid, 2, 1000);
        _frozen(paid, 4);
        assertEq(c.withdrawableOf(ETH, B), 405);
        assertEq(c.withdrawableOf(ETH, S), 615 + 1019);
        assertEq(c.withdrawableOf(ETH, F), 1);
        assertEq(c.donationBalance(ETH), 0);
        assertEq(address(c).balance, 2040);
    }

    function test_TESTPausedOrdersAllowPolicyAndOrdinaryReductions() public {
        c.schedulePause(true);
        vm.warp(START + 1 days - 1);
        uint256 pending = _pending(10, 0);
        uint256 id = _active(1);
        uint256 v = _active(2);
        uint256 d = _active(3);
        _propose(id, B);
        vm.warp(START + 1 days);
        c.executePause();
        _switch(pending, B, false);
        _switch(id, S, true);
        _switch(v, B, false);
        _switch(d, S, false);
        _accept(pending, S);
        bytes32 price = c.exposureHash(id, false);
        bytes32 bond = c.exposureHash(id, true);
        _deny(B);
        c.increasePrice{ value: 1 }(id, price, 1);
        _deny(S);
        c.increaseBond{ value: 1 }(id, bond, 1);
        vm.prank(S);
        c.returnPrice(id, 1000, 1000);
        vm.prank(B);
        c.releaseBond(id, 20, 20);
        assertEq(c.phaseOf(id), 1);
        assertEq(c.withdrawableOf(ETH, B), 1000);
        assertEq(c.withdrawableOf(ETH, S), 20);
        vm.prank(B);
        c.settle(id, 1, 0);
        _frozen(id, 4);
        assertTrue(c.paused());
    }

    function test_TESTFreshIncreasesAndUnchangedExtendedClocks() public {
        uint256 id = _active(1);
        bytes32 beforeExtension = c.termsHash(id);
        vm.prank(B);
        c.extendDue(id, 200);
        vm.prank(S);
        c.extendReview(id, 60);
        _refuse(id, S, beforeExtension);
        _switch(id, S, false);
        bytes32 price = c.exposureHash(id, false);
        bytes32 bond = c.exposureHash(id, true);
        vm.prank(B);
        c.increasePrice{ value: 7 }(id, price, 7);
        vm.prank(S);
        c.increaseBond{ value: 9 }(id, bond, 9);
        assertEq(c.getOrder(id).escrow, 1007);
        assertEq(c.getOrder(id).bond, 29);
        vm.warp(START + 199);
        assertEq(c.phaseOf(id), 1);
        vm.warp(START + 200);
        assertEq(c.phaseOf(id), 9);
        vm.warp(START + 229);
        assertEq(c.phaseOf(id), 9);
        vm.warp(START + 230);
        assertEq(c.phaseOf(id), 10);
    }

    function _close(uint256 id, uint8 effective) private {
        if (effective == 9) {
            vm.prank(B);
            c.lateRefund(id, 1000);
        } else {
            vm.prank(O);
            if (effective == 10) c.timeoutDelivery(id);
            else if (effective == 11) c.timeoutSettle(id);
            else c.timeoutForfeit(id);
        }
    }

    function _race(uint8 stored, uint256 offset, uint8 effective) private {
        uint256 left = _active(stored);
        uint256 right = _active(stored);
        bytes32 leftOld = _propose(left, B);
        bytes32 rightOld = _propose(right, S);
        vm.warp(vm.getBlockTimestamp() + offset);
        assertEq(c.phaseOf(left), effective);
        assertEq(c.phaseOf(right), effective);
        if (effective == 1 || effective == 9) {
            _deny(O);
            c.timeoutDelivery(left);
        } else if (effective == 2) {
            _deny(O);
            c.timeoutSettle(left);
        } else if (effective == 3) {
            _deny(O);
            c.timeoutForfeit(left);
        }
        _refuse(left, O, leftOld);
        _refuse(left, address(this), leftOld);
        if (effective <= 3) {
            _switch(left, B, true);
            _switch(right, S, true);
            _deny(S);
            c.acceptProposal(left, leftOld);
            bytes32 rightFresh = c.termsHash(right);
            _deny(B);
            c.acceptProposal(right, rightFresh);
            return;
        }
        // In a due window no keeper call is necessary to disable the old offer.
        assertEq(c.getProposal(left).maker, address(0));
        _deny(S);
        c.acceptProposal(left, leftOld);
        _switch(left, B, true);
        _deny(S);
        c.markReady(left);
        _deny(B);
        c.raiseDispute(left);
        _deny(B);
        c.extendDue(left, 200);
        _deny(S);
        c.extendReview(left, 60);
        _deny(B);
        c.releaseBond(left, 20, 1);
        _deny(S);
        c.returnPrice(left, 1000, 1);
        bytes32 fresh = c.termsHash(left);
        _deny(S);
        c.propose(left, fresh, 600, 5);
        uint256 donation = c.donationBalance(ETH);
        uint256 current = SINK.balance;
        _close(left, effective);
        // The opposite ordering commits Donate and freezes that destination.
        _close(right, effective);
        _refuse(right, S, rightOld);
        uint8 finalStage = effective == 12 ? 5 : effective == 11 ? 4 : 8;
        _frozen(left, finalStage);
        _frozen(right, finalStage);
        uint256 price = effective == 12 ? 1000 : 0;
        uint256 bond = effective == 11 ? 0 : 20;
        assertEq(c.sentBurn(left, ETH, false), price);
        assertEq(c.sentBurn(left, ETH, true), bond);
        assertEq(SINK.balance, current + price + bond);
        assertEq(c.donationBalance(ETH), donation + price + bond);
        assertEq(c.sentBurn(right, ETH, false), 0);
        assertEq(c.sentBurn(right, ETH, true), 0);
        uint256 sellerFirst = _active(stored);
        vm.warp(vm.getBlockTimestamp() + offset);
        _switch(sellerFirst, S, false);
        _close(sellerFirst, effective);
        _frozen(sellerFirst, finalStage);
    }

    function test_TESTDeliveryCutoffAndChoiceRace() public {
        _race(1, 99, 1);
        _race(1, 100, 9);
        _race(1, 101, 9);
        assertEq(c.withdrawableOf(ETH, B), 6000);
        assertEq(c.withdrawableOf(ETH, F), 0);
    }

    function test_TESTChoiceCutoffAndPublicRefundRace() public {
        _race(1, 129, 9);
        _race(1, 130, 10);
        _race(1, 131, 10);
        assertEq(c.withdrawableOf(ETH, B), 9000);
        assertEq(c.withdrawableOf(ETH, F), 0);
    }

    function test_TESTReviewCutoffAndSettlementRace() public {
        _race(2, 29, 2);
        _race(2, 30, 11);
        _race(2, 31, 11);
        assertEq(c.withdrawableOf(ETH, S), 6 * 1019);
        assertEq(c.withdrawableOf(ETH, F), 6);
    }

    function test_TESTDisputeCutoffAndForfeitRace() public {
        _race(3, 49, 3);
        _race(3, 50, 12);
        _race(3, 51, 12);
        assertEq(c.withdrawableOf(ETH, B), 0);
        assertEq(c.withdrawableOf(ETH, S), 0);
        assertEq(c.withdrawableOf(ETH, F), 0);
    }

    function test_TESTLateBuyerPaymentBeatsForfeitureWithoutReopeningDelivery() public {
        c.schedulePause(true);
        vm.warp(START + 1 days - 100);
        uint256 id = _active(1);
        bytes32 old = c.termsHash(id);
        vm.warp(START + 1 days);
        c.executePause();
        assertEq(c.phaseOf(id), 9);
        assertEq(c.termsHash(id), old);
        _switch(id, S, false);
        _deny(B);
        c.settle(id, 1, 1000);
        _deny(S);
        c.lateRefund(id, 1000);
        _deny(O);
        c.timeoutDelivery(id);
        vm.prank(B);
        c.settle(id, 9, 1000);
        assertEq(c.withdrawableOf(ETH, S), 1019);
        assertEq(c.withdrawableOf(ETH, F), 1);
        assertEq(c.sentBurn(id, ETH, true), 0);
        _frozen(id, 4);
    }

    function test_TESTPolicyIsNotAStandingPriceWithdrawalOrWaiver() public {
        uint256 id = _pending(2000, 20);
        _accept(id, S);
        bytes32 seen = c.termsHash(id);
        bytes32 extra = c.exposureHash(id, true);
        vm.prank(S);
        c.increaseBond{ value: 1 }(id, extra, 1);
        vm.prank(B);
        c.releaseBond(id, 21, 1);
        _refuse(id, B, seen);
        _switch(id, B, false);
        vm.prank(S);
        c.markReady(id);
        vm.prank(B);
        c.raiseDispute(id);
        bytes32 current = c.termsHash(id);
        vm.prank(S);
        c.propose(id, current, 1200, 5);
        bytes32 agreed = c.termsHash(id);
        vm.prank(B);
        c.acceptProposal(id, agreed);
        _frozen(id, 4);
        assertEq(c.withdrawableOf(ETH, B), 805);
        assertEq(c.withdrawableOf(ETH, S), 1 + 1199 + 15);
        assertEq(c.withdrawableOf(ETH, F), 1);
        assertEq(c.donationBalance(ETH), 0);
        assertEq(address(c).balance, 2021);
        assertEq(c.sentBurn(id, ETH, false), 0);
        assertEq(c.sentBurn(id, ETH, true), 0);
    }

    function test_TESTZeroRemaindersProduceNoBurnOrDonation() public {
        uint256 id = _pending(0, 0);
        _accept(id, S);
        vm.prank(S);
        c.markReady(id);
        vm.prank(B);
        c.raiseDispute(id);
        vm.warp(START + 50);
        _switch(id, S, false);
        uint256 beforeSink = SINK.balance;
        vm.recordLogs();
        c.timeoutForfeit(id);
        Vm.Log[] memory records = vm.getRecordedLogs();
        assertEq(records.length, 2);
        assertEq(records[0].topics[0], Core.Revised.selector);
        assertEq(records[1].topics[0], Core.Closed.selector);
        assertEq(SINK.balance, beforeSink);
        assertEq(c.donationBalance(ETH), 0);
        assertEq(c.pendingBurn(id, ETH, false), 0);
        assertEq(c.pendingBurn(id, ETH, true), 0);
        _frozen(id, 5);
    }
}
