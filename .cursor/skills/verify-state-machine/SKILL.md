---
name: verify-state-machine
description: "Check the NESP #25 order lifecycle, effective collection right, escrow conservation, terminal orders and one-shot timing anchors."
---

# Verify the NESP state machine

Use [SPEC/zh/spec-full.md §§2–4](../../../SPEC/zh/spec-full.md) and [the permission table](../../../SPEC/commons/permissions-25.md) for #25, based on issue #24. The model and harness describe the candidate working tree. Earlier signatures and the retired E5 path belong to the historical checkout.

## Run from the repository root

Use the pinned submodules, Forge 1.10.1, solc 0.8.24 and Java 21. For offline use, set `FOUNDRY_OFFLINE=true` and preinstall the SHA-256 pinned tla2tools 1.7.4 jar at `tools/tla2tools-1.7.4.jar` inside each skill. These two check scripts require the local jar before calling the shared runner. Its SHA-256 must be `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`. No download is necessary.

```bash
python3 .cursor/skills/verify-state-machine/scripts/check.py
python3 .cursor/skills/verify-timing/scripts/check.py
forge test --offline -vv --match-path 'TESTS/unit/Repricing*.t.sol'
```

Each script runs its own bytecode harness and TLC 2.19. Inspect both the process exit and `verdict=pass`. A Forge failure or a violated invariant is a failed check. A missing function, failed tool, or interrupted TLC run leaves the check incomplete. Preserve the log before retrying. Never treat a missing check or empty trace as evidence. The generated configurations and logs are under each skill's `results/issue25/`. The files directly under `results/` and in `results/issue24/` are historical evidence.

## Model and implementation

One order starts with E=0, Donate and an unassigned or selected seller. It can receive at most five discrete units in total. The effective fee rate takes one of 0, 500, 2500 and 10000 bps. A zero recipient corresponds to the effective rate 0. Funding, decrease and expiration can interleave with pause and unpause. `SourceMatches` checks syntax indicators extracted from comment-stripped Solidity. The action model is handwritten. The source checks do not establish semantic equivalence between TLA+ and Solidity.

| StateMachine.tla | NESPCore.sol | Observable check |
|---|---|---|
| Assign, ChangePolicy, PauseOrResume | setContractor, setForfeitPolicy, executePause | Policy can change before acceptance. Pause stops inflows and leaves existing rights intact. Governance scheduling is abstracted. |
| Fund, grant, approved | depositEscrow with two or three arguments, _granted | Ordinary gifts confer no right. An increase grants the whole new E. The ghost approved amount exists only in the model. |
| Accept, MarkReady, Raise | acceptOrder, markReady, raiseDispute | The three clock anchors are written in order, at most once. Only the buyer disputes after delivery. |
| Expire, Right | _deadline, contractorCanSettle | An expired grant is ineffective before the timeout transaction. See verify-timing for precise instants. |
| Decrease, CancelOnce | decreaseAmount, _credit, _cancel | A strict positive reduction credits the difference and revokes the grant. A reduction to zero on positive E uses the same cancellation transition as direct cancellation. |
| CancellationRights, OrderRights | cancelOrder(id,expectedE), decreaseAmount, settle, both deposit overloads | Check enabledness against a separate phase-first cancellation table. For mismatched expectedE in 0..6 verify that payment, cancellation, increases and reductions cannot proceed. |
| Settle, TimeoutSettle, ExactTerminal | settle, timeoutSettle | The buyer may pay after missed delivery. A positive gross splits into net and fee, even at 100% fees. Zero gross can complete free of charge. |
| Cancel, TimeoutForfeit | cancelOrder, timeoutForfeit | The remaining E goes to the buyer or the frozen pool. Prior refunds remain disjoint. |
| TerminalFrozen, TerminalEscrow, AnchorsOnce, KnownState | getOrder | Only known states occur, terminal identity stays fixed, and final E is zero. |
| Conserved, GrantedOnlyAfterIncrease | _balances, donationBalance, lockedForfeitBalance, contractorCanSettle | Cumulative receipts equal current E plus net, fee, cumulative refunds and both pools. The effective right agrees with the latest explicit amount and current window. |

The model distinguishes the buyer, two potential sellers and a third party. Assignment and policy changes abstract away their buyer-only caller. The access-control harness checks those callers. The model treats all timeout callers alike and distinguishes zero, partial and total refunds through the amount, cause and final credit count. It omits withdrawal, token behavior, external calls, scheduling and the mechanics of reverts. It establishes bounded safety only.

## #25 bytecode checks

- `test_full_refund_has_one_credit_then_one_cancellation` forks the state after the buyer has withdrawn 40 of 100. Both seller exits credit exactly the remaining 60 then emit Cancelled with the disputed phase and appropriate cause. Exactly two logs are required, so neither Settled nor AmountAdjusted can accompany this exit.
- `test_free_completion_cancellation_and_forfeit_have_distinct_receipts` checks separate buyer and timeout payments, seller cancellation and dispute forfeiture for an unfunded order. Each produces one terminal log and no balance entry. The seller cannot reduce an already-zero amount.
- The access-control, edge-case and conservation harnesses cover stale E, restored E, unassigned and replaced sellers, recipient-independent fee caps, per-order rounding and two-asset balances. The timing model follows prospective and repeated extensions across delivery.

## Issue #24 self-review crosswalk

| Scenario | Bytecode evidence |
|---|---|
| 1–2. Partial or early delivery | RepricingMatrixTest._prepare advances from the seller declaration, then exercises the buyer's review clock. Work quality is off-chain. |
| 3. No delivery | The Executing rows reject early buyer cancellation and direct disputes, then permit cancellation and voluntary payment at expiry. |
| 4. Original amount in dispute | RepricingAmountsTest.test_ZeroHasNoGrantAndDisputeCanEndAtOriginalAmount and the E12 harness test. |
| 5. Buyer adds 20 before delivery | StateMachineSkillTest.test_funding_order_and_early_full_collection and test_E12_client_pays_original_amount_or_seller_collects_a_grant. |
| 6. Buyer withdraws 40 | RepricingAmountsTest._branches checks six mutually exclusive outcomes for the remaining 60 in each currency. |
| 7. Alternating concessions | RepricingAmountsTest._alternate checks 100 → 60 → 80, the alternative 70 reduction, repeated changes and cumulative receipts. |
| 8. Funding and acceptance swap order | test_funding_order_and_early_full_collection runs both orders from the same snapshot. |
| 9. Late expected E | _alternate rejects a different E, rejects a matching E after revocation, then allows matching E with a renewed grant. |
| 10. Buyer wants to pay less | The matrix rejects buyer reductions. _branches executes the seller's reduction followed by buyer payment. |
| 11. Neither acts | The expired Disputing rows accept only public forfeiture. _branches checks both destinations and retained refunds. |

Re-run after editing the core, types, guards or tests. Keep previously failing traces separate from the candidate's evidence. When a source indicator fails, inspect the underlying comparison before changing the model.
