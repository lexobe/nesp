---
name: verify-timing
description: "Check NESPCore complementary deadlines: at due, review, and dispute instants only the timeout path is enabled, windows extend only forward before Disputing, and D_dis stays fixed. Use when a change touches dueSec, revSec, disSec, markReady, cancelOrder, timeoutSettle, timeoutForfeit, or settleWithSigs."
---

# Verify NESP timing

Property: at the exact due, review, and dispute deadlines the non-timeout entry reverts and the timeout entry is the one that can succeed. `dueSec` and `revSec` only increase, and only before Disputing. `disSec` never changes after create. After review expiry, `cancelOrder` reverts and `timeoutSettle` is the settlement path (G1, INV.6).

Harm: at `disputeStart + disSec` a signature settlement can still succeed while `timeoutForfeit` is also open, so the two paths the whitepaper says are complementary are both live. The payer can be settled and forfeited depending on who is mined.

Due and review are checked on the bytecode and in TLC. The dispute complement is checked the same way. TLC is the ordering check. The harness is the bytecode check because no Solidity verifier is installed. Constants are read from `CONTRACTS/core/NESPCore.sol`. `SettleRejectsAtDispute` is true only when `settleWithSigs` mentions `disputeStart` and `disSec`.

## When a change touches this check

Covered source: `CONTRACTS/core/NESPCore.sol` at sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

Functions: `markReady`, `raiseDispute`, `cancelOrder`, `approveReceipt`, `timeoutSettle`, `settleWithSigs`, `timeoutForfeit`, `extendDue`, `extendReview`.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after the extracted comparisons still describe those bodies and the check has been run.

## Run

From the repo root, with `forge` and `java` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-timing/scripts/check.py
```

Logs: `.cursor/skills/verify-timing/results/forge.txt`, `results/tlc-due.txt`, `results/tlc-review.txt`, `results/tlc-dispute.txt`. The script rewrites `results/due.cfg`, `results/review.cfg`, and `results/dispute.cfg`.

Exit `0` and `verdict=pass`: bytecode and all three TLC invariants hold.

Exit `1` and `verdict=fail property`: a deadline check failed. Read each TLC log with the pstack `/statechart` skill. Do not delete `DisputeComplementary` to make the command pass. Do not change `CONTRACTS/` unless the user asked.

Exit `2`: the source no longer has the functions this model names, or TLC did not finish.

On the current source, `settleWithSigs` compares `block.timestamp` to the signature `deadline` and does not compare it to `disputeStart + disSec`. `DisputeComplementary` fails. The bytecode test `test_dispute_boundary_blocks_signature_settle` fails the same way: at the dispute deadline, with a signature deadline still in the future, `settleWithSigs` returns success instead of `ErrExpired`. That is a finding. The due and review complements are separate runs so this finding does not hide them.

Action names:

- `DueMarkReady`, `DueRaise` — non-timeout paths at `startTime + dueSec`. Enabled only when the source lost the reject.
- `DueClientCancel` — client `cancelOrder` at that instant.
- `ReviewApprove`, `ReviewRaise`, `ReviewCancel` — non-timeout paths at `readyAt + revSec`. `ReviewCancel` is the G1 cancel.
- `ReviewTimeout` — `timeoutSettle`.
- `DisputeSettle` — `settleWithSigs` at `disputeStart + disSec`.
- `DisputeForfeit` — `timeoutForfeit`.
- `Wait` — a step that changes nothing, so a state with no deadline action is not reported as a deadlock.

## Bounds and assumptions

Checked: one instant per window, equal to the deadline, not after it. Extension monotonicity and fixed `disSec` are bytecode tests. Signature validity is assumed by the dispute bytecode test, which builds a real EIP-712 pair.

Not checked: block-timestamp miner drift, and the anchor one-shot rule (`verify-state-machine`).

## Updating the model on purpose

If `settleWithSigs` gains a real `disputeStart + disSec` reject, `SettleRejectsAtDispute` becomes true and `DisputeComplementary` passes. Keep the invariant. Cite SPEC/zh §3.3. Rerun, then move the sync commit.
