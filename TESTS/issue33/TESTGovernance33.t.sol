// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { Test } from "forge-std/Test.sol";
import { TESTNESP33 as Core } from "../../CONTRACTS/issue33/TESTNESP33.sol";
import { TESTFixedFeeValidator } from "../../CONTRACTS/issue29/TESTFixedFeeValidator.sol";
import { MockERC20 } from "../../CONTRACTS/mocks/MockERC20.sol";

/// TEST Local EVM only. Synthetic role and timestamp boundaries, no public transactions.
contract TESTGovernance33 is Test {
    Core private core;
    address private constant B = address(0x3301);
    address private constant S = address(0x3302);
    address private constant G = address(0x3303);
    address private constant N = address(0x3304);
    address private constant O = address(0x3305);
    address private constant ETH = address(0);
    uint256 private constant START = 1_790_000_000;

    function setUp() public {
        vm.warp(START);
        core = new Core(G);
        vm.deal(B, 1 ether);
        vm.deal(S, 1 ether);
        vm.deal(O, 1 ether);
    }

    function _deny(address who) private {
        vm.prank(who);
        vm.expectRevert(Core.Invalid.selector);
    }

    function _terms() private pure returns (Core.Terms memory t) {
        t.contractor = S;
        t.consent = 1;
    }

    function _accept(uint256 id, uint256 value) private {
        bytes32 seen = core.termsHash(id);
        vm.prank(S);
        core.acceptOrder{ value: value }(id, seen);
    }

    function test_TESTZeroCallerAndAbsentOrder() public {
        vm.expectRevert(Core.Invalid.selector);
        new Core(address(0));
        vm.expectRevert(Core.Invalid.selector);
        core.phaseOf(1);
        _deny(O);
        core.timeoutDelivery(1);
        Core.Terms memory t = _terms();
        t.contractor = address(0);
        vm.prank(B);
        uint256 id = core.createOrder(t);
        bytes32 h = core.termsHash(id);
        // The zero caller is an artificial EVM boundary. It exercises the address
        // predicate, making no execution claim about the separate busy predicate.
        _deny(address(0));
        core.createOrder(t);
        _deny(address(0));
        core.setGovernance(N);
        _deny(address(0));
        core.acceptGovernance();
        _deny(address(0));
        core.schedulePause(true);
        _deny(address(0));
        core.cancelPause();
        _deny(address(0));
        core.executePause();
        _deny(address(0));
        core.setFeeValidator(N);
        _deny(address(0));
        core.withdrawDonation(ETH, O, 1);
        _deny(address(0));
        core.acceptOrder(id, h);
        _deny(address(0));
        core.cancelOrder(id, h);
        _deny(address(0));
        core.withdraw(ETH);
        assertEq(core.termsHash(id), h);
        assertEq(core.governance(), G);
        _deny(B);
        core.setForfeitPolicy(id, 0);
        _deny(B);
        core.setForfeitPolicy(id, 3);
        _deny(B);
        core.setContractor(id, B);
        assertEq(core.termsHash(id), h);
        vm.prank(B);
        core.cancelOrder(id, h);
        assertEq(core.getOrder(id).state, 6);
    }

    function test_TESTNominationDoesNotGrantPowerOrMoveAPendingSchedule() public {
        _deny(G);
        core.setGovernance(address(0));
        _deny(O);
        core.setGovernance(O);
        vm.prank(G);
        vm.expectEmit(true, true, false, true, address(core));
        emit Core.GovernanceTransferStarted(G, S);
        core.setGovernance(S);
        assertEq(core.governance(), G);
        assertEq(core.pendingGovernance(), S);
        _deny(S);
        core.setFeeValidator(S);
        _deny(S);
        core.schedulePause(true);
        vm.startPrank(G);
        core.schedulePause(true);
        core.setGovernance(N);
        vm.stopPrank();
        _deny(S);
        core.acceptGovernance();
        _deny(N);
        core.cancelPause();
        vm.expectEmit(true, true, false, true, address(core));
        emit Core.GovernanceTransferred(G, N);
        vm.prank(N);
        core.acceptGovernance();
        assertEq(core.governance(), N);
        assertEq(core.pendingGovernance(), address(0));
        assertEq(core.pauseEta(), START + 1 days);
        assertTrue(core.pendingPause());
        assertFalse(core.paused());
        _deny(G);
        core.cancelPause();
        _deny(G);
        core.setGovernance(G);
        _deny(N);
        core.acceptGovernance();
        vm.prank(N);
        core.cancelPause();
        assertEq(core.pauseEta(), 0);
        assertFalse(core.pendingPause());
        vm.warp(START + 1 days);
        _deny(O);
        core.executePause();
    }

    function test_TESTTimingForEachIndependentGovernanceRequest() public {
        assertEq(core.PAUSE_DELAY(), 86_400);
        vm.prank(G);
        core.schedulePause(true);
        // A replacement obtains its own full delay.
        vm.warp(START + 1);
        vm.prank(G);
        core.schedulePause(true);
        uint256 first = START + 1 days + 1;
        assertEq(core.pauseEta(), first);
        vm.warp(first - 1);
        _deny(O);
        core.executePause();
        assertFalse(core.paused());
        vm.warp(first);
        vm.prank(O);
        core.executePause();
        assertTrue(core.paused());
        assertFalse(core.pendingPause());
        assertEq(core.pauseEta(), 0);
        _deny(G);
        core.executePause();
        _deny(B);
        core.createOrder(_terms());

        vm.warp(first + 41);
        uint256 second = first + 41 + 1 days;
        vm.prank(G);
        core.schedulePause(false);
        assertEq(core.pauseEta(), second);
        assertFalse(core.pendingPause());
        vm.warp(second - 1);
        _deny(S);
        core.executePause();
        assertTrue(core.paused());
        vm.warp(second);
        vm.prank(S);
        core.executePause();
        assertFalse(core.paused());
        assertEq(core.pauseEta(), 0);
        vm.warp(second + 1);
        _deny(O);
        core.executePause();
        vm.prank(B);
        assertEq(core.createOrder(_terms()), 1);
    }

    function test_TESTCreationDefaultsAndImmutableValidatedFees() public {
        Core.Terms memory t = _terms();
        _deny(S);
        core.createOrder(t);
        t.feeRecipient = O;
        t.feeBps = 10_001;
        _deny(B);
        core.createOrder(t);
        t.feeBps = 10;
        _deny(B);
        core.createOrder(t);
        TESTFixedFeeValidator policy = new TESTFixedFeeValidator(O);
        vm.prank(G);
        core.setFeeValidator(address(policy));
        t.feeBps = 11;
        _deny(B);
        core.createOrder(t);
        t.feeBps = 10;
        vm.prank(B);
        uint256 id = core.createAndDeposit{ value: 1000 }(t, 1000);
        assertEq(id, 1);
        Core.Order memory order = core.getOrder(id);
        assertEq(order.dueSec, 1 days);
        assertEq(order.revSec, 1 days);
        assertEq(order.disSec, 7 days);
        assertEq(order.maxDueSec, order.dueSec);
        assertEq(order.maxRevSec, order.revSec);
        assertEq(order.choiceSec, order.revSec);
        assertEq(order.consent, 1);
        _accept(id, 0);
        bytes32 accepted = core.termsHash(id);
        vm.prank(G);
        core.setFeeValidator(address(0));
        _deny(B);
        core.createOrder(t);
        assertEq(core.termsHash(id), accepted);
        vm.prank(B);
        core.settle(id, 1, 1000);
        assertEq(core.withdrawableOf(ETH, S), 999);
        assertEq(core.withdrawableOf(ETH, O), 1);
        _deny(G);
        core.withdrawDonation(ETH, G, 1);
        vm.prank(O);
        core.withdraw(ETH);
        _deny(O);
        core.withdraw(ETH);
        assertEq(O.balance, 1 ether + 1);
        assertEq(core.withdrawableOf(ETH, S), 999);
    }

    function _missed(address asset, uint256 q, bool lockFunds) private {
        Core.Terms memory t = _terms();
        t.bondToken = asset;
        t.bondRequired = q;
        vm.prank(B);
        uint256 id = core.createOrder(t);
        if (lockFunds) {
            vm.prank(B);
            core.setForfeitPolicy(id, 2);
        }
        _accept(id, asset == ETH ? q : 0);
    }

    function test_TESTDonationAuthorityIsolationExactWithdrawalAndRollback() public {
        MockERC20 token = new MockERC20("TEST Donation", "TESTD");
        token.mint(S, 7);
        vm.prank(S);
        token.approve(address(core), 7);
        _missed(ETH, 11, false);
        _missed(ETH, 13, true);
        _missed(address(token), 7, false);
        vm.prank(O);
        (bool received,) = address(core).call{ value: 5 }("");
        assertTrue(received);
        vm.warp(START + 2 days);
        for (uint256 id = 1; id <= 3; ++id) {
            vm.prank(O);
            core.timeoutDelivery(id);
            assertEq(core.getOrder(id).state, 8);
        }
        assertEq(address(core).balance, 29);
        assertEq(core.donationBalance(ETH), 11);
        assertEq(core.lockedForfeitBalance(ETH), 13);
        assertEq(core.donationBalance(address(token)), 7);
        _deny(O);
        core.withdrawDonation(ETH, O, 1);
        _deny(G);
        core.withdrawDonation(ETH, O, 0);
        _deny(G);
        core.withdrawDonation(ETH, O, 12);
        // Ordinary failed native transfer to a contract with no payable entry.
        _deny(G);
        core.withdrawDonation(ETH, address(token), 7);
        assertEq(core.donationBalance(ETH), 11);
        assertEq(address(core).balance, 29);
        vm.prank(G);
        core.withdrawDonation(ETH, B, 4);
        assertEq(core.donationBalance(ETH), 7);
        vm.prank(G);
        core.withdrawDonation(ETH, B, 7);
        assertEq(B.balance, 1 ether + 11);
        vm.prank(G);
        core.withdrawDonation(address(token), B, 7);
        assertEq(token.balanceOf(B), 7);
        assertEq(core.donationBalance(address(token)), 0);
        assertEq(core.donationBalance(ETH), 0);
        _deny(G);
        core.withdrawDonation(ETH, B, 1);
        _deny(G);
        core.withdraw(ETH);
        assertEq(core.lockedForfeitBalance(ETH), 13);
        assertEq(address(core).balance, 18);
    }

    function test_TESTTimestampWidthOnlyGatesNewClockWrites() public {
        uint256 maxTime = type(uint48).max;
        vm.warp(maxTime);
        Core.Terms memory t = _terms();
        vm.startPrank(B);
        uint256 i = core.createOrder(t);
        uint256 x = core.createOrder(t);
        uint256 v = core.createOrder(t);
        uint256 d = core.createOrder(t);
        vm.stopPrank();
        _accept(x, 0);
        _accept(v, 0);
        _accept(d, 0);
        vm.startPrank(S);
        core.markReady(v);
        core.markReady(d);
        vm.stopPrank();
        vm.prank(B);
        core.raiseDispute(d);
        assertEq(core.getOrder(x).startTime, maxTime);
        assertEq(core.getOrder(v).readyAt, maxTime);
        assertEq(core.getOrder(d).disputeStart, maxTime);
        bytes32 hi = core.termsHash(i);
        bytes32 hx = core.termsHash(x);
        bytes32 hv = core.termsHash(v);
        vm.warp(maxTime + 1);
        _deny(S);
        core.acceptOrder(i, hi);
        _deny(S);
        core.markReady(x);
        _deny(B);
        core.raiseDispute(v);
        assertEq(core.termsHash(i), hi);
        assertEq(core.termsHash(x), hx);
        assertEq(core.termsHash(v), hv);
        assertEq(core.phaseOf(x), 1);
        assertEq(core.phaseOf(v), 2);
        assertEq(core.phaseOf(d), 3);
        vm.warp(maxTime + 1 days);
        assertEq(core.phaseOf(x), 9);
        core.timeoutSettle(v);
        vm.warp(maxTime + 2 days);
        core.timeoutDelivery(x);
        vm.warp(maxTime + 7 days);
        core.timeoutForfeit(d);
        assertEq(core.getOrder(x).state, 8);
        assertEq(core.getOrder(v).state, 4);
        assertEq(core.getOrder(d).state, 5);
    }
}
