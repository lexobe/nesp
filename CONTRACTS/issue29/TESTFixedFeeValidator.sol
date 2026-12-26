// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { IFeeValidator } from "../interfaces/IFeeValidator.sol";

/// TEST NESP 29. A single immutable nonzero payee and exactly ten basis points.
/// Core governance controls which validator is active for new orders.
contract TESTFixedFeeValidator is IFeeValidator {
    address public immutable recipient;
    error InvalidRecipient();

    constructor(address payee) {
        if (payee == address(0)) revert InvalidRecipient();
        recipient = payee;
    }

    function validate(address payee, uint16 bps) external view override returns (bool) {
        return payee == recipient && bps == 10;
    }
}
