// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {NESPHarness} from "nesp-harness/NESPHarness.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "core/Types.sol";

contract CallbackToken {
    NESPCore public core;
    uint256 public orderId;
    bytes public payload;
    bool public entered;
    bool public innerSucceeded;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    constructor(NESPCore core_) {
        core = core_;
    }

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function arm(uint256 id, bytes calldata data) external {
        orderId = id;
        payload = data;
        entered = false;
        innerSucceeded = false;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        _move(msg.sender, to, amount);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        allowance[from][msg.sender] -= amount;
        if (!entered && payload.length > 0) {
            entered = true;
            (bool ok,) = address(core).call(payload);
            innerSucceeded = ok;
        }
        _move(from, to, amount);
        return true;
    }

    function _move(address from, address to, uint256 amount) internal {
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
    }
}

contract ReenterPull {
    NESPCore public core;
    bool public entered;
    bool public secondOk;
    bytes public payload;

    constructor(NESPCore core_, bytes memory payload_) {
        core = core_;
        payload = payload_;
    }

    function setPayload(bytes calldata data) external {
        payload = data;
    }

    function pullEth() external {
        core.withdraw(address(0));
    }

    function pullForfeit(uint256 amount) external {
        core.withdrawDonation(address(0), address(this), amount);
    }

    receive() external payable {
        if (entered) return;
        entered = true;
        (bool ok,) = address(core).call(payload);
        secondOk = ok;
    }
}

contract StaticValidator {
    NESPCore public core;
    uint256 public orderId;
    bool public mutated;

    constructor(NESPCore core_) {
        core = core_;
    }

    function setOrder(uint256 id) external {
        orderId = id;
    }

    function validate(address, uint16) external returns (bool) {
        try core.cancelOrder(orderId) {
            mutated = true;
        } catch {
            mutated = false;
        }
        return true;
    }
}

contract DepositDuringWithdraw {
    NESPCore public core;
    uint256 public target;
    bool public entered;
    bool public deposited;

    constructor(NESPCore core_) {
        core = core_;
    }

    function arm(uint256 id) external {
        target = id;
    }

    function pull() external {
        core.withdraw(address(0));
    }

    receive() external payable {
        if (entered) return;
        entered = true;
        try core.depositEscrow{value: 1}(target, 1) {
            deposited = true;
        } catch {}
    }
}

contract ClientDuringWithdraw {
    NESPCore public core;
    uint256 public executingId;
    bool public extended;

    constructor(NESPCore core_) {
        core = core_;
    }

    function setExecuting(uint256 id) external {
        executingId = id;
    }

    function pull() external {
        core.withdraw(address(0));
    }

    receive() external payable {
        try core.extendDue(executingId, 500) {
            extended = true;
        } catch {}
    }
}

/// @notice Reentrancy across deposit, withdraw, withdrawDonation, and the fee validator.
contract ReentrancySkillTest is NESPHarness {
    function test_deposit_callback_cannot_cancel_or_rewrite_escrow() public {
        CallbackToken taxed = new CallbackToken(core);
        taxed.mint(client, 50 ether);
        vm.prank(client);
        uint256 id = core.createOrder(address(taxed), contractor, DUE, REV, DIS, address(0), 0);
        taxed.arm(id, abi.encodeWithSignature("cancelOrder(uint256)", id));
        vm.startPrank(client);
        taxed.approve(address(core), 4 ether);
        core.depositEscrow(id, 4 ether);
        vm.stopPrank();
        Order memory order = core.getOrder(id);
        assertTrue(taxed.entered());
        assertFalse(taxed.innerSucceeded());
        assertEq(uint256(order.state), uint256(OrderState.Initialized));
        assertEq(order.escrow, 4 ether);
    }

    function test_create_and_deposit_callback_cannot_cancel() public {
        CallbackToken taxed = new CallbackToken(core);
        taxed.mint(client, 50 ether);
        uint256 predicted = core.nextOrderId();
        taxed.arm(predicted, abi.encodeWithSignature("cancelOrder(uint256)", predicted));
        vm.startPrank(client);
        taxed.approve(address(core), 2 ether);
        uint256 id = core.createAndDeposit(
            address(taxed), contractor, DUE, REV, DIS, address(0), 0, 2 ether
        );
        vm.stopPrank();
        assertEq(id, predicted);
        assertFalse(taxed.innerSucceeded());
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Initialized));
        assertEq(core.getOrder(id).escrow, 2 ether);
    }

    function test_deposit_callback_cannot_reenter_guarded_entries() public {
        CallbackToken taxed = new CallbackToken(core);
        taxed.mint(client, 50 ether);
        vm.prank(client);
        uint256 id = core.createOrder(address(taxed), contractor, DUE, REV, DIS, address(0), 0);
        taxed.arm(id, abi.encodeWithSignature("acceptOrder(uint256)", id));
        vm.startPrank(client);
        taxed.approve(address(core), 1 ether);
        core.depositEscrow(id, 1 ether);
        vm.stopPrank();
        assertFalse(taxed.innerSucceeded());
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Initialized));
        taxed.arm(id, abi.encodeWithSignature("withdraw(address)", address(0)));
        vm.startPrank(client);
        taxed.approve(address(core), 1 ether);
        core.depositEscrow(id, 1 ether);
        vm.stopPrank();
        assertFalse(taxed.innerSucceeded());
        assertEq(core.getOrder(id).escrow, 2 ether);
    }

    /// issue #11: setForfeitPolicy holds the lock. The token itself is the client, so inside the deposit's
    /// transferFrom its call passes the caller and state checks and can only fail on the lock.
    function test_deposit_callback_cannot_change_forfeit_policy() public {
        CallbackToken taxed = new CallbackToken(core);
        taxed.mint(client, 50 ether);
        vm.prank(address(taxed));
        uint256 id = core.createOrder(address(taxed), contractor, DUE, REV, DIS, address(0), 0);
        assertEq(core.getOrder(id).client, address(taxed));
        taxed.arm(id, abi.encodeWithSignature("setForfeitPolicy(uint256,uint8)", id, uint8(ForfeitPolicy.Lock)));
        vm.startPrank(client);
        taxed.approve(address(core), 1 ether);
        core.depositEscrow(id, 1 ether);
        vm.stopPrank();
        assertTrue(taxed.entered());
        assertFalse(taxed.innerSucceeded());
        assertEq(uint256(core.getOrder(id).forfeitPolicy), uint256(ForfeitPolicy.Donate));
        assertEq(core.getOrder(id).escrow, 1 ether);
    }

    function test_deposit_callback_cannot_change_contractor() public {
        CallbackToken taxed = new CallbackToken(core);
        taxed.mint(client, 50 ether);
        vm.prank(address(taxed));
        uint256 id = core.createOrder(address(taxed), contractor, DUE, REV, DIS, address(0), 0);
        taxed.arm(id, abi.encodeCall(core.setContractor, (id, stranger)));
        vm.startPrank(client);
        taxed.approve(address(core), 1 ether);
        core.depositEscrow(id, 1 ether);
        vm.stopPrank();
        assertTrue(taxed.entered());
        assertFalse(taxed.innerSucceeded());
        assertEq(core.getOrder(id).contractor, contractor);
        assertEq(core.getOrder(id).escrow, 1 ether);
    }

    function test_withdraw_callback_cannot_withdraw_twice() public {
        ReenterPull puller = new ReenterPull(core, abi.encodeWithSignature("withdraw(address)", address(0)));
        vm.deal(address(puller), 1 ether);
        vm.prank(client);
        uint256 id = core.createOrder(address(0), address(puller), DUE, REV, DIS, address(0), 0);
        vm.prank(client);
        core.depositEscrow{value: ONE}(id, ONE);
        vm.prank(address(puller));
        core.acceptOrder(id);
        vm.prank(client);
        core.approveReceipt(id);
        uint256 before = address(puller).balance;
        puller.pullEth();
        assertTrue(puller.entered());
        assertFalse(puller.secondOk());
        assertEq(address(puller).balance, before + ONE);
        assertEq(core.withdrawableOf(address(0), address(puller)), 0);
        assertEq(address(core).balance, 0);
    }

    function test_withdraw_forfeit_callback_cannot_pull_twice() public {
        ReenterPull puller = new ReenterPull(core, "");
        puller.setPayload(
            abi.encodeWithSignature("withdrawDonation(address,address,uint256)", address(0), address(puller), ONE)
        );
        vm.prank(governance);
        core.setGovernance(address(puller));
        vm.prank(address(puller));
        core.acceptGovernance();
        uint256 id = _ethOrder();
        _depositEth(id, ONE);
        _toDisputing(id);
        vm.warp(core.getOrder(id).disputeStart + DIS);
        vm.prank(stranger);
        core.timeoutForfeit(id);
        uint256 before = address(puller).balance;
        puller.pullForfeit(ONE);
        assertTrue(puller.entered());
        assertFalse(puller.secondOk());
        assertEq(address(puller).balance, before + ONE);
        assertEq(core.donationBalance(address(0)), 0);
    }

    function test_fee_validator_staticcall_cannot_cancel() public {
        uint256 existing = _ethOrder();
        _depositEth(existing, ONE);
        StaticValidator validator = new StaticValidator(core);
        validator.setOrder(existing);
        vm.prank(governance);
        core.setFeeValidator(address(validator));
        vm.prank(client);
        (bool ok,) = address(core).call(
            abi.encodeWithSignature(
                "createOrder(address,address,uint48,uint48,uint48,address,uint16)",
                address(0),
                contractor,
                DUE,
                REV,
                DIS,
                feeTo,
                uint16(100)
            )
        );
        assertFalse(validator.mutated());
        assertEq(uint256(core.getOrder(existing).state), uint256(OrderState.Initialized));
        assertEq(core.getOrder(existing).escrow, ONE);
        if (ok) {
            assertEq(core.getOrder(existing + 1).client, client);
        } else {
            assertEq(core.getOrder(existing + 1).client, address(0));
        }
    }

    function test_withdraw_callback_cannot_deposit_another_order() public {
        DepositDuringWithdraw puller = new DepositDuringWithdraw(core);
        vm.deal(address(puller), 1 ether);
        vm.prank(address(puller));
        uint256 refundId = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        vm.prank(address(puller));
        core.depositEscrow{value: ONE}(refundId, ONE);
        vm.prank(address(puller));
        core.cancelOrder(refundId);

        uint256 target = _ethOrder();
        puller.arm(target);
        puller.pull();
        assertTrue(puller.entered());
        assertFalse(puller.deposited());
        assertEq(core.getOrder(target).escrow, 0);
        assertEq(core.withdrawableOf(address(0), address(puller)), 0);
    }

    function test_client_can_extend_due_from_withdraw_callback() public {
        ClientDuringWithdraw hook = new ClientDuringWithdraw(core);
        vm.deal(address(hook), 10 ether);
        vm.prank(address(hook));
        uint256 refundId = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        vm.prank(address(hook));
        core.depositEscrow{value: ONE}(refundId, ONE);
        vm.prank(address(hook));
        core.cancelOrder(refundId);

        vm.prank(address(hook));
        uint256 live = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0);
        vm.prank(address(hook));
        core.depositEscrow{value: 1}(live, 1);
        vm.prank(contractor);
        core.acceptOrder(live);
        hook.setExecuting(live);
        hook.pull();
        assertTrue(hook.extended());
        assertEq(core.getOrder(live).dueSec, 500);
        assertEq(core.withdrawableOf(address(0), address(hook)), 0);
    }
}
