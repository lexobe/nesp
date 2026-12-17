// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test, Vm} from "forge-std/Test.sol";

/**
 * @title OnchainReplayTest
 * @notice 把 nespv 在链上（测试链或本地 anvil）实际执行过的交易序列，按原地址、原区块号和原区块时间逐笔重放。
 *         每笔交易的成败、回滚数据、事件（发出地址、topics、data）以及每次只读调用的返回值都必须和链上一致。
 *         在这个测试上跑 forge coverage，量到的就是那串链上交易实际走过的代码。
 *
 *         回放文件由 `nespv export-replay` 生成，放在 TESTS/onchain/runs/issue25/。
 *         NESP_REPLAY_FILE 指定单个文件；不指定时回放该目录下的全部文件；一个也没有时跳过。
 */
contract OnchainReplayTest is Test {
    string internal constant RUNS = "TESTS/onchain/runs/issue25";

    function test_ReplayMatchesChain() public {
        string[] memory files = _replayFiles();
        if (files.length == 0) vm.skip(true);
        for (uint256 i = 0; i < files.length; i++) {
            uint256 snap = vm.snapshotState();
            _replay(files[i]);
            vm.revertToState(snap);
        }
    }

    function _replayFiles() internal returns (string[] memory files) {
        string memory one = vm.envOr("NESP_REPLAY_FILE", string(""));
        if (bytes(one).length != 0) {
            files = new string[](1);
            files[0] = one;
            return files;
        }
        if (!vm.exists(RUNS)) return new string[](0);
        Vm.DirEntry[] memory entries = vm.readDir(RUNS);
        uint256 n;
        for (uint256 i = 0; i < entries.length; i++) {
            if (!entries[i].isDir && _endsWith(entries[i].path, ".json")) n++;
        }
        files = new string[](n);
        n = 0;
        for (uint256 i = 0; i < entries.length; i++) {
            if (!entries[i].isDir && _endsWith(entries[i].path, ".json")) files[n++] = entries[i].path;
        }
    }

    function _replay(string memory path) internal {
        string memory j = vm.readFile(path);
        vm.chainId(vm.parseJsonUint(j, ".chainId"));
        address[] memory senders = vm.parseJsonAddressArray(j, ".senders");
        for (uint256 i = 0; i < senders.length; i++) {
            vm.deal(senders[i], 1_000_000 ether);
        }
        string[] memory steps = vm.parseJsonStringArray(j, ".steps");
        assertEq(steps.length, vm.parseJsonUint(j, ".count"), "step count");
        for (uint256 i = 0; i < steps.length; i++) {
            _step(steps[i], string.concat(path, " step ", vm.toString(i), " "));
        }
    }

    struct Step {
        string kind;
        string label;
        address from;
        address to;
        bytes data;
        bool ok;
        bytes ret;
    }

    function _parse(string memory s, string memory where) internal pure returns (Step memory st) {
        st.kind = vm.parseJsonString(s, ".kind");
        st.label = string.concat(where, vm.parseJsonString(s, ".label"));
        st.from = vm.parseJsonAddress(s, ".from");
        st.to = vm.parseJsonAddress(s, ".to");
        st.data = vm.parseJsonBytes(s, ".data");
        st.ok = vm.parseJsonBool(s, ".ok");
        st.ret = vm.parseJsonBytes(s, ".ret");
    }

    function _step(string memory s, string memory where) internal {
        Step memory st = _parse(s, where);
        vm.roll(vm.parseJsonUint(s, ".block"));
        vm.warp(vm.parseJsonUint(s, ".timestamp"));

        if (_eq(st.kind, "view")) {
            (bool success, bytes memory out) = st.to.staticcall(st.data);
            assertTrue(success, st.label);
            assertEq(out, st.ret, st.label);
            return;
        }

        vm.recordLogs();
        if (_eq(st.kind, "create")) {
            _create(s, st);
        } else {
            uint256 value = vm.parseJsonUint(s, ".value");
            vm.prank(st.from, st.from);
            (bool success, bytes memory out) = st.to.call{value: value}(st.data);
            assertEq(success, st.ok, st.label);
            if (!st.ok) assertEq(out, st.ret, st.label);
        }
        _checkLogs(s, st.label);
    }

    /// 用原部署者、原 nonce 真实执行一次 CREATE。地址只取决于这两者，所以落在链上的同一个地址，构造函数也照常计入覆盖率
    function _create(string memory s, Step memory st) internal {
        bytes memory init = abi.encodePacked(vm.getCode(vm.parseJsonString(s, ".artifact")), st.data);
        if (st.ok) vm.setNonceUnsafe(st.from, uint64(vm.parseJsonUint(s, ".nonce")));
        address made;
        bytes memory out;
        vm.prank(st.from, st.from);
        assembly ("memory-safe") {
            made := create(0, add(init, 0x20), mload(init))
            out := mload(0x40)
            mstore(out, returndatasize())
            returndatacopy(add(out, 0x20), 0, returndatasize())
            mstore(0x40, add(add(out, 0x20), returndatasize()))
        }
        if (st.ok) {
            assertEq(made, st.to, st.label);
        } else {
            assertEq(made, address(0), st.label);
            assertEq(out, st.ret, st.label);
        }
    }

    function _checkLogs(string memory s, string memory label) internal {
        Vm.Log[] memory got = vm.getRecordedLogs();
        uint256 n;
        while (vm.keyExistsJson(s, string.concat(".logs[", vm.toString(n), "]"))) n++;
        assertEq(got.length, n, string.concat(label, ": log count"));
        for (uint256 i = 0; i < n; i++) {
            string memory k = string.concat(".logs[", vm.toString(i), "]");
            assertEq(got[i].emitter, vm.parseJsonAddress(s, string.concat(k, ".emitter")), string.concat(label, ": log emitter"));
            bytes32[] memory topics = vm.parseJsonBytes32Array(s, string.concat(k, ".topics"));
            assertEq(got[i].topics.length, topics.length, string.concat(label, ": topic count"));
            for (uint256 t = 0; t < topics.length; t++) {
                assertEq(got[i].topics[t], topics[t], string.concat(label, ": topic"));
            }
            assertEq(got[i].data, vm.parseJsonBytes(s, string.concat(k, ".data")), string.concat(label, ": log data"));
        }
    }

    function _eq(string memory a, string memory b) internal pure returns (bool) {
        return keccak256(bytes(a)) == keccak256(bytes(b));
    }

    function _endsWith(string memory s, string memory suffix) internal pure returns (bool) {
        bytes memory a = bytes(s);
        bytes memory b = bytes(suffix);
        if (a.length < b.length) return false;
        for (uint256 i = 0; i < b.length; i++) {
            if (a[a.length - b.length + i] != b[i]) return false;
        }
        return true;
    }
}
