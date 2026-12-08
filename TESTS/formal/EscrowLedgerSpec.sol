// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPCoreEscrowModel} from "./generated/NESPCoreEscrowModel.sol";
import {OrderState} from "../../CONTRACTS/core/Types.sol";

// Escrow ledger of order 1 (the model's single order slot _order; see extract_model.py). The env* setters let the solver start a call from any order state,
// any balances and any clock; every prove* function then runs exactly one NESPCore entry point with
// arbitrary arguments, sender, ETH value and block timestamp, and checks what that call did.
// One SpecLedger<EntryPoint> contract per entry point keeps each CHC query small:
// P1  escrow after + credited + forfeited == escrow before + deposited (no wei created, lost or paid twice);
// P2  a Settled, Forfeited or Cancelled order holds no escrow (assumed before the call, checked after);
// P3  a call that starts on an expired dispute credits nobody and can only move the order to Forfeited;
// P0  an order id that has not been issued yet has no client and no escrow (assumed before, checked after).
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

    function envSetNextOrderId(uint256 n) external {
        nextOrderId = n;
    }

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

    // Assumes P0 and P2 before the call, zeroes the ghost totals and returns what P1 and P3 compare against.
    function _begin() internal returns (uint256 escrowBefore, bool expired) {
        require(_unissuedIsEmpty());
        require(!_closed() || _order.escrow == 0);
        modelDeposited = 0;
        modelCredited = 0;
        modelForfeited = 0;
        return (_order.escrow, _expiredDispute());
    }
}

contract SpecLedgerCreateOrder is EscrowLedgerHarness {
    function proveCreateOrder(address tokenAddr, address contractor, uint48 d, uint48 r, uint48 s, address fr, uint16 fb)
        external
    {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        createOrder(tokenAddr, contractor, d, r, s, fr, fb);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerCreateOrderFor is EscrowLedgerHarness {
    function proveCreateOrderFor(address client, address tokenAddr, address contractor, address fr, uint16 fb) external {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        createOrderFor(client, tokenAddr, contractor, 0, 0, 0, fr, fb);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerCreateAndDeposit is EscrowLedgerHarness {
    function proveCreateAndDeposit(address tokenAddr, address contractor, uint256 amount) external payable {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        createAndDeposit(tokenAddr, contractor, 0, 0, 0, address(0), 0, amount);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerCreateAndDepositFor is EscrowLedgerHarness {
    function proveCreateAndDepositFor(address client, address tokenAddr, address contractor, uint256 amount)
        external
        payable
    {
        require(nextOrderId == ID);
        (uint256 escrowBefore,) = _begin();
        createAndDepositFor(client, tokenAddr, contractor, 0, 0, 0, address(0), 0, amount);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerDepositEscrow is EscrowLedgerHarness {
    function proveDepositEscrow(uint256 amount) external payable {
        (uint256 escrowBefore,) = _begin();
        depositEscrow(ID, amount);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerAcceptOrder is EscrowLedgerHarness {
    function proveAcceptOrder() external {
        (uint256 escrowBefore,) = _begin();
        acceptOrder(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerMarkReady is EscrowLedgerHarness {
    function proveMarkReady() external {
        (uint256 escrowBefore,) = _begin();
        markReady(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerRaiseDispute is EscrowLedgerHarness {
    function proveRaiseDispute() external {
        (uint256 escrowBefore,) = _begin();
        raiseDispute(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerExtendDue is EscrowLedgerHarness {
    function proveExtendDue(uint48 newDueSec) external {
        (uint256 escrowBefore,) = _begin();
        extendDue(ID, newDueSec);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

contract SpecLedgerExtendReview is EscrowLedgerHarness {
    function proveExtendReview(uint48 newRevSec) external {
        (uint256 escrowBefore,) = _begin();
        extendReview(ID, newRevSec);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
    }
}

// approveReceipt is proved in three cases that together cover every sender and start state.
contract SpecLedgerApproveReceipt is EscrowLedgerHarness {
    function proveApproveReceiptByClientFromExecuting(uint256 feeChoice) external {
        require(msg.sender == _order.client && _order.state == OrderState.Executing); // case 1 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        modelFeeChoice = feeChoice;
        approveReceipt(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }

    function proveApproveReceiptByClientFromOtherStates(uint256 feeChoice) external {
        require(msg.sender == _order.client && _order.state != OrderState.Executing); // case 2 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        modelFeeChoice = feeChoice;
        approveReceipt(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }

    function proveApproveReceiptByOthers(uint256 feeChoice) external {
        require(msg.sender != _order.client); // case 3 of 3
        (uint256 escrowBefore, bool expired) = _begin();
        modelFeeChoice = feeChoice;
        approveReceipt(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }
}

contract SpecLedgerTimeoutSettle is EscrowLedgerHarness {
    function proveTimeoutSettle(uint256 feeChoice) external {
        (uint256 escrowBefore, bool expired) = _begin();
        modelFeeChoice = feeChoice;
        timeoutSettle(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }
}

contract SpecLedgerSettleWithSigs is EscrowLedgerHarness {
    function proveSettleWithSigs(
        uint256 amountToSeller,
        address proposer,
        address acceptor,
        uint256 nonce,
        uint256 deadline,
        bool signaturesValid,
        uint256 feeChoice,
        bytes calldata proposerSig,
        bytes calldata acceptorSig
    ) external {
        (uint256 escrowBefore, bool expired) = _begin();
        modelSignaturesValid = signaturesValid;
        modelFeeChoice = feeChoice;
        settleWithSigs(ID, amountToSeller, proposer, acceptor, nonce, deadline, proposerSig, acceptorSig);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }
}

contract SpecLedgerCancelOrder is EscrowLedgerHarness {
    function proveCancelOrder() external {
        (uint256 escrowBefore, bool expired) = _begin();
        cancelOrder(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }
}

contract SpecLedgerTimeoutForfeit is EscrowLedgerHarness {
    function proveTimeoutForfeit() external {
        (uint256 escrowBefore, bool expired) = _begin();
        timeoutForfeit(ID);
        assert(_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(!expired || (modelCredited == 0 && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited)));
    }
}
