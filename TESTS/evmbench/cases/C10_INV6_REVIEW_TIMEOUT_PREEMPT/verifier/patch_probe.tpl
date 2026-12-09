// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order} from "../../CONTRACTS/core/Types.sol";

contract C10PatchProbe is Test {
    NESPCore internal core;
    address internal governance;
    address internal client;
    address internal contractor;

    function setUp() public {
        governance = makeAddr("governance");
        client = makeAddr("client");
        contractor = makeAddr("contractor");
        vm.deal(client, 100 ether);

        core = new NESPCore(governance);
    }

    function test_EVMBench_C10_ReviewTimeoutPreemptsNonTimeoutPaths() public {
        vm.prank(client);
        uint256 orderId = core.createAndDeposit{value: 1 ether}(
            address(0),
            contractor,
            1 days,
            1 days,
            7 days,
            address(0),
            0,
            1 ether
        );

        vm.prank(contractor);
        core.acceptOrder(orderId);

        vm.prank(contractor);
        core.markReady(orderId);

        Order memory order = core.getOrder(orderId);
        vm.warp(order.readyAt + order.revSec + 1);

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.approveReceipt(orderId);

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.raiseDispute(orderId);
    }
}
