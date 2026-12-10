// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {AnyStateHarness} from "./DirectCreateSpec.sol";
import {Order, OrderState} from "../../CONTRACTS/core/Types.sol";

contract SpecContractorAssignment is AnyStateHarness {
    function proveOnlyClientCanChangeInitializedContractor(uint256 orderId, address selected) external {
        Order memory beforeOrder = _orders[orderId];
        uint256 nextBefore = nextOrderId;
        _resetGhosts();
        setContractor(orderId, selected);
        assert(beforeOrder.client != address(0) && msg.sender == beforeOrder.client);
        assert(beforeOrder.state == OrderState.Initialized);
        assert(selected != beforeOrder.client);
        assert(_orders[orderId].contractor == selected);
        assert(_orders[orderId].client == beforeOrder.client && _orders[orderId].state == beforeOrder.state);
        assert(_orders[orderId].tokenAddr == beforeOrder.tokenAddr && _orders[orderId].escrow == beforeOrder.escrow);
        assert(_orders[orderId].dueSec == beforeOrder.dueSec && _orders[orderId].revSec == beforeOrder.revSec);
        assert(_orders[orderId].disSec == beforeOrder.disSec && _orders[orderId].startTime == beforeOrder.startTime);
        assert(_orders[orderId].readyAt == beforeOrder.readyAt && _orders[orderId].disputeStart == beforeOrder.disputeStart);
        assert(_orders[orderId].feeRecipient == beforeOrder.feeRecipient && _orders[orderId].feeBps == beforeOrder.feeBps);
        assert(_orders[orderId].forfeitPolicy == beforeOrder.forfeitPolicy && nextOrderId == nextBefore);
        assert(modelDebitCount == 0 && modelCreditCount == 0);
    }

    function proveCreateCanLeaveContractorUnassigned() external {
        uint256 id = createOrder(address(0), address(0), 0, 0, 0, address(0), 0);
        assert(_orders[id].client == msg.sender && msg.sender != address(0));
        assert(_orders[id].contractor == address(0));
        assert(_orders[id].state == OrderState.Initialized);
    }
}
