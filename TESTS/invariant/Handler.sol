// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {MockERC20} from "../../CONTRACTS/mocks/MockERC20.sol";
import {MockERC1271Wallet} from "../../CONTRACTS/mocks/MockERC1271Wallet.sol";

/**
 * @title Handler
 * @notice Handler contract for Foundry invariant testing
 * @dev Defines constrained random actions that maintain protocol invariants
 *
 * Purpose:
 * - Generate realistic test scenarios through guided fuzzing
 * - Track ghost variables for invariant checking
 * - Ensure actions respect protocol constraints
 *
 * Usage:
 * - Foundry calls handler functions with random parameters
 * - Handler selects random actors/orders and performs valid actions
 * - InvariantTest contract checks invariants after each action
 */
contract Handler is Test {
    /*//////////////////////////////////////////////////////////////
                                CORE CONTRACTS
    //////////////////////////////////////////////////////////////*/

    NESPCore public immutable core;
    MockERC20 public immutable token;

    /*//////////////////////////////////////////////////////////////
                            ACTOR MANAGEMENT
    //////////////////////////////////////////////////////////////*/

    address[] public actors;
    mapping(address => bool) public isActor;

    address public governance;
    uint256 internal constant NUM_EOA_ACTORS = 5;
    uint256 public constant NUM_ACTORS = NUM_EOA_ACTORS + 1;

    mapping(address => uint256) internal signingKey;

    address public donationSink;

    /// A wallet that never becomes client or contractor: it only tops up escrow, sends extra assets, triggers
    /// timeouts and tries the governance withdrawal (issue #9 maps the old on-behalf creator onto it).
    address public outsider;

    /*//////////////////////////////////////////////////////////////
                            GHOST VARIABLES
    //////////////////////////////////////////////////////////////*/

    // Track total deposits and withdrawals for conservation check
    uint256 public ghost_ethDeposited;
    uint256 public ghost_ethWithdrawn;
    uint256 public ghost_tokenDeposited;
    uint256 public ghost_tokenWithdrawn;
    uint256 public ghost_ethDonationWithdrawn;
    uint256 public ghost_tokenDonationWithdrawn;

    // Issue #8: forfeits by destination and assets sent straight to the core. Issue #11: the policy each order must
    // hold (Donate at creation, then the last value a successful setForfeitPolicy wrote), and the value it held when
    // it left Initialized.
    mapping(address => uint256) public ghost_donated; // token => escrow forfeited by Donate orders
    mapping(address => uint256) public ghost_locked; // token => escrow forfeited by Lock orders
    mapping(address => uint256) public ghost_extra; // token => sent to the core outside any entry point
    mapping(uint256 => ForfeitPolicy) public ghost_policy; // orderId => policy the order must hold
    mapping(uint256 => bool) public ghost_leftInitialized; // orderId => accept or cancel moved it out of Initialized
    mapping(uint256 => ForfeitPolicy) public ghost_frozenPolicy; // orderId => policy when it left Initialized
    mapping(uint256 => address) public ghost_client;
    mapping(uint256 => address) public ghost_token;
    mapping(uint256 => address) public ghost_contractor;
    mapping(uint256 => address) public ghost_frozenContractor;
    bool public ghost_contractorSetterBreach;
    bool public ghost_setterBreach; // a setForfeitPolicy call succeeded when it must revert, or the reverse
    uint256 public callCount_setPolicyDonate;
    uint256 public callCount_setPolicyLock;
    uint256 public callCount_setPolicyRejected;
    uint256 public callCount_forfeitDonate;
    uint256 public callCount_forfeitLock;
    uint256 public callCount_sendExtra;

    bool public ghost_lateSettleSucceeded;
    bool public ghost_nonGovDonationWithdrawSucceeded;

    // Track order IDs for random selection
    uint256[] public orderIds;
    mapping(uint256 => bool) public orderExists;

    // Track action counts for statistics
    uint256 public callCount_createAndDepositETH;
    uint256 public callCount_createAndDepositERC20;
    uint256 public callCount_outsiderTopUpETH;
    uint256 public callCount_outsiderTopUpERC20;
    uint256 public callCount_acceptOrder;
    uint256 public callCount_markReady;
    uint256 public callCount_approveReceipt;
    uint256 public callCount_raiseDispute;
    uint256 public callCount_cancelOrder;
    uint256 public callCount_timeoutSettle;
    uint256 public callCount_timeoutForfeit;
    uint256 public callCount_withdraw;
    uint256 public callCount_driveToDispute;
    uint256 public callCount_settleWithSigs;
    uint256 public callCount_settleWithSigs1271;
    uint256 public callCount_lateSettleAttempt;
    uint256 public callCount_withdrawDonation;
    uint256 public callCount_nonGovDonationAttempt;

    /*//////////////////////////////////////////////////////////////
                                CONSTRUCTOR
    //////////////////////////////////////////////////////////////*/

    constructor(NESPCore _core, MockERC20 _token) {
        core = _core;
        token = _token;
        governance = msg.sender;

        // Create actors
        for (uint256 i = 0; i < NUM_EOA_ACTORS; i++) {
            (address actor, uint256 pk) = makeAddrAndKey(string(abi.encodePacked("actor", vm.toString(i))));
            _addActor(actor, pk);
        }
        (address walletOwner, uint256 ownerPk) = makeAddrAndKey("walletOwner");
        _addActor(address(new MockERC1271Wallet(walletOwner)), ownerPk);

        donationSink = makeAddr("donationSink");

        outsider = makeAddr("outsider");
        vm.deal(outsider, 1_000_000 ether);
        token.mint(outsider, 1_000_000_000e18);
    }

    /*//////////////////////////////////////////////////////////////
                            HELPER FUNCTIONS
    //////////////////////////////////////////////////////////////*/

    function _addActor(address actor, uint256 pk) internal {
        actors.push(actor);
        isActor[actor] = true;
        signingKey[actor] = pk;

        vm.deal(actor, 1000 ether);
        token.mint(actor, 1000000e18);
    }

    function _findOrder(uint256 seed, OrderState state) internal view returns (uint256) {
        uint256 n = orderIds.length;
        if (n == 0) return 0;
        uint256 start = seed % n;
        for (uint256 i = 0; i < n; i++) {
            uint256 id = orderIds[(start + i) % n];
            if (core.getOrder(id).state == state) return id;
        }
        return 0;
    }

    function _isWallet(address a) internal view returns (bool) {
        return a.code.length > 0;
    }

    /**
     * @notice Select a random actor
     */
    function _randomActor(uint256 seed) internal view returns (address) {
        return actors[seed % NUM_ACTORS];
    }

    /**
     * @notice Select a random existing order
     */
    function _randomOrder(uint256 seed) internal view returns (uint256) {
        if (orderIds.length == 0) return 0;
        return orderIds[seed % orderIds.length];
    }

    /**
     * @notice Bound amount to reasonable range
     */
    function _boundAmount(uint256 amount) internal pure returns (uint256) {
        return bound(amount, 0.01 ether, 10 ether);
    }

    /**
     * @notice Bound time windows to reasonable range
     */
    function _boundTime(uint48 time) internal pure returns (uint48) {
        return uint48(bound(time, 1 hours, 30 days));
    }

    /*//////////////////////////////////////////////////////////////
                            HANDLER ACTIONS
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Create and deposit ETH order. packedWindows carries dueSec, revSec and disSec in its low 144 bits.
     */
    function createAndDepositETH(uint256 actorSeed, uint256 contractorSeed, uint256 amount, uint256 packedWindows)
        external
    {
        address client = _randomActor(actorSeed);
        address contractor = contractorSeed % (NUM_ACTORS + 1) == NUM_ACTORS ? address(0) : _randomActor(contractorSeed);

        // Prevent self-dealing
        if (client == contractor) return;

        amount = _boundAmount(amount);
        (bool ok,) = _create(client, contractor, address(0), amount, packedWindows);
        if (ok) {
            ghost_ethDeposited += amount;
            callCount_createAndDepositETH++;
        }
    }

    /**
     * @notice Create and deposit ERC-20 order
     */
    function createAndDepositERC20(uint256 actorSeed, uint256 contractorSeed, uint256 amount, uint256 packedWindows)
        external
    {
        address client = _randomActor(actorSeed);
        address contractor = contractorSeed % (NUM_ACTORS + 1) == NUM_ACTORS ? address(0) : _randomActor(contractorSeed);

        if (client == contractor) return;

        amount = bound(amount, 1e18, 1000e18); // 1-1000 tokens

        // Approve token
        vm.prank(client);
        token.approve(address(core), amount);

        (bool ok,) = _create(client, contractor, address(token), amount, packedWindows);
        if (ok) {
            ghost_tokenDeposited += amount;
            callCount_createAndDepositERC20++;
        }
    }

    /// @notice The outsider gifts escrow to a random order (depositEscrow is permissionless, WP §6.3).
    function outsiderTopUp(uint256 orderSeed, uint256 amount) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;
        address tokenAddr = core.getOrder(orderId).tokenAddr;
        bool eth = tokenAddr == address(0);
        amount = eth ? _boundAmount(amount) : bound(amount, 1e18, 1000e18);
        if (!eth) {
            vm.prank(outsider);
            token.approve(address(core), amount);
        }
        vm.prank(outsider);
        try core.depositEscrow{value: eth ? amount : 0}(orderId, amount) {
            if (eth) {
                ghost_ethDeposited += amount;
                callCount_outsiderTopUpETH++;
            } else {
                ghost_tokenDeposited += amount;
                callCount_outsiderTopUpERC20++;
            }
        } catch {
            // Expected: ErrFrozen in Disputing or a terminal state
        }
    }

    /// @dev The client is the calling wallet (issue #9: createAndDeposit is the only funded creation entry).
    function _create(
        address client,
        address contractor,
        address tokenAddr,
        uint256 amount,
        uint256 packedWindows
    ) internal returns (bool ok, uint256 orderId) {
        bytes memory callData = _directCalldata(contractor, tokenAddr, amount, packedWindows);
        vm.prank(client);
        bytes memory ret;
        (ok, ret) = address(core).call{value: tokenAddr == address(0) ? amount : 0}(callData);
        if (!ok) return (false, 0);
        orderId = abi.decode(ret, (uint256));
        orderIds.push(orderId);
        orderExists[orderId] = true;
        // WP §2.6: every order starts as Donate.
        ghost_policy[orderId] = ForfeitPolicy.Donate;
        ghost_client[orderId] = client;
        ghost_token[orderId] = tokenAddr;
        ghost_contractor[orderId] = contractor;
    }

    /// @dev Records the policy an order holds when accept or cancel moves it out of Initialized.
    function _leaveInitialized(uint256 orderId) internal {
        ghost_leftInitialized[orderId] = true;
        ghost_frozenPolicy[orderId] = core.getOrder(orderId).forfeitPolicy;
        ghost_frozenContractor[orderId] = core.getOrder(orderId).contractor;
    }

    /// #20: select, replace or clear from any lifecycle state and actor.
    function setContractor(uint256 orderSeed, uint256 actorSeed, uint256 selectedSeed, bool asClient) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;
        Order memory order = core.getOrder(orderId);
        address actor = asClient ? order.client : _randomActor(actorSeed);
        address selected = selectedSeed % (NUM_ACTORS + 1) == NUM_ACTORS ? address(0) : _randomActor(selectedSeed);
        bool allowed = order.state == OrderState.Initialized && actor == order.client && selected != order.client;
        vm.prank(actor);
        try core.setContractor(orderId, selected) {
            if (!allowed) ghost_contractorSetterBreach = true;
            ghost_contractor[orderId] = selected;
        } catch {
            if (allowed) ghost_contractorSetterBreach = true;
        }
    }

    /**
     * @notice Issue #11 (WP §3.2 SIA4): a wallet sets a policy input (Default, Donate or Lock) on an order in any
     * state. The call must succeed exactly when the order is Initialized, the caller is its client and the input is
     * not Default; any other outcome sets ghost_setterBreach.
     */
    function setForfeitPolicy(uint256 orderSeed, uint256 actorSeed, uint8 policySeed, bool asClient) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;
        Order memory order = core.getOrder(orderId);
        address actor = asClient ? order.client : _randomActor(actorSeed);
        ForfeitPolicy policy = ForfeitPolicy(policySeed % 3);
        bool allowed =
            order.state == OrderState.Initialized && actor == order.client && policy != ForfeitPolicy.Default;

        vm.prank(actor);
        try core.setForfeitPolicy(orderId, policy) {
            if (!allowed) ghost_setterBreach = true;
            ghost_policy[orderId] = policy;
            if (policy == ForfeitPolicy.Lock) callCount_setPolicyLock++;
            else callCount_setPolicyDonate++;
        } catch {
            if (allowed) ghost_setterBreach = true;
            callCount_setPolicyRejected++;
        }
    }

    function _directCalldata(address contractor, address tokenAddr, uint256 amount, uint256 w)
        internal
        view
        returns (bytes memory)
    {
        return abi.encodeCall(
            core.createAndDeposit,
            (
                tokenAddr,
                contractor,
                _boundTime(uint48(w)),
                _boundTime(uint48(w >> 48)),
                _boundTime(uint48(w >> 96)),
                address(0),
                0,
                amount
            )
        );
    }

    /// @dev Calls timeoutForfeit and books the escrow to the destination the order's policy names.
    function _forfeit(uint256 orderId) internal {
        Order memory order = core.getOrder(orderId);
        try core.timeoutForfeit(orderId) {
            callCount_timeoutForfeit++;
            if (order.forfeitPolicy == ForfeitPolicy.Lock) {
                ghost_locked[order.tokenAddr] += order.escrow;
                callCount_forfeitLock++;
            } else {
                ghost_donated[order.tokenAddr] += order.escrow;
                callCount_forfeitDonate++;
            }
        } catch {
            // Expected: ErrInvalidState
        }
    }

    /**
     * @notice Send ETH or tokens straight to the core, outside every entry point (WP §4.3 INV.8: extra assets,
     * counted apart from escrow, withdrawable balances, the donation pool and the locked balance).
     */
    function sendExtra(uint256 amountSeed, uint256 tokenChoice) external {
        if (tokenChoice % 2 == 0) {
            uint256 amount = bound(amountSeed, 1, 1 ether);
            vm.prank(outsider);
            (bool ok,) = address(core).call{value: amount}("");
            require(ok, "receive() rejected ETH");
            ghost_extra[address(0)] += amount;
        } else {
            uint256 amount = bound(amountSeed, 1, 100e18);
            vm.prank(outsider);
            token.transfer(address(core), amount);
            ghost_extra[address(token)] += amount;
        }
        callCount_sendExtra++;
    }

    /**
     * @notice Accept an order
     */
    function acceptOrder(uint256 orderSeed, uint256 actorSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Initialized) return;

        address actor = _randomActor(actorSeed);

        vm.prank(actor);
        try core.acceptOrder(orderId) {
            callCount_acceptOrder++;
            _leaveInitialized(orderId);
        } catch {
            // Expected: ErrUnauthorized if not contractor
        }
    }

    /**
     * @notice Mark order as ready
     */
    function markReady(uint256 orderSeed, uint256 actorSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Executing) return;

        address actor = _randomActor(actorSeed);

        vm.prank(actor);
        try core.markReady(orderId) {
            callCount_markReady++;
        } catch {
            // Expected: ErrUnauthorized, ErrExpired
        }
    }

    /**
     * @notice Approve receipt and settle
     */
    function approveReceipt(uint256 orderSeed, uint256 actorSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Executing && order.state != OrderState.Reviewing) return;

        address actor = _randomActor(actorSeed);

        vm.prank(actor);
        try core.approveReceipt(orderId) {
            callCount_approveReceipt++;
        } catch {
            // Expected: ErrUnauthorized, ErrExpired
        }
    }

    /**
     * @notice Raise dispute
     */
    function raiseDispute(uint256 orderSeed, uint256 actorSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Executing && order.state != OrderState.Reviewing) return;

        address actor = _randomActor(actorSeed);

        vm.prank(actor);
        try core.raiseDispute(orderId) {
            callCount_raiseDispute++;
        } catch {
            // Expected: ErrUnauthorized, ErrExpired
        }
    }

    /**
     * @notice Cancel order
     */
    function cancelOrder(uint256 orderSeed, uint256 actorSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (
            order.state != OrderState.Initialized && order.state != OrderState.Executing
                && order.state != OrderState.Reviewing
        ) return;

        address actor = _randomActor(actorSeed);

        vm.prank(actor);
        try core.cancelOrder(orderId) {
            callCount_cancelOrder++;
            if (order.state == OrderState.Initialized) _leaveInitialized(orderId);
        } catch {
            // Expected: ErrUnauthorized, ErrInvalidState
        }
    }

    /**
     * @notice Timeout settle (E9)
     */
    function timeoutSettle(uint256 orderSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Reviewing) return;

        // Warp past review deadline
        if (block.timestamp < order.readyAt + order.revSec) {
            vm.warp(order.readyAt + order.revSec + 1);
        }

        try core.timeoutSettle(orderId) {
            callCount_timeoutSettle++;
        } catch {
            // Expected: ErrInvalidState, ErrExpired
        }
    }

    /**
     * @notice Timeout forfeit (E13)
     */
    function timeoutForfeit(uint256 orderSeed) external {
        uint256 orderId = _randomOrder(orderSeed);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Disputing) return;

        // Warp past dispute deadline
        if (block.timestamp < order.disputeStart + order.disSec) {
            vm.warp(order.disputeStart + order.disSec + 1);
        }

        _forfeit(orderId);
    }

    /**
     * @notice Withdraw funds
     */
    function withdraw(uint256 actorSeed, uint256 tokenChoice) external {
        address actor = _randomActor(actorSeed);
        address tokenAddr = (tokenChoice % 2 == 0) ? address(0) : address(token);

        uint256 balanceBefore;
        if (tokenAddr == address(0)) {
            balanceBefore = actor.balance;
        } else {
            balanceBefore = token.balanceOf(actor);
        }

        vm.prank(actor);
        try core.withdraw(tokenAddr) {
            callCount_withdraw++;

            // Track withdrawn amount
            if (tokenAddr == address(0)) {
                ghost_ethWithdrawn += (actor.balance - balanceBefore);
            } else {
                ghost_tokenWithdrawn += (token.balanceOf(actor) - balanceBefore);
            }
        } catch {
            // Expected: ErrZeroAmount
        }
    }

    function driveToDispute(uint256 orderSeed, bool byClient) external {
        uint256 orderId = _findOrder(orderSeed, OrderState.Initialized);
        if (orderId != 0) {
            vm.prank(core.getOrder(orderId).contractor);
            try core.acceptOrder(orderId) {
                _leaveInitialized(orderId);
            } catch {}
        }
        orderId = _findOrder(orderSeed, OrderState.Executing);
        if (orderId == 0) orderId = _findOrder(orderSeed, OrderState.Reviewing);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        vm.prank(byClient ? order.client : order.contractor);
        try core.raiseDispute(orderId) {
            callCount_driveToDispute++;
        } catch {}
    }

    function settleWithSigs(uint256 orderSeed, uint256 amountSeed, bool clientProposes) external {
        uint256 orderId = _findOrder(orderSeed, OrderState.Disputing);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Disputing) return;
        if (block.timestamp >= order.disputeStart + order.disSec) return;

        (address proposer, address acceptor) =
            clientProposes ? (order.client, order.contractor) : (order.contractor, order.client);
        bytes memory data = _settleCalldata(orderId, bound(amountSeed, 0, order.escrow), proposer, acceptor);

        (bool ok,) = address(core).call(data);
        if (ok) {
            callCount_settleWithSigs++;
            if (_isWallet(proposer) || _isWallet(acceptor)) callCount_settleWithSigs1271++;
        }
    }

    function settleWithSigsAfterExpiry(uint256 orderSeed, uint256 amountSeed, uint256 delaySeed) external {
        uint256 orderId = _findOrder(orderSeed, OrderState.Disputing);
        if (orderId == 0) return;

        Order memory order = core.getOrder(orderId);
        if (order.state != OrderState.Disputing) return;

        uint256 expiry = order.disputeStart + order.disSec;
        if (block.timestamp < expiry) vm.warp(expiry + bound(delaySeed, 0, 3 days));

        bytes memory data = _settleCalldata(orderId, bound(amountSeed, 0, order.escrow), order.client, order.contractor);
        callCount_lateSettleAttempt++;
        (bool ok,) = address(core).call(data);
        if (ok) {
            ghost_lateSettleSucceeded = true;
            return;
        }

        _forfeit(orderId);
    }

    function withdrawDonationAsGovernance(uint256 amountSeed, uint256 tokenChoice) external {
        address tokenAddr = (tokenChoice % 2 == 0) ? address(0) : address(token);
        uint256 available = core.donationBalance(tokenAddr);
        if (available == 0) return;
        uint256 amount = bound(amountSeed, 1, available);

        vm.prank(governance);
        try core.withdrawDonation(tokenAddr, donationSink, amount) {
            callCount_withdrawDonation++;
            if (tokenAddr == address(0)) ghost_ethDonationWithdrawn += amount;
            else ghost_tokenDonationWithdrawn += amount;
        } catch {}
    }

    function withdrawDonationAsNonGovernance(uint256 actorSeed, uint256 amountSeed, uint256 tokenChoice) external {
        address tokenAddr = (tokenChoice % 2 == 0) ? address(0) : address(token);
        address caller = (actorSeed % (NUM_ACTORS + 1) == NUM_ACTORS) ? outsider : _randomActor(actorSeed);
        uint256 available = core.donationBalance(tokenAddr);
        uint256 amount = available == 0 ? 1 : bound(amountSeed, 1, available);

        callCount_nonGovDonationAttempt++;
        vm.prank(caller);
        try core.withdrawDonation(tokenAddr, caller, amount) {
            ghost_nonGovDonationWithdrawSucceeded = true;
        } catch {}
    }

    function _settleCalldata(uint256 orderId, uint256 amountToSeller, address proposer, address acceptor)
        internal
        view
        returns (bytes memory)
    {
        uint256 nonce = core.nonces(orderId, proposer);
        uint256 deadline = block.timestamp + 1 hours;
        bytes32 digest = keccak256(
            abi.encodePacked(
                "\x19\x01",
                core.DOMAIN_SEPARATOR(),
                keccak256(
                    abi.encode(
                        core.SETTLEMENT_TYPEHASH(),
                        orderId,
                        core.getOrder(orderId).tokenAddr,
                        amountToSeller,
                        proposer,
                        acceptor,
                        nonce,
                        deadline
                    )
                )
            )
        );
        return abi.encodeCall(
            core.settleWithSigs,
            (orderId, amountToSeller, proposer, acceptor, nonce, deadline, _sign(proposer, digest), _sign(acceptor, digest))
        );
    }

    function _sign(address signer, bytes32 digest) internal view returns (bytes memory) {
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(signingKey[signer], digest);
        return abi.encodePacked(r, s, v);
    }

    /*//////////////////////////////////////////////////////////////
                        TIME MANIPULATION
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Warp time forward
     * @dev Allows fuzzer to test time-dependent transitions
     */
    function warpTime(uint256 timeSkip) external {
        timeSkip = bound(timeSkip, 1 minutes, 30 days);
        vm.warp(block.timestamp + timeSkip);
    }
}
