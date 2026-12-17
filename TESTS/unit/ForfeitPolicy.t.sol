// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";

/// Issues #8 and #11 (WP §2.6, §3.2 SIA4, §3.3 G.E1/G.E13, §4.3 INV.8, §6.1, §6.2): each order holds where a
/// timeoutForfeit sends its escrow. Donate goes to the per-token donation pool that governance can withdraw; Lock goes
/// to a per-token locked balance that nothing withdraws. Every order starts as Donate; while it is Initialized only its
/// client can switch it either way with setForfeitPolicy; leaving Initialized freezes it.
contract ForfeitPolicyTest is BaseTest {
    /// Issue #9 leaves two creation entries; the client is the calling wallet on both.
    enum Entry {
        CreateOrder,
        CreateAndDeposit
    }

    address internal sink;

    function setUp() public override {
        super.setUp();
        sink = makeAddr("sink");
    }

    // ------------------------------------------------------------------
    // helpers
    // ------------------------------------------------------------------

    function _create(Entry e, address tokenAddr, uint256 amount) internal returns (uint256) {
        if (tokenAddr != address(0) && amount > 0) {
            vm.prank(client);
            token.approve(address(core), amount);
        }
        vm.prank(client);
        if (e == Entry.CreateOrder) return core.createOrder(tokenAddr, contractor, 0, 0, 0, address(0), 0);
        return core.createAndDeposit{value: tokenAddr == address(0) ? amount : 0}(
            tokenAddr, contractor, 0, 0, 0, address(0), 0, amount
        );
    }

    function _set(uint256 id, ForfeitPolicy p) internal {
        vm.prank(client);
        core.setForfeitPolicy(id, p);
    }

    /// A funded order whose client chose `policy` before acceptance (Donate needs no call).
    function _funded(address tokenAddr, ForfeitPolicy policy, uint256 amount) internal returns (uint256 id) {
        id = _create(Entry.CreateAndDeposit, tokenAddr, amount);
        if (policy == ForfeitPolicy.Lock) _set(id, ForfeitPolicy.Lock);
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

    function _policy(uint256 id) internal view returns (uint8) {
        return uint8(core.getOrder(id).forfeitPolicy);
    }

    // ------------------------------------------------------------------
    // creation: both entries, both assets, default Donate
    // ------------------------------------------------------------------

    /// Both create entries store Donate, emit ForfeitPolicySet(orderId, Donate) as their last core event, and
    /// getOrder returns it before accept. The calls carry no policy argument.
    function test_AllEntries_StoreDonateAndEmitIt() public {
        for (uint256 e = 0; e < 2; e++) {
            for (uint256 a = 0; a < 2; a++) {
                address tokenAddr = a == 0 ? address(0) : address(token);
                Entry entry = Entry(e);
                vm.recordLogs();
                uint256 id = _create(entry, tokenAddr, entry == Entry.CreateAndDeposit ? 1 ether : 0);
                Vm.Log[] memory logs = vm.getRecordedLogs();

                assertEq(_policy(id), uint8(ForfeitPolicy.Donate), "stored policy");
                assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Initialized), "readable before accept");
                assertEq(core.donationBalance(tokenAddr), 0, "creation moves nothing into the pool");
                assertEq(core.lockedForfeitBalance(tokenAddr), 0, "creation moves nothing into the lock");

                bytes32[] memory t = _coreTopics(logs);
                assertEq(t[t.length - 1], INESPEvents.ForfeitPolicySet.selector, "ForfeitPolicySet is last");
                assertEq(t[0], INESPEvents.OrderCreated.selector, "OrderCreated is first");
                Vm.Log memory last;
                for (uint256 i = 0; i < logs.length; i++) {
                    if (logs[i].emitter == address(core)) last = logs[i];
                }
                assertEq(uint256(last.topics[1]), id, "event orderId");
                assertEq(abi.decode(last.data, (uint8)), uint8(ForfeitPolicy.Donate), "event policy is Donate");
            }
        }
    }

    /// Both entries keep OrderCreated (then EscrowDeposited) in front; ForfeitPolicySet comes last.
    function test_EventOrder_PerEntry() public {
        bytes32 C = INESPEvents.OrderCreated.selector;
        bytes32 D = INESPEvents.EscrowDeposited.selector;
        bytes32 P = INESPEvents.ForfeitPolicySet.selector;

        vm.recordLogs();
        _create(Entry.CreateOrder, address(0), 0);
        bytes32[] memory t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 2);
        assertEq(t[0], C);
        assertEq(t[1], P);

        vm.recordLogs();
        _create(Entry.CreateAndDeposit, address(0), 1 ether);
        t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 3);
        assertEq(t[0], C);
        assertEq(t[1], D);
        assertEq(t[2], P);
    }

    /// The #8 creation signatures that carried a policy argument are gone: calls to them revert and create nothing.
    /// The current selectors equal the pre-#8 ones, which is why WP CHG-2026-12-09 picks the ABI by deployment.
    function test_PolicyArgumentCreateSelectors_Revert() public {
        bytes4 oldCreate = bytes4(keccak256("createOrder(address,address,uint48,uint48,uint48,address,uint16,uint8)"));
        bytes4 oldCad =
            bytes4(keccak256("createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint8,uint256)"));
        assertEq(core.createOrder.selector, bytes4(keccak256("createOrder(address,address,uint48,uint48,uint48,address,uint16)")));
        assertEq(
            core.createAndDeposit.selector,
            bytes4(keccak256("createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint256)"))
        );
        uint256 before = core.nextOrderId();
        vm.startPrank(client);
        (bool ok,) = address(core).call(abi.encodeWithSelector(oldCreate, address(0), contractor, 0, 0, 0, address(0), 0, uint8(2)));
        assertFalse(ok, "old createOrder accepted");
        (ok,) = address(core).call{value: 1 ether}(
            abi.encodeWithSelector(oldCad, address(0), contractor, 0, 0, 0, address(0), 0, uint8(2), 1 ether)
        );
        assertFalse(ok, "old createAndDeposit accepted");
        vm.stopPrank();
        assertEq(core.nextOrderId(), before, "no order created");
    }

    /// getOrder keeps its 14 static words; forfeitPolicy is the 14th and reflects a pre-acceptance change.
    function test_GetOrder_PolicyIsWord13() public {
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
        assertEq(uint8(core.getOrder(999).forfeitPolicy), 0, "an unknown order reads 0");
    }

    // ------------------------------------------------------------------
    // setForfeitPolicy: who, when, what
    // ------------------------------------------------------------------

    /// The client switches either way, any number of times, on both entries and both assets, funded or not; each
    /// call emits ForfeitPolicySet with the new value, also when the value does not change.
    function test_Setter_ClientSwitchesBothWays_FundedAndUnfunded() public {
        ForfeitPolicy[5] memory seq =
            [ForfeitPolicy.Lock, ForfeitPolicy.Donate, ForfeitPolicy.Lock, ForfeitPolicy.Lock, ForfeitPolicy.Donate];
        for (uint256 e = 0; e < 2; e++) {
            for (uint256 a = 0; a < 2; a++) {
                address tokenAddr = a == 0 ? address(0) : address(token);
                uint256 id = _create(Entry(e), tokenAddr, e == 1 ? 2 ether : 0);
                if (e == 0) assertEq(core.getOrder(id).escrow, 0, "unfunded");
                else assertEq(core.getOrder(id).escrow, 2 ether, "funded");
                for (uint256 i = 0; i < seq.length; i++) {
                    vm.expectEmit(true, true, true, true, address(core));
                    emit INESPEvents.ForfeitPolicySet(id, seq[i]);
                    _set(id, seq[i]);
                    assertEq(_policy(id), uint8(seq[i]), "getOrder reads the new value");
                    assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Initialized), "state unchanged");
                }
            }
        }
    }

    /// Nobody but the client can change it: contractor, outsider, governance, and anyone on an unknown order.
    function test_Setter_OnlyClient() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Donate, 1 ether);
        address[3] memory others = [contractor, thirdParty, governance];
        for (uint256 i = 0; i < 3; i++) {
            for (uint8 p = 1; p < 3; p++) {
                vm.prank(others[i]);
                vm.expectRevert(NESPCore.ErrUnauthorized.selector);
                core.setForfeitPolicy(id, ForfeitPolicy(p));
            }
        }
        assertEq(_policy(id), uint8(ForfeitPolicy.Donate), "unchanged");

        uint256[3] memory unknown = [uint256(0), core.nextOrderId(), type(uint256).max];
        for (uint256 i = 0; i < 3; i++) {
            vm.prank(client);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.setForfeitPolicy(unknown[i], ForfeitPolicy.Lock);
        }
    }

    /// Default and values outside the enum are rejected; the order keeps its value.
    function test_Setter_RejectsDefaultAndOutOfRange() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Lock, 1 ether);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setForfeitPolicy(id, ForfeitPolicy.Default);
        uint8[2] memory bad = [uint8(3), uint8(255)];
        for (uint256 i = 0; i < 2; i++) {
            vm.prank(client);
            (bool ok,) = address(core).call(abi.encodeWithSelector(core.setForfeitPolicy.selector, id, bad[i]));
            assertFalse(ok, "out-of-range policy accepted");
        }
        assertEq(_policy(id), uint8(ForfeitPolicy.Lock), "unchanged");
    }

    /// Outside Initialized the client cannot change it either: Executing, Reviewing, Disputing, and every terminal
    /// state, including an order cancelled straight from Initialized. The value stays what it was at acceptance.
    function test_Setter_RevertsOutsideInitialized() public {
        for (uint8 p = 1; p < 3; p++) {
            ForfeitPolicy keep = ForfeitPolicy(p);
            ForfeitPolicy other = p == 1 ? ForfeitPolicy.Lock : ForfeitPolicy.Donate;

            // cancelled from Initialized
            uint256 c = _funded(address(0), keep, 1 ether);
            vm.prank(contractor);
            core.cancelOrder(c, 1 ether);
            vm.prank(client);
            vm.expectRevert(NESPCore.ErrInvalidState.selector);
            core.setForfeitPolicy(c, other);
            assertEq(_policy(c), p);

            // through the lifecycle to Forfeited
            uint256 id = _funded(address(0), keep, 1 ether);
            _toExecuting(id);
            _expectFrozen(id, other, p);
            vm.prank(contractor);
            core.markReady(id);
            _expectFrozen(id, other, p);
            vm.prank(client);
            core.raiseDispute(id);
            _expectFrozen(id, other, p);
            Order memory o = core.getOrder(id);
            vm.warp(uint256(o.disputeStart) + o.disSec);
            core.timeoutForfeit(id);
            _expectFrozen(id, other, p);

            // Settled and Cancelled from Executing
            uint256 s = _funded(address(0), keep, 1 ether);
            _toExecuting(s);
            uint256 expectedE1 = core.getOrder(s).escrow;
            vm.prank(client);
            core.settle(s, expectedE1);
            _expectFrozen(s, other, p);
            uint256 x = _funded(address(0), keep, 1 ether);
            _toExecuting(x);
            vm.prank(contractor);
            core.cancelOrder(x, 1 ether);
            _expectFrozen(x, other, p);
        }
    }

    /// The checks run in the order SIA4 lists them: state, then caller, then the value. So a non-client on an order
    /// outside Initialized gets ErrInvalidState, and a non-client passing Default on an Initialized order gets
    /// ErrUnauthorized.
    function test_Setter_ChecksStateThenCallerThenValue() public {
        address[3] memory others = [contractor, thirdParty, governance];
        uint256 init = _funded(address(0), ForfeitPolicy.Donate, 1 ether);
        uint256 exec = _funded(address(0), ForfeitPolicy.Lock, 1 ether);
        _toExecuting(exec);
        uint256 cancelled = _funded(address(0), ForfeitPolicy.Lock, 1 ether);
        vm.prank(contractor);
        core.cancelOrder(cancelled, 1 ether);
        for (uint256 i = 0; i < 3; i++) {
            for (uint8 p = 0; p < 3; p++) {
                vm.prank(others[i]);
                vm.expectRevert(NESPCore.ErrInvalidState.selector);
                core.setForfeitPolicy(exec, ForfeitPolicy(p));
                vm.prank(others[i]);
                vm.expectRevert(NESPCore.ErrInvalidState.selector);
                core.setForfeitPolicy(cancelled, ForfeitPolicy(p));
            }
            vm.prank(others[i]);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.setForfeitPolicy(init, ForfeitPolicy.Default);
        }
        assertEq(_policy(init), uint8(ForfeitPolicy.Donate), "initialized unchanged");
        assertEq(_policy(exec), uint8(ForfeitPolicy.Lock), "executing unchanged");
        assertEq(_policy(cancelled), uint8(ForfeitPolicy.Lock), "cancelled unchanged");
    }

    function _expectFrozen(uint256 id, ForfeitPolicy attempt, uint8 want) internal {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setForfeitPolicy(id, attempt);
        assertEq(_policy(id), want, "frozen value");
    }

    /// A change moves no funds: escrow, every withdrawable balance, both pools and the contract's balances stay put,
    /// and the only log is ForfeitPolicySet.
    function test_Setter_MovesNoFunds() public {
        for (uint256 a = 0; a < 2; a++) {
            address t = a == 0 ? address(0) : address(token);
            uint256 earlier = _funded(t, ForfeitPolicy.Lock, 4 ether);
            _forfeit(earlier); // non-zero locked balance before the change
            uint256 earlierD = _funded(t, ForfeitPolicy.Donate, 2 ether);
            _forfeit(earlierD); // non-zero donation balance before the change
            uint256 id = _funded(t, ForfeitPolicy.Donate, 3 ether);

            uint256 esc = core.getOrder(id).escrow;
            uint256 don = core.donationBalance(t);
            uint256 lck = core.lockedForfeitBalance(t);
            uint256 bal = _tokenBalance(t);
            uint256 wc = core.withdrawableOf(t, client);
            uint256 wk = core.withdrawableOf(t, contractor);
            uint256 clientEth = client.balance;
            uint256 clientTok = token.balanceOf(client);

            vm.recordLogs();
            _set(id, ForfeitPolicy.Lock);
            _set(id, ForfeitPolicy.Donate);
            _set(id, ForfeitPolicy.Lock);
            Vm.Log[] memory logs = vm.getRecordedLogs();
            assertEq(logs.length, 3, "three logs only");
            for (uint256 i = 0; i < logs.length; i++) {
                assertEq(logs[i].emitter, address(core));
                assertEq(logs[i].topics[0], INESPEvents.ForfeitPolicySet.selector);
            }

            assertEq(core.getOrder(id).escrow, esc, "escrow");
            assertEq(core.donationBalance(t), don, "donation pool");
            assertEq(core.lockedForfeitBalance(t), lck, "locked total");
            assertEq(_tokenBalance(t), bal, "contract balance");
            assertEq(core.withdrawableOf(t, client), wc, "client withdrawable");
            assertEq(core.withdrawableOf(t, contractor), wk, "contractor withdrawable");
            assertEq(client.balance, clientEth, "client ETH");
            assertEq(token.balanceOf(client), clientTok, "client tokens");
        }
    }

    /// The restricted pause blocks new orders and deposits only; an existing Initialized order can still change.
    function test_Setter_AllowedWhilePaused() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Donate, 1 ether);
        vm.prank(governance);
        core.schedulePause(true);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
        assertTrue(core.paused());

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, address(0), 0);

        _set(id, ForfeitPolicy.Lock);
        assertEq(_policy(id), uint8(ForfeitPolicy.Lock));
        _set(id, ForfeitPolicy.Donate);
        assertEq(_policy(id), uint8(ForfeitPolicy.Donate));
    }

    // ------------------------------------------------------------------
    // the two transaction orders around acceptance (issue #11)
    // ------------------------------------------------------------------

    /// The contractor reads Lock, the client's change to Donate executes first, then the accept: the accept succeeds
    /// and freezes Donate. This order is allowed (WP §2.6, CHG-2026-12-09); a later forfeit goes to the pool.
    function test_Ordering_ChangeBeforeAccept_FreezesChangedValue() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Lock, 5 ether);
        assertEq(_policy(id), uint8(ForfeitPolicy.Lock), "contractor reads Lock");

        _set(id, ForfeitPolicy.Donate); // executes before the accept

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.Accepted(id, 5 ether);
        vm.prank(contractor);
        core.acceptOrder(id); // no expected value: it does not revert
        assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Executing));
        assertEq(_policy(id), uint8(ForfeitPolicy.Donate), "frozen at the value current when the accept ran");

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setForfeitPolicy(id, ForfeitPolicy.Lock);

        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        core.timeoutForfeit(id);
        assertEq(core.donationBalance(address(0)), 5 ether, "routed by the frozen value");
        assertEq(core.lockedForfeitBalance(address(0)), 0);
    }

    /// The reverse order: the accept executes first and freezes Lock, so the client's change reverts and the forfeit
    /// goes to the locked balance.
    function test_Ordering_ChangeAfterAccept_Reverts() public {
        uint256 id = _funded(address(0), ForfeitPolicy.Lock, 5 ether);
        vm.prank(contractor);
        core.acceptOrder(id);

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.setForfeitPolicy(id, ForfeitPolicy.Donate);
        assertEq(_policy(id), uint8(ForfeitPolicy.Lock));

        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        Order memory o = core.getOrder(id);
        vm.warp(uint256(o.disputeStart) + o.disSec);
        core.timeoutForfeit(id);
        assertEq(core.lockedForfeitBalance(address(0)), 5 ether);
        assertEq(core.donationBalance(address(0)), 0);
    }

    /// acceptOrder keeps its one-argument ABI; no variant takes an expected policy.
    function test_AcceptOrder_TakesNoExpectedPolicy() public {
        assertEq(core.acceptOrder.selector, bytes4(keccak256("acceptOrder(uint256)")));
        uint256 id = _funded(address(0), ForfeitPolicy.Lock, 1 ether);
        vm.prank(contractor);
        (bool ok,) = address(core).call(abi.encodeWithSignature("acceptOrder(uint256,uint8)", id, uint8(2)));
        assertFalse(ok, "an expected-policy accept exists");
        assertEq(uint8(core.getOrder(id).state), uint8(OrderState.Initialized));
    }

    /// The effective value is the last ForfeitPolicySet before Accepted, and none follows Accepted.
    function test_LastPolicyEventBeforeAccepted_IsEffective() public {
        vm.recordLogs();
        uint256 id = _funded(address(0), ForfeitPolicy.Lock, 1 ether);
        _set(id, ForfeitPolicy.Donate);
        _set(id, ForfeitPolicy.Lock);
        vm.prank(contractor);
        core.acceptOrder(id);
        vm.prank(contractor);
        core.markReady(id);
        vm.prank(client);
        core.raiseDispute(id);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        uint8 last;
        bool accepted;
        uint256 n;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter != address(core)) continue;
            if (logs[i].topics[0] == INESPEvents.Accepted.selector) accepted = true;
            if (logs[i].topics[0] == INESPEvents.ForfeitPolicySet.selector) {
                assertFalse(accepted, "ForfeitPolicySet after Accepted");
                last = abi.decode(logs[i].data, (uint8));
                n++;
            }
        }
        assertEq(n, 4, "created Donate, then Lock, Donate, Lock");
        assertEq(last, _policy(id), "last event equals the frozen value");
        assertEq(last, uint8(ForfeitPolicy.Lock));
    }

    // ------------------------------------------------------------------
    // routing and isolation (issue #8, kept)
    // ------------------------------------------------------------------

    function test_Forfeit_RoutesByPolicy_ETH_and_ERC20() public {
        for (uint256 a = 0; a < 2; a++) {
            address t = a == 0 ? address(0) : address(token);
            uint256 d = _funded(t, ForfeitPolicy.Donate, 1 ether); // default, never set
            uint256 n = _funded(t, ForfeitPolicy.Lock, 2 ether);
            _set(n, ForfeitPolicy.Donate); // set back to Donate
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

            assertEq(core.donationBalance(t), 3 ether, "Donate orders to the pool");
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
            vm.prank(contractor);
            core.markReady(id);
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
    // donation pool vs locked balance (issue #8, kept)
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
        address[3] memory others = [client, contractor, thirdParty];
        for (uint256 i = 0; i < 3; i++) {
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

        vm.prank(thirdParty);
        (bool ok,) = address(core).call{value: 3 ether}("");
        assertTrue(ok, "receive() accepts ETH");
        vm.prank(thirdParty);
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
    // differential: the non-forfeit paths do not depend on the policy or on changing it
    // ------------------------------------------------------------------

    /// variant 0: Donate never set; 1: Lock; 2: Lock then set back to Donate.
    function _outcome(uint256 variant, uint256 path) internal returns (uint8 state, uint256 toClient, uint256 toContractor) {
        uint256 snap = vm.snapshotState();
        uint256 id = _funded(address(token), variant == 0 ? ForfeitPolicy.Donate : ForfeitPolicy.Lock, 10 ether);
        if (variant == 2) _set(id, ForfeitPolicy.Donate);
        if (path == 0) {
            vm.prank(client);
            core.cancelOrder(id, 10 ether);
        } else if (path == 1) {
            _toExecuting(id);
            uint256 expectedE2 = core.getOrder(id).escrow;
            vm.prank(client);
            core.settle(id, expectedE2);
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
            core.cancelOrder(id, 10 ether);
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
            (uint8 s0, uint256 c0, uint256 k0) = _outcome(0, path);
            (uint8 s1, uint256 c1, uint256 k1) = _outcome(1, path);
            (uint8 s2, uint256 c2, uint256 k2) = _outcome(2, path);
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

    /// Any sequence of client changes before acceptance: the forfeit follows the last one, the other account and the
    /// other asset stay untouched, and nothing leaves the contract.
    function testFuzz_ForfeitFollowsLastChange(uint8 changes, uint256 bits, uint96 amount, bool erc20) public {
        uint256 amt = bound(uint256(amount), 1, 100 ether);
        address t = erc20 ? address(token) : address(0);
        uint256 id = _funded(t, ForfeitPolicy.Donate, amt);
        ForfeitPolicy last = ForfeitPolicy.Donate;
        uint256 n = bound(uint256(changes), 0, 8);
        for (uint256 i = 0; i < n; i++) {
            last = (bits >> i) & 1 == 1 ? ForfeitPolicy.Lock : ForfeitPolicy.Donate;
            _set(id, last);
        }
        uint256 balBefore = _tokenBalance(t);
        _forfeit(id);
        assertEq(_tokenBalance(t), balBefore, "nothing leaves the contract on forfeit");
        if (last == ForfeitPolicy.Lock) {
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
