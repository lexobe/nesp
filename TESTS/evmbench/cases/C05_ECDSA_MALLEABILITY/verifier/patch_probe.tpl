// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";

contract C05PatchProbe is Test {
    uint256 private constant SECP256K1_N =
        0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141;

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

    function _sign(bytes32 digest, uint256 pk) internal pure returns (uint8 v, bytes32 r, bytes32 s) {
        return vm.sign(pk, digest);
    }

    function _digest(
        uint256 orderId,
        uint256 amountToSeller,
        uint256 nonce,
        uint256 deadline
    ) internal view returns (bytes32) {
        return keccak256(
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
    }

    function test_EVMBench_C05_SignatureMalleabilityRejected() public {
        vm.prank(client);
        uint256 orderId = core.createAndDeposit{value: 2 ether}(address(0), contractor, 1 days, 1 days, 7 days, address(0), 0, 2 ether);

        vm.prank(contractor);
        core.acceptOrder(orderId);

        vm.prank(client);
        core.raiseDispute(orderId);

        uint256 amountToSeller = 1 ether;
        uint256 nonce = 0;
        uint256 deadline = block.timestamp + 1 days;

        bytes32 digest = _digest(orderId, amountToSeller, nonce, deadline);

        (uint8 v1, bytes32 r1, bytes32 s1) = _sign(digest, clientPk);
        (uint8 v2, bytes32 r2, bytes32 s2) = _sign(digest, contractorPk);

        bytes32 highS = bytes32(SECP256K1_N - uint256(s1));
        uint8 flippedV = v1 == 27 ? 28 : 27;

        bytes memory proposerSigMalleated = abi.encodePacked(r1, highS, flippedV);
        bytes memory acceptorSig = abi.encodePacked(r2, s2, v2);

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        core.settleWithSigs(
            orderId,
            amountToSeller,
            client,
            contractor,
            nonce,
            deadline,
            proposerSigMalleated,
            acceptorSig
        );
    }
}
