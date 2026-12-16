// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Order, OrderState, BalanceKind, SettleActor, ForfeitPolicy} from "./Types.sol";
import {INESPEvents} from "../interfaces/INESPEvents.sol";
import {IFeeValidator} from "../interfaces/IFeeValidator.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract NESPCore is INESPEvents {
    using SafeERC20 for IERC20;

    // Errors
    error ErrInvalidState();
    error ErrUnauthorized();
    error ErrFrozen();
    error ErrExpired();
    error ErrInvalidAmount();
    error ErrAssetUnsupported();
    error ErrZeroAmount();
    error ErrInsufficientDonation();
    error ErrZeroAddress();
    error ErrSelfDealing();
    error ErrOrderNotFound();
    error ErrPaused();
    error ErrTimelockNotReady();

    // Reentrancy guard
    uint256 private _locked = 1;
    error ErrReentrant();
    modifier nonReentrant() {
        if (_locked != 1) revert ErrReentrant();
        _locked = 2;
        _;
        _locked = 1;
    }

    // Removed onlyGovernance modifier due to via-IR compiler bug with vm.prank()
    // Using inline checks with assembly workaround instead

    // Config
    uint48 public constant DEFAULT_DUE_SEC = 86400; // 1d
    uint48 public constant DEFAULT_REV_SEC = 86400; // 1d
    uint48 public constant DEFAULT_DIS_SEC = 604800; // 7d
    address public constant ETH_ADDRESS = address(0);

    // Storage
    address public governance;
    address public pendingGovernance;
    bool public paused;
    bool public pendingPause;
    uint256 public pauseEta;
    uint256 public constant PAUSE_DELAY = 1 days;
    address public feeValidator; // global fee validator (optional)
    uint256 public nextOrderId;
    mapping(uint256 => Order) internal _orders;
    mapping(address => mapping(address => uint256)) internal _balances; // token => user => amount
    mapping(address => uint256) public donationBalance; // token => amount (WP §4.3 INV.8: donation pool)
    mapping(address => uint256) public lockedForfeitBalance; // token => amount; only grows, nothing withdraws it
    mapping(uint256 => bool) internal _granted;

    constructor(address _governance) {
        if (_governance == address(0)) revert ErrZeroAddress();
        governance = _governance;
        nextOrderId = 1;
    }

    // Views
    function getOrder(uint256 orderId) external view returns (Order memory order) { return _orders[orderId]; }
    function withdrawableOf(address tokenAddr, address account) external view returns (uint256) {
        return _balances[tokenAddr][account];
    }

    // Create
    function createOrder(
        address tokenAddr,
        address contractor,
        uint48 dueSec,
        uint48 revSec,
        uint48 disSec,
        address feeRecipient,
        uint16 feeBps
    ) external returns (uint256 orderId) {
        orderId = _createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps);
        emit ForfeitPolicySet(orderId, ForfeitPolicy.Donate);
    }

    function _createOrder(
        address tokenAddr,
        address contractor,
        uint48 dueSec,
        uint48 revSec,
        uint48 disSec,
        address feeRecipient,
        uint16 feeBps
    ) internal returns (uint256 orderId) {
        if (paused) revert ErrPaused();
        if (contractor == msg.sender) revert ErrSelfDealing();

        if (dueSec == 0) dueSec = DEFAULT_DUE_SEC;
        if (revSec == 0) revSec = DEFAULT_REV_SEC;
        if (disSec == 0) disSec = DEFAULT_DIS_SEC;

        if (feeBps > 10_000) revert ErrUnauthorized();
        if (feeRecipient != address(0) && feeBps > 0) {
            address v = feeValidator;
            if (v == address(0)) revert ErrUnauthorized();
            if (!IFeeValidator(v).validate(feeRecipient, feeBps)) revert ErrUnauthorized();
        }

        orderId = nextOrderId++;
        Order storage order = _orders[orderId];
        order.client = msg.sender;
        order.contractor = contractor;
        order.tokenAddr = tokenAddr;
        order.state = OrderState.Initialized;
        order.forfeitPolicy = ForfeitPolicy.Donate; // WP §2.6: every order starts as Donate
        order.escrow = 0;
        order.dueSec = dueSec;
        order.revSec = revSec;
        order.disSec = disSec;
        order.feeRecipient = feeRecipient;
        order.feeBps = feeBps;

        emit OrderCreated(orderId, msg.sender, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps);
    }

    function createAndDeposit(
        address tokenAddr,
        address contractor,
        uint48 dueSec,
        uint48 revSec,
        uint48 disSec,
        address feeRecipient,
        uint16 feeBps,
        uint256 amount
    ) external payable nonReentrant returns (uint256 orderId) {
        orderId = _createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps);
        _depositEscrow(orderId, amount, msg.sender, address(0));
        emit ForfeitPolicySet(orderId, ForfeitPolicy.Donate);
    }

    /// A zero contractor leaves the order open. Only its client may choose or replace the wallet before acceptance.
    function setContractor(uint256 orderId, address newContractor) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.client == address(0)) revert ErrOrderNotFound();
        if (order.state != OrderState.Initialized) revert ErrInvalidState();
        if (msg.sender != order.client) revert ErrUnauthorized();
        if (newContractor == order.client) revert ErrSelfDealing();
        address previous = order.contractor;
        order.contractor = newContractor;
        emit ContractorSet(orderId, previous, newContractor);
    }

    /// WP §3.2 SIA4: the client switches the forfeit policy while the order waits for acceptance. Leaving
    /// Initialized freezes it, so acceptOrder fixes whatever value is current when it executes.
    function setForfeitPolicy(uint256 orderId, ForfeitPolicy policy) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Initialized) revert ErrInvalidState();
        if (msg.sender != order.client) revert ErrUnauthorized();
        if (policy == ForfeitPolicy.Default) revert ErrInvalidState();
        order.forfeitPolicy = policy;
        emit ForfeitPolicySet(orderId, policy);
    }

    // Deposit
    function depositEscrow(uint256 orderId, uint256 amount) external payable nonReentrant {
        if (_orders[orderId].state != OrderState.Initialized) revert ErrFrozen();
        _depositEscrow(orderId, amount, msg.sender, address(0));
    }

    /// Explicitly authorize collection of the entire updated escrow, including before delivery.
    function depositEscrow(uint256 orderId, uint256 expectedE, uint256 amount) external payable nonReentrant {
        _checkAmountWindow(orderId);
        Order storage order = _orders[orderId];
        if (msg.sender != order.client) revert ErrUnauthorized();
        if (order.escrow != expectedE) revert ErrInvalidAmount();
        _depositEscrow(orderId, amount, msg.sender, address(0));
        _granted[orderId] = true;
        emit AmountAdjusted(orderId, msg.sender, expectedE, order.escrow);
    }

    function _depositEscrow(uint256 orderId, uint256 amount, address from, address via) internal {
        if (paused) revert ErrPaused();
        Order storage order = _orders[orderId];
        if (order.client == address(0)) revert ErrOrderNotFound();
        if (amount == 0) revert ErrZeroAmount();

        if (order.tokenAddr == ETH_ADDRESS) {
            require(msg.value == amount, "ETH mismatch");
        } else {
            require(msg.value == 0, "No ETH for ERC20");
            uint256 beforeBal = IERC20(order.tokenAddr).balanceOf(address(this));
            IERC20(order.tokenAddr).safeTransferFrom(from, address(this), amount);
            uint256 afterBal = IERC20(order.tokenAddr).balanceOf(address(this));
            require(afterBal - beforeBal == amount, "Transfer amount mismatch");
        }

        order.escrow += amount;
        emit EscrowDeposited(orderId, from, amount, order.escrow, via);
    }

    function _deadline(uint256 orderId) internal view returns (uint256) {
        Order storage order = _orders[orderId];
        if (order.state == OrderState.Executing) return uint256(order.startTime) + order.dueSec;
        if (order.state == OrderState.Reviewing) return uint256(order.readyAt) + order.revSec;
        if (order.state == OrderState.Disputing) return uint256(order.disputeStart) + order.disSec;
        return 0;
    }

    /// Effective right, including expiration even before anyone sends a timeout transaction.
    function contractorCanSettle(uint256 orderId) public view returns (bool) {
        return _granted[orderId] && block.timestamp < _deadline(orderId);
    }

    function _checkAmountWindow(uint256 orderId) internal view {
        uint256 end = _deadline(orderId);
        if (end == 0) revert ErrInvalidState();
        if (block.timestamp >= end) revert ErrExpired();
    }

    function decreaseAmount(uint256 orderId, uint256 expectedE, uint256 newE) external nonReentrant {
        _checkAmountWindow(orderId);
        Order storage order = _orders[orderId];
        if (msg.sender != order.contractor) revert ErrUnauthorized();
        if (order.escrow != expectedE || newE >= expectedE) revert ErrInvalidAmount();
        if (newE == 0) {
            _cancel(orderId, true);
        } else {
            emit AmountAdjusted(orderId, msg.sender, expectedE, newE);
            delete _granted[orderId];
            order.escrow = newE;
            _credit(orderId, order.client, order.tokenAddr, expectedE - newE, BalanceKind.Refund);
        }
    }

    function settle(uint256 orderId, uint256 expectedE) external nonReentrant {
        Order storage order = _orders[orderId];
        bool buyer = msg.sender == order.client;
        // After a missed delivery the buyer may still voluntarily pay.
        if (!buyer || order.state != OrderState.Executing) _checkAmountWindow(orderId);
        if (!buyer && (msg.sender != order.contractor || !_granted[orderId])) revert ErrUnauthorized();
        if (expectedE != order.escrow) revert ErrInvalidAmount();
        _settle(orderId, buyer ? SettleActor.Client : SettleActor.Contractor);
    }

    // State transitions
    function acceptOrder(uint256 orderId) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Initialized) revert ErrInvalidState();
        if (order.contractor == address(0) || msg.sender != order.contractor) revert ErrUnauthorized();
        order.state = OrderState.Executing;
        order.startTime = uint48(block.timestamp);
        emit Accepted(orderId, order.escrow);
    }

    function cancelOrder(uint256 orderId, uint256 expectedE) external nonReentrant {
        Order storage order = _orders[orderId];
        OrderState st = order.state;
        if (st == OrderState.Initialized) {
            if (msg.sender != order.client && msg.sender != order.contractor) revert ErrUnauthorized();
        } else if (st == OrderState.Executing) {
            if (msg.sender == order.client) {
                if (block.timestamp < uint256(order.startTime) + uint256(order.dueSec)) revert ErrInvalidState();
            } else if (msg.sender == order.contractor) {
                // contractor can cancel during Executing
            } else {
                revert ErrUnauthorized();
            }
        } else if (st == OrderState.Reviewing || st == OrderState.Disputing) {
            _checkAmountWindow(orderId);
            if (msg.sender != order.contractor) revert ErrUnauthorized();
        } else {
            revert ErrInvalidState();
        }
        if (order.escrow != expectedE) revert ErrInvalidAmount();
        _cancel(orderId, false);
    }

    function _cancel(uint256 orderId, bool viaDecrease) internal {
        Order storage order = _orders[orderId];
        OrderState previousState = order.state;
        uint256 amount = order.escrow;
        delete _granted[orderId];
        order.state = OrderState.Cancelled;
        order.escrow = 0;
        if (amount > 0) {
            _credit(orderId, order.client, order.tokenAddr, amount, BalanceKind.Refund);
        }
        emit Cancelled(orderId, msg.sender, previousState, amount, viaDecrease);
    }

    function markReady(uint256 orderId) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Executing) revert ErrInvalidState();
        // WP §3.3 G.E3: now < startTime + D_due (non-timeout path)
        if (block.timestamp >= uint256(order.startTime) + uint256(order.dueSec)) revert ErrExpired();
        if (msg.sender != order.contractor) revert ErrUnauthorized();
        order.state = OrderState.Reviewing;
        order.readyAt = uint48(block.timestamp);
        emit ReadyMarked(orderId, order.readyAt);
    }

    function raiseDispute(uint256 orderId) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Reviewing) revert ErrInvalidState();
        _checkAmountWindow(orderId);
        if (msg.sender != order.client) revert ErrUnauthorized();
        order.state = OrderState.Disputing;
        order.disputeStart = uint48(block.timestamp);
        emit DisputeRaised(orderId, msg.sender);
    }

    function timeoutSettle(uint256 orderId) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Reviewing) revert ErrInvalidState();
        if (block.timestamp < uint256(order.readyAt) + uint256(order.revSec)) revert ErrInvalidState();
        _settle(orderId, SettleActor.Timeout);
    }

    function timeoutForfeit(uint256 orderId) external nonReentrant {
        Order storage order = _orders[orderId];
        if (order.state != OrderState.Disputing) revert ErrInvalidState();
        if (block.timestamp < uint256(order.disputeStart) + uint256(order.disSec)) revert ErrInvalidState();
        delete _granted[orderId];
        order.state = OrderState.Forfeited;
        uint256 amount = order.escrow;
        if (amount > 0) {
            order.escrow = 0; // terminal clear
            // WP §4.3 INV.8: the order's policy, frozen when it left Initialized, picks the one account the escrow goes to.
            if (order.forfeitPolicy == ForfeitPolicy.Lock) {
                lockedForfeitBalance[order.tokenAddr] += amount;
            } else {
                donationBalance[order.tokenAddr] += amount;
            }
        }
        emit Forfeited(orderId, order.tokenAddr, amount);
    }

    // Window extensions
    function extendDue(uint256 orderId, uint48 newDueSec) external {
        Order storage order = _orders[orderId];
        if (msg.sender != order.client) revert ErrUnauthorized();
        if (order.state != OrderState.Executing) revert ErrInvalidState();
        _checkAmountWindow(orderId);
        if (newDueSec <= order.dueSec) revert ErrInvalidState();
        uint48 old = order.dueSec;
        order.dueSec = newDueSec;
        emit DueExtended(orderId, old, newDueSec, msg.sender);
    }

    function extendReview(uint256 orderId, uint48 newRevSec) external {
        Order storage order = _orders[orderId];
        if (msg.sender != order.contractor) revert ErrUnauthorized();
        if (order.state != OrderState.Executing && order.state != OrderState.Reviewing) revert ErrInvalidState();
        _checkAmountWindow(orderId);
        if (newRevSec <= order.revSec) revert ErrInvalidState();
        uint48 old = order.revSec;
        order.revSec = newRevSec;
        emit ReviewExtended(orderId, old, newRevSec, msg.sender);
    }

    // Withdrawals
    function withdraw(address tokenAddr) external nonReentrant {
        uint256 amount = _balances[tokenAddr][msg.sender];
        if (amount == 0) revert ErrZeroAmount();
        _balances[tokenAddr][msg.sender] = 0;
        if (tokenAddr == ETH_ADDRESS) {
            (bool ok, ) = msg.sender.call{value: amount}("");
            require(ok, "ETH transfer failed");
        } else {
            // M3 Fix: Check balance difference to detect fee-on-transfer tokens
            uint256 balBefore = IERC20(tokenAddr).balanceOf(address(this));
            IERC20(tokenAddr).safeTransfer(msg.sender, amount);
            uint256 balAfter = IERC20(tokenAddr).balanceOf(address(this));
            // Ensure the actual transferred amount equals the recorded amount
            require(balBefore - balAfter == amount, "Fee-on-transfer not supported");
        }
        emit BalanceWithdrawn(msg.sender, tokenAddr, amount);
    }

    // Governance
    function setGovernance(address newGovernance) external {
        if (msg.sender != governance) revert ErrUnauthorized();
        if (newGovernance == address(0)) revert ErrZeroAddress();
        pendingGovernance = newGovernance;
        emit GovernanceTransferStarted(governance, newGovernance);
    }

    function acceptGovernance() external {
        if (msg.sender != pendingGovernance) revert ErrUnauthorized();
        address prev = governance;
        governance = pendingGovernance;
        pendingGovernance = address(0);
        emit GovernanceTransferred(prev, governance);
    }

    function schedulePause(bool pause_) external {
        if (msg.sender != governance) revert ErrUnauthorized();
        pendingPause = pause_;
        pauseEta = block.timestamp + PAUSE_DELAY;
        emit PauseScheduled(pause_, pauseEta, msg.sender);
    }

    function executePause() external {
        if (pauseEta == 0) revert ErrInvalidState();
        if (block.timestamp < pauseEta) revert ErrTimelockNotReady();
        paused = pendingPause;
        pendingPause = false;
        pauseEta = 0;
        emit PauseExecuted(paused, msg.sender);
    }

    function cancelPause() external {
        if (msg.sender != governance) revert ErrUnauthorized();
        pendingPause = false;
        pauseEta = 0;
        emit PauseCancelled(msg.sender);
    }

    // L2 Fix: Allow setting feeValidator to address(0) to disable fee validation
    function setFeeValidator(address validator) external {
        if (msg.sender != governance) revert ErrUnauthorized();
        address prev = feeValidator;
        feeValidator = validator;
        emit FeeValidatorUpdated(prev, validator);
    }

    /// @notice WP §6.1: governance withdraws from the donation pool only; locked forfeits have no way out.
    function withdrawDonation(address tokenAddr, address to, uint256 amount) external nonReentrant {
        if (msg.sender != governance) revert ErrUnauthorized();
        if (amount == 0) revert ErrZeroAmount();
        if (amount > donationBalance[tokenAddr]) revert ErrInsufficientDonation();
        donationBalance[tokenAddr] -= amount;
        if (tokenAddr == ETH_ADDRESS) {
            (bool ok, ) = to.call{value: amount}("");
            require(ok, "ETH transfer failed");
        } else {
            uint256 balBefore = IERC20(tokenAddr).balanceOf(address(this));
            IERC20(tokenAddr).safeTransfer(to, amount);
            uint256 balAfter = IERC20(tokenAddr).balanceOf(address(this));
            require(balBefore - balAfter == amount, "Fee-on-transfer not supported");
        }
        emit DonationWithdrawn(tokenAddr, to, amount, msg.sender);
    }

    // Internal helpers
    function _settle(uint256 orderId, SettleActor actor) internal {
        Order storage order = _orders[orderId];
        uint256 amountToSeller = order.escrow;
        delete _granted[orderId];
        order.state = OrderState.Settled;

        uint256 fee = 0;
        if (order.feeRecipient != address(0) && order.feeBps > 0 && amountToSeller > 0) {
            // Split before multiplying so the floor is exact even for a uint256-sized deposit.
            fee = (amountToSeller / 10_000) * order.feeBps
                + (amountToSeller % 10_000) * order.feeBps / 10_000;
        }
        uint256 payout = amountToSeller - fee;

        if (payout > 0) _credit(orderId, order.contractor, order.tokenAddr, payout, BalanceKind.Payout);
        if (fee > 0) _credit(orderId, order.feeRecipient, order.tokenAddr, fee, BalanceKind.Fee);

        uint256 escrowAtSettle = order.escrow;
        order.escrow = 0; // terminal clear
        emit Settled(orderId, amountToSeller, escrowAtSettle, actor);
    }

    function _credit(
        uint256 orderId,
        address to,
        address tokenAddr,
        uint256 amount,
        BalanceKind kind
    ) internal {
        _balances[tokenAddr][to] += amount;
        emit BalanceCredited(orderId, to, tokenAddr, amount, kind);
    }

    receive() external payable {}
}
