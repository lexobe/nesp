// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPCoreEscrowModel} from "./generated/NESPCoreEscrowModel.sol";
import {Order, OrderState} from "../../CONTRACTS/core/Types.sol";

// Successful calls from arbitrary order data. Acceptance starts ungranted. Check the grant
// independently of _deadline. Fees are abstract and credits are totals, not account balances.
contract SpecSettlementRights is NESPCoreEscrowModel {
    uint256 internal constant ID = 1;

    function _load(Order calldata initial, bool granted, bool pausedBefore) internal {
        _order = initial;
        _granted[ID] = granted;
        paused = pausedBefore;
        modelDeposited = 0;
        modelCredited = 0;
    }

    function _live(Order calldata o) internal view returns (bool) {
        return (o.state == OrderState.Executing && block.timestamp < uint256(o.startTime) + o.dueSec)
            || (o.state == OrderState.Reviewing && block.timestamp < uint256(o.readyAt) + o.revSec)
            || (o.state == OrderState.Disputing && block.timestamp < uint256(o.disputeStart) + o.disSec);
    }

    function proveRight(Order calldata initial, bool granted, bool pausedBefore) external {
        _load(initial, granted, pausedBefore);
        assert(contractorCanSettle(ID) == (granted && _live(initial)));
    }

    function proveAccept(Order calldata initial, bool pausedBefore) external {
        // Fresh IDs have no grant, and the only grant writer requires an active order.
        _load(initial, false, pausedBefore);
        acceptOrder(ID);
        assert(initial.state == OrderState.Initialized && _order.state == OrderState.Executing);
        assert(!_granted[ID] && _order.escrow == initial.escrow);
    }

    function proveReady(Order calldata initial, bool granted, bool pausedBefore) external {
        _load(initial, granted, pausedBefore);
        markReady(ID);
        assert(initial.state == OrderState.Executing && msg.sender == initial.contractor && _live(initial));
        assert(_order.state == OrderState.Reviewing && _order.readyAt == uint48(block.timestamp));
        assert(_granted[ID] == granted && _order.escrow == initial.escrow);
    }

    function proveDispute(Order calldata initial, bool granted, bool pausedBefore) external {
        _load(initial, granted, pausedBefore);
        raiseDispute(ID);
        assert(initial.state == OrderState.Reviewing && msg.sender == initial.client && _live(initial));
        assert(_order.state == OrderState.Disputing && _order.disputeStart == uint48(block.timestamp));
        assert(_granted[ID] == granted && _order.escrow == initial.escrow);
    }

    function proveCancel(Order calldata initial, bool granted, bool pausedBefore, uint256 expected) external {
        _load(initial, granted, pausedBefore);
        cancelOrder(ID, expected);
        bool buyer = msg.sender == initial.client;
        bool seller = msg.sender == initial.contractor;
        assert(initial.state == OrderState.Initialized && (buyer || seller)
            || initial.state == OrderState.Executing && (seller || (buyer && !_live(initial)))
            || seller && (initial.state == OrderState.Reviewing || initial.state == OrderState.Disputing)
                && _live(initial));
        assert(initial.escrow == expected && modelCredited == expected);
        assert(_order.state == OrderState.Cancelled && !_granted[ID] && _order.escrow == 0);
    }

    function provePayment(Order calldata initial, bool granted, bool pausedBefore, uint256 expected, uint256 fee)
        external
    {
        _load(initial, granted, pausedBefore);
        modelFeeChoice = fee;
        settle(ID, expected);
        bool buyer = msg.sender == initial.client;
        assert(buyer || (msg.sender == initial.contractor && granted));
        assert(_live(initial) || (buyer && initial.state == OrderState.Executing));
        assert(expected == initial.escrow && modelCredited == expected);
        assert(!_granted[ID] && _order.state == OrderState.Settled && _order.escrow == 0);
    }
}
