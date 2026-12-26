// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { IERC20 } from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import { TESTNESP29 } from "../../CONTRACTS/issue29/TESTNESP29.sol";
import { Test, Vm } from "forge-std/Test.sol";

/// TEST Base Sepolia, offline. In a disposable build copy, derive a test
/// contract with function test_TESTReplay() external { replay(); }.
/// No ordinary suite silently counts a missing public run as a passing test.
/// The independent ledger verifies the optimized runtime digest separately
/// because coverage recompiles the sources with instrumentation.
abstract contract TESTPublicReplay29 is Test {
    string private constant CORE = "CONTRACTS/issue29/TESTNESP29.sol:TESTNESP29";
    string private constant TOKEN = "CONTRACTS/mocks/MockERC20.sol:MockERC20";
    string private constant VALIDATOR = "CONTRACTS/issue29/TESTFixedFeeValidator.sol:TESTFixedFeeValidator";
    mapping(address => bool) private deployed;
    uint256 private cores;
    TESTNESP29[2] private instances;
    IERC20 private token;
    uint256 private validators;
    uint256 private probes;

    function replay() public { _replay(false); }
    function replayStageA() public { _replay(true); }

    function _replay(bool early) private {
        string memory run = vm.readFile(vm.envString("NESP_REPLAY_FILE"));
        assertEq(vm.parseJsonUint(run, ".chainId"), 84_532);
        assertEq(vm.parseJsonUint(run, ".build.network"), 84_532);
        vm.chainId(84_532);
        address[] memory senders = vm.parseJsonAddressArray(run, ".senders");
        for (uint256 i; i < senders.length; ++i) vm.deal(senders[i], 1_000_000 ether);
        string[] memory steps = vm.parseJsonStringArray(run, ".steps");
        assertEq(steps.length, vm.parseJsonUint(run, ".count"), "step count");
        uint256 prevBlock;
        uint256 prevTime;
        for (uint256 i; i < steps.length; ++i) {
            string memory step = steps[i];
            uint256 height = vm.parseJsonUint(step, ".block");
            uint256 timestamp = vm.parseJsonUint(step, ".timestamp");
            assertTrue(height >= prevBlock && timestamp >= prevTime, "chronology");
            if (height == prevBlock) assertEq(timestamp, prevTime, "same block");
            vm.roll(height);
            vm.warp(timestamp);
            prevBlock = height;
            prevTime = timestamp;
            _step(step, string.concat("TEST ", vm.toString(i), " ", vm.parseJsonString(step, ".label")));
        }
        assertEq(cores, 2, "TEST core count");
        assertTrue(address(token) != address(0), "TEST token");
        assertEq(validators, 1, "TEST fee validator count");
        assertEq(probes, 1, "TEST receipt check count");
        // The two contracts have independent order counters and custody.
        // The primary retains one surplus wei, one locked wei and a fee of two.
        assertEq(instances[0].nextOrderId(), 13);
        assertEq(instances[1].nextOrderId(), 4);
        assertEq(address(instances[0]).balance, 4);
        assertEq(address(instances[1]).balance, early ? 89 : 0);
        assertEq(token.balanceOf(address(instances[0])), 1);
        assertEq(token.balanceOf(address(instances[1])), 0);
    }

    function _step(string memory s, string memory label) private {
        address from = vm.parseJsonAddress(s, ".from");
        address to = vm.parseJsonAddress(s, ".to");
        bytes memory data = vm.parseJsonBytes(s, ".data");
        bool ok = vm.parseJsonBool(s, ".ok");
        bytes32 kind = keccak256(bytes(vm.parseJsonString(s, ".kind")));
        if (kind == keccak256("probe")) {
            assertFalse(ok);
            _probe(s, from, to);
            return;
        }
        vm.recordLogs();
        if (kind == keccak256("create")) {
            assertTrue(ok && !deployed[to], label);
            assertEq(vm.parseJsonUint(s, ".value"), 0, label);
            _create(s, from, to, data);
        } else {
            assertTrue(deployed[to], label);
            bool success;
            bytes memory out;
            if (kind == keccak256("view")) {
                vm.prank(from, from);
                (success, out) = to.staticcall(data);
                assertEq(out, vm.parseJsonBytes(s, ".ret"), label);
            } else {
                assertEq(kind, keccak256("call"), label);
                uint256 value = vm.parseJsonUint(s, ".value");
                vm.prank(from, from);
                (success, out) = to.call{ value: value }(data);
                if (!success) assertEq(out, vm.parseJsonBytes(s, ".ret"), label);
            }
            assertEq(success, ok, label);
        }
        _logs(s, label);
    }

    function _probe(string memory s, address from, address to) private {
        assertEq(++probes, 1);
        assertEq(vm.parseJsonString(s, ".label"), "TEST-receipt-check");
        assertEq(to, address(instances[0]));
        assertEq(from, instances[0].governance());
        assertEq(vm.parseJsonUint(s, ".value"), 0);
        // Nested events may be recorded by Foundry even if the entire CREATE
        // reverts. Only the canonical receipt must contain no logs.
        assertFalse(vm.keyExistsJson(s, ".logs[0]"));
        bytes memory expected = abi.encodeWithSignature("TESTVerified(uint256)", 4);
        assertEq(vm.parseJsonBytes(s, ".ret"), expected);
        // The ledger and audit bind the optimized initcode byte for byte.
        // Coverage must run the locally instrumented version of this source.
        bytes memory init =
            bytes.concat(vm.getCode("TESTS/issue29/public/TESTReadChecks.sol:TESTReadChecks"), abi.encode(to));
        uint256 nonce = vm.parseJsonUint(s, ".nonce");
        assertLt(nonce, type(uint64).max);
        address predicted = vm.computeCreateAddress(from, nonce);
        assertEq(predicted.code.length, 0);
        assertEq(instances[0].nextOrderId(), 1);
        vm.setNonceUnsafe(from, uint64(nonce));
        vm.prank(from, from);
        address made;
        bytes memory out;
        assembly ("memory-safe") {
            made := create(0, add(init, 0x20), mload(init))
            out := mload(0x40)
            mstore(out, returndatasize())
            returndatacopy(add(out, 0x20), 0, returndatasize())
            mstore(0x40, and(add(add(out, 0x3f), returndatasize()), not(0x1f)))
        }
        assertEq(made, address(0));
        assertEq(out, expected);
        assertEq(predicted.code.length, 0);
        assertEq(instances[0].nextOrderId(), 1);
        assertEq(vm.getNonce(from), nonce + 1);
    }

    function _create(string memory s, address from, address to, bytes memory args) private {
        string memory artifact = vm.parseJsonString(s, ".artifact");
        bytes32 key = keccak256(bytes(artifact));
        if (key == keccak256(bytes(CORE))) {
            instances[cores++] = TESTNESP29(payable(to));
        } else if (key == keccak256(bytes(TOKEN))) {
            assertEq(address(token), address(0), "TEST duplicate token");
            token = IERC20(to);
        } else if (key == keccak256(bytes(VALIDATOR))) {
            ++validators;
        } else {
            revert("TEST unexpected artifact");
        }
        bytes memory init = bytes.concat(vm.getCode(artifact), args);
        uint256 nonce = vm.parseJsonUint(s, ".nonce");
        assertLe(nonce, type(uint64).max);
        vm.setNonceUnsafe(from, uint64(nonce));
        address made;
        vm.prank(from, from);
        assembly ("memory-safe") {
            made := create(0, add(init, 0x20), mload(init))
        }
        assertEq(made, to, "TEST CREATE address");
        assertGt(to.code.length, 0, "TEST deployed code");
        deployed[to] = true;
    }

    function _logs(string memory s, string memory label) private view {
        Vm.Log[] memory actual = vm.getRecordedLogs();
        for (uint256 i; i < actual.length; ++i) {
            string memory path = string.concat(".logs[", vm.toString(i), "]");
            assertEq(actual[i].emitter, vm.parseJsonAddress(s, string.concat(path, ".emitter")), label);
            assertEq(actual[i].topics, vm.parseJsonBytes32Array(s, string.concat(path, ".topics")), label);
            assertEq(actual[i].data, vm.parseJsonBytes(s, string.concat(path, ".data")), label);
        }
        assertFalse(vm.keyExistsJson(s, string.concat(".logs[", vm.toString(actual.length), "]")), label);
    }
}
