// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test } from "forge-std/Test.sol";
import { TESTNESP29 as Core } from "../../CONTRACTS/issue29/TESTNESP29.sol";
import { ERC20 } from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// TEST asset with a documented one-unit transfer tax. No callbacks.
contract TESTTaxAsset is ERC20 {
    bool immutable feeOnSender;

    constructor(bool extra, address to) ERC20("TEST local tax token", "TEST") {
        feeOnSender = extra;
        _mint(to, 200);
    }

    function _update(address from, address to, uint256 value) internal override {
        if (from == address(0) || to == address(0) || value == 0) {
            super._update(from, to, value);
            return;
        }
        super._update(from, address(0), 1);
        super._update(from, to, feeOnSender ? value : value - 1);
    }
}

contract TESTBoundary29 is Test {
    address constant B = address(0x2901);
    address constant S = address(0x2902);
    address constant O = address(0x2903);
    Core c;

    function setUp() public {
        c = new Core(address(this));
        vm.deal(B, 500);
        vm.deal(S, 500);
        vm.deal(O, 500);
        vm.deal(address(this), 500);
    }

    function test_TESTGovernanceAndCallerGuards() public {
        vm.expectRevert(Core.Invalid.selector);
        c.setGovernance(address(0));
        vm.startPrank(O);
        vm.expectRevert(Core.Invalid.selector);
        c.setGovernance(S);
        vm.expectRevert(Core.Invalid.selector);
        c.setFeeValidator(S);
        vm.expectRevert(Core.Invalid.selector);
        c.schedulePause(true);
        vm.expectRevert(Core.Invalid.selector);
        c.cancelPause();
        vm.stopPrank();
        Core.Terms memory t;
        vm.startPrank(address(0));
        vm.expectRevert(Core.Invalid.selector);
        c.createOrder(t);
        vm.expectRevert(Core.Invalid.selector);
        c.withdraw(address(0));
        vm.expectRevert(Core.Invalid.selector);
        c.setGovernance(O);
        vm.expectRevert(Core.Invalid.selector);
        c.acceptGovernance();
        vm.expectRevert(Core.Invalid.selector);
        c.cancelPause();
        vm.expectRevert(Core.Invalid.selector);
        c.executePause();
        vm.expectRevert(Core.Invalid.selector);
        c.setFeeValidator(O);
        vm.expectRevert(Core.Invalid.selector);
        c.withdrawDonation(address(0), S, 1);
        vm.expectRevert(Core.Invalid.selector);
        c.schedulePause(false);
        vm.stopPrank();
        assertEq(c.nextOrderId(), 1);
        assertEq(c.governance(), address(this));
        assertEq(c.pendingGovernance(), address(0));
    }

    function _newOrder() internal returns (uint256) {
        Core.Terms memory t;
        t.contractor = S;
        t.bondRequired = 20;
        t.dueSec = 10;
        t.revSec = 7;
        t.disSec = 9;
        vm.prank(B);
        return c.createAndDeposit{ value: 100 }(t, 100);
    }

    function _accept(uint256 id) internal {
        bytes32 snapshot = c.termsHash(id);
        vm.prank(S);
        c.acceptOrder{ value: 20 }(id, snapshot);
    }

    function test_TESTPriceAndBondPoolsAndSurplus() public {
        uint256 id = _newOrder();
        _accept(id);
        vm.prank(S);
        c.markReady(id);
        vm.prank(B);
        c.raiseDispute(id);
        vm.warp(uint256(c.getOrder(id).disputeStart) + 9);
        vm.prank(O);
        c.timeoutForfeit(id);
        assertEq(c.donationBalance(address(0)), 120);
        assertEq(c.lockedForfeitBalance(address(0)), 0);
        vm.prank(O);
        vm.expectRevert(Core.Invalid.selector);
        c.withdrawDonation(address(0), B, 1);
        vm.expectRevert(Core.Invalid.selector);
        c.withdrawDonation(address(0), B, 0);
        vm.expectRevert(Core.Invalid.selector);
        c.withdrawDonation(address(0), B, 121);
        c.withdrawDonation(address(0), O, 120);
        assertEq(O.balance, 620);
        (bool ok,) = address(c).call{ value: 1 }("");
        assertTrue(ok);
        assertEq(address(c).balance, 1);
        assertEq(c.donationBalance(address(0)), 0);
        vm.expectRevert(Core.Invalid.selector);
        c.withdrawDonation(address(0), O, 1);
    }

    function test_TESTMissingTermsAndGuards() public {
        vm.expectRevert(Core.Invalid.selector);
        new Core(address(0));
        vm.expectRevert(Core.Invalid.selector);
        c.phaseOf(7);
        uint256 id = _newOrder();
        vm.startPrank(B);
        vm.expectRevert(Core.Invalid.selector);
        c.setContractor(id, B);
        vm.expectRevert(Core.Invalid.selector);
        c.setForfeitPolicy(id, 0);
        vm.expectRevert(Core.Invalid.selector);
        c.setForfeitPolicy(id, 3);
        c.setContractor(id, address(0));
        vm.stopPrank();
        bytes32 terms = c.termsHash(id);
        vm.prank(address(0));
        vm.expectRevert(Core.Invalid.selector);
        c.acceptOrder{ value: 0 }(id, terms);
        vm.prank(B);
        c.cancelOrder(id, 100);
        assertEq(c.withdrawableOf(address(0), B), 100);
        assertEq(c.getOrder(id).bond, 0);
    }

    function test_TESTChoiceBoundariesAfterBothExtensions() public {
        Core.Terms memory t;
        t.contractor = S;
        t.dueSec = 5;
        t.maxDueSec = 10;
        t.revSec = 1;
        t.maxRevSec = 200;
        vm.prank(B);
        uint256 id = c.createOrder(t);
        bytes32 quoted = c.termsHash(id);
        vm.prank(S);
        c.acceptOrder(id, quoted);
        uint256 start = c.getOrder(id).startTime;
        vm.prank(S);
        c.extendReview(id, 200);
        vm.prank(B);
        c.extendDue(id, 10);
        vm.warp(start + 9);
        vm.prank(B);
        c.depositEscrow{ value: 3 }(id, 0, 3);
        assertTrue(c.contractorCanSettle(id));
        vm.warp(start + 10);
        assertFalse(c.contractorCanSettle(id));
        assertEq(c.phaseOf(id), 9);
        vm.expectRevert(Core.Invalid.selector);
        c.timeoutDelivery(id);
        vm.warp(start + 11);
        assertEq(c.phaseOf(id), 10);
        vm.prank(B);
        vm.expectRevert(Core.Invalid.selector);
        c.settle(id, 3);
        c.timeoutDelivery(id);
        assertEq(c.withdrawableOf(address(0), B), 3);
        assertEq(c.getOrder(id).state, 8);
    }

    function test_TESTTwoMaximumClocks() public {
        Core.Terms memory t;
        uint48 high = type(uint48).max;
        t.contractor = S;
        t.dueSec = high - 1;
        t.maxDueSec = high;
        t.revSec = high;
        vm.prank(B);
        uint256 id = c.createOrder(t);
        bytes32 quoted = c.termsHash(id);
        vm.prank(S);
        c.acceptOrder(id, quoted);
        vm.prank(B);
        c.extendDue(id, high);
        uint256 due = uint256(c.getOrder(id).startTime) + high;
        assertGt(due, high);
        vm.warp(due - 1);
        assertEq(c.phaseOf(id), 1);
        vm.warp(due);
        assertEq(c.phaseOf(id), 9);
        vm.warp(due + high - 1);
        assertEq(c.phaseOf(id), 9);
        vm.warp(due + high);
        assertEq(c.phaseOf(id), 10);
        c.timeoutDelivery(id);
        assertEq(c.getOrder(id).state, 8);
    }

    function test_TESTFarFutureTimestampRejectsBeforeLock() public {
        uint256 id = _newOrder();
        bytes32 snapshot = c.termsHash(id);
        vm.warp(uint256(type(uint48).max) + 1);
        vm.prank(S);
        vm.expectRevert(Core.Invalid.selector);
        c.acceptOrder{ value: 20 }(id, snapshot);
        assertEq(c.getOrder(id).state, 0);
        assertEq(c.getOrder(id).bond, 0);
        assertEq(address(c).balance, 100);
    }

    function test_TESTPartialAssetReceiptRevertsAcceptance() public {
        TESTTaxAsset token = new TESTTaxAsset(false, S);
        Core.Terms memory t;
        t.contractor = S;
        t.bondRequired = 20;
        t.bondToken = address(token);
        vm.prank(B);
        uint256 id = c.createAndDeposit{ value: 100 }(t, 100);
        bytes32 key = c.termsHash(id);
        vm.startPrank(S);
        token.approve(address(c), 20);
        vm.expectRevert(Core.Invalid.selector);
        c.acceptOrder(id, key);
        vm.stopPrank();
        assertEq(token.balanceOf(S), 200);
        assertEq(token.balanceOf(address(c)), 0);
        assertEq(c.termsHash(id), key);
    }

    function test_TESTUnsupportedDebitRestoresFullCredit() public {
        TESTTaxAsset token = new TESTTaxAsset(true, B);
        Core.Terms memory t;
        t.tokenAddr = address(token);
        t.contractor = S;
        vm.startPrank(B);
        token.approve(address(c), 100);
        uint256 id = c.createAndDeposit(t, 100);
        c.cancelOrder(id, 100);
        token.transfer(address(c), 1);
        vm.expectRevert(Core.Invalid.selector);
        c.withdraw(address(token));
        vm.stopPrank();
        assertEq(c.withdrawableOf(address(token), B), 100);
        assertEq(token.balanceOf(address(c)), 101);
    }

    function test_TESTOrdinaryNonReceivingBeneficiary() public {
        Core.Terms memory t;
        // No receive or fallback. A failed payout must preserve the credit.
        TESTNoReceiver receiver = new TESTNoReceiver();
        t.contractor = address(receiver);
        vm.prank(B);
        uint256 id = c.createAndDeposit{ value: 40 }(t, 40);
        receiver.accept(c, id);
        vm.prank(B);
        c.settle(id, 40);
        vm.expectRevert(Core.Invalid.selector);
        receiver.claim(c);
        assertEq(c.withdrawableOf(address(0), address(receiver)), 40);
    }
}

contract TESTNoReceiver {
    function accept(Core c, uint256 id) external {
        c.acceptOrder(id, c.termsHash(id));
    }

    function claim(Core c) external {
        c.withdraw(address(0));
    }
}
