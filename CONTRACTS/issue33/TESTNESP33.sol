// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import { IERC20 } from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import { SafeERC20 } from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import { IFeeValidator } from "../interfaces/IFeeValidator.sol";
import { TESTRules33 as Rules } from "./TESTRules33.sol";

/// TEST local candidate only. Separate ABI and storage, no legacy acceptance shortcut.
/// See SPEC/zh/issue33.md. No deployment, migration or production configuration.
contract TESTNESP33 {
    using SafeERC20 for IERC20;
    error Invalid();

    uint8 public constant DONATE = 1;
    uint8 public constant LOCK = 2;
    uint256 public constant PAUSE_DELAY = 1 days;

    uint256 public constant VERSION = 33;

    struct Terms {
        address tokenAddr;
        address contractor;
        uint48 dueSec;
        uint48 revSec;
        uint48 disSec;
        address feeRecipient;
        uint16 feeBps;
        address bondToken;
        uint256 bondRequired;
        uint48 maxDueSec;
        uint48 maxRevSec;
        uint8 consent;
    }

    struct Order {
        address client;
        address contractor;
        address tokenAddr;
        uint8 state; // 0 I, 1 X, 2 V, 3 D, 4 L, 5 F, 6 C, 8 M
        uint48 dueSec;
        uint48 revSec;
        uint256 escrow;
        uint48 startTime;
        uint48 readyAt;
        uint48 disputeStart;
        uint48 disSec;
        address feeRecipient;
        uint16 feeBps;
        uint8 forfeitPolicy;
        address bondToken;
        uint256 bondRequired;
        uint256 bond;
        uint48 maxDueSec;
        uint48 maxRevSec;
        uint48 choiceSec;
        uint256 revision;
        uint8 consent;
    }

    struct Proposal {
        address maker;
        uint256 x;
        uint256 y;
    }

    event OrderCreated(uint256 indexed orderId, address indexed client, bytes32 terms);
    event ContractorSet(uint256 indexed orderId, address previous, address current);
    event ForfeitPolicySet(uint256 indexed orderId, uint8 policy);
    event Accepted(uint256 indexed orderId, address indexed seller, bytes32 terms, uint256 escrow);
    event EscrowDeposited(uint256 indexed orderId, address indexed payer, uint256 amount, uint256 total);
    event BondDeposited(uint256 indexed orderId, address indexed seller, address asset, uint256 amount);
    event AmountAdjusted(uint256 indexed orderId, address actor, uint256 previous, uint256 current);
    event ClockExtended(uint256 indexed orderId, uint8 action, uint48 previous, uint48 current);
    event PhaseStarted(uint256 indexed orderId, uint8 phase, uint256 deadline);
    event Revised(uint256 indexed orderId, uint256 revision, uint8 action, address actor);
    event Proposed(uint256 indexed orderId, uint256 revision, address indexed maker, uint256 x, uint256 y);
    event ProposalCleared(uint256 indexed orderId, uint256 revision, uint8 action);
    event Settlement(uint256 indexed orderId, uint256 x, uint256 y, uint256 fee);
    event Exposure(uint256 indexed orderId, uint8 consent, uint256 escrow, uint256 bond, uint8 policy);
    // 0 seller proceeds, 1 buyer refund, 2 fee, 3 returned seller principal, 4 buyer compensation
    event BalanceCredited(uint256 indexed orderId, address indexed to, address tokenAddr, uint256 amount, uint8 kind);
    event PoolCredited(uint256 indexed orderId, address indexed tokenAddr, uint256 amount, uint8 policy, bool fromBond);
    event Closed(uint256 indexed orderId, uint8 stage, uint8 action, address actor);
    event BalanceWithdrawn(address indexed to, address tokenAddr, uint256 amount);
    event GovernanceTransferStarted(address indexed previous, address indexed nominee);
    event GovernanceTransferred(address indexed previous, address indexed current);
    event PauseScheduled(bool state, uint256 eta, address actor);
    event PauseCancelled(address actor);
    event PauseExecuted(bool state, address actor);
    event FeeValidatorUpdated(address previous, address current);
    event DonationWithdrawn(address indexed tokenAddr, address to, uint256 amount, address actor);

    uint256 private busy = 1;
    uint256 public nextOrderId = 1;
    address public governance;
    address public pendingGovernance;
    address public feeValidator;
    bool public paused;
    bool public pendingPause;
    uint256 public pauseEta;
    mapping(uint256 => Order) internal _orders;
    mapping(uint256 => Proposal) private offers;
    mapping(address => mapping(address => uint256)) private credits;
    mapping(address => uint256) public donationBalance;
    mapping(address => uint256) public lockedForfeitBalance;

    modifier guarded() {
        if (busy != 1 || msg.sender == address(0)) revert Invalid();
        busy = 2;
        _;
        busy = 1;
    }
    modifier onlyGov() {
        if (msg.sender != governance) revert Invalid();
        _;
    }

    constructor(address gov) {
        if (gov == address(0)) revert Invalid();
        governance = gov;
    }

    function getOrder(uint256 id) external view returns (Order memory) {
        return _orders[id];
    }

    function withdrawableOf(address asset, address who) external view returns (uint256) {
        return credits[asset][who];
    }

    /// Expiry is evaluated by phaseOf, even if no transaction cleared storage.
    function getProposal(uint256 id) external view returns (Proposal memory) {
        uint8 p = phaseOf(id);
        if (p >= 1 && p <= 3) return offers[id];
        return Proposal(address(0), 0, 0);
    }

    /// One commitment to the observed version, its contents and the exact order domain.
    function termsHash(uint256 id) public view returns (bytes32) {
        return keccak256(abi.encode(VERSION, block.chainid, address(this), id, _orders[id], offers[id]));
    }

    /// Top-ups acknowledge the economics of this side without depending on a live offer.
    function exposureHash(uint256 id, bool bondSide) public view returns (bytes32) {
        Order storage o = _orders[id];
        bytes32 terms = keccak256(
            abi.encode(
                o.client, o.contractor, o.tokenAddr, o.bondToken, o.feeRecipient, o.feeBps, o.forfeitPolicy, o.consent
            )
        );
        bytes32 times = keccak256(
            abi.encode(o.dueSec, o.revSec, o.disSec, o.choiceSec, o.maxDueSec, o.maxRevSec, phaseOf(id), _deadline(o))
        );
        return keccak256(
            abi.encode(VERSION, block.chainid, address(this), id, terms, times, bondSide, bondSide ? o.bond : o.escrow)
        );
    }

    function _deadline(Order storage o) private view returns (uint256) {
        if (o.state == 1) return uint256(o.startTime) + o.dueSec;
        if (o.state == 2) return uint256(o.readyAt) + o.revSec;
        if (o.state == 3) return uint256(o.disputeStart) + o.disSec;
        return 0;
    }

    function phaseOf(uint256 id) public view returns (uint8) {
        Order storage o = _orders[id];
        if (o.client == address(0)) revert Invalid();
        return Rules.phaseAt(o.state, block.timestamp, _deadline(o), o.choiceSec);
    }

    function createOrder(Terms calldata t) external guarded returns (uint256) {
        return _create(t);
    }

    function createAndDeposit(Terms calldata t, uint256 amount) external payable guarded returns (uint256 id) {
        id = _create(t);
        _run(id, 0, amount, true);
    }

    function _create(Terms calldata t) private returns (uint256 id) {
        if (paused || t.contractor == msg.sender || t.feeBps > 10_000) revert Invalid();
        if (t.feeBps != 0 && t.feeRecipient != address(0)) {
            if (feeValidator == address(0) || !IFeeValidator(feeValidator).validate(t.feeRecipient, t.feeBps)) {
                revert Invalid();
            }
        }
        id = nextOrderId++;
        Order storage o = _orders[id];
        o.client = msg.sender;
        o.contractor = t.contractor;
        o.tokenAddr = t.tokenAddr;
        o.bondToken = t.bondToken;
        o.bondRequired = t.bondRequired;
        o.forfeitPolicy = DONATE;
        o.dueSec = t.dueSec == 0 ? uint48(1 days) : t.dueSec;
        o.revSec = t.revSec == 0 ? uint48(1 days) : t.revSec;
        o.disSec = t.disSec == 0 ? uint48(7 days) : t.disSec;
        o.choiceSec = o.revSec;
        o.maxDueSec = t.maxDueSec == 0 ? o.dueSec : t.maxDueSec;
        o.maxRevSec = t.maxRevSec == 0 ? o.revSec : t.maxRevSec;
        if (o.maxDueSec < o.dueSec || o.maxRevSec < o.revSec) revert Invalid();
        uint8 required = 1;
        if (o.maxDueSec > o.dueSec) required |= 2;
        if (o.maxRevSec > o.revSec) required |= 4;
        if (t.consent != required) revert Invalid();
        o.consent = required;
        o.revision = 1;
        o.feeRecipient = t.feeRecipient;
        o.feeBps = t.feeBps;
        emit OrderCreated(id, msg.sender, termsHash(id));
        emit ForfeitPolicySet(id, DONATE);
    }

    function setContractor(uint256 id, address who) external guarded {
        Order storage o = _orders[id];
        if (who == o.client) revert Invalid();
        _run(id, 1, 0, true);
        emit ContractorSet(id, o.contractor, who);
        o.contractor = who;
    }

    function setForfeitPolicy(uint256 id, uint8 policy) external guarded {
        if (policy != DONATE && policy != LOCK) revert Invalid();
        _run(id, 2, 0, true);
        _orders[id].forfeitPolicy = policy;
        emit ForfeitPolicySet(id, policy);
    }

    function depositEscrow(uint256 id, uint256 amount) external payable guarded {
        _run(id, 0, amount, true);
    }

    function acceptOrder(uint256 id, bytes32 expected) external payable guarded {
        _run(id, 3, 0, expected == termsHash(id));
        emit Accepted(id, msg.sender, expected, _orders[id].escrow);
    }

    function extendDue(uint256 id, uint48 seconds_) external guarded {
        Order storage o = _orders[id];
        if (seconds_ <= o.dueSec || seconds_ > o.maxDueSec) revert Invalid();
        _run(id, 4, 0, true);
        emit ClockExtended(id, 4, o.dueSec, seconds_);
        o.dueSec = seconds_;
    }

    function extendReview(uint256 id, uint48 seconds_) external guarded {
        Order storage o = _orders[id];
        if (seconds_ <= o.revSec || seconds_ > o.maxRevSec) revert Invalid();
        _run(id, 5, 0, true);
        emit ClockExtended(id, 5, o.revSec, seconds_);
        o.revSec = seconds_;
    }

    function markReady(uint256 id) external guarded {
        _run(id, 6, 0, true);
    }

    function raiseDispute(uint256 id) external guarded {
        _run(id, 7, 0, true);
    }

    function increasePrice(uint256 id, bytes32 expected, uint256 amount) external payable guarded {
        _run(id, 8, amount, expected == exposureHash(id, false));
    }

    function returnPrice(uint256 id, uint256 expectedE, uint256 amount) external guarded {
        _run(id, 9, amount, expectedE == _orders[id].escrow);
    }

    function increaseBond(uint256 id, bytes32 expected, uint256 amount) external payable guarded {
        _run(id, 20, amount, expected == exposureHash(id, true));
    }

    function releaseBond(uint256 id, uint256 expectedQ, uint256 amount) external guarded {
        _run(id, 16, amount, expectedQ == _orders[id].bond);
    }

    function cancelOrder(uint256 id, bytes32 expected) external guarded {
        _run(id, 11, 0, expected == termsHash(id));
    }

    function settle(uint256 id, uint8 expectedPhase, uint256 expectedE) external guarded {
        _run(id, 12, 0, phaseOf(id) == expectedPhase && expectedE == _orders[id].escrow);
    }

    function lateRefund(uint256 id, uint256 expectedE) external guarded {
        _run(id, 24, 0, expectedE == _orders[id].escrow);
    }

    function timeoutSettle(uint256 id) external guarded {
        _run(id, 14, 0, true);
    }

    function timeoutForfeit(uint256 id) external guarded {
        _run(id, 15, 0, true);
    }

    function timeoutDelivery(uint256 id) external guarded {
        _run(id, 18, 0, true);
    }

    function propose(uint256 id, bytes32 observed, uint256 x, uint256 y) external guarded {
        _apply(id, 21, 0, observed == termsHash(id), x, y);
    }

    function acceptProposal(uint256 id, bytes32 observed) external guarded {
        _run(id, 22, 0, observed == termsHash(id));
    }

    function withdrawProposal(uint256 id, bytes32 observed) external guarded {
        _run(id, 23, 0, observed == termsHash(id));
    }

    function _run(uint256 id, uint8 action, uint256 amount, bool matches) private {
        Proposal storage p = offers[id];
        _apply(id, action, amount, matches, p.x, p.y);
    }

    function _apply(uint256 id, uint8 a, uint256 amount, bool matches, uint256 x, uint256 y) private {
        Order storage o = _orders[id];
        Rules.Input memory i;
        i.phase = phaseOf(id);
        i.actor = msg.sender == o.client ? 0 : msg.sender == o.contractor ? 1 : 2;
        address maker = offers[id].maker;
        i.maker = maker == address(0) ? 2 : maker == o.client ? 0 : 1;
        i.action = a;
        i.e = o.escrow;
        i.q = o.state == 0 ? o.bondRequired : o.bond;
        i.amount = amount;
        i.x = x;
        i.y = y;
        i.paused = paused;
        i.matches = matches;
        if (o.feeRecipient != address(0)) i.bps = o.feeBps;
        if (!Rules.permitted(i)) revert Invalid();
        Rules.Output memory out = Rules.applyRule(i);
        if (a == 0 || a == 8) {
            _receiveExact(o.tokenAddr, amount);
            emit EscrowDeposited(id, msg.sender, amount, out.e);
        } else if (a == 3 || a == 20) {
            uint256 delta = a == 3 ? i.q : amount;
            _receiveExact(o.bondToken, delta);
            if (delta != 0) emit BondDeposited(id, msg.sender, o.bondToken, delta);
        }
        if (a == 8 || a == 9) emit AmountAdjusted(id, msg.sender, i.e, out.e);
        if (maker != address(0)) {
            emit ProposalCleared(id, o.revision, a);
            delete offers[id];
        }
        o.revision++;
        emit Revised(id, o.revision, a, msg.sender);
        if (a == 21) {
            offers[id] = Proposal(msg.sender, x, y);
            emit Proposed(id, o.revision, msg.sender, x, y);
        }
        if (a == 3 || a == 6 || a == 7) {
            if (block.timestamp > type(uint48).max) revert Invalid();
            if (a == 3) o.startTime = uint48(block.timestamp);
            if (a == 6) o.readyAt = uint48(block.timestamp);
            if (a == 7) o.disputeStart = uint48(block.timestamp);
        }
        o.state = out.stage;
        o.escrow = out.e;
        o.bond = out.q;
        if (a == 3 || a == 6 || a == 7) emit PhaseStarted(id, out.stage, _deadline(o));
        if (a == 3 || a == 8 || a == 20) emit Exposure(id, o.consent, out.e, out.q, o.forfeitPolicy);
        _book(id, o, out, a);
    }

    function _book(uint256 id, Order storage o, Rules.Output memory out, uint8 a) private {
        if (out.compensation != 0) _credit(id, o.client, o.bondToken, out.compensation, 4);
        if (out.stage == 4) emit Settlement(id, out.payout + out.fee, out.compensation, out.fee);
        if (out.refund != 0) _credit(id, o.client, o.tokenAddr, out.refund, 1);
        if (out.payout != 0) _credit(id, o.contractor, o.tokenAddr, out.payout, 0);
        if (out.fee != 0) _credit(id, o.feeRecipient, o.tokenAddr, out.fee, 2);
        if (out.releaseQ != 0) _credit(id, o.contractor, o.bondToken, out.releaseQ, 3);
        if (out.forfeitE != 0) _pool(id, o.tokenAddr, out.forfeitE, o.forfeitPolicy, false);
        if (out.forfeitQ != 0) _pool(id, o.bondToken, out.forfeitQ, o.forfeitPolicy, true);
        if (out.stage >= 4) emit Closed(id, out.stage, a, msg.sender);
    }

    function _credit(uint256 id, address who, address asset, uint256 amount, uint8 kind) private {
        credits[asset][who] += amount;
        emit BalanceCredited(id, who, asset, amount, kind);
    }

    function _pool(uint256 id, address asset, uint256 amount, uint8 policy, bool fromBond) private {
        if (policy == LOCK) lockedForfeitBalance[asset] += amount;
        else donationBalance[asset] += amount;
        emit PoolCredited(id, asset, amount, policy, fromBond);
    }

    function _receiveExact(address asset, uint256 amount) private {
        if (asset == address(0)) {
            if (msg.value != amount) revert Invalid();
        } else {
            if (msg.value != 0) revert Invalid();
            if (amount == 0) return;
            IERC20 token = IERC20(asset);
            uint256 beforeBal = token.balanceOf(address(this));
            token.safeTransferFrom(msg.sender, address(this), amount);
            if (token.balanceOf(address(this)) - beforeBal != amount) revert Invalid();
        }
    }

    function _pay(address asset, address who, uint256 amount) private {
        if (asset == address(0)) {
            (bool ok,) = payable(who).call{ value: amount }("");
            if (!ok) revert Invalid();
        } else {
            IERC20 token = IERC20(asset);
            uint256 beforeBal = token.balanceOf(address(this));
            token.safeTransfer(who, amount);
            if (beforeBal - token.balanceOf(address(this)) != amount) revert Invalid();
        }
    }

    function withdraw(address asset) external guarded {
        uint256 amount = credits[asset][msg.sender];
        if (amount == 0) revert Invalid();
        credits[asset][msg.sender] = 0;
        _pay(asset, msg.sender, amount);
        emit BalanceWithdrawn(msg.sender, asset, amount);
    }

    function withdrawDonation(address asset, address to, uint256 amount) external guarded onlyGov {
        if (amount == 0 || amount > donationBalance[asset]) revert Invalid();
        donationBalance[asset] -= amount;
        _pay(asset, to, amount);
        emit DonationWithdrawn(asset, to, amount, msg.sender);
    }

    function setGovernance(address next) external guarded onlyGov {
        if (next == address(0)) revert Invalid();
        pendingGovernance = next;
        emit GovernanceTransferStarted(governance, next);
    }

    function acceptGovernance() external guarded {
        if (msg.sender != pendingGovernance) revert Invalid();
        emit GovernanceTransferred(governance, msg.sender);
        governance = msg.sender;
        pendingGovernance = address(0);
    }

    function setFeeValidator(address validator) external guarded onlyGov {
        emit FeeValidatorUpdated(feeValidator, validator);
        feeValidator = validator;
    }

    function schedulePause(bool value) external guarded onlyGov {
        pendingPause = value;
        pauseEta = block.timestamp + PAUSE_DELAY;
        emit PauseScheduled(value, pauseEta, msg.sender);
    }

    function cancelPause() external guarded onlyGov {
        pendingPause = false;
        pauseEta = 0;
        emit PauseCancelled(msg.sender);
    }

    function executePause() external guarded {
        if (pauseEta == 0 || block.timestamp < pauseEta) revert Invalid();
        paused = pendingPause;
        pauseEta = 0;
        pendingPause = false;
        emit PauseExecuted(paused, msg.sender);
    }
    receive() external payable { }
}
