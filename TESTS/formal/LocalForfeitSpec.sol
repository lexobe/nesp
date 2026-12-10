// SPDX-License-Identifier: CC0-1.0
// Supplementary single-call proof: arbitrary relevant initial state, followed by the original proof body.
// Original specs and models remain unchanged. See check_local_state.py and README.md for the projection argument.
pragma solidity ^0.8.24;
import { NESPCoreEscrowModel } from "./generated/NESPCoreEscrowModel.sol";
import { Order, OrderState, ForfeitPolicy } from "../../CONTRACTS/core/Types.sol";

abstract contract LocalEscrowHarness is NESPCoreEscrowModel {
    uint256 internal constant ID = 1;

    function _closed() internal view returns (bool) {
        OrderState s = _order.state;
        return s == OrderState.Settled || s == OrderState.Forfeited || s == OrderState.Cancelled;
    }

    function _expiredDispute() internal view returns (bool) {
        return _order.state == OrderState.Disputing && block.timestamp >= uint256(_order.disputeStart) + _order.disSec;
    }

    function _unissuedIsEmpty() internal view returns (bool) {
        return nextOrderId > ID || (_order.client == address(0) && _order.escrow == 0);
    }

    // The pools and the policy before a call, in one memory value; used where a prove* function would
    // otherwise run out of stack slots (settleWithSigs takes eight arguments).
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

contract SpecLocalForfeit is LocalEscrowHarness {
    function proveLocalForfeit(
        Order calldata initial,
        address probe,
        uint256 nextId,
        uint256 tokenDonated,
        uint256 tokenLocked,
        uint256 probeDonated,
        uint256 probeLocked
    )
        external
    {
        _order = initial;
        nextOrderId = nextId;
        donationBalance[initial.tokenAddr] = tokenDonated;
        lockedForfeitBalance[initial.tokenAddr] = tokenLocked;
        donationBalance[probe] = probeDonated;
        lockedForfeitBalance[probe] = probeLocked;

        (uint256 escrowBefore, bool expired) = _begin();
        uint256 donBefore = donationBalance[probe];
        uint256 lockBefore = lockedForfeitBalance[probe];
        ForfeitPolicy policyBefore = _order.forfeitPolicy;
        timeoutForfeit(ID);
        assert(_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited);
        assert(!_closed() || _order.escrow == 0);
        assert(_unissuedIsEmpty());
        assert(
            !expired
                || (modelCredited == 0
                    && (_order.state == OrderState.Disputing || _order.state == OrderState.Forfeited))
        );
        assert(_order.forfeitPolicy == ForfeitPolicy.Lock ? modelDonated == 0 : modelLocked == 0);
        assert(donationBalance[probe] == donBefore + (probe == _order.tokenAddr ? modelDonated : 0));
        assert(lockedForfeitBalance[probe] == lockBefore + (probe == _order.tokenAddr ? modelLocked : 0));
        assert(_order.forfeitPolicy == policyBefore);
        assert(_issuedHasPolicy());
    }
}
