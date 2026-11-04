// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState} from "../../CONTRACTS/core/Types.sol";

contract ReentrantCancelToken {
    string public constant name = "ReentrantCancelToken";
    string public constant symbol = "RCT";
    uint8 public constant decimals = 18;

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    NESPCore public core;
    uint256 public targetOrderId;
    bool public armed;
    bool public entered;

    constructor(address coreAddr) {
        core = NESPCore(payable(coreAddr));
    }

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function setTargetOrderId(uint256 orderId) external {
        targetOrderId = orderId;
    }

    function arm(bool v) external {
        armed = v;
        if (!v) {
            entered = false;
        }
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        _transfer(msg.sender, to, amount);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        uint256 allowed = allowance[from][msg.sender];
        require(allowed >= amount, "insufficient allowance");
        allowance[from][msg.sender] = allowed - amount;

        if (armed && !entered && targetOrderId != 0) {
            entered = true;
            // Attempt to cancel as contractor during escrow deposit callback.
            try core.cancelOrder(targetOrderId) {
                // do nothing
            } catch {
                // expected when reentrancy guard works
            }
        }

        _transfer(from, to, amount);
        return true;
    }

    function _transfer(address from, address to, uint256 amount) internal {
        require(balanceOf[from] >= amount, "insufficient balance");
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
    }
}

contract DepositReentrancyTest is BaseTest {
    ReentrantCancelToken internal reentrantToken;

    function setUp() public override {
        super.setUp();
        reentrantToken = new ReentrantCancelToken(address(core));
        reentrantToken.mint(client, INITIAL_BALANCE);
    }

    function test_DepositEscrow_ReentrancyCannotCancelInitializedOrder() public {
        vm.prank(client);
        uint256 orderId = core.createOrder(address(reentrantToken), address(reentrantToken), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0);

        vm.startPrank(client);
        reentrantToken.approve(address(core), ESCROW_AMOUNT);
        vm.stopPrank();

        reentrantToken.setTargetOrderId(orderId);
        reentrantToken.arm(true);

        vm.prank(client);
        core.depositEscrow(orderId, ESCROW_AMOUNT);

        Order memory order = core.getOrder(orderId);
        assertEq(uint256(order.state), uint256(OrderState.Initialized), "reentrancy should not cancel order");
        assertEq(order.escrow, ESCROW_AMOUNT, "escrow amount mismatch");
    }

    function test_CreateAndDeposit_ReentrancyCannotCancelInitializedOrder() public {
        uint256 predictedOrderId = core.nextOrderId();
        reentrantToken.setTargetOrderId(predictedOrderId);
        reentrantToken.arm(true);

        vm.startPrank(client);
        reentrantToken.approve(address(core), ESCROW_AMOUNT);
        uint256 orderId = core.createAndDeposit(
            address(reentrantToken),
            address(reentrantToken),
            DUE_SEC,
            REV_SEC,
            DIS_SEC,
            address(0),
            0,
            ESCROW_AMOUNT
        );
        vm.stopPrank();

        assertEq(orderId, predictedOrderId, "unexpected order id");
        Order memory order = core.getOrder(orderId);
        assertEq(uint256(order.state), uint256(OrderState.Initialized), "reentrancy should not cancel order");
        assertEq(order.escrow, ESCROW_AMOUNT, "escrow amount mismatch");
    }
}
