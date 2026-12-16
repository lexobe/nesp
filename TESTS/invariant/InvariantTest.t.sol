// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {console2} from "forge-std/console2.sol";
import {StdInvariant} from "forge-std/StdInvariant.sol";

import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {MockERC20} from "../../CONTRACTS/mocks/MockERC20.sol";
import {AlwaysYesValidator} from "../../CONTRACTS/mocks/AlwaysYesValidator.sol";

import {Handler} from "./Handler.sol";

/**
 * @title InvariantTest
 * @notice Foundry invariant tests for NESP protocol
 * @dev Uses Handler contract for guided fuzzing
 *
 * Purpose:
 * - Automatically test protocol invariants across random action sequences
 * - Discover edge cases that manual tests might miss
 * - Verify that invariants hold under all conditions
 *
 * How it works:
 * 1. Foundry randomly calls handler functions (createOrder, acceptOrder, etc.)
 * 2. After each sequence of actions, invariant functions are checked
 * 3. If any invariant fails, Foundry minimizes the failing sequence
 *
 * Configuration (foundry.toml):
 * - runs: 256 (number of random sequences to try)
 * - depth: 15 (actions per sequence)
 */
contract InvariantTest is StdInvariant, Test {
    /*//////////////////////////////////////////////////////////////
                            CORE CONTRACTS
    //////////////////////////////////////////////////////////////*/

    NESPCore public core;
    MockERC20 public token;
    Handler public handler;

    address public governance;

    /*//////////////////////////////////////////////////////////////
                                SETUP
    //////////////////////////////////////////////////////////////*/

    function setUp() public {
        governance = address(this);

        // Deploy contracts
        core = new NESPCore(governance);
        token = new MockERC20("Test Token", "TEST");

        // Deploy fee validator
        AlwaysYesValidator validator = new AlwaysYesValidator();
        core.setFeeValidator(address(validator));

        // Deploy handler
        handler = new Handler(core, token);

        // Configure Foundry to call handler functions
        targetContract(address(handler));

        // Optionally: target specific functions for more focused testing
        // bytes4[] memory selectors = new bytes4[](3);
        // selectors[0] = Handler.createAndDepositETH.selector;
        // selectors[1] = Handler.acceptOrder.selector;
        // selectors[2] = Handler.withdraw.selector;
        // targetSelector(FuzzSelector({addr: address(handler), selectors: selectors}));
    }

    /*//////////////////////////////////////////////////////////////
                        INV.8: GLOBAL BALANCE EQUALITY
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice INV.8: contract balance = pending escrows + withdrawable balances + donation pool + locked balance
     * + extra assets (sent outside every entry point, counted apart and never withdrawable)
     * @dev This must ALWAYS hold, regardless of action sequence
     */
    function invariant_GlobalBalanceEquality_ETH() public view {
        _checkConservation(address(0), address(core).balance);
    }

    /**
     * @notice INV.8 for ERC-20 tokens
     */
    function invariant_GlobalBalanceEquality_ERC20() public view {
        _checkConservation(address(token), token.balanceOf(address(core)));
    }

    function _checkConservation(address tokenAddr, uint256 contractBalance) internal view {
        assertEq(
            contractBalance,
            _sumPendingEscrows(tokenAddr) + _sumUserBalances(tokenAddr) + core.donationBalance(tokenAddr)
                + core.lockedForfeitBalance(tokenAddr) + handler.ghost_extra(tokenAddr),
            "INV.8 violation: balance mismatch"
        );
    }

    /**
     * @notice INV.8: the locked balance is exactly the escrow forfeited by Lock orders; nothing lowers it.
     */
    function invariant_LockedIsLockForfeits() public view {
        assertEq(core.lockedForfeitBalance(address(0)), handler.ghost_locked(address(0)), "ETH locked balance");
        assertEq(core.lockedForfeitBalance(address(token)), handler.ghost_locked(address(token)), "ERC-20 locked balance");
    }

    /**
     * @notice INV.8: the donation pool is the escrow forfeited by Donate orders less what governance withdrew;
     * extra assets and locked forfeits never enter it.
     */
    function invariant_DonationIsDonateForfeitsLessWithdrawn() public view {
        assertEq(
            core.donationBalance(address(0)),
            handler.ghost_donated(address(0)) - handler.ghost_ethDonationWithdrawn(),
            "ETH donation pool"
        );
        assertEq(
            core.donationBalance(address(token)),
            handler.ghost_donated(address(token)) - handler.ghost_tokenDonationWithdrawn(),
            "ERC-20 donation pool"
        );
    }

    /**
     * @notice WP §2.6 (issue #11): every order holds Donate or Lock. It starts as Donate and only a successful
     * setForfeitPolicy changes it, so it always equals the handler's record.
     */
    function invariant_PolicyOnlyChangedBySetter() public view {
        uint256 nextId = core.nextOrderId();
        for (uint256 i = 1; i < nextId; i++) {
            ForfeitPolicy p = core.getOrder(i).forfeitPolicy;
            assertTrue(p != ForfeitPolicy.Default, "order holds Default");
            assertEq(uint8(p), uint8(handler.ghost_policy(i)), "policy changed outside setForfeitPolicy");
        }
    }

    /**
     * @notice WP §2.6, §3.2 SIA4 (issue #11): once an order leaves Initialized its policy is the value it held when
     * accept or cancel moved it, in every later state.
     */
    function invariant_PolicyFrozenOutsideInitialized() public view {
        uint256 nextId = core.nextOrderId();
        for (uint256 i = 1; i < nextId; i++) {
            Order memory o = core.getOrder(i);
            if (o.state == OrderState.Initialized) continue;
            assertTrue(handler.ghost_leftInitialized(i), "left Initialized without accept or cancel");
            assertEq(uint8(o.forfeitPolicy), uint8(handler.ghost_frozenPolicy(i)), "policy changed after leaving Initialized");
        }
    }

    /// @notice WP §3.2 SIA4: setForfeitPolicy succeeds exactly for the client, in Initialized, with Donate or Lock.
    function invariant_SetterOnlyClientWhileInitialized() public view {
        assertFalse(handler.ghost_setterBreach(), "setForfeitPolicy outcome broke SIA4");
    }

    /*//////////////////////////////////////////////////////////////
                    INV.4: PER-ORDER ALLOCATION
    //////////////////////////////////////////////////////////////*/

    function invariant_PerOrderConservation() public view {
        assertFalse(handler.allocationMismatch(), "incorrect credit, authorization or repeated close");
        for (uint256 i = 1; i < core.nextOrderId(); i++) {
            assertEq(handler.incoming(i), core.getOrder(i).escrow + handler.refunded(i)
                + handler.paid(i) + handler.forfeited(i), "order funds allocated incorrectly");
        }
    }

    /*//////////////////////////////////////////////////////////////
                    INV.10: PULL SEMANTICS ONLY
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice INV.10: Only withdraw() transfers funds to users
     * @dev Verified by checking ghost variables: withdrawn ≤ deposited
     */
    function invariant_PullSemanticsOnly_ETH() public view {
        assertLe(
            handler.ghost_ethWithdrawn() + handler.ghost_ethDonationWithdrawn(),
            handler.ghost_ethDeposited(),
            "INV.10 violation: withdrew more ETH than deposited"
        );
    }

    /**
     * @notice INV.10 for ERC-20
     */
    function invariant_PullSemanticsOnly_ERC20() public view {
        assertLe(
            handler.ghost_tokenWithdrawn() + handler.ghost_tokenDonationWithdrawn(),
            handler.ghost_tokenDeposited(),
            "INV.10 violation: withdrew more tokens than deposited"
        );
    }

    /*//////////////////////////////////////////////////////////////
                    SPEC/zh/spec-full.md §§2, 3.1 — PARTIES AND ASSET
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Client and asset stay fixed; contractor changes only through the client's Initialized setter.
     * @dev SIA5 allows unassigned orders until acceptance. An unassigned order can be cancelled.
     *      The zero-client failure string retains its historical label.
     */
    function invariant_ContractorLifecycleAndImmutableAnchors() public view {
        assertFalse(handler.ghost_contractorSetterBreach(), "contractor setter permission/state breach");
        uint256 nextId = core.nextOrderId();

        for (uint256 i = 1; i < nextId; i++) {
            Order memory order = core.getOrder(i);

            assertTrue(order.client != address(0), "INV.11 violation: client is zero address");
            assertEq(order.client, handler.ghost_client(i), "client changed");
            assertEq(order.tokenAddr, handler.ghost_token(i), "asset changed");
            assertEq(order.contractor, handler.ghost_contractor(i), "contractor changed outside setter");
            if (handler.ghost_leftInitialized(i)) {
                assertEq(order.contractor, handler.ghost_frozenContractor(i), "contractor changed after leaving Initialized");
            }
            if (order.state != OrderState.Initialized && order.state != OrderState.Cancelled) {
                assertTrue(order.contractor != address(0), "accepted without contractor");
            }
        }
    }

    /*//////////////////////////////////////////////////////////////
                        SPEC/zh/spec-full.md §2 — DISTINCT PARTIES
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice The client must differ from the selected contractor.
     * @dev SPEC/zh/spec-full.md §§2, 3.1 (SIA5). The failure string retains the historical label.
     */
    function invariant_NoSelfDealing() public view {
        uint256 nextId = core.nextOrderId();

        for (uint256 i = 1; i < nextId; i++) {
            Order memory order = core.getOrder(i);
            assertTrue(order.client != order.contractor, "INV.1 violation: self-dealing detected");
        }
    }

    /// Issue #9 maps #4's invariant_CreatorHasNoClaims onto the direct entries: a wallet that funds orders it is not a
    /// party to (depositEscrow gifts, extra assets, timeouts, governance attempts) gains no claim and no party role.
    function invariant_OutsiderHasNoClaims() public view {
        address outsider = handler.outsider();

        assertEq(core.withdrawableOf(address(0), outsider), 0, "outsider credited ETH");
        assertEq(core.withdrawableOf(address(token), outsider), 0, "outsider credited ERC-20");

        uint256 nextId = core.nextOrderId();
        for (uint256 i = 1; i < nextId; i++) {
            Order memory order = core.getOrder(i);
            assertTrue(order.client != outsider, "outsider became client");
            assertTrue(order.contractor != outsider, "outsider became contractor");
        }
    }

    function invariant_NoAmountAcceptanceAfterDisputeExpiry() public view {
        assertFalse(handler.ghost_lateSettleSucceeded(), "buyer settle succeeded after dispute expiry");
    }

    function invariant_OnlyGovernanceWithdrawsDonation() public view {
        assertFalse(handler.ghost_nonGovDonationWithdrawSucceeded(), "non-governance withdrew from the donation pool");
    }

    /*//////////////////////////////////////////////////////////////
                    SPEC/zh/spec-full.md §4 — BALANCE READS
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Check that user and pool balances can be read for both assets.
     * @dev These uint256 getters support INV.8 accounting. Readability alone does not establish conservation.
     */
    function invariant_NonNegativeBalances() public view {
        // Check all actors
        for (uint256 i = 0; i < handler.NUM_ACTORS(); i++) {
            address actor = handler.actors(i);

            // Withdrawable balances must exist (not revert)
            core.withdrawableOf(address(0), actor); // ETH
            core.withdrawableOf(address(token), actor); // ERC-20
        }

        // Check the donation pool and the locked balance
        core.donationBalance(address(0));
        core.donationBalance(address(token));
        core.lockedForfeitBalance(address(0));
        core.lockedForfeitBalance(address(token));
    }

    /*//////////////////////////////////////////////////////////////
                    SPEC/zh/spec-full.md §3.3 — TERMINAL STATES FROZEN
    //////////////////////////////////////////////////////////////*/

    function invariant_TerminalStatesFrozen() public view {
        for (uint256 i = 1; i < core.nextOrderId(); i++) {
            Order memory order = core.getOrder(i);
            bytes32 frozen = handler.closedOrder(i);
            if (order.state == OrderState.Settled || order.state == OrderState.Cancelled
                || order.state == OrderState.Forfeited) {
                assertEq(order.escrow, 0);
                assertFalse(core.contractorCanSettle(i));
                assertEq(frozen, keccak256(abi.encode(order)), "terminal order changed");
            } else {
                assertEq(frozen, bytes32(0), "terminal order reopened");
            }
        }
    }

    /*//////////////////////////////////////////////////////////////
                        HELPER FUNCTIONS
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Sum all user withdrawable balances for a token
     */
    function _sumUserBalances(address tokenAddr) internal view returns (uint256 total) {
        for (uint256 i = 0; i < handler.NUM_ACTORS(); i++) {
            address actor = handler.actors(i);
            total += core.withdrawableOf(tokenAddr, actor);
        }
        total += core.withdrawableOf(tokenAddr, governance);
        total += core.withdrawableOf(tokenAddr, handler.outsider());
    }

    /**
     * @notice Sum all pending escrows (non-terminal orders)
     */
    function _sumPendingEscrows(address tokenAddr) internal view returns (uint256 total) {
        uint256 nextId = core.nextOrderId();

        for (uint256 i = 1; i < nextId; i++) {
            Order memory order = core.getOrder(i);

            if (order.tokenAddr != tokenAddr) continue;

            // Only count non-terminal states
            if (
                order.state != OrderState.Settled && order.state != OrderState.Forfeited
                    && order.state != OrderState.Cancelled
            ) {
                total += order.escrow;
            }
        }
    }

    /*//////////////////////////////////////////////////////////////
                        POST-TEST STATISTICS
    //////////////////////////////////////////////////////////////*/

    /**
     * @notice Log statistics after invariant testing completes
     * @dev Call this manually with: forge test --match-test invariant_CallSummary -vv
     */
    function invariant_CallSummary() public view {
        console2.log("\n=== Invariant Test Statistics ===");
        console2.log("Orders created (ETH):", handler.callCount_createAndDepositETH());
        console2.log("Orders created (ERC20):", handler.callCount_createAndDepositERC20());
        console2.log("Outsider top-ups (ETH):", handler.callCount_outsiderTopUpETH());
        console2.log("Outsider top-ups (ERC20):", handler.callCount_outsiderTopUpERC20());
        console2.log("acceptOrder calls:", handler.callCount_acceptOrder());
        console2.log("markReady calls:", handler.callCount_markReady());
        console2.log("settleAsActor calls:", handler.callCount_settleAsActor());
        console2.log("raiseDispute calls:", handler.callCount_raiseDispute());
        console2.log("cancelOrder calls:", handler.callCount_cancelOrder());
        console2.log("timeoutSettle calls:", handler.callCount_timeoutSettle());
        console2.log("timeoutForfeit calls:", handler.callCount_timeoutForfeit());
        console2.log("withdraw calls:", handler.callCount_withdraw());
        console2.log("driveToDispute calls:", handler.callCount_driveToDispute());
        console2.log("collectAsContractor calls:", handler.callCount_collectAsContractor());
        console2.log("  with an ERC-1271 party:", handler.callCount_collectAsContractorWallet());
        console2.log("late buyer settle attempts:", handler.callCount_lateSettleAttempt());
        console2.log("withdrawDonation (governance):", handler.callCount_withdrawDonation());
        console2.log("withdrawDonation attempts (others):", handler.callCount_nonGovDonationAttempt());
        console2.log("setForfeitPolicy Donate / Lock / rejected:", handler.callCount_setPolicyDonate(), handler.callCount_setPolicyLock());
        console2.log("  rejected:", handler.callCount_setPolicyRejected());
        console2.log("forfeits Donate / Lock:", handler.callCount_forfeitDonate(), handler.callCount_forfeitLock());
        console2.log("sendExtra calls:", handler.callCount_sendExtra());
        console2.log("\nGhost variables:");
        console2.log("ETH deposited:", handler.ghost_ethDeposited());
        console2.log("ETH withdrawn:", handler.ghost_ethWithdrawn());
        console2.log("Tokens deposited:", handler.ghost_tokenDeposited());
        console2.log("Tokens withdrawn:", handler.ghost_tokenWithdrawn());
        console2.log("\nTotal orders created:", core.nextOrderId() - 1);
    }
}
