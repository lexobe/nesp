// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";

/// Issue #8 (WP §2.6, §3.3 G.E13, §4.3 INV.8, §6.1, §6.2): each order picks where a timeoutForfeit sends its escrow.
/// Default (input only) and Donate go to the per-token donation pool that governance can withdraw; Lock goes to a
/// per-token locked balance that nothing withdraws. The choice is fixed at creation and readable before accept.
contract ForfeitPolicyTest is BaseTest {
    enum Entry {
        CreateOrder,
        CreateOrderFor,
        CreateAndDeposit,
        CreateAndDepositFor
    }

    address internal creator;
    address internal sink;

    function setUp() public override {
        super.setUp();
        creator = makeAddr("creator");
        sink = makeAddr("sink");
        vm.deal(creator, INITIAL_BALANCE);
        token.mint(creator, INITIAL_BALANCE);
    }

    // ------------------------------------------------------------------
    // helpers
    // ------------------------------------------------------------------

    function _stored(ForfeitPolicy input) internal pure returns (ForfeitPolicy) {
        return input == ForfeitPolicy.Default ? ForfeitPolicy.Donate : input;
    }

    function _create(Entry e, address tokenAddr, ForfeitPolicy policy, uint256 amount) internal returns (uint256) {
        address caller = (e == Entry.CreateOrderFor || e == Entry.CreateAndDepositFor) ? creator : client;
        if (tokenAddr != address(0) && amount > 0) {
            vm.prank(caller);
            token.approve(address(core), amount);
        }
        vm.prank(caller);
        if (e == Entry.CreateOrder) return core.createOrder(tokenAddr, contractor, 0, 0, 0, address(0), 0, policy);
        if (e == Entry.CreateOrderFor) {
            return core.createOrderFor(client, tokenAddr, contractor, 0, 0, 0, address(0), 0, policy);
        }
        if (e == Entry.CreateAndDeposit) return _createAndDeposit(tokenAddr, policy, amount);
        return _createAndDepositFor(tokenAddr, policy, amount);
    }

    function _createAndDeposit(address tokenAddr, ForfeitPolicy policy, uint256 amount) internal returns (uint256) {
        return core.createAndDeposit{value: tokenAddr == address(0) ? amount : 0}(
            tokenAddr, contractor, 0, 0, 0, address(0), 0, policy, amount
        );
    }

    function _createAndDepositFor(address tokenAddr, ForfeitPolicy policy, uint256 amount) internal returns (uint256) {
        return core.createAndDepositFor{value: tokenAddr == address(0) ? amount : 0}(
            client, tokenAddr, contractor, 0, 0, 0, address(0), 0, policy, amount
        );
    }

    function _funded(address tokenAddr, ForfeitPolicy policy, uint256 amount) internal returns (uint256 id) {
        id = _create(Entry.CreateAndDeposit, tokenAddr, policy, amount);
    }

    /// Disputes the order and moves the clock to the first second a forfeit is allowed.
    function _expireDispute(uint256 id) internal {
        _toDisputing(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
    }

    function _forfeit(uint256 id) internal {
        _expireDispute(id);
        vm.prank(thirdParty);
        core.timeoutForfeit(id);
    }

    function _coreTopics(Vm.Log[] memory logs) internal view returns (bytes32[] memory t) {
        uint256 n;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) n++;
        }
        t = new bytes32[](n);
        n = 0;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) t[n++] = logs[i].topics[0];
        }
    }

    function _tokenBalance(address tokenAddr) internal view returns (uint256) {
        return tokenAddr == address(0) ? address(core).balance : token.balanceOf(address(core));
    }

    // ------------------------------------------------------------------
    // creation: every entry, both assets, every input
    // ------------------------------------------------------------------

    /// Every create entry stores the resolved choice, emits ForfeitPolicySet(orderId, stored) as its last core event,
    /// and getOrder returns it before accept.
    function test_AllEntries_StoreAndEmitResolvedPolicy() public {
        for (uint256 e = 0; e < 4; e++) {
            for (uint256 a = 0; a < 2; a++) {
                for (uint8 p = 0; p < 3; p++) {
                    address tokenAddr = a == 0 ? address(0) : address(token);
                    Entry entry = Entry(e);
                    uint256 amount = (entry == Entry.CreateAndDeposit || entry == Entry.CreateAndDepositFor) ? 1 ether : 0;
                    vm.recordLogs();
                    uint256 id = _create(entry, tokenAddr, ForfeitPolicy(p), amount);
                    Vm.Log[] memory logs = vm.getRecordedLogs();

                    ForfeitPolicy want = _stored(ForfeitPolicy(p));
                    assertEq(uint8(core.getOrder(id).forfeitPolicy), uint8(want), "stored policy");
                    assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Initialized), "readable before accept");

                    bytes32[] memory t = _coreTopics(logs);
                    assertEq(t[t.length - 1], INESPEvents.ForfeitPolicySet.selector, "ForfeitPolicySet is last");
                    assertEq(t[0], INESPEvents.OrderCreated.selector, "OrderCreated is first");
                    Vm.Log memory last;
                    for (uint256 i = 0; i < logs.length; i++) {
                        if (logs[i].emitter == address(core)) last = logs[i];
                    }
                    assertEq(uint256(last.topics[1]), id, "event orderId");
                    assertEq(abi.decode(last.data, (uint8)), uint8(want), "event policy is the stored value");
                }
            }
        }
    }

    /// The direct entries keep OrderCreated (then EscrowDeposited) in front; the For entries keep #4's
    /// OrderCreated -> OrderCreatedFor adjacency. ForfeitPolicySet never sits between them.
    function test_EventOrder_PerEntry() public {
        bytes32 C = INESPEvents.OrderCreated.selector;
        bytes32 F = INESPEvents.OrderCreatedFor.selector;
        bytes32 D = INESPEvents.EscrowDeposited.selector;
        bytes32 P = INESPEvents.ForfeitPolicySet.selector;

        vm.recordLogs();
        _create(Entry.CreateOrder, address(0), ForfeitPolicy.Lock, 0);
        bytes32[] memory t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 2);
        assertEq(t[0], C);
        assertEq(t[1], P);

        vm.recordLogs();
        _create(Entry.CreateOrderFor, address(0), ForfeitPolicy.Lock, 0);
        t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 3);
        assertEq(t[0], C);
        assertEq(t[1], F);
        assertEq(t[2], P);

        vm.recordLogs();
        _create(Entry.CreateAndDeposit, address(0), ForfeitPolicy.Lock, 1 ether);
        t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 3);
        assertEq(t[0], C);
        assertEq(t[1], D);
        assertEq(t[2], P);

        vm.recordLogs();
        _create(Entry.CreateAndDepositFor, address(0), ForfeitPolicy.Lock, 1 ether);
        t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 4);
        assertEq(t[0], C);
        assertEq(t[1], F);
        assertEq(t[2], D);
        assertEq(t[3], P);
    }

    /// An on-behalf creator's input reaches the order unchanged: the client is the order's buyer, the policy is the input.
    function test_ForEntries_PassThroughChoice() public {
        uint256 a = _create(Entry.CreateOrderFor, address(token), ForfeitPolicy.Lock, 0);
        uint256 b = _create(Entry.CreateAndDepositFor, address(token), ForfeitPolicy.Donate, 1 ether);
        uint256 c = _create(Entry.CreateAndDepositFor, address(0), ForfeitPolicy.Default, 1 ether);
        assertEq(uint8(core.getOrder(a).forfeitPolicy), uint8(ForfeitPolicy.Lock));
        assertEq(uint8(core.getOrder(b).forfeitPolicy), uint8(ForfeitPolicy.Donate));
        assertEq(uint8(core.getOrder(c).forfeitPolicy), uint8(ForfeitPolicy.Donate));
        assertEq(core.getOrder(a).client, client);
        assertEq(core.getOrder(b).client, client);
    }

    /// The ABI decoder rejects a policy outside the enum on every entry; no order is created.
    function test_InvalidPolicy_Reverts() public {
        uint256 before = core.nextOrderId();
        bytes[4] memory calls = [
            abi.encodeWithSelector(core.createOrder.selector, address(0), contractor, 0, 0, 0, address(0), 0, uint8(3)),
            abi.encodeWithSelector(core.createOrderFor.selector, client, address(0), contractor, 0, 0, 0, address(0), 0, uint8(3)),
            abi.encodeWithSelector(core.createAndDeposit.selector, address(0), contractor, 0, 0, 0, address(0), 0, uint8(3), 1 ether),
            abi.encodeWithSelector(core.createAndDepositFor.selector, client, address(0), contractor, 0, 0, 0, address(0), 0, uint8(255), 1 ether)
        ];
        for (uint256 i = 0; i < 4; i++) {
            vm.prank(client);
            (bool ok,) = address(core).call{value: i >= 2 ? 1 ether : 0}(calls[i]);
            assertFalse(ok, "out-of-range policy accepted");
        }
        assertEq(core.nextOrderId(), before, "no order created");
    }

    /// getOrder keeps its first 13 fields in the pre-#8 order; forfeitPolicy is appended as the 14th word.
    function test_GetOrder_AppendsPolicyLast() public {
        uint256 id = _funded(address(token), ForfeitPolicy.Lock, 3 ether);
        (bool ok, bytes memory ret) = address(core).staticcall(abi.encodeCall(core.getOrder, (id)));
        assertTrue(ok);
        assertEq(ret.length, 14 * 32, "14 static words");
        bytes32[] memory w = new bytes32[](14);
        for (uint256 i = 0; i < 14; i++) {
            bytes32 x;
            assembly {
                x := mload(add(add(ret, 32), mul(i, 32)))
            }
            w[i] = x;
        }
        assertEq(address(uint160(uint256(w[0]))), client, "word 0 client");
        assertEq(address(uint160(uint256(w[1]))), contractor, "word 1 contractor");
        assertEq(address(uint160(uint256(w[2]))), address(token), "word 2 tokenAddr");
        assertEq(uint256(w[3]), uint256(OrderState.Initialized), "word 3 state");
        assertEq(uint256(w[6]), 3 ether, "word 6 escrow");
        assertEq(uint256(w[13]), uint256(ForfeitPolicy.Lock), "word 13 forfeitPolicy");
    }

    // ------------------------------------------------------------------
    // immutability across the lifecycle
    // ------------------------------------------------------------------

    function test_PolicyFixedThroughLifecycle() public {
        for (uint8 p = 1; p < 3; p++) {
            uint256 id = _funded(address(0), ForfeitPolicy(p), 2 ether);
            _toExecuting(id);
            assertEq(uint8(core.getOrder(id).forfeitPolicy), p);
            uint48 newDue = uint48(core.getOrder(id).dueSec + 1 days);
            vm.prank(client);
            core.extendDue(id, newDue);
            assertEq(uint8(core.getOrder(id).forfeitPolicy), p);
            vm.prank(contractor);
            core.markReady(id);
            assertEq(uint8(core.getOrder(id).forfeitPolicy), p);
            vm.prank(client);
            core.raiseDispute(id);
            assertEq(uint8(core.getOrder(id).forfeitPolicy), p);
            Order memory o = core.getOrder(id);
            vm.warp(uint256(o.disputeStart) + o.disSec);
            core.timeoutForfeit(id);
            assertEq(uint8(core.getOrder(id).forfeitPolicy), p, "terminal order keeps its policy");
        }
    }

    // ------------------------------------------------------------------
    // routing and isolation
    // ------------------------------------------------------------------

    function test_Forfeit_RoutesByPolicy_ETH_and_ERC20() public {
        for (uint256 a = 0; a < 2; a++) {
            address t = a == 0 ? address(0) : address(token);
            uint256 d = _funded(t, ForfeitPolicy.Default, 1 ether);
            uint256 n = _funded(t, ForfeitPolicy.Donate, 2 ether);
            uint256 l = _funded(t, ForfeitPolicy.Lock, 4 ether);

            // Forfeited keeps its pre-#8 fields for both destinations.
            _expireDispute(d);
            vm.expectEmit(true, true, true, true, address(core));
            emit INESPEvents.Forfeited(d, t, 1 ether);
            core.timeoutForfeit(d);
            _forfeit(n);
            _expireDispute(l);
            vm.expectEmit(true, true, true, true, address(core));
            emit INESPEvents.Forfeited(l, t, 4 ether);
            core.timeoutForfeit(l);

            assertEq(core.donationBalance(t), 3 ether, "Default + Donate to the pool");
            assertEq(core.lockedForfeitBalance(t), 4 ether, "Lock to the locked balance");
            for (uint256 i = 0; i < 3; i++) {
                uint256 id = i == 0 ? d : (i == 1 ? n : l);
                assertEq(core.getOrder(id).escrow, 0);
                assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Forfeited));
            }
            assertEq(core.withdrawableOf(t, client), 0, "no refund");
            assertEq(core.withdrawableOf(t, contractor), 0, "no payout");
        }
        // the two assets never mix
        assertEq(_tokenBalance(address(0)), 7 ether);
        assertEq(_tokenBalance(address(token)), 7 ether);
    }

    function test_Forfeit_NoDoubleForfeit_BothPolicies() public {
        for (uint8 p = 1; p < 3; p++) {
            uint256 id = _funded(address(0), ForfeitPolicy(p), 1 ether);
            _forfeit(id);
            uint256 don = core.donationBalance(address(0));
            uint256 lck = core.lockedForfeitBalance(address(0));
            vm.expectRevert(NESPCore.ErrInvalidState.selector);
            core.timeoutForfeit(id);
            assertEq(core.donationBalance(address(0)), don);
            assertEq(core.lockedForfeitBalance(address(0)), lck);
        }
    }

    /// The forfeit guards do not depend on the policy: before expiry and outside Disputing both choices revert alike,
    /// and both succeed at exactly disputeStart + disSec.
    function test_TimeoutGuards_SameForBothPolicies() public {
        for (uint8 p = 1; p < 3; p++) {
            uint256 id = _funded(address(0), ForfeitPolicy(p), 1 ether);
            vm.expectRevert(NESPCore.ErrInvalidState.selector);
            core.timeoutForfeit(id); // Initialized
            _toExecuting(id);
            vm.expectRevert(NESPCore.ErrInvalidState.selector);
            core.timeoutForfeit(id); // Executing
            vm.prank(client);
            core.raiseDispute(id);
            Order memory o = core.getOrder(id);
            vm.warp(uint256(o.disputeStart) + o.disSec - 1);
            vm.expectRevert(NESPCore.ErrInvalidState.selector);
            core.timeoutForfeit(id); // one second early
            vm.warp(uint256(o.disputeStart) + o.disSec);
            core.timeoutForfeit(id);
            assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Forfeited));
        }
    }

    // ------------------------------------------------------------------
    // donation pool vs locked balance
    // ------------------------------------------------------------------

    /// Donate 100 and Lock 200 in one token: governance withdraws at most 100; 200 stays in the contract for good.
    function test_Donate100_Lock200_WithdrawAtMost100() public {
        uint256 d = _funded(address(token), ForfeitPolicy.Donate, 100 ether);
        uint256 l = _funded(address(token), ForfeitPolicy.Lock, 200 ether);
        _forfeit(d);
        _forfeit(l);
        assertEq(core.donationBalance(address(token)), 100 ether);
        assertEq(core.lockedForfeitBalance(address(token)), 200 ether);

        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrInsufficientDonation.selector);
        core.withdrawDonation(address(token), sink, 100 ether + 1);

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.DonationWithdrawn(address(token), sink, 100 ether, governance);
        vm.prank(governance);
        core.withdrawDonation(address(token), sink, 100 ether);
        assertEq(token.balanceOf(sink), 100 ether);

        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrInsufficientDonation.selector);
        core.withdrawDonation(address(token), sink, 1);

        assertEq(core.donationBalance(address(token)), 0);
        assertEq(core.lockedForfeitBalance(address(token)), 200 ether, "locked stays");
        assertEq(token.balanceOf(address(core)), 200 ether, "the locked tokens stay in the contract");
    }

    function test_WithdrawDonation_OnlyGovernance() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Donate, 1 ether);
        _forfeit(id);
        address[4] memory others = [client, contractor, thirdParty, creator];
        for (uint256 i = 0; i < 4; i++) {
            vm.prank(others[i]);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.withdrawDonation(address(0), others[i], 1 ether);
        }
        assertEq(core.donationBalance(address(0)), 1 ether);
    }

    /// Assets sent outside every entry point are counted apart: they enter neither the donation pool nor the locked
    /// balance, and governance cannot withdraw them through withdrawDonation.
    function test_ExtraAssets_CountedApart() public {
        uint256 l = _funded(address(0), ForfeitPolicy.Lock, 5 ether);
        uint256 lt = _funded(address(token), ForfeitPolicy.Lock, 5 ether);
        _forfeit(l);
        _forfeit(lt);

        vm.prank(creator);
        (bool ok,) = address(core).call{value: 3 ether}("");
        assertTrue(ok, "receive() accepts ETH");
        vm.prank(creator);
        token.transfer(address(core), 3 ether);

        assertEq(core.donationBalance(address(0)), 0);
        assertEq(core.donationBalance(address(token)), 0);
        assertEq(core.lockedForfeitBalance(address(0)), 5 ether);
        assertEq(core.lockedForfeitBalance(address(token)), 5 ether);

        vm.startPrank(governance);
        vm.expectRevert(NESPCore.ErrInsufficientDonation.selector);
        core.withdrawDonation(address(0), sink, 1);
        vm.expectRevert(NESPCore.ErrInsufficientDonation.selector);
        core.withdrawDonation(address(token), sink, 1);
        vm.stopPrank();

        // INV.8: balance = escrow (0) + withdrawable (0) + donation (0) + locked (5) + extra (3)
        assertEq(address(core).balance, 8 ether);
        assertEq(token.balanceOf(address(core)), 8 ether);
    }

    // ------------------------------------------------------------------
    // differential: the non-forfeit paths do not depend on the policy
    // ------------------------------------------------------------------

    function _outcome(ForfeitPolicy p, uint256 path) internal returns (uint8 state, uint256 toClient, uint256 toContractor) {
        // fresh balances per run: use a clean snapshot
        uint256 snap = vm.snapshotState();
        uint256 id = _funded(address(token), p, 10 ether);
        if (path == 0) {
            vm.prank(client);
            core.cancelOrder(id);
        } else if (path == 1) {
            _toExecuting(id);
            vm.prank(client);
            core.approveReceipt(id);
        } else if (path == 2) {
            _toReviewing(id);
            Order memory o = core.getOrder(id);
            vm.warp(uint256(o.readyAt) + o.revSec);
            core.timeoutSettle(id);
        } else {
            _toExecuting(id);
            Order memory o = core.getOrder(id);
            vm.warp(uint256(o.startTime) + o.dueSec);
            vm.prank(client);
            core.cancelOrder(id);
        }
        state = uint8(core.getOrder(id).state);
        toClient = core.withdrawableOf(address(token), client);
        toContractor = core.withdrawableOf(address(token), contractor);
        assertEq(core.donationBalance(address(token)), 0);
        assertEq(core.lockedForfeitBalance(address(token)), 0);
        vm.revertToState(snap);
    }

    function test_Differential_NonForfeitPathsIgnorePolicy() public {
        for (uint256 path = 0; path < 4; path++) {
            (uint8 s0, uint256 c0, uint256 k0) = _outcome(ForfeitPolicy.Default, path);
            (uint8 s1, uint256 c1, uint256 k1) = _outcome(ForfeitPolicy.Donate, path);
            (uint8 s2, uint256 c2, uint256 k2) = _outcome(ForfeitPolicy.Lock, path);
            assertEq(s0, s1);
            assertEq(s0, s2);
            assertEq(c0, c1);
            assertEq(c0, c2);
            assertEq(k0, k1);
            assertEq(k0, k2);
        }
    }

    // ------------------------------------------------------------------
    // fuzz
    // ------------------------------------------------------------------

    function testFuzz_ForfeitRouting(uint8 rawPolicy, uint96 amount, bool erc20) public {
        ForfeitPolicy p = ForfeitPolicy(rawPolicy % 3);
        uint256 amt = bound(uint256(amount), 1, 100 ether);
        address t = erc20 ? address(token) : address(0);
        uint256 id = _funded(t, p, amt);
        uint256 balBefore = _tokenBalance(t);
        _forfeit(id);
        assertEq(_tokenBalance(t), balBefore, "nothing leaves the contract on forfeit");
        if (_stored(p) == ForfeitPolicy.Lock) {
            assertEq(core.lockedForfeitBalance(t), amt);
            assertEq(core.donationBalance(t), 0);
        } else {
            assertEq(core.donationBalance(t), amt);
            assertEq(core.lockedForfeitBalance(t), 0);
        }
        address other = erc20 ? address(0) : address(token);
        assertEq(core.donationBalance(other), 0, "other asset untouched");
        assertEq(core.lockedForfeitBalance(other), 0, "other asset untouched");
    }
}
