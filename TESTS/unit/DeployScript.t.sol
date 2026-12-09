// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {DeployBaseSepolia} from "../../script/DeployBaseSepolia.s.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";

/**
 * @title DeployScriptTest
 * @notice 跑一遍测试链部署脚本：部署、接线、写出部署记录；部署者余额不足时拒绝部署
 */
contract DeployScriptTest is Test {
    uint256 internal constant DEPLOYER_PK = 0xD3910;
    address internal deployer;
    DeployBaseSepolia internal script;

    function setUp() public {
        deployer = vm.addr(DEPLOYER_PK);
        vm.setEnv("PRIVATE_KEY", vm.toString(bytes32(DEPLOYER_PK)));
        script = new DeployBaseSepolia();
    }

    /// @notice 部署者成为治理，校验器已接上，部署者拿到测试代币，部署记录里的地址与链上一致
    function test_Run_DeploysWiresAndRecords() public {
        vm.deal(deployer, 1 ether);
        vm.warp(1000);
        script.run();

        NESPCore core = script.core();
        assertEq(core.governance(), deployer);
        assertEq(core.feeValidator(), address(script.feeValidator()));
        assertEq(core.nextOrderId(), 1);
        assertFalse(core.paused());
        assertEq(script.testToken().balanceOf(deployer), 1_000_000 ether);

        string memory path = "deployments/base-sepolia-1000.json";
        string memory json = vm.readFile(path);
        vm.removeFile(path);
        assertEq(vm.parseJsonAddress(json, ".deployer"), deployer);
        assertEq(vm.parseJsonAddress(json, ".contracts.NESPCore"), address(core));
        assertEq(vm.parseJsonAddress(json, ".contracts.TestToken"), address(script.testToken()));
        assertEq(vm.parseJsonAddress(json, ".contracts.FeeValidator"), address(script.feeValidator()));
    }

    /// @notice 部署者余额不超过 0.01 ETH 时拒绝部署
    function test_Run_RevertWhen_DeployerUnderfunded() public {
        vm.deal(deployer, 0.01 ether);
        vm.expectRevert(bytes("Insufficient balance for deployment"));
        script.run();
    }

    /// @notice 自动化入口按传入的门槛判断：余额刚好超过门槛即可部署，低于 0.01 ETH 也行
    function test_RunWithFloor_DeploysAboveMeasuredFloor() public {
        vm.deal(deployer, 0.002 ether + 1);
        vm.warp(2000);
        script.run(0.002 ether);
        assertEq(script.core().governance(), deployer);
        vm.removeFile("deployments/base-sepolia-2000.json");
    }

    /// @notice 余额等于门槛时拒绝部署
    function test_RunWithFloor_RevertWhen_AtFloor() public {
        vm.deal(deployer, 0.002 ether);
        vm.expectRevert(bytes("Insufficient balance for deployment"));
        script.run(0.002 ether);
    }
}
