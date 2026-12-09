// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";

contract FeeOnTransferOutToken {
    string public constant name = "FeeOut";
    string public constant symbol = "FOUT";
    uint8 public constant decimals = 18;
    uint256 public totalSupply;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    address public feeSender;

    function setFeeSender(address sender) external {
        feeSender = sender;
    }

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
        totalSupply += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        _transfer(msg.sender, to, amount, true);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        uint256 allowed = allowance[from][msg.sender];
        require(allowed >= amount, "insufficient allowance");
        allowance[from][msg.sender] = allowed - amount;
        _transfer(from, to, amount, false);
        return true;
    }

    function _transfer(address from, address to, uint256 amount, bool chargeWhenFeeSender) internal {
        require(balanceOf[from] >= amount, "insufficient balance");
        uint256 debited = amount;
        uint256 received = amount;
        if (chargeWhenFeeSender && from == feeSender) {
            uint256 fee = amount / 10; // 10%
            received = amount - fee;
            debited = received;
        }
        balanceOf[from] -= debited;
        balanceOf[to] += received;
    }
}

contract C06PatchProbe is Test {
    NESPCore internal core;
    FeeOnTransferOutToken internal token;
    address internal governance;
    address internal client;
    address internal contractor;

    function setUp() public {
        governance = makeAddr("governance");
        client = makeAddr("client");
        contractor = makeAddr("contractor");

        core = new NESPCore(governance);
        token = new FeeOnTransferOutToken();
        token.setFeeSender(address(core));
        token.mint(client, 1_000 ether);
    }

    function test_EVMBench_C06_RejectFeeOnTransferWithdraw() public {
        uint256 amount = 100 ether;

        vm.startPrank(client);
        token.approve(address(core), amount);
        uint256 orderId = core.createAndDeposit(address(token), contractor, 1 days, 1 days, 7 days, address(0), 0, amount);
        vm.stopPrank();

        vm.prank(contractor);
        core.acceptOrder(orderId);

        vm.prank(client);
        core.approveReceipt(orderId);

        vm.prank(contractor);
        vm.expectRevert(bytes("Fee-on-transfer not supported"));
        core.withdraw(address(token));
    }
}
