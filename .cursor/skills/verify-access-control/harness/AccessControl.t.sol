// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "core/Types.sol";

/// @notice Who may call each entry on this branch.
///         Pause is timelocked and governance transfers in two steps. Deposit, timeoutSettle,
///         and timeoutForfeit are permissionless. settleWithSigs is a relayer
///         entry: authorization is the two signatures, not msg.sender.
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
        _revert(contractor, abi.encodeCall(core.cancelOrder, (id)), NESPCore.ErrUnauthorized.selector);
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
        _revert(stranger, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        vm.prank(contractor);
        core.acceptOrder(id);

        _revert(client, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("markReady(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(contractor, abi.encodeWithSignature("approveReceipt(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("raiseDispute(uint256)", id), NESPCore.ErrUnauthorized.selector);
        vm.prank(contractor);
        core.markReady(id);
        _revert(client, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        _revert(stranger, abi.encodeWithSignature("cancelOrder(uint256)", id), NESPCore.ErrUnauthorized.selector);
        vm.prank(client);
        core.approveReceipt(id);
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

    function test_timeouts_are_permissionless_and_signature_settle_is_relayed() public {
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

        uint256 signed = _ethOrder();
        _depositEth(signed, ONE);
        _toDisputing(signed);
        _settleSigned(signed, address(0), ONE / 2);
        assertEq(uint256(core.getOrder(signed).state), uint256(OrderState.Settled));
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
        core.approveReceipt(id);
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
}
