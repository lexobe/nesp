// SPDX-License-Identifier: CC0-1.0
// Supplementary single-call proof: arbitrary relevant initial state, followed by the original proof body.
// Original specs and models remain unchanged. See check_local_state.py and README.md for the projection argument.
pragma solidity ^0.8.24;
import { NESPCoreModel } from "./generated/NESPCoreModel.sol";
import { Order } from "../../CONTRACTS/core/Types.sol";

contract SpecLocalTimeout is NESPCoreModel {
    function _resetGhosts() internal {
        modelDebitCount = 0;
        modelLastDebitFrom = address(0);
        modelLastDebitAmount = 0;
        modelCreditCount = 0;
        modelLastCreditTo = address(0);
        modelLastCreditAmount = 0;
        modelCreditsOutsideParties = 0;
    }

    function proveLocalTimeout(
        uint256 orderId,
        Order calldata initial,
        uint256 clientBalance,
        uint256 contractorBalance,
        uint256 feeBalance,
        bool pausedBefore
    )
        external
    {
        _orders[orderId] = initial;
        _balances[initial.tokenAddr][initial.client] = clientBalance;
        _balances[initial.tokenAddr][initial.contractor] = contractorBalance;
        _balances[initial.tokenAddr][initial.feeRecipient] = feeBalance;
        paused = pausedBefore;

        _resetGhosts();
        timeoutSettle(orderId);
        assert(modelCreditsOutsideParties == 0);
        assert(_orders[orderId].escrow == 0);
    }
}
