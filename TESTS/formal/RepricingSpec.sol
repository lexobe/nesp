// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {AnyStateHarness} from "./DirectCreateSpec.sol";
import {Order, OrderState} from "../../CONTRACTS/core/Types.sol";

contract SpecRepricing is AnyStateHarness {
    function proveTopUp(uint256 id, uint256 expected, uint256 delta) external payable {
        Order memory o = _orders[id];
        _resetGhosts();
        topUp(id, expected, delta);
        assert(o.escrow == expected && msg.sender == o.client && delta > 0);
        assert(_orders[id].escrow == expected + delta && _granted[id]);
        assert(!paused && modelCreditCount == 0);
        assert(_orders[id].state == o.state);
        assert(o.tokenAddr == address(0) ? msg.value == delta && modelDebitCount == 0
            : msg.value == 0 && modelDebitCount == 1 && modelLastDebitAmount == delta && modelLastDebitFrom == o.client);
        _unchangedWindow(id, o);
    }

    function proveDecrease(uint256 id, uint256 expected, uint256 target) external {
        Order memory o = _orders[id];
        _resetGhosts();
        decreaseAmount(id, expected, target);
        assert(o.escrow == expected && target < expected && msg.sender == o.contractor);
        assert(_orders[id].escrow == target && !_granted[id]);
        assert(modelDebitCount == 0 && modelCreditCount == 1);
        assert(modelLastCreditTo == o.client && modelLastCreditAmount == expected - target);
        assert(_orders[id].state == (target == 0 ? OrderState.Cancelled : o.state));
        _unchangedWindow(id, o);
    }

    function _unchangedWindow(uint256 id, Order memory o) internal view {
        assert(o.state == OrderState.Executing && block.timestamp < uint256(o.startTime) + o.dueSec
            || o.state == OrderState.Reviewing && block.timestamp < uint256(o.readyAt) + o.revSec
            || o.state == OrderState.Disputing && block.timestamp < uint256(o.disputeStart) + o.disSec);
        assert(_orders[id].startTime == o.startTime && _orders[id].readyAt == o.readyAt);
        assert(_orders[id].disputeStart == o.disputeStart && _orders[id].disSec == o.disSec);
        assert(_orders[id].dueSec == o.dueSec && _orders[id].revSec == o.revSec);
        assert(_orders[id].forfeitPolicy == o.forfeitPolicy && _orders[id].tokenAddr == o.tokenAddr);
        assert(_orders[id].feeRecipient == o.feeRecipient && _orders[id].feeBps == o.feeBps);
        assert(_orders[id].client == o.client && _orders[id].contractor == o.contractor);
    }
}
