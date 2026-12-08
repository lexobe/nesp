// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20Errors} from "@openzeppelin/contracts/interfaces/draft-IERC6093.sol";

contract ReentrantForToken is ERC20 {
    NESPCore public core;
    address public reClient;
    address public reContractor;
    bool public armed;

    constructor() ERC20("Reentrant", "RE") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }

    function arm(NESPCore core_, address client_, address contractor_) external {
        core = core_;
        reClient = client_;
        reContractor = contractor_;
        armed = true;
    }

    function transferFrom(address from, address to, uint256 value) public override returns (bool) {
        if (armed) {
            armed = false;
            core.createAndDepositFor(reClient, address(this), reContractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 1);
        }
        return super.transferFrom(from, to, value);
    }
}

contract CreateOrderForTest is BaseTest {
    address internal creator;

    function setUp() public override {
        super.setUp();
        creator = makeAddr("creator");
        vm.deal(creator, INITIAL_BALANCE);
        token.mint(creator, INITIAL_BALANCE);
        vm.label(creator, "Creator");
    }

    function _orderForETH(uint256 amount) internal returns (uint256 orderId) {
        vm.prank(creator);
        orderId = core.createAndDepositFor{value: amount}(
            client, address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, amount
        );
    }

    function _orderForERC20(uint256 amount) internal returns (uint256 orderId) {
        vm.startPrank(creator);
        token.approve(address(core), amount);
        orderId = core.createAndDepositFor(
            client, address(token), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, amount
        );
        vm.stopPrank();
    }

    function _pause() internal {
        vm.prank(governance);
        core.schedulePause(true);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
    }

    function _coreTopics(Vm.Log[] memory logs) internal view returns (bytes32[] memory topics) {
        uint256 n;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) n++;
        }
        topics = new bytes32[](n);
        uint256 j;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) topics[j++] = logs[i].topics[0];
        }
    }

    function _countTopic(Vm.Log[] memory logs, bytes32 topic) internal view returns (uint256 n) {
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core) && logs[i].topics[0] == topic) n++;
        }
    }

    function _signSettlement(
        uint256 pk,
        uint256 orderId,
        address tokenAddr,
        uint256 amountToSeller,
        address proposer,
        address acceptor,
        uint256 nonce,
        uint256 deadline
    ) internal view returns (bytes memory) {
        bytes32 structHash = keccak256(
            abi.encode(
                core.SETTLEMENT_TYPEHASH(), orderId, tokenAddr, amountToSeller, proposer, acceptor, nonce, deadline
            )
        );
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", core.DOMAIN_SEPARATOR(), structHash));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(pk, digest);
        return abi.encodePacked(r, s, v);
    }

    function test_CreateOrderFor_StoresDesignatedClient() public {
        vm.prank(creator);
        uint256 orderId = core.createOrderFor(
            client, address(token), contractor, DUE_SEC, REV_SEC, DIS_SEC, provider, uint16(FEE_BPS)
        , ForfeitPolicy.Default);

        Order memory o = core.getOrder(orderId);
        assertEq(o.client, client, "client must be the parameter");
        assertEq(o.contractor, contractor);
        assertEq(o.tokenAddr, address(token));
        assertEq(uint8(o.state), uint8(OrderState.Initialized));
        assertEq(o.escrow, 0);
        assertEq(o.dueSec, DUE_SEC);
        assertEq(o.revSec, REV_SEC);
        assertEq(o.disSec, DIS_SEC);
        assertEq(o.feeRecipient, provider);
        assertEq(o.feeBps, uint16(FEE_BPS));
        assertEq(o.startTime, 0);
        assertEq(o.readyAt, 0);
        assertEq(o.disputeStart, 0);
    }

    function test_CreateOrderFor_ZeroWindowsUseDefaults() public {
        vm.prank(creator);
        uint256 orderId = core.createOrderFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);

        Order memory o = core.getOrder(orderId);
        assertEq(o.dueSec, core.DEFAULT_DUE_SEC());
        assertEq(o.revSec, core.DEFAULT_REV_SEC());
        assertEq(o.disSec, core.DEFAULT_DIS_SEC());
    }

    function test_CreateOrderFor_SharesOrderIdSequence() public {
        uint256 a = _createETHOrder();
        vm.prank(creator);
        uint256 b = core.createOrderFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        uint256 c = _createETHOrder();
        assertEq(b, a + 1);
        assertEq(c, b + 1);
    }

    function test_CreateOrderFor_EmitsOrderCreatedThenOrderCreatedFor() public {
        uint256 expectedId = core.nextOrderId();

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreated(
            expectedId, client, contractor, address(0), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0
        );
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreatedFor(expectedId, creator);

        vm.prank(creator);
        core.createOrderFor(client, address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_ETH_EventOrder() public {
        uint256 expectedId = core.nextOrderId();

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreated(
            expectedId, client, contractor, address(0), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0
        );
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreatedFor(expectedId, creator);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.EscrowDeposited(expectedId, creator, ESCROW_AMOUNT, ESCROW_AMOUNT, address(0));

        vm.recordLogs();
        _orderForETH(ESCROW_AMOUNT);

        // Issue #8 appends ForfeitPolicySet as the last core event; the first three keep #4's order and adjacency.
        bytes32[] memory t = _coreTopics(vm.getRecordedLogs());
        assertEq(t.length, 4, "#4's three core events, then ForfeitPolicySet");
        assertEq(t[0], INESPEvents.OrderCreated.selector);
        assertEq(t[1], INESPEvents.OrderCreatedFor.selector);
        assertEq(t[2], INESPEvents.EscrowDeposited.selector);
        assertEq(t[3], INESPEvents.ForfeitPolicySet.selector);
    }

    function test_CreateAndDepositFor_ERC20_EventOrder() public {
        uint256 expectedId = core.nextOrderId();

        vm.recordLogs();
        _orderForERC20(ESCROW_AMOUNT);
        Vm.Log[] memory logs = vm.getRecordedLogs();

        // Issue #8 appends ForfeitPolicySet as the last core event; the first three keep #4's order and adjacency.
        bytes32[] memory t = _coreTopics(logs);
        assertEq(t.length, 4, "#4's three core events, then ForfeitPolicySet");
        assertEq(t[0], INESPEvents.OrderCreated.selector);
        assertEq(t[1], INESPEvents.OrderCreatedFor.selector);
        assertEq(t[2], INESPEvents.EscrowDeposited.selector);
        assertEq(t[3], INESPEvents.ForfeitPolicySet.selector);

        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core) && logs[i].topics[0] == INESPEvents.OrderCreatedFor.selector) {
                assertEq(uint256(logs[i].topics[1]), expectedId);
                assertEq(address(uint160(uint256(logs[i].topics[2]))), creator);
            }
            if (logs[i].emitter == address(core) && logs[i].topics[0] == INESPEvents.EscrowDeposited.selector) {
                assertEq(address(uint160(uint256(logs[i].topics[2]))), creator, "EscrowDeposited.from = caller");
            }
        }
    }

    function test_DirectEntries_DoNotEmitOrderCreatedFor() public {
        vm.recordLogs();
        _createETHOrder();
        _createAndDepositETH(ESCROW_AMOUNT);
        _createAndDepositERC20(ESCROW_AMOUNT);
        Vm.Log[] memory logs = vm.getRecordedLogs();

        assertEq(_countTopic(logs, INESPEvents.OrderCreated.selector), 3);
        assertEq(_countTopic(logs, INESPEvents.OrderCreatedFor.selector), 0, "direct entries must not emit");
    }

    function test_CreateOrderFor_ClientIsCaller_StillEmits() public {
        uint256 expectedId = core.nextOrderId();

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreatedFor(expectedId, client);

        vm.prank(client);
        uint256 orderId = core.createOrderFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        assertEq(core.getOrder(orderId).client, client);
    }

    function test_CreateOrderFor_RevertsOnZeroClient() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.createOrderFor(address(0), address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_RevertsOnZeroClient() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.createAndDepositFor{value: ESCROW_AMOUNT}(
            address(0), address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateOrderFor_RevertsOnSelfDealing() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createOrderFor(client, address(0), client, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_RevertsOnSelfDealing() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createAndDepositFor{value: ESCROW_AMOUNT}(
            contractor, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateOrderFor_RevertsOnZeroContractor() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.createOrderFor(client, address(0), address(0), 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateOrderFor_CallerMayBeContractor() public {
        vm.prank(contractor);
        uint256 orderId = core.createOrderFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        Order memory o = core.getOrder(orderId);
        assertEq(o.client, client);
        assertEq(o.contractor, contractor);
    }

    function test_CreateOrderFor_RevertsWhenPaused() public {
        _pause();
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createOrderFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_RevertsWhenPaused() public {
        _pause();
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createAndDepositFor{value: ESCROW_AMOUNT}(
            client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateOrderFor_FeeValidatorStillRequired() public {
        vm.prank(governance);
        core.setFeeValidator(address(0));

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrderFor(client, address(0), contractor, 0, 0, 0, provider, uint16(FEE_BPS), ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_ETH_FundedByCaller() public {
        uint256 clientBefore = client.balance;
        uint256 creatorBefore = creator.balance;
        uint256 coreBefore = address(core).balance;

        uint256 orderId = _orderForETH(ESCROW_AMOUNT);

        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT);
        assertEq(creator.balance, creatorBefore - ESCROW_AMOUNT, "caller pays");
        assertEq(client.balance, clientBefore, "client pays nothing");
        assertEq(address(core).balance, coreBefore + ESCROW_AMOUNT);
    }

    function test_CreateAndDepositFor_ETH_ValueMismatchReverts() public {
        vm.prank(creator);
        vm.expectRevert(bytes("ETH mismatch"));
        core.createAndDepositFor{value: ESCROW_AMOUNT - 1}(
            client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateAndDepositFor_ZeroAmountReverts() public {
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.createAndDepositFor(client, address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 0);
    }

    function test_CreateAndDepositFor_ERC20_PullsFromCallerNotClient() public {
        vm.prank(client);
        token.approve(address(core), type(uint256).max);

        uint256 clientBefore = token.balanceOf(client);
        uint256 creatorBefore = token.balanceOf(creator);
        uint256 coreBefore = token.balanceOf(address(core));

        uint256 orderId = _orderForERC20(ESCROW_AMOUNT);

        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT);
        assertEq(token.balanceOf(creator), creatorBefore - ESCROW_AMOUNT, "caller pays");
        assertEq(token.balanceOf(client), clientBefore, "client balance untouched");
        assertEq(token.allowance(client, address(core)), type(uint256).max, "client allowance untouched");
        assertEq(token.balanceOf(address(core)), coreBefore + ESCROW_AMOUNT);
    }

    function test_CreateAndDepositFor_ERC20_NeverSpendsClientAllowance() public {
        vm.prank(client);
        token.approve(address(core), type(uint256).max);
        uint256 clientBefore = token.balanceOf(client);

        vm.prank(creator);
        vm.expectRevert(
            abi.encodeWithSelector(
                IERC20Errors.ERC20InsufficientAllowance.selector, address(core), 0, ESCROW_AMOUNT
            )
        );
        core.createAndDepositFor(client, address(token), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT);

        assertEq(token.balanceOf(client), clientBefore);
    }

    function test_CreateAndDepositFor_ERC20_RejectsMsgValue() public {
        vm.startPrank(creator);
        token.approve(address(core), ESCROW_AMOUNT);
        vm.expectRevert(bytes("No ETH for ERC20"));
        core.createAndDepositFor{value: 1}(
            client, address(token), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        vm.stopPrank();
    }

    function test_ThirdPartyTopUp_AfterFor_RefundsToClient() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _depositETH(orderId, 1 ether, thirdParty);
        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT + 1 ether);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT + 1 ether);
        _assertWithdrawable(address(0), creator, 0);
        _assertWithdrawable(address(0), thirdParty, 0);
    }

    function test_Creator_NoPermission_Initialized() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Creator_NoPermission_Executing() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.approveReceipt(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.raiseDispute(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.extendDue(orderId, DUE_SEC + 1);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.markReady(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.extendReview(orderId, REV_SEC + 1);

        vm.warp(core.getOrder(orderId).startTime + DUE_SEC);
        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Creator_NoPermission_Reviewing() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.approveReceipt(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.raiseDispute(orderId);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Creator_CannotSettleWithSigs() public {
        uint256 creatorPk = 0xC0FFEE;
        address signingCreator = vm.addr(creatorPk);
        vm.deal(signingCreator, INITIAL_BALANCE);

        vm.prank(signingCreator);
        uint256 orderId = core.createAndDepositFor{value: ESCROW_AMOUNT}(
            client, address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        _toDisputing(orderId);

        uint256 deadline = block.timestamp + 1 hours;
        bytes memory sig = _signSettlement(
            creatorPk, orderId, address(0), 0, signingCreator, contractor, 0, deadline
        );
        vm.prank(signingCreator);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.settleWithSigs(orderId, 0, signingCreator, contractor, 0, deadline, sig, sig);
    }

    function test_Client_CancelInitialized_RefundAndWithdraw_ETH() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertState(orderId, OrderState.Cancelled);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), creator, 0);

        uint256 before = client.balance;
        vm.prank(client);
        core.withdraw(address(0));
        assertEq(client.balance, before + ESCROW_AMOUNT);

        vm.prank(creator);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
    }

    function test_Client_CancelInitialized_RefundAndWithdraw_ERC20() public {
        uint256 orderId = _orderForERC20(ESCROW_AMOUNT);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(token), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(token), creator, 0);

        uint256 before = token.balanceOf(client);
        vm.prank(client);
        core.withdraw(address(token));
        assertEq(token.balanceOf(client), before + ESCROW_AMOUNT);
    }

    function test_Client_ApproveReceipt_PaysContractor() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(client);
        core.approveReceipt(orderId);
        _assertState(orderId, OrderState.Settled);
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), client, 0);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_Client_CancelAfterDue_RefundToClient() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toExecuting(orderId);
        vm.warp(core.getOrder(orderId).startTime + DUE_SEC);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_Client_ExtendDue() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(client);
        core.extendDue(orderId, DUE_SEC * 2);
        assertEq(core.getOrder(orderId).dueSec, DUE_SEC * 2);
    }

    function test_Contractor_CancelExecuting_RefundToClient() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(contractor);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_Contractor_CancelReviewing_RefundToClient() public {
        uint256 orderId = _orderForERC20(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(contractor);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(token), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(token), creator, 0);
    }

    function test_TimeoutSettle_PaysContractor() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toReviewing(orderId);
        vm.warp(core.getOrder(orderId).readyAt + REV_SEC);

        core.timeoutSettle(orderId);
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_Client_RaiseDispute_ThenForfeit() public {
        uint256 orderId = _orderForETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(client);
        core.raiseDispute(orderId);
        _assertState(orderId, OrderState.Disputing);

        vm.warp(core.getOrder(orderId).disputeStart + DIS_SEC);
        core.timeoutForfeit(orderId);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
        _assertWithdrawable(address(0), client, 0);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_Client_SettleWithSigs_RefundToClient() public {
        uint256 clientPk = 0xA11CE;
        uint256 contractorPk = 0xB0B;
        address sClient = vm.addr(clientPk);
        address sContractor = vm.addr(contractorPk);

        vm.prank(creator);
        uint256 orderId = core.createAndDepositFor{value: ESCROW_AMOUNT}(
            sClient, address(0), sContractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        vm.prank(sContractor);
        core.acceptOrder(orderId);
        vm.prank(sClient);
        core.raiseDispute(orderId);

        uint256 amount = 4 ether;
        uint256 deadline = block.timestamp + 1 hours;
        bytes memory sigC = _signSettlement(clientPk, orderId, address(0), amount, sClient, sContractor, 0, deadline);
        bytes memory sigK =
            _signSettlement(contractorPk, orderId, address(0), amount, sClient, sContractor, 0, deadline);

        vm.prank(sClient);
        core.settleWithSigs(orderId, amount, sClient, sContractor, 0, deadline, sigC, sigK);

        _assertState(orderId, OrderState.Settled);
        _assertWithdrawable(address(0), sContractor, amount);
        _assertWithdrawable(address(0), sClient, ESCROW_AMOUNT - amount);
        _assertWithdrawable(address(0), creator, 0);
    }

    function test_OldCreateOrder_ClientIsCaller() public {
        uint256 orderId = _createETHOrder();
        assertEq(core.getOrder(orderId).client, client);
    }

    function test_OldCreateAndDeposit_PullsFromCaller() public {
        uint256 before = token.balanceOf(client);
        uint256 orderId = _createAndDepositERC20(ESCROW_AMOUNT);
        assertEq(core.getOrder(orderId).client, client);
        assertEq(token.balanceOf(client), before - ESCROW_AMOUNT);
    }

    function test_OldCreateOrder_SelfDealingStillRejected() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createOrder(address(0), client, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDepositFor_ReentrancyBlocked() public {
        ReentrantForToken re = new ReentrantForToken();
        re.mint(creator, ESCROW_AMOUNT);
        re.arm(core, client, contractor);

        vm.startPrank(creator);
        re.approve(address(core), ESCROW_AMOUNT);
        vm.expectRevert(NESPCore.ErrReentrant.selector);
        core.createAndDepositFor(client, address(re), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT);
        vm.stopPrank();

        assertEq(core.nextOrderId(), 1, "no order persisted");
        assertEq(re.balanceOf(address(core)), 0);
    }

    function testFuzz_CreateOrderFor_ClientIsParameter(address caller, address client_, address contractor_)
        public
    {
        vm.assume(client_ != address(0) && contractor_ != address(0) && contractor_ != client_);

        vm.prank(caller);
        uint256 orderId = core.createOrderFor(client_, address(0), contractor_, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);

        Order memory o = core.getOrder(orderId);
        assertEq(o.client, client_);
        assertEq(o.contractor, contractor_);
    }

    function testFuzz_CreateOrderFor_RevertsIffInvalid(address caller, address client_, address contractor_) public {
        bool valid = client_ != address(0) && contractor_ != address(0) && contractor_ != client_;
        vm.prank(caller);
        try core.createOrderFor(client_, address(0), contractor_, 0, 0, 0, address(0), 0, ForfeitPolicy.Default) returns (uint256) {
            assertTrue(valid, "invalid parameters were accepted");
        } catch {
            assertFalse(valid, "valid parameters were rejected");
        }
    }

    function testFuzz_CreateOrderFor_MatchesCreateOrder(address caller, uint48 dueSec, uint48 revSec, uint48 disSec)
        public
    {
        vm.prank(client);
        uint256 a = core.createOrder(address(token), contractor, dueSec, revSec, disSec, provider, uint16(FEE_BPS), ForfeitPolicy.Default);
        vm.prank(caller);
        uint256 b =
            core.createOrderFor(client, address(token), contractor, dueSec, revSec, disSec, provider, uint16(FEE_BPS), ForfeitPolicy.Default);

        assertEq(keccak256(abi.encode(core.getOrder(a))), keccak256(abi.encode(core.getOrder(b))));
    }

    function testFuzz_CreateAndDepositFor_ETH_FundedByCaller(uint256 amount) public {
        amount = bound(amount, 1, INITIAL_BALANCE);
        uint256 clientBefore = client.balance;
        uint256 creatorBefore = creator.balance;

        uint256 orderId = _orderForETH(amount);

        assertEq(core.getOrder(orderId).escrow, amount);
        assertEq(creator.balance, creatorBefore - amount);
        assertEq(client.balance, clientBefore);
    }

    function testFuzz_CreateAndDepositFor_ERC20_FundedByCaller(uint256 amount) public {
        amount = bound(amount, 1, INITIAL_BALANCE);
        vm.prank(client);
        token.approve(address(core), type(uint256).max);
        uint256 clientBefore = token.balanceOf(client);
        uint256 creatorBefore = token.balanceOf(creator);

        uint256 orderId = _orderForERC20(amount);

        assertEq(core.getOrder(orderId).escrow, amount);
        assertEq(token.balanceOf(creator), creatorBefore - amount);
        assertEq(token.balanceOf(client), clientBefore);
    }
}
