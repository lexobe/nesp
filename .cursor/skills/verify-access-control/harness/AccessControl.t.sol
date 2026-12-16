// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "core/Types.sol";

/// @notice Who may call each entry on this branch.
///         Pre-acceptance funding and public timeouts are permissionless.
///         Only a client-funded increase authorizes contractor collection.
contract AccessControlSkillTest is NESPHarness {
    function _revert(address who, bytes memory data, bytes4 selector) internal {
        vm.prank(who);
        (bool ok, bytes memory ret) = address(core).call(data);
        assertFalse(ok);
        assertGe(ret.length, 4);
        assertEq(bytes4(ret), selector);
    }

    function test_create_is_open_and_rejects_self_dealing() public {
        vm.prank(stranger);
        uint256 id = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        assertEq(core.getOrder(id).client, stranger);
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createOrder(address(0), client, DUE, REV, DIS, address(0), 0);
        vm.prank(client);
        id = core.createOrder(address(0), address(0), DUE, REV, DIS, address(0), 0);
        assertEq(core.getOrder(id).contractor, address(0));
        _revert(contractor, abi.encodeCall(core.acceptOrder, (id)), NESPCore.ErrUnauthorized.selector);
    }

    function test_contractor_setter_uses_current_client_and_wallet() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        bytes memory change = abi.encodeCall(core.setContractor, (id, stranger));
        _revert(contractor, change, NESPCore.ErrUnauthorized.selector);
        _revert(stranger, change, NESPCore.ErrUnauthorized.selector);
        _revert(governance, change, NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeCall(core.setContractor, (id + 1000, stranger)), NESPCore.ErrOrderNotFound.selector);
        _revert(client, abi.encodeCall(core.setContractor, (id, client)), NESPCore.ErrSelfDealing.selector);
        vm.prank(client);
        core.setContractor(id, stranger);
        _revert(contractor, abi.encodeCall(core.acceptOrder, (id)), NESPCore.ErrUnauthorized.selector);
        _revert(contractor, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        vm.prank(stranger);
        core.acceptOrder(id);
        _revert(client, change, NESPCore.ErrInvalidState.selector);
        assertEq(core.getOrder(id).contractor, stranger);
        assertEq(core.getOrder(id).escrow, ONE);
    }

    function test_deposit_is_permissionless_and_does_not_change_parties() public {
        uint256 id = _ethOrder();
        vm.prank(stranger);
        core.depositEscrow{value: ONE}(id, ONE);
        Order memory order = core.getOrder(id);
        assertEq(order.escrow, ONE);
        assertEq(order.client, client);
        assertEq(order.contractor, contractor);
        assertEq(uint256(order.state), uint256(OrderState.Initialized));
        vm.prank(contractor);
        core.depositEscrow{value: 2}(id, 2);
        assertEq(core.getOrder(id).escrow, ONE + 2);
        assertEq(core.getOrder(id).client, client);
    }

    function test_party_gates_on_live_orders() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _revert(client, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(governance, abi.encodeWithSignature("acceptOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        vm.prank(contractor);
        core.acceptOrder(id);

        _revert(client, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(contractor, abi.encodeCall(core.settle, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeCall(core.raiseDispute, (id)), NESPCore.ErrInvalidState.selector);
        _revert(stranger, abi.encodeWithSignature("depositEscrow(uint256,uint256,uint256)", id, ONE, 1), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeCall(core.decreaseAmount, (id, ONE, 1)), NESPCore.ErrUnauthorized.selector);
        vm.prank(contractor);
        core.markReady(id);
        _revert(stranger, abi.encodeCall(core.raiseDispute, (id)), NESPCore.ErrUnauthorized.selector);
        _revert(contractor, abi.encodeCall(core.raiseDispute, (id)), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        vm.prank(client);
        core.settle(id, ONE);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
    }

    /// WP §3.2 SIA4 (issue #11): only the client changes the forfeit policy, and only while Initialized.
    function test_forfeit_policy_setter_is_client_only_while_initialized() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        bytes memory toLock = abi.encodeWithSignature("setForfeitPolicy(uint256,uint8)", id, uint8(ForfeitPolicy.Lock));
        _revert(contractor, toLock, NESPCore.ErrUnauthorized.selector);
        _revert(stranger, toLock, NESPCore.ErrUnauthorized.selector);
        _revert(governance, toLock, NESPCore.ErrUnauthorized.selector);
        _revert(
            client,
            abi.encodeWithSignature("setForfeitPolicy(uint256,uint8)", id + 1000, uint8(ForfeitPolicy.Lock)),
            NESPCore.ErrUnauthorized.selector
        );
        vm.prank(client);
        core.setForfeitPolicy(id, ForfeitPolicy.Lock);
        assertEq(uint256(core.getOrder(id).forfeitPolicy), uint256(ForfeitPolicy.Lock));
        _accept(id);
        _revert(
            client,
            abi.encodeWithSignature("setForfeitPolicy(uint256,uint8)", id, uint8(ForfeitPolicy.Donate)),
            NESPCore.ErrInvalidState.selector
        );
        assertEq(uint256(core.getOrder(id).forfeitPolicy), uint256(ForfeitPolicy.Lock));
    }

    function test_timeouts_are_permissionless_and_dispute_payment_is_direct() public {
        uint256 settleId = _ethOrder();
        _depositEth(settleId, ONE);
        _toReviewing(settleId);
        vm.warp(core.getOrder(settleId).readyAt + REV);
        vm.prank(stranger);
        core.timeoutSettle(settleId);
        assertEq(uint256(core.getOrder(settleId).state), uint256(OrderState.Settled));

        uint256 forfeitId = _ethOrder();
        _depositEth(forfeitId, ONE);
        _toDisputing(forfeitId);
        vm.warp(core.getOrder(forfeitId).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(forfeitId);
        assertEq(uint256(core.getOrder(forfeitId).state), uint256(OrderState.Forfeited));

        uint256 disputed = _ethOrder();
        _depositEth(disputed, ONE);
        _toDisputing(disputed);
        vm.prank(contractor);
        core.decreaseAmount(disputed, ONE, ONE / 2);
        bytes memory pay = abi.encodeCall(core.settle, (disputed, ONE / 2));
        _revert(stranger, pay, NESPCore.ErrUnauthorized.selector);
        _revert(contractor, pay, NESPCore.ErrUnauthorized.selector);
        vm.prank(client);
        core.settle(disputed, ONE / 2);
        assertEq(uint256(core.getOrder(disputed).state), uint256(OrderState.Settled));
        assertEq(core.withdrawableOf(address(0), contractor), ONE + ONE / 2);
    }

    function test_extensions_are_party_gated() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        _revert(contractor, abi.encodeWithSignature("extendDue(uint256,uint48)", id, uint48(DUE + 1)), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("extendDue(uint256,uint48)", id, uint48(DUE + 1)), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeWithSignature("extendReview(uint256,uint48)", id, uint48(REV + 1)), NESPCore.ErrUnauthorized.selector);
        vm.prank(client);
        core.extendDue(id, DUE + 1);
        vm.prank(contractor);
        core.extendReview(id, REV + 1);
        assertEq(core.getOrder(id).dueSec, DUE + 1);
        assertEq(core.getOrder(id).revSec, REV + 1);
        assertEq(core.getOrder(id).disSec, DIS);
    }

    function test_governance_is_two_step_and_pause_is_timelocked() public {
        _revert(client, abi.encodeWithSignature("setGovernance(address)", stranger), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeWithSignature("setFeeValidator(address)", address(0)), NESPCore.ErrUnauthorized.selector);
        _revert(
            client,
            abi.encodeWithSignature("withdrawDonation(address,address,uint256)", address(0), client, 1),
            NESPCore.ErrUnauthorized.selector
        );
        _revert(client, abi.encodeWithSignature("schedulePause(bool)", true), NESPCore.ErrUnauthorized.selector);
        _revert(client, abi.encodeWithSignature("cancelPause()"), NESPCore.ErrUnauthorized.selector);
        vm.prank(governance);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.setGovernance(address(0));

        address next = makeAddr("nextGovernance");
        vm.prank(governance);
        core.setGovernance(next);
        assertEq(core.governance(), governance);
        assertEq(core.pendingGovernance(), next);
        _revert(stranger, abi.encodeWithSignature("acceptGovernance()"), NESPCore.ErrUnauthorized.selector);
        vm.prank(next);
        core.acceptGovernance();
        assertEq(core.governance(), next);
        assertEq(core.pendingGovernance(), address(0));
        _revert(governance, abi.encodeWithSignature("setFeeValidator(address)", address(0)), NESPCore.ErrUnauthorized.selector);
        vm.prank(next);
        core.setFeeValidator(address(0));
        assertEq(core.feeValidator(), address(0));

        vm.prank(next);
        core.schedulePause(true);
        vm.expectRevert(NESPCore.ErrTimelockNotReady.selector);
        core.executePause();
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
        assertTrue(core.paused());
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        uint256 existing = 0;
        // The create above reverted, so open an order only after unpausing.
        vm.prank(next);
        core.schedulePause(false);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
        assertFalse(core.paused());
        vm.prank(client);
        existing = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        vm.prank(next);
        core.schedulePause(true);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.depositEscrow{value: 1}(existing, 1);
    }

    function test_withdraw_pays_only_the_credited_account() public {
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _accept(id);
        vm.prank(client);
        core.settle(id, ONE);
        vm.prank(stranger);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
        uint256 before = contractor.balance;
        vm.prank(contractor);
        core.withdraw(address(0));
        assertEq(contractor.balance, before + ONE);
        assertEq(core.withdrawableOf(address(0), contractor), 0);
    }

    function test_cancel_checks_current_amount_for_all_eligible_callers() public {
        uint256 id = _ethOrder();
        _depositEth(id, 100);
        _stale(id, client, 99);
        _stale(id, contractor, 101);
        _accept(id);
        _stale(id, contractor, 99);
        uint256 beforeExpiry = vm.snapshotState();
        vm.warp(core.getOrder(id).startTime + DUE);
        _stale(id, contractor, 99);
        _stale(id, client, 101);
        assertTrue(vm.revertToStateAndDelete(beforeExpiry));
        _ready(id);
        _stale(id, contractor, 0);
        _dispute(id);
        bytes memory cancel = abi.encodeCall(core.cancelOrder, (id, 100));
        _revert(client, cancel, NESPCore.ErrUnauthorized.selector);
        _revert(stranger, cancel, NESPCore.ErrUnauthorized.selector);
        _revert(governance, cancel, NESPCore.ErrUnauthorized.selector);
        vm.prank(contractor);
        core.decreaseAmount(id, 100, 60);
        _stale(id, contractor, 100);
        vm.prank(client);
        core.depositEscrow{value: 40}(id, 60, 40);
        assertTrue(core.contractorCanSettle(id));
        _stale(id, contractor, 60);
        vm.prank(contractor);
        core.cancelOrder(id, 100);
        assertFalse(core.contractorCanSettle(id));
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Cancelled));
        assertEq(core.withdrawableOf(address(0), client), 140);
    }

    function _stale(uint256 id, address who, uint256 expected) internal {
        Order memory beforeOrder = core.getOrder(id);
        bool right = core.contractorCanSettle(id);
        uint256 credit = core.withdrawableOf(address(0), client);
        vm.recordLogs();
        _revert(who, abi.encodeCall(core.cancelOrder, (id, expected)), NESPCore.ErrInvalidAmount.selector);
        assertEq(vm.getRecordedLogs().length, 0);
        assertEq(abi.encode(core.getOrder(id)), abi.encode(beforeOrder));
        assertEq(core.contractorCanSettle(id), right);
        assertEq(core.withdrawableOf(address(0), client), credit);
    }

    function test_unassigned_client_can_cancel_gifts_but_no_outside_role_is_seller() public {
        vm.prank(client);
        uint256 id = core.createOrder(address(0), address(0), DUE, REV, DIS, stranger, 500);
        vm.prank(stranger);
        core.depositEscrow{value: ONE}(id, ONE);
        _revert(stranger, abi.encodeCall(core.cancelOrder, (id, ONE)), NESPCore.ErrUnauthorized.selector);
        vm.prank(client);
        core.cancelOrder(id, ONE);
        assertEq(core.withdrawableOf(address(0), client), ONE);
        assertEq(core.withdrawableOf(address(0), stranger), 0);
    }
}
