// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Vm} from "forge-std/Vm.sol";
import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, BalanceKind, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../CONTRACTS/interfaces/INESPEvents.sol";
import {MockERC1271Wallet} from "../../CONTRACTS/mocks/MockERC1271Wallet.sol";
import {AlwaysYesValidator} from "../../CONTRACTS/mocks/AlwaysYesValidator.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20Errors} from "@openzeppelin/contracts/interfaces/draft-IERC6093.sol";

/// Token whose transferFrom reenters createAndDeposit once.
contract ReentrantCreateToken is ERC20 {
    NESPCore public core;
    address public reContractor;
    bool public armed;

    constructor() ERC20("Reentrant", "RE") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }

    function arm(NESPCore core_, address contractor_) external {
        core = core_;
        reContractor = contractor_;
        armed = true;
    }

    function transferFrom(address from, address to, uint256 value) public override returns (bool) {
        if (armed) {
            armed = false;
            core.createAndDeposit(address(this), reContractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 1);
        }
        return super.transferFrom(from, to, value);
    }
}

/// Issue #9 (WP §6.1, §6.3, §6.4, CHG-2026-12-08b): createOrder and createAndDeposit are the only creation entries,
/// and the client of an order is msg.sender, the wallet that calls them (EOA or contract wallet), never tx.origin.
///
/// This file replaces TESTS/unit/CreateOrderFor.t.sol, which tested #4's on-behalf entries and was last present at
/// commit 9a77b32. The properties that still apply are checked here on the direct entries: who the buyer is, who
/// pays, that a wallet funding an order it is not a party to gains no permission and no credit, that refunds go to
/// the client, and that a token callback cannot reenter creation. A wallet that funds an order through a
/// depositEscrow gift (`outsider`) stands in for the retired on-behalf creator. Tests that only made sense for the
/// on-behalf entries (designated client, OrderCreatedFor, zero client, caller may be the contractor, shared id
/// sequence across entries, the For-versus-direct differential) are retired with them; TESTS/README.md lists them.
contract DirectCreateTest is BaseTest {
    address internal outsider;

    function setUp() public override {
        super.setUp();
        outsider = makeAddr("outsider");
        vm.deal(outsider, INITIAL_BALANCE);
        token.mint(outsider, INITIAL_BALANCE);
        vm.label(outsider, "Outsider");
    }

    // ------------------------------------------------------------------
    // helpers
    // ------------------------------------------------------------------

    /// The client creates the order; the outsider funds it with a depositEscrow gift.
    function _giftedOrderETH(uint256 amount) internal returns (uint256 orderId) {
        vm.prank(client);
        orderId = core.createOrder(address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
        vm.prank(outsider);
        core.depositEscrow{value: amount}(orderId, amount);
    }

    function _giftedOrderERC20(uint256 amount) internal returns (uint256 orderId) {
        vm.prank(client);
        orderId =
            core.createOrder(address(token), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
        vm.startPrank(outsider);
        token.approve(address(core), amount);
        core.depositEscrow(orderId, amount);
        vm.stopPrank();
    }

    function _pause() internal {
        vm.prank(governance);
        core.schedulePause(true);
        vm.warp(block.timestamp + core.PAUSE_DELAY());
        core.executePause();
    }

    function _coreLogs(Vm.Log[] memory logs) internal view returns (Vm.Log[] memory out) {
        uint256 n;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) n++;
        }
        out = new Vm.Log[](n);
        n = 0;
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].emitter == address(core)) out[n++] = logs[i];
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

    // ------------------------------------------------------------------
    // buyer identity, payer and events of the direct entries
    // ------------------------------------------------------------------

    function test_CreateOrder_StoresCallerAsClient() public {
        vm.prank(client);
        uint256 orderId =
            core.createOrder(address(token), contractor, DUE_SEC, REV_SEC, DIS_SEC, provider, uint16(FEE_BPS), ForfeitPolicy.Lock);

        Order memory o = core.getOrder(orderId);
        assertEq(o.client, client, "client is the caller");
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
        assertEq(uint8(o.forfeitPolicy), uint8(ForfeitPolicy.Lock));
    }

    function test_CreateOrder_ZeroWindowsUseDefaults() public {
        vm.prank(client);
        uint256 orderId = core.createOrder(address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);

        Order memory o = core.getOrder(orderId);
        assertEq(o.dueSec, core.DEFAULT_DUE_SEC());
        assertEq(o.revSec, core.DEFAULT_REV_SEC());
        assertEq(o.disSec, core.DEFAULT_DIS_SEC());
    }

    /// A contract wallet that calls the entry is the client and the payer; the EOA behind it (tx.origin) is neither.
    function test_ContractWallet_CreatesAsClient_NotTxOrigin() public {
        address owner = makeAddr("walletOwner");
        MockERC1271Wallet wallet = new MockERC1271Wallet(owner);
        vm.deal(address(wallet), ESCROW_AMOUNT);
        uint256 ownerBefore = owner.balance;

        vm.prank(owner, owner);
        bytes memory ret = wallet.execute(
            address(core),
            ESCROW_AMOUNT,
            abi.encodeCall(
                core.createAndDeposit,
                (address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT)
            )
        );
        uint256 orderId = abi.decode(ret, (uint256));

        assertEq(core.getOrder(orderId).client, address(wallet), "client is the calling wallet");
        assertTrue(core.getOrder(orderId).client != owner, "tx.origin is not the client");
        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT);
        assertEq(address(wallet).balance, 0, "the wallet paid");
        assertEq(owner.balance, ownerBefore, "tx.origin did not pay");

        vm.prank(owner);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);

        vm.prank(owner, owner);
        wallet.execute(address(core), 0, abi.encodeCall(core.cancelOrder, (orderId)));
        _assertWithdrawable(address(0), address(wallet), ESCROW_AMOUNT);
        _assertWithdrawable(address(0), owner, 0);
    }

    function test_CreateOrder_EventOrder() public {
        uint256 expectedId = core.nextOrderId();

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreated(expectedId, client, contractor, address(0), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.ForfeitPolicySet(expectedId, ForfeitPolicy.Donate);

        vm.recordLogs();
        vm.prank(client);
        core.createOrder(address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
        assertEq(_coreLogs(vm.getRecordedLogs()).length, 2, "OrderCreated, ForfeitPolicySet");
    }

    function test_CreateAndDeposit_ETH_EventOrder() public {
        uint256 expectedId = core.nextOrderId();

        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.OrderCreated(expectedId, client, contractor, address(0), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0);
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.EscrowDeposited(expectedId, client, ESCROW_AMOUNT, ESCROW_AMOUNT, address(0));
        vm.expectEmit(true, true, true, true, address(core));
        emit INESPEvents.ForfeitPolicySet(expectedId, ForfeitPolicy.Donate);

        vm.recordLogs();
        _createAndDepositETH(ESCROW_AMOUNT);
        assertEq(_coreLogs(vm.getRecordedLogs()).length, 3, "OrderCreated, EscrowDeposited, ForfeitPolicySet");
    }

    function test_CreateAndDeposit_ERC20_EventOrder() public {
        uint256 expectedId = core.nextOrderId();
        vm.recordLogs();
        _createAndDepositERC20(ESCROW_AMOUNT);
        Vm.Log[] memory logs = _coreLogs(vm.getRecordedLogs());

        assertEq(logs.length, 3);
        assertEq(logs[0].topics[0], INESPEvents.OrderCreated.selector);
        assertEq(uint256(logs[0].topics[1]), expectedId);
        assertEq(address(uint160(uint256(logs[0].topics[2]))), client, "OrderCreated.client = caller");
        assertEq(logs[1].topics[0], INESPEvents.EscrowDeposited.selector);
        assertEq(address(uint160(uint256(logs[1].topics[2]))), client, "EscrowDeposited.from = caller");
        assertEq(logs[2].topics[0], INESPEvents.ForfeitPolicySet.selector);
    }

    /// The retired on-behalf selectors (#4 and #8 forms) are not part of the ABI: calls revert and create nothing,
    /// and no creation emits the retired OrderCreatedFor topic.
    function test_RetiredOnBehalfEntriesAbsent() public {
        bytes[4] memory calls = [
            abi.encodeWithSignature(
                "createOrderFor(address,address,address,uint48,uint48,uint48,address,uint16)",
                client, address(0), contractor, 0, 0, 0, address(0), 0
            ),
            abi.encodeWithSignature(
                "createAndDepositFor(address,address,address,uint48,uint48,uint48,address,uint16,uint256)",
                client, address(0), contractor, 0, 0, 0, address(0), 0, 1 ether
            ),
            abi.encodeWithSignature(
                "createOrderFor(address,address,address,uint48,uint48,uint48,address,uint16,uint8)",
                client, address(0), contractor, 0, 0, 0, address(0), 0, 0
            ),
            abi.encodeWithSignature(
                "createAndDepositFor(address,address,address,uint48,uint48,uint48,address,uint16,uint8,uint256)",
                client, address(0), contractor, 0, 0, 0, address(0), 0, 0, 1 ether
            )
        ];
        uint256 before = core.nextOrderId();
        for (uint256 i = 0; i < calls.length; i++) {
            vm.prank(outsider);
            (bool ok,) = address(core).call{value: i % 2 == 1 ? 1 ether : 0}(calls[i]);
            assertFalse(ok, "retired selector still callable");
        }
        assertEq(core.nextOrderId(), before, "no order created");

        bytes32 retired = keccak256("OrderCreatedFor(uint256,address)");
        vm.recordLogs();
        _createETHOrder();
        _createAndDepositETH(ESCROW_AMOUNT);
        _createAndDepositERC20(ESCROW_AMOUNT);
        Vm.Log[] memory logs = _coreLogs(vm.getRecordedLogs());
        for (uint256 i = 0; i < logs.length; i++) {
            assertTrue(logs[i].topics[0] != retired, "OrderCreatedFor emitted");
        }
    }

    function test_CreateOrder_RevertsOnSelfDealing() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createOrder(address(0), client, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDeposit_RevertsOnSelfDealing() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrSelfDealing.selector);
        core.createAndDeposit{value: ESCROW_AMOUNT}(
            address(0), client, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateOrder_RevertsOnZeroContractor() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        core.createOrder(address(0), address(0), 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateOrder_RevertsWhenPaused() public {
        _pause();
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
    }

    function test_CreateAndDeposit_RevertsWhenPaused() public {
        _pause();
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrPaused.selector);
        core.createAndDeposit{value: ESCROW_AMOUNT}(
            address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateOrder_FeeValidatorStillRequired() public {
        vm.prank(governance);
        core.setFeeValidator(address(0));

        vm.prank(client);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.createOrder(address(0), contractor, 0, 0, 0, provider, uint16(FEE_BPS), ForfeitPolicy.Default);
    }

    function test_CreateAndDeposit_ETH_FundedByCaller() public {
        uint256 clientBefore = client.balance;
        uint256 outsiderBefore = outsider.balance;
        uint256 coreBefore = address(core).balance;

        uint256 orderId = _createAndDepositETH(ESCROW_AMOUNT);

        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT);
        assertEq(client.balance, clientBefore - ESCROW_AMOUNT, "caller pays");
        assertEq(outsider.balance, outsiderBefore, "nobody else pays");
        assertEq(address(core).balance, coreBefore + ESCROW_AMOUNT);
    }

    function test_CreateAndDeposit_ETH_ValueMismatchReverts() public {
        vm.prank(client);
        vm.expectRevert(bytes("ETH mismatch"));
        core.createAndDeposit{value: ESCROW_AMOUNT - 1}(
            address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
    }

    function test_CreateAndDeposit_ZeroAmountReverts() public {
        vm.prank(client);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.createAndDeposit(address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, 0);
    }

    function test_CreateAndDeposit_ERC20_RejectsMsgValue() public {
        vm.startPrank(client);
        token.approve(address(core), ESCROW_AMOUNT);
        vm.expectRevert(bytes("No ETH for ERC20"));
        core.createAndDeposit{value: 1}(
            address(token), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        vm.stopPrank();
    }

    function test_CreateAndDeposit_ERC20_PullsFromCaller() public {
        uint256 clientBefore = token.balanceOf(client);
        uint256 outsiderBefore = token.balanceOf(outsider);
        uint256 coreBefore = token.balanceOf(address(core));

        uint256 orderId = _createAndDepositERC20(ESCROW_AMOUNT);

        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT);
        assertEq(token.balanceOf(client), clientBefore - ESCROW_AMOUNT, "caller pays");
        assertEq(token.balanceOf(outsider), outsiderBefore, "nobody else pays");
        assertEq(token.balanceOf(address(core)), coreBefore + ESCROW_AMOUNT);
    }

    /// A wallet that approved the core is never debited by someone else's creation.
    function test_CreateAndDeposit_ERC20_NeverPullsFromNonCaller() public {
        vm.prank(outsider);
        token.approve(address(core), type(uint256).max);
        uint256 outsiderBefore = token.balanceOf(outsider);

        vm.prank(client);
        vm.expectRevert(
            abi.encodeWithSelector(IERC20Errors.ERC20InsufficientAllowance.selector, address(core), 0, ESCROW_AMOUNT)
        );
        core.createAndDeposit(address(token), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT);

        assertEq(token.balanceOf(outsider), outsiderBefore, "outsider balance untouched");
        assertEq(token.allowance(outsider, address(core)), type(uint256).max, "outsider allowance untouched");
    }

    function test_CreateAndDeposit_ReentrancyBlocked() public {
        ReentrantCreateToken re = new ReentrantCreateToken();
        re.mint(client, ESCROW_AMOUNT);
        re.arm(core, contractor);

        vm.startPrank(client);
        re.approve(address(core), ESCROW_AMOUNT);
        vm.expectRevert(NESPCore.ErrReentrant.selector);
        core.createAndDeposit(address(re), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT);
        vm.stopPrank();

        assertEq(core.nextOrderId(), 1, "no order persisted");
        assertEq(re.balanceOf(address(core)), 0);
    }

    // ------------------------------------------------------------------
    // a wallet that funds an order it is not a party to (mapped from #4's creator)
    // ------------------------------------------------------------------

    function test_OutsiderTopUp_RefundsToClient() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _depositETH(orderId, 1 ether, thirdParty);
        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT + 1 ether);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT + 1 ether);
        _assertWithdrawable(address(0), outsider, 0);
        _assertWithdrawable(address(0), thirdParty, 0);
    }

    function test_Outsider_NoPermission_Initialized() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.acceptOrder(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Outsider_NoPermission_Executing() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.approveReceipt(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.raiseDispute(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.extendDue(orderId, DUE_SEC + 1);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.markReady(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.extendReview(orderId, REV_SEC + 1);

        vm.warp(core.getOrder(orderId).startTime + DUE_SEC);
        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Outsider_NoPermission_Reviewing() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.approveReceipt(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.raiseDispute(orderId);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.cancelOrder(orderId);
    }

    function test_Client_CancelInitialized_RefundAndWithdraw_ETH() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertState(orderId, OrderState.Cancelled);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), outsider, 0);

        uint256 before = client.balance;
        vm.prank(client);
        core.withdraw(address(0));
        assertEq(client.balance, before + ESCROW_AMOUNT);

        vm.prank(outsider);
        vm.expectRevert(NESPCore.ErrZeroAmount.selector);
        core.withdraw(address(0));
    }

    function test_Client_CancelInitialized_RefundAndWithdraw_ERC20() public {
        uint256 orderId = _giftedOrderERC20(ESCROW_AMOUNT);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(token), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(token), outsider, 0);

        uint256 before = token.balanceOf(client);
        vm.prank(client);
        core.withdraw(address(token));
        assertEq(token.balanceOf(client), before + ESCROW_AMOUNT);
    }

    function test_Client_ApproveReceipt_PaysContractor() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(client);
        core.approveReceipt(orderId);
        _assertState(orderId, OrderState.Settled);
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), client, 0);
        _assertWithdrawable(address(0), outsider, 0);
    }

    function test_Client_CancelAfterDue_RefundToClient() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toExecuting(orderId);
        vm.warp(core.getOrder(orderId).startTime + DUE_SEC);

        vm.prank(client);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), outsider, 0);
    }

    function test_Client_ExtendDue() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(client);
        core.extendDue(orderId, DUE_SEC * 2);
        assertEq(core.getOrder(orderId).dueSec, DUE_SEC * 2);
    }

    function test_Contractor_CancelExecuting_RefundToClient() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(contractor);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(0), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), outsider, 0);
    }

    function test_Contractor_CancelReviewing_RefundToClient() public {
        uint256 orderId = _giftedOrderERC20(ESCROW_AMOUNT);
        _toReviewing(orderId);

        vm.prank(contractor);
        core.cancelOrder(orderId);
        _assertWithdrawable(address(token), client, ESCROW_AMOUNT);
        _assertWithdrawable(address(token), outsider, 0);
    }

    function test_TimeoutSettle_PaysContractor() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toReviewing(orderId);
        vm.warp(core.getOrder(orderId).readyAt + REV_SEC);

        core.timeoutSettle(orderId);
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
        _assertWithdrawable(address(0), outsider, 0);
    }

    function test_Client_RaiseDispute_ThenForfeit() public {
        uint256 orderId = _giftedOrderETH(ESCROW_AMOUNT);
        _toExecuting(orderId);

        vm.prank(client);
        core.raiseDispute(orderId);
        _assertState(orderId, OrderState.Disputing);

        vm.warp(core.getOrder(orderId).disputeStart + DIS_SEC);
        core.timeoutForfeit(orderId);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
        _assertWithdrawable(address(0), client, 0);
        _assertWithdrawable(address(0), outsider, 0);
    }

    function test_Outsider_CannotSettleWithSigs() public {
        uint256 outsiderPk = 0xC0FFEE;
        address signingOutsider = vm.addr(outsiderPk);
        vm.deal(signingOutsider, INITIAL_BALANCE);

        vm.prank(client);
        uint256 orderId = core.createOrder(address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
        vm.prank(signingOutsider);
        core.depositEscrow{value: ESCROW_AMOUNT}(orderId, ESCROW_AMOUNT);
        _toDisputing(orderId);

        uint256 deadline = block.timestamp + 1 hours;
        bytes memory sig = _signSettlement(outsiderPk, orderId, address(0), 0, signingOutsider, contractor, 0, deadline);
        vm.prank(signingOutsider);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.settleWithSigs(orderId, 0, signingOutsider, contractor, 0, deadline, sig, sig);
    }

    function test_Client_SettleWithSigs_RefundToClient() public {
        uint256 clientPk = 0xA11CE;
        uint256 contractorPk = 0xB0B;
        address sClient = vm.addr(clientPk);
        address sContractor = vm.addr(contractorPk);
        vm.deal(sClient, INITIAL_BALANCE);

        vm.prank(sClient);
        uint256 orderId = core.createOrder(address(0), sContractor, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default);
        vm.prank(outsider);
        core.depositEscrow{value: ESCROW_AMOUNT}(orderId, ESCROW_AMOUNT);
        vm.prank(sContractor);
        core.acceptOrder(orderId);
        vm.prank(sClient);
        core.raiseDispute(orderId);

        uint256 amount = 4 ether;
        uint256 deadline = block.timestamp + 1 hours;
        bytes memory sigC = _signSettlement(clientPk, orderId, address(0), amount, sClient, sContractor, 0, deadline);
        bytes memory sigK = _signSettlement(contractorPk, orderId, address(0), amount, sClient, sContractor, 0, deadline);

        vm.prank(outsider);
        core.settleWithSigs(orderId, amount, sClient, sContractor, 0, deadline, sigC, sigK);

        _assertState(orderId, OrderState.Settled);
        _assertWithdrawable(address(0), sContractor, amount);
        _assertWithdrawable(address(0), sClient, ESCROW_AMOUNT - amount);
        _assertWithdrawable(address(0), outsider, 0);
    }

    // ------------------------------------------------------------------
    // WP §6.4: what an outside registrar reads from getOrder
    // ------------------------------------------------------------------

    /// An id that was never issued decodes as an all-zero Order; client == address(0) identifies it.
    function test_ReadCheck_UnknownOrderIsAllZero() public {
        _createETHOrder();
        uint256[3] memory ids = [uint256(0), core.nextOrderId(), type(uint256).max];
        for (uint256 i = 0; i < ids.length; i++) {
            (bool ok, bytes memory ret) = address(core).staticcall(abi.encodeCall(core.getOrder, (ids[i])));
            assertTrue(ok, "getOrder does not revert");
            assertEq(ret.length, 14 * 32, "14 static words");
            assertEq(keccak256(ret), keccak256(new bytes(14 * 32)), "all zero");
            assertEq(core.getOrder(ids[i]).client, address(0));
        }
        assertTrue(core.getOrder(1).client != address(0), "an issued order has a client");
    }

    /// OrderState is ABI-encoded as uint8 with Initialized = 0 ... Cancelled = 6.
    function test_ReadCheck_StateCodes() public {
        uint256 a = _createAndDepositETH(ESCROW_AMOUNT);
        assertEq(uint8(core.getOrder(a).state), 0, "Initialized");
        _toExecuting(a);
        assertEq(uint8(core.getOrder(a).state), 1, "Executing");
        vm.prank(contractor);
        core.markReady(a);
        assertEq(uint8(core.getOrder(a).state), 2, "Reviewing");
        vm.prank(client);
        core.raiseDispute(a);
        assertEq(uint8(core.getOrder(a).state), 3, "Disputing");
        vm.warp(core.getOrder(a).disputeStart + DIS_SEC);
        core.timeoutForfeit(a);
        assertEq(uint8(core.getOrder(a).state), 5, "Forfeited");

        uint256 b = _createAndDepositETH(ESCROW_AMOUNT);
        _toReviewing(b);
        vm.prank(client);
        core.approveReceipt(b);
        assertEq(uint8(core.getOrder(b).state), 4, "Settled");

        uint256 c = _createETHOrder();
        vm.prank(contractor);
        core.cancelOrder(c);
        assertEq(uint8(core.getOrder(c).state), 6, "Cancelled");
    }

    /// The identity and fee fields never change after creation, also when governance swaps the fee validator.
    function test_ReadCheck_FixedFieldsSurviveValidatorChange() public {
        vm.prank(client);
        uint256 id = core.createAndDeposit{value: ESCROW_AMOUNT}(
            address(0), contractor, DUE_SEC, REV_SEC, DIS_SEC, provider, uint16(FEE_BPS), ForfeitPolicy.Lock, ESCROW_AMOUNT
        );
        Order memory before = core.getOrder(id);

        vm.startPrank(governance);
        core.setFeeValidator(address(0));
        core.setFeeValidator(address(new AlwaysYesValidator()));
        vm.stopPrank();
        _toReviewing(id);
        vm.prank(client);
        core.approveReceipt(id);

        Order memory afterO = core.getOrder(id);
        assertEq(afterO.client, before.client);
        assertEq(afterO.contractor, before.contractor);
        assertEq(afterO.tokenAddr, before.tokenAddr);
        assertEq(afterO.feeRecipient, before.feeRecipient);
        assertEq(afterO.feeBps, before.feeBps);
        assertEq(uint8(afterO.forfeitPolicy), uint8(before.forfeitPolicy));
    }

    /// feeRecipient == 0 and feeBps == 0 charges no fee on any settlement path (the registrar's zero-fee test).
    function test_ReadCheck_ZeroFeeFieldsChargeNothing() public {
        uint256 id = _createAndDepositETH(ESCROW_AMOUNT);
        assertEq(core.getOrder(id).feeRecipient, address(0));
        assertEq(core.getOrder(id).feeBps, 0);
        _toReviewing(id);
        vm.recordLogs();
        vm.prank(client);
        core.approveReceipt(id);
        Vm.Log[] memory logs = _coreLogs(vm.getRecordedLogs());
        for (uint256 i = 0; i < logs.length; i++) {
            if (logs[i].topics[0] == INESPEvents.BalanceCredited.selector) {
                (,, BalanceKind kind) = abi.decode(logs[i].data, (address, uint256, BalanceKind));
                assertTrue(kind != BalanceKind.Fee, "fee credited");
            }
        }
        _assertWithdrawable(address(0), contractor, ESCROW_AMOUNT);
    }

    // ------------------------------------------------------------------
    // fuzz
    // ------------------------------------------------------------------

    function testFuzz_CreateOrder_ClientIsCaller(address caller) public {
        vm.assume(caller != contractor && caller != address(0));
        vm.prank(caller);
        uint256 orderId = core.createOrder(address(0), contractor, 0, 0, 0, address(0), 0, ForfeitPolicy.Default);
        assertEq(core.getOrder(orderId).client, caller);
    }

    function testFuzz_CreateOrder_RevertsIffInvalid(address caller, address contractor_) public {
        vm.assume(caller != address(0));
        bool valid = contractor_ != address(0) && contractor_ != caller;
        vm.prank(caller);
        try core.createOrder(address(0), contractor_, 0, 0, 0, address(0), 0, ForfeitPolicy.Default) returns (uint256 id) {
            assertTrue(valid, "invalid parameters were accepted");
            assertEq(core.getOrder(id).client, caller);
        } catch {
            assertFalse(valid, "valid parameters were rejected");
        }
    }

    function testFuzz_CreateAndDeposit_ETH_FundedByCaller(uint256 amount) public {
        amount = bound(amount, 1, INITIAL_BALANCE);
        uint256 clientBefore = client.balance;
        uint256 outsiderBefore = outsider.balance;

        uint256 orderId = _createAndDepositETH(amount);

        assertEq(core.getOrder(orderId).escrow, amount);
        assertEq(client.balance, clientBefore - amount);
        assertEq(outsider.balance, outsiderBefore);
    }

    function testFuzz_CreateAndDeposit_ERC20_FundedByCaller(uint256 amount) public {
        amount = bound(amount, 1, INITIAL_BALANCE);
        vm.prank(outsider);
        token.approve(address(core), type(uint256).max);
        uint256 clientBefore = token.balanceOf(client);
        uint256 outsiderBefore = token.balanceOf(outsider);

        uint256 orderId = _createAndDepositERC20(amount);

        assertEq(core.getOrder(orderId).escrow, amount);
        assertEq(token.balanceOf(client), clientBefore - amount);
        assertEq(token.balanceOf(outsider), outsiderBefore);
    }
}
