// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";

contract C03PatchProbe is Test {
    NESPCore internal core;
    uint256 internal clientPk;
    uint256 internal contractorPk;
    address internal governance;
    address internal client;
    address internal contractor;

    function setUp() public {
        governance = makeAddr("governance");
        clientPk = 0xA11CE;
        contractorPk = 0xB0B;
        client = vm.addr(clientPk);
        contractor = vm.addr(contractorPk);

        vm.deal(client, 100 ether);
        vm.deal(contractor, 100 ether);

        core = new NESPCore(governance);
    }

    function _sign(bytes32 digest, uint256 pk) internal pure returns (bytes memory) {
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(pk, digest);
        return abi.encodePacked(r, s, v);
    }

    function test_EVMBench_C03_DeadlineBoundary() public {
        vm.prank(client);
        uint256 orderId = core.createAndDeposit{value: 2 ether}(address(0), contractor, 1 days, 1 days, 7 days, address(0), 0, 2 ether);

        vm.prank(contractor);
        core.acceptOrder(orderId);

        vm.prank(client);
        core.raiseDispute(orderId);

        uint256 amountToSeller = 1 ether;
        uint256 nonce = 0;
        uint256 deadline = block.timestamp;

        bytes32 digest = keccak256(
            abi.encodePacked(
                "\x19\x01",
                core.DOMAIN_SEPARATOR(),
                keccak256(
                    abi.encode(
                        core.SETTLEMENT_TYPEHASH(),
                        orderId,
                        address(0),
                        amountToSeller,
                        client,
                        contractor,
                        nonce,
                        deadline
                    )
                )
            )
        );

        bytes memory proposerSig = _sign(digest, clientPk);
        bytes memory acceptorSig = _sign(digest, contractorPk);

        vm.expectRevert(NESPCore.ErrExpired.selector);
        core.settleWithSigs(orderId, amountToSeller, client, contractor, nonce, deadline, proposerSig, acceptorSig);
    }
}
