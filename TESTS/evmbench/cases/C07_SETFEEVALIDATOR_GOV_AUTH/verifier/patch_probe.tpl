// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";

contract C07PatchProbe is Test {
    NESPCore internal core;
    address internal governance;
    address internal attacker;
    address internal validator;

    function setUp() public {
        governance = makeAddr("governance");
        attacker = makeAddr("attacker");
        validator = makeAddr("validator");
        core = new NESPCore(governance);
    }

    function test_EVMBench_C07_SetFeeValidatorGovernanceOnly() public {
        vm.prank(attacker);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.setFeeValidator(validator);
    }
}
