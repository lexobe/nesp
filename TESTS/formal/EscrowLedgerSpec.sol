// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPCoreEscrowModel} from "./generated/NESPCoreEscrowModel.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";

// Escrow ledger of order 1 (the model's single order slot _order; see extract_model.py). The env* setters let the solver start a call from any order state,
// any balances and any clock; every prove* function then runs exactly one NESPCore entry point with
// arbitrary arguments, sender, ETH value and block timestamp, and checks what that call did.
// One SpecLedger<EntryPoint> contract per entry point keeps each CHC query small:
// P1  escrow after + credited + donated + locked == escrow before + deposited (no wei created, lost or paid twice);
// P2  a Settled, Forfeited or Cancelled order holds no escrow (assumed before the call, checked after);
// P3  a call that starts on an expired dispute credits nobody and can only move the order to Forfeited;
// P0  an order id that has not been issued yet has no client and no escrow (assumed before, checked after);
// P4  a forfeit goes only to the account the order's policy names: Lock adds nothing to the donation pool,
//     Donate adds nothing to the locked balance (WP §4.3 INV.8);
// P5  for every token `probe`: timeoutForfeit adds exactly the order's forfeit to the pool its policy names, in
//     the order's token, and touches no other pool; every other entry except withdrawDonation leaves both pools of
//     every token unchanged. So only timeoutForfeit raises a pool, only withdrawDonation lowers the donation pool,
//     and nothing lowers a locked balance;
// P6  a create entry stores Donate (WP §2.6). setForfeitPolicy succeeds only when the order was Initialized, the
//     caller is its client and the input is not Default; it then stores the input and moves no funds: escrow,
//     state, client, every ghost total and both pools of every token are unchanged (WP §3.2 SIA4, issue #11).
//     Every other entry leaves the policy unchanged, so once the order has left Initialized nothing changes it;
// P7  an issued order holds Donate or Lock, never Default (assumed before, checked after);
// P8  withdrawDonation: only governance succeeds; the pool of its token drops by exactly the amount paid out,
//     every other pool, locked balance, order escrow, state and policy are unchanged.
// The model's ghost totals start at zero in every prove* function, so P1 sums over any sequence of
// calls from the empty initial state: escrow + all credits + all forfeits == all deposits.
abstract contract EscrowLedgerHarness is NESPCoreEscrowModel {
    uint256 internal constant ID = 1;

    function envSetParties(address client, address contractor, address tokenAddr, address fr, uint16 fb) external {
        _order.client = client;
        _order.contractor = contractor;
        _order.tokenAddr = tokenAddr;
        _order.feeRecipient = fr;
        _order.feeBps = fb;
    }

    function envSetProgress(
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
        _order.state = OrderState(state);
        _order.escrow = escrow;
        _order.dueSec = dueSec;
        _order.revSec = revSec;
        _order.disSec = disSec;
        _order.startTime = startTime;
        _order.readyAt = readyAt;
        _order.disputeStart = disputeStart;
    }

    function envSetPolicy(uint8 policy) external {
        require(policy <= uint8(ForfeitPolicy.Lock));
        _order.forfeitPolicy = ForfeitPolicy(policy);
    }

    function envSetPools(address tokenAddr, uint256 donated, uint256 locked) external {
        donationBalance[tokenAddr] = donated;
        lockedForfeitBalance[tokenAddr] = locked;
    }

    function envSetGovernance(address g) external {
        governance = g;
    }

    function envSetNextOrderId(uint256 n) external {
        nextOrderId = n;
    }

    function envGrant(bool granted) external { _granted[ID] = granted; }

    function envSetPaused(bool p) external {
        paused = p;
    }

    function _closed() internal view returns (bool) {
        OrderState s = _order.state;
        return s == OrderState.Settled || s == OrderState.Forfeited || s == OrderState.Cancelled;
    }

    function _expiredDispute() internal view returns (bool) {
        return _order.state == OrderState.Disputing
            && block.timestamp >= uint256(_order.disputeStart) + _order.disSec;
    }

    function _unissuedIsEmpty() internal view returns (bool) {
        return nextOrderId > ID || (_order.client == address(0) && _order.escrow == 0);
    }

    // The pools and the policy before a call, in one memory value; used where a prove* function would
    // otherwise run out of stack slots.
    struct Before {
        uint256 escrow;
        bool expired;
        uint256 donated;
        uint256 locked;
        ForfeitPolicy policy;
    }

    function _before(address probe) internal view returns (Before memory b) {
        b.donated = donationBalance[probe];
        b.locked = lockedForfeitBalance[probe];
        b.policy = _order.forfeitPolicy;
    }

    function _issuedHasPolicy() internal view returns (bool) {
        return nextOrderId <= ID || _order.forfeitPolicy != ForfeitPolicy.Default;
    }

    // Assumes P0, P2 and P7 before the call, zeroes the ghost totals and returns what P1 and P3 compare against.
    function _begin() internal returns (uint256 escrowBefore, bool expired) {
        require(_unissuedIsEmpty());
        require(!_closed() || _order.escrow == 0);
        require(_issuedHasPolicy());
        modelDeposited = 0;
        modelCredited = 0;
        modelDonated = 0;
        modelLocked = 0;
        modelPaidOut = 0;
        return (_order.escrow, _expiredDispute());
    }
}

// The fee validator only participates in creation. Its address and the verdict for any
// (recipient, bps) must be selectable, otherwise every positive-fee creation reverts.
abstract contract EscrowCreationHarness is EscrowLedgerHarness {
    function envFee(address validator, address recipient, uint16 bps, bool ok) external {
        feeValidator = validator;
        modelFeeVerdict[validator][recipient][bps] = ok;
    }
}

contract SpecLedgerCreateOrder is EscrowCreationHarness {
    function proveCreateOrder(
        address tokenAddr,
        address contractor,
        uint48 d,
        uint48 r,
        uint48 s,
        address fr,
        uint16 fb,
        address probe
    ) external {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        createOrder(tokenAddr, contractor, d, r, s, fr, fb);
        assert(_order.feeRecipient == fr && _order.feeBps == fb);
        assert(_order.feeBps <= 10_000);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == ForfeitPolicy.Donate);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerCreateAndDeposit is EscrowCreationHarness {
    function proveCreateAndDeposit(Order calldata terms, uint256 amount, address probe)
        external
        payable
    {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        createAndDeposit(terms.tokenAddr, terms.contractor, terms.dueSec, terms.revSec, terms.disSec,
            terms.feeRecipient, terms.feeBps, amount);
        assert(_order.feeRecipient == terms.feeRecipient && _order.feeBps == terms.feeBps);
        assert(_order.feeBps <= 10_000);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == ForfeitPolicy.Donate);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerDepositEscrow is EscrowLedgerHarness {
    function proveDepositEscrow(uint256 amount, address probe) external payable {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        depositEscrow(ID, amount);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerAcceptOrder is EscrowLedgerHarness {
    function proveAcceptOrder(address probe) external {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        acceptOrder(ID);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerMarkReady is EscrowLedgerHarness {
    function proveMarkReady(address probe) external {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        markReady(ID);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerRaiseDispute is EscrowLedgerHarness {
    function proveRaiseDispute(address probe) external {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        raiseDispute(ID);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerExtendDue is EscrowLedgerHarness {
    function proveExtendDue(uint48 newDueSec, address probe) external {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        extendDue(ID, newDueSec);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerExtendReview is EscrowLedgerHarness {
    function proveExtendReview(uint48 newRevSec, address probe) external {
        (uint256 escrowBefore,) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        extendReview(ID, newRevSec);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

// settle is checked in three cases that together cover every sender and start state.
contract SpecLedgerApproveReceipt is EscrowLedgerHarness {
    function proveApproveReceiptByClientFromExecuting(uint256 expectedE, uint256 feeChoice, address probe) external {
        require(msg.sender == _order.client && _order.state == OrderState.Executing); // case 1 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        modelFeeChoice = feeChoice;
        settle(ID, expectedE);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }

    function proveApproveReceiptByClientFromOtherStates(uint256 expectedE, uint256 feeChoice, address probe) external {
        require(msg.sender == _order.client && _order.state != OrderState.Executing); // case 2 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        modelFeeChoice = feeChoice;
        settle(ID, expectedE);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }

    function proveApproveReceiptByOthers(uint256 expectedE, uint256 feeChoice, address probe) external {
        require(msg.sender != _order.client); // case 3 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        modelFeeChoice = feeChoice;
        settle(ID, expectedE);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerTimeoutSettle is EscrowLedgerHarness {
    function proveTimeoutSettle(uint256 feeChoice, address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        modelFeeChoice = feeChoice;
        timeoutSettle(ID);
        assert(_order.state == OrderState.Settled && _order.escrow == 0 && !_granted[ID]);
        assert(modelCredited == escrowBefore);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerTopUp is EscrowLedgerHarness {
    function proveTopUp(uint256 expectedE, uint256 amount, address probe) external payable {
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        (uint256 escrowBefore, bool expired) = _begin();
        topUp(ID, expectedE, amount);
        assert(msg.sender == _order.client && expectedE == escrowBefore);
        assert(amount > 0 && modelDeposited == amount && _order.escrow == expectedE + amount);
        assert(contractorCanSettle(ID) && modelCredited == 0);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerDecrease is EscrowLedgerHarness {
    function proveDecrease(uint256 expectedE, uint256 amount, address probe) external {
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        (uint256 escrowBefore, bool expired) = _begin();
        decreaseAmount(ID, expectedE, amount);
        assert(msg.sender == _order.contractor && escrowBefore == expectedE);
        assert(amount < expectedE && _order.escrow == amount && !_granted[ID]);
        assert(modelCredited == expectedE - amount && modelDeposited == 0);
        assert((_order.state == OrderState.Cancelled) == (amount == 0));
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerCancelOrder is EscrowLedgerHarness {
    function proveCancelOrder(uint256 expectedE, address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        cancelOrder(ID, expectedE);
        assert(_order.state == OrderState.Cancelled && _order.escrow == 0 && !_granted[ID]);
        assert(expectedE == escrowBefore && modelCredited == escrowBefore && modelDeposited == 0);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerTimeoutForfeit is EscrowLedgerHarness {
    function proveTimeoutForfeit(address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        timeoutForfeit(ID);
        assert(_order.state == OrderState.Forfeited && _order.escrow == 0 && !_granted[ID]);
        assert(expired && modelCredited == 0 && modelDonated + modelLocked == escrowBefore);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore + (probe == _order.tokenAddr ? modelDonated : 0));
        assert(lockedForfeitBalance[probe] == lockBefore + (probe == _order.tokenAddr ? modelLocked : 0));
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}

contract SpecLedgerSetForfeitPolicy is EscrowLedgerHarness {
    function proveSetForfeitPolicy(ForfeitPolicy policy, address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        Before memory b = _before(probe);
        OrderState stateBefore = _order.state;
        address clientBefore = _order.client;
        setForfeitPolicy(ID, policy);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == b.donated);
        assert(lockedForfeitBalance[probe] == b.locked);
        assert(_issuedHasPolicy());
        // P6
        assert(stateBefore == OrderState.Initialized);
        assert(msg.sender == clientBefore);
        assert(policy != ForfeitPolicy.Default);
        assert(_order.forfeitPolicy == policy);
        assert(_order.escrow == escrowBefore && _order.state == stateBefore && _order.client == clientBefore);
        assert(modelDeposited == 0 && modelCredited == 0 && modelDonated == 0 && modelLocked == 0 && modelPaidOut == 0);
    }
}

contract SpecLedgerWithdrawDonation is EscrowLedgerHarness {
    function proveWithdrawDonation(address tokenAddr, address to, uint256 amount, address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        OrderState stateBefore = _order.state;
        withdrawDonation(tokenAddr, to, amount);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
        // P8
        assert(msg.sender == governance);
        assert(modelPaidOut == amount);
        assert(_order.escrow == escrowBefore && _order.state == stateBefore && modelCredited == 0);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(donationBalance[probe] + (probe == tokenAddr ? amount : 0) == donBefore);
    }
}

contract SpecLedgerSetContractor is EscrowLedgerHarness {
    function proveSetContractor(address selected, address probe) external {
        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        bool granted = _granted[ID];
        Order memory beforeOrder = _order;
        setContractor(ID, selected);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
        assert(donationBalance[probe] == donBefore);
        assert(lockedForfeitBalance[probe] == lockBefore);
        assert(_order.forfeitPolicy == beforeOrder.forfeitPolicy);
        assert(_issuedHasPolicy());
        assert(msg.sender == beforeOrder.client && beforeOrder.client != address(0));
        assert(beforeOrder.state == OrderState.Initialized && _order.state == beforeOrder.state);
        assert(selected != beforeOrder.client && _order.contractor == selected);
        assert(_order.client == beforeOrder.client && _order.tokenAddr == beforeOrder.tokenAddr);
        assert(_order.escrow == beforeOrder.escrow && modelDeposited == 0 && modelCredited == 0);
        assert(modelDonated == 0 && modelLocked == 0 && modelPaidOut == 0);
        assert(_granted[ID] == granted);
    }
}
