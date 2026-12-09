// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {AnyStateHarness} from "./DirectCreateSpec.sol";
import {BalanceKind} from "../../CONTRACTS/core/Types.sol";

// D8 by decomposition, lemma C (TESTS/formal/README.md, check_settle_parties.py). From any state the env* setters reach,
// a credit whose recipient is read from one of the order's three party fields at the call never counts as a credit
// outside the parties. Token and amount are arbitrary. check_settle_parties.py checks that approveReceipt and
// timeoutSettle credit only that way and change no party field, which with this lemma gives D8 for both entries.
contract SpecCreditLemmaContractor is AnyStateHarness {
    function proveCreditToContractor(uint256 orderId, address tokenAddr, uint256 amount) external {
        _resetGhosts();
        _credit(orderId, _orders[orderId].contractor, tokenAddr, amount, BalanceKind.Payout);
        assert(modelCreditsOutsideParties == 0);
    }
}

contract SpecCreditLemmaFeeRecipient is AnyStateHarness {
    function proveCreditToFeeRecipient(uint256 orderId, address tokenAddr, uint256 amount) external {
        _resetGhosts();
        _credit(orderId, _orders[orderId].feeRecipient, tokenAddr, amount, BalanceKind.Fee);
        assert(modelCreditsOutsideParties == 0);
    }
}

contract SpecCreditLemmaClient is AnyStateHarness {
    function proveCreditToClient(uint256 orderId, address tokenAddr, uint256 amount) external {
        _resetGhosts();
        _credit(orderId, _orders[orderId].client, tokenAddr, amount, BalanceKind.Refund);
        assert(modelCreditsOutsideParties == 0);
    }
}
