---
name: verify-state-machine
description: "Check NESPCore allowed transitions E1–E13, frozen Settled/Forfeited/Cancelled orders, and one-shot startTime/readyAt/disputeStart anchors. Use when a change touches order state, cancel, settle, forfeit, or the anchor fields in CONTRACTS/core/NESPCore.sol."
---

# Verify the NESP state machine

Property: an order only moves along the whitepaper transitions E1–E13, a terminal order stays terminal with escrow 0, and `startTime`, `readyAt`, and `disputeStart` are each written at most once and never decrease.

Harm: a skipped guard lets a Settled, Forfeited, or Cancelled order accept again or keep escrow, so a payer cannot withdraw funds the terminal path already cleared, or a second settlement credits the same escrow twice.

The ordering question is checked with TLC on `.cursor/skills/verify-state-machine/model/StateMachine.tla`. The same transitions are executed on the real bytecode by the Foundry harness. TLC is used because the failure is a bad order of state changes. No Solidity proof tool is installed here, so the harness is the check of the compiled contract. Forge is not a substitute for the model, and the model is not a substitute for the bytecode.

## When a change touches this check

Covered source: `CONTRACTS/core/NESPCore.sol` at sync commit `70b40fa2628fca65c0817122b6eba981bd31559e`.

Functions: `acceptOrder`, `cancelOrder`, `markReady`, `approveReceipt`, `raiseDispute`, `timeoutSettle`, `settleWithSigs`, `timeoutForfeit`, `_settle`, `_depositEscrow`, `extendDue`, `extendReview`. Fields: `Order.state`, `escrow`, `startTime`, `readyAt`, `disputeStart`.

```bash
git diff 70b40fa2628fca65c0817122b6eba981bd31559e -- CONTRACTS/core/NESPCore.sol CONTRACTS/core/Types.sol
```

Move the sync commit forward only after the actions still match those functions and both halves of the check have been run.

## Run

From the repo root. `lib/forge-std` and `lib/openzeppelin-contracts` must be the committed submodules. `forge` and `java` must be on `PATH`.

```bash
python3 .cursor/skills/verify-state-machine/scripts/check.py
```

The script writes `.cursor/skills/verify-state-machine/results/forge.txt` and `results/tlc.txt`. It overwrites `results/StateMachine.cfg` from the source. Do not hand-edit those booleans.

Exit `0` and `verdict=pass`: the harness passed and TLC found no violation of `TerminalFrozen`, `TerminalEscrow`, `AnchorsOnce`, or `KnownState`.

Exit `1` and `verdict=fail property`: the bytecode or the model broke a property. The counterexample is the forge trace or the TLC error trace. Read every TLC result with the pstack `/statechart` skill. Do not weaken an invariant, and do not change `CONTRACTS/` unless the user asked.

Exit `2`: the script could not find a function the model names, or TLC did not reach a verdict.

Removing the `OrderState.Initialized` check from `acceptOrder` makes TLC enable `BadAcceptFromTerminal` and fail `TerminalFrozen`.

Action names, in the words of the contract:

- `Accept` — `acceptOrder` from Initialized, sets Executing and writes `startTime`.
- `Cancel` — `cancelOrder` moves to Cancelled and clears escrow.
- `MarkReady` — `markReady` moves Executing to Reviewing and writes `readyAt`.
- `Approve` — `approveReceipt` settles and clears escrow.
- `Raise` — `raiseDispute` moves to Disputing and writes `disputeStart`.
- `TimeoutSettle` — `timeoutSettle` settles a Reviewing order.
- `TimeoutForfeit` — `timeoutForfeit` forfeits a Disputing order and clears escrow.
- `BadAcceptFromTerminal`, `BadCancelKeepsEscrow`, `BadDepositOnTerminal`, `RewindAnchor` — enabled only when the matching source guard is gone.
- `Done` — a terminal order stays put so a finished order is not reported as a deadlock.

## Bounds and assumptions

Checked: one order, escrow of 1, the legal transitions, and the four bad actions above. Time windows are not in this model. They are checked by `verify-timing`. Signature bytes are checked on the bytecode in `test_E12_replay_bad_sig_over_escrow_and_deadline`, not as a separate TLC action.

Not checked: fee arithmetic, ETH `receive()`, and reentrancy. A pass is this model plus this harness, not the whole contract.

## Updating the model on purpose

When the transition set changes on purpose, edit `model/StateMachine.tla` so each action is still one entry, keep the four invariants unless the whitepaper changed, and cite the clause. Then rerun the command and replace the sync commit.
