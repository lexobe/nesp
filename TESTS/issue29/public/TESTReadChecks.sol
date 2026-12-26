// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { TESTNESP29 as Core } from "../../../CONTRACTS/issue29/TESTNESP29.sol";
import { TESTFixedFeeValidator as Fixed } from "../../../CONTRACTS/issue29/TESTFixedFeeValidator.sol";
import { TESTTaxAsset } from "../TESTBoundary29.t.sol";

/// TEST temporary constructor. Both eth_call and a recorded TEST transaction must revert.
/// Discard all intermediate state. The final revert is the success marker.
contract TESTReadChecks {
    error TESTVerified(uint256 branches);

    constructor(Core core) {
        require(block.chainid == 84532);
        uint256 start = core.nextOrderId();
        try new Core(address(0)) { revert(); }
        catch (bytes memory err) { _exact(err, Core.Invalid.selector); }
        try new Fixed(address(0)) { revert(); }
        catch (bytes memory err) { _exact(err, Fixed.InvalidRecipient.selector); }

        Core.Terms memory t;
        TESTTaxAsset shortAsset = new TESTTaxAsset(false, address(this));
        t.tokenAddr = address(shortAsset);
        shortAsset.approve(address(core), 20);
        try core.createAndDeposit(t, 20) { revert(); }
        catch (bytes memory err) { _exact(err, Core.Invalid.selector); }
        require(shortAsset.balanceOf(address(core)) == 0 && shortAsset.balanceOf(address(this)) == 200);
        require(core.nextOrderId() == start);
        TESTTaxAsset extra = new TESTTaxAsset(true, address(this));
        t.tokenAddr = address(extra);
        extra.approve(address(core), 100);
        uint256 id = core.createAndDeposit(t, 100);
        require(id == start);
        core.cancelOrder(id, 100);
        extra.transfer(address(core), 1);
        try core.withdraw(address(extra)) { revert(); }
        catch (bytes memory err) { _exact(err, Core.Invalid.selector); }
        require(core.withdrawableOf(address(extra), address(this)) == 100);
        require(extra.balanceOf(address(core)) == 101);
        revert TESTVerified(4);
    }

    function _exact(bytes memory err, bytes4 expected) private pure {
        require(keccak256(err) == keccak256(abi.encodeWithSelector(expected)));
    }
}
