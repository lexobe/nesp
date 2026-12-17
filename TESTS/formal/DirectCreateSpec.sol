// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPCoreModel} from "./generated/NESPCoreModel.sol";
import {OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";

abstract contract AnyStateHarness is NESPCoreModel {
    function envSetParties(uint256 id, address client, address contractor, address tokenAddr, address fr, uint16 fb)
        external
    {
        _orders[id].client = client;
        _orders[id].contractor = contractor;
        _orders[id].tokenAddr = tokenAddr;
        _orders[id].feeRecipient = fr;
        _orders[id].feeBps = fb;
    }

    function envSetProgress(
        uint256 id,
        uint8 state,
        uint256 escrow,
        uint48 dueSec,
        uint48 revSec,
        uint48 disSec,
        uint48 startTime,
        uint48 readyAt,
        uint48 disputeStart
    ) external {
        require(state <= uint8(OrderState.Cancelled));
        _orders[id].state = OrderState(state);
        _orders[id].escrow = escrow;
        _orders[id].dueSec = dueSec;
        _orders[id].revSec = revSec;
        _orders[id].disSec = disSec;
        _orders[id].startTime = startTime;
        _orders[id].readyAt = readyAt;
        _orders[id].disputeStart = disputeStart;
    }

    function envSetPolicy(uint256 id, uint8 policy) external {
        require(policy <= uint8(ForfeitPolicy.Lock));
        _orders[id].forfeitPolicy = ForfeitPolicy(policy);
    }

    function envSetNextOrderId(uint256 n) external {
        nextOrderId = n;
    }

    function envSetBalance(address token, address who, uint256 a) external {
        _balances[token][who] = a;
    }

    function envGrant(uint256 id, bool granted) external { _granted[id] = granted; }

    function envSetPaused(bool p) external {
        paused = p;
    }

    function envSetFeeValidator(address v) external {
        feeValidator = v;
    }

    function envSetFeeVerdict(address v, address fr, uint16 fb, bool ok) external {
        modelFeeVerdict[v][fr][fb] = ok;
    }

    function _resetGhosts() internal {
        modelDebitCount = 0;
        modelLastDebitFrom = address(0);
        modelLastDebitAmount = 0;
        modelCreditCount = 0;
        modelLastCreditTo = address(0);
        modelLastCreditAmount = 0;
        modelCreditsOutsideParties = 0;
    }
}

// Issue #9 retired createOrderFor/createAndDepositFor. This file was CreateOrderForSpec.sol (last at 9a77b32);
// its proofs that only concern the on-behalf entries (proveForStoresDesignatedClient, the zero-client half of
// proveForRejectsInvalidParties, proveForETHFundedByCaller and proveForERC20FundedByCaller with a designated client)
// are retired with them. The properties that still apply are proved below on the two direct entries: the client
// is msg.sender, the payer is msg.sender, invalid parties revert, and (issue #11) the stored policy is Donate.
contract SpecDirectCreate is AnyStateHarness {
    function proveCreateStoresCallerAsClient(
        address tokenAddr,
        address contractor,
        uint48 dueSec,
        uint48 revSec,
        uint48 disSec
    ) external {
        uint256 expectedId = nextOrderId;
        uint256 orderId = createOrder(tokenAddr, contractor, dueSec, revSec, disSec, address(0), 0);
        assert(orderId == expectedId);
        assert(nextOrderId == expectedId + 1);
        assert(_orders[orderId].client == msg.sender);
        assert(_orders[orderId].contractor == contractor);
        assert(_orders[orderId].tokenAddr == tokenAddr);
        assert(_orders[orderId].state == OrderState.Initialized);
        assert(_orders[orderId].escrow == 0);
        assert(_orders[orderId].forfeitPolicy == ForfeitPolicy.Donate);
    }

    function proveCreateRejectsInvalidParties(address contractor) external {
        createOrder(address(0), contractor, 0, 0, 0, address(0), 0);
        assert(contractor != msg.sender);
    }
}

contract SpecDirectFunding is AnyStateHarness {
    function proveCreateAndDepositETHFundedByCaller(address contractor, uint256 amount)
        external
        payable
    {
        uint256 orderId = createAndDeposit(address(0), contractor, 0, 0, 0, address(0), 0, amount);
        assert(amount > 0);
        assert(msg.value == amount);
        assert(_orders[orderId].escrow == amount);
        assert(_orders[orderId].client == msg.sender);
        assert(_orders[orderId].state == OrderState.Initialized);
        assert(_orders[orderId].forfeitPolicy == ForfeitPolicy.Donate);
    }

    function proveCreateAndDepositERC20FundedByCaller(address token, address contractor, uint256 amount)
        external
    {
        require(token != address(0));
        _resetGhosts();
        uint256 orderId = createAndDeposit(token, contractor, 0, 0, 0, address(0), 0, amount);
        assert(modelDebitCount == 1);
        assert(modelLastDebitFrom == msg.sender);
        assert(modelLastDebitAmount == amount);
        assert(_orders[orderId].escrow == amount);
        assert(_orders[orderId].client == msg.sender);
        assert(_orders[orderId].forfeitPolicy == ForfeitPolicy.Donate);
    }
}

contract SpecPartyPermissions is AnyStateHarness {
    function proveAcceptOnlyContractor(uint256 orderId) external {
        address contractor = _orders[orderId].contractor;
        acceptOrder(orderId);
        assert(msg.sender == contractor);
        assert(contractor != address(0));
    }

    function proveMarkReadyOnlyContractor(uint256 orderId) external {
        address contractor = _orders[orderId].contractor;
        markReady(orderId);
        assert(msg.sender == contractor);
    }

    function proveAuthorizedSettlement(uint256 orderId, uint256 expectedE) external {
        address client = _orders[orderId].client;
        address contractor = _orders[orderId].contractor;
        bool granted = contractorCanSettle(orderId);
        uint256 beforeE = _orders[orderId].escrow;
        settle(orderId, expectedE);
        assert(msg.sender == client || (msg.sender == contractor && granted));
        assert(beforeE == expectedE && !_granted[orderId]);
    }

    function proveExtendDueOnlyClient(uint256 orderId, uint48 newDueSec) external {
        address client = _orders[orderId].client;
        extendDue(orderId, newDueSec);
        assert(msg.sender == client);
    }

    function proveExtendReviewOnlyContractor(uint256 orderId, uint48 newRevSec) external {
        address contractor = _orders[orderId].contractor;
        extendReview(orderId, newRevSec);
        assert(msg.sender == contractor);
    }

    function proveDisputeOnlyBuyerInReview(uint256 orderId) external {
        address client = _orders[orderId].client;
        OrderState beforeState = _orders[orderId].state;
        bool granted = _granted[orderId];
        raiseDispute(orderId);
        assert(msg.sender == client && beforeState == OrderState.Reviewing);
        assert(_granted[orderId] == granted);
    }

    function proveCancelOnlyParties(uint256 orderId, uint256 expectedE) external {
        address client = _orders[orderId].client;
        address contractor = _orders[orderId].contractor;
        cancelOrder(orderId, expectedE);
        assert(msg.sender == client || msg.sender == contractor);
        assert(!_granted[orderId] && _orders[orderId].state == OrderState.Cancelled);
    }

    // WP §3.2 SIA4 (issue #11): the setter succeeds only for the client of an Initialized order and an input other
    // than Default; it stores the input and leaves the order's other fields as they were.
    function proveSetForfeitPolicyOnlyClientWhileInitialized(uint256 orderId, ForfeitPolicy policy) external {
        OrderState stateBefore = _orders[orderId].state;
        address client = _orders[orderId].client;
        address contractor = _orders[orderId].contractor;
        uint256 escrowBefore = _orders[orderId].escrow;
        setForfeitPolicy(orderId, policy);
        assert(stateBefore == OrderState.Initialized);
        assert(msg.sender == client);
        assert(policy != ForfeitPolicy.Default);
        assert(_orders[orderId].forfeitPolicy == policy);
        assert(_orders[orderId].state == stateBefore);
        assert(_orders[orderId].client == client && _orders[orderId].contractor == contractor);
        assert(_orders[orderId].escrow == escrowBefore);
    }
}

// The payout proofs, one entry point per contract. They hold for any order, however it was created. Before issue
// #8 they were one contract, SpecForPayouts, whose
// proveSettleCreditsOnlyParties(orderId, viaTimeout) ran timeoutSettle when viaTimeout and settle
// otherwise. Each function below keeps that function's reset, call and assertions verbatim and adds no
// precondition; the two settle functions take viaTimeout == false and viaTimeout == true, so together they cover
// exactly the original inputs. TESTS/formal/check_payouts_split.py checks this mapping against the pre-split
// text. Splitting changes no reachable start state: every storage field these functions read can be set by the
// AnyStateHarness env* setters, which every Spec contract here inherits.
contract SpecCancelPayouts is AnyStateHarness {
    function proveCancelRefundsClient(uint256 orderId, uint256 expectedE) external {
        address client = _orders[orderId].client;
        uint256 escrow = _orders[orderId].escrow;
        _resetGhosts();
        cancelOrder(orderId, expectedE);
        assert(_orders[orderId].state == OrderState.Cancelled);
        assert(_orders[orderId].escrow == 0);
        assert(expectedE == escrow && !_granted[orderId]);
        if (escrow == 0) {
            assert(modelCreditCount == 0);
        } else {
            assert(modelCreditCount == 1);
            assert(modelLastCreditTo == client);
            assert(modelLastCreditAmount == escrow);
        }
    }
}

contract SpecApprovePayouts is AnyStateHarness {
    // proveSettleCreditsOnlyParties(orderId, viaTimeout = false)
    function proveSettleCreditsOnlyPartiesViaApprove(uint256 orderId, uint256 expectedE) external {
        _resetGhosts();
        settle(orderId, expectedE);
        assert(modelCreditsOutsideParties == 0);
        assert(_orders[orderId].escrow == 0);
        assert(!_granted[orderId] && _orders[orderId].state == OrderState.Settled);
    }
}

contract SpecTimeoutPayouts is AnyStateHarness {
    // proveSettleCreditsOnlyParties(orderId, viaTimeout = true)
    function proveSettleCreditsOnlyPartiesViaTimeout(uint256 orderId) external {
        _resetGhosts();
        timeoutSettle(orderId);
        assert(modelCreditsOutsideParties == 0);
        assert(_orders[orderId].escrow == 0);
        assert(!_granted[orderId] && _orders[orderId].state == OrderState.Settled);
    }
}
