// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { Test } from "forge-std/Test.sol";
import { Vm } from "forge-std/Vm.sol";
import { SpecLedgerCancelOrder as Original } from "./EscrowLedgerSpec.sol";
import { SpecLedgerCancelOrder as Expanded } from "./generated/CancelFrame.sol";
import { BalanceKind, ForfeitPolicy, OrderState } from "../../CONTRACTS/core/Types.sol";

interface ICancelProof {
    function envSetParties(address, address, address, address, uint16) external;
    function envSetProgress(uint8, uint256, uint48, uint48, uint48, uint48, uint48, uint48) external;
    function envSetPolicy(uint8) external;
    function envSetNextOrderId(uint256) external;
    function envSetPools(address, uint256, uint256) external;
    function envSetPaused(bool) external;
    function envGrant(bool) external;
    function proveCancelOrder(uint256, address) external;
    function donationBalance(address) external view returns (uint256);
    function lockedForfeitBalance(address) external view returns (uint256);
}

/// Executes both proof entries. These witnesses supplement the universal checks.
contract CancelFrameTest is Test {
    address constant BUYER = address(101);
    address constant ASSET = address(102);
    address constant OTHER = address(103);

    function exercise(ICancelProof target, uint8 phase, uint256 amount, address probe) internal {
        target.envSetNextOrderId(2);
        target.envSetParties(BUYER, address(this), ASSET, address(0), 0);
        target.envSetPolicy(uint8(ForfeitPolicy.Lock));
        target.envSetPaused(true);
        target.envGrant(true);
        target.envSetPools(ASSET, 19, 31);
        target.envSetPools(OTHER, 41, 47);
        target.envSetProgress(phase, amount, 1, 5, 5, 90, 97, 99);
        vm.recordLogs();
        target.proveCancelOrder(amount, probe);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, amount == 0 ? 1 : 2);
        if (amount > 0) {
            assertEq(logs[0].emitter, address(target));
            assertEq(logs[0].topics.length, 3);
            assertEq(logs[0].topics[0], keccak256("BalanceCredited(uint256,address,address,uint256,uint8)"));
            assertEq(logs[0].topics[1], bytes32(uint256(1)));
            assertEq(logs[0].topics[2], bytes32(uint256(uint160(BUYER))));
            assertEq(logs[0].data, abi.encode(ASSET, amount, BalanceKind.Refund));
        }
        Vm.Log memory last = logs[logs.length - 1];
        assertEq(last.emitter, address(target));
        assertEq(last.topics.length, 2);
        assertEq(last.topics[0], keccak256("Cancelled(uint256,address,uint8,uint256,bool)"));
        assertEq(last.topics[1], bytes32(uint256(1)));
        assertEq(last.data, abi.encode(address(this), phase, amount, false));
        assertEq(target.donationBalance(ASSET), 19);
        assertEq(target.lockedForfeitBalance(ASSET), 31);
        assertEq(target.donationBalance(OTHER), 41);
        assertEq(target.lockedForfeitBalance(OTHER), 47);
    }

    function testCancelFramePositiveWitnesses() external {
        vm.warp(100);
        ICancelProof original = ICancelProof(address(new Original()));
        ICancelProof expanded = ICancelProof(address(new Expanded()));
        for (uint8 phase = 0; phase <= uint8(OrderState.Disputing); ++phase) {
            for (uint256 n = 0; n < 4; ++n) {
                address probe = n < 2 ? ASSET : OTHER;
                uint256 amount = n % 2 == 0 ? 0 : 123;
                exercise(original, phase, amount, probe);
                exercise(expanded, phase, amount, probe);
            }
        }
    }
}
