---
name: verify-deposit-reentrancy
description: "Model-check the NESPCore ERC-20 deposit reentrancy promise: a token callback during depositEscrow or createAndDeposit must not cancel the order out from under the escrow write. Use when a change touches depositEscrow, createAndDeposit, _depositEscrow, cancelOrder, or the nonReentrant lock in CONTRACTS/core/NESPCore.sol."
---

# Verify deposit reentrancy

Property: when `depositEscrow` or `createAndDeposit` returns from an ERC-20 deposit into an Initialized order, that order is still Initialized and its escrow equals the amount just deposited, even if the token calls `cancelOrder` during `safeTransferFrom`.

Harm: if that callback cancels the order before `order.escrow += amount`, the deposit then adds escrow onto a Cancelled order. The cancel credited a zero refund, and a Cancelled order is frozen, so the payer's tokens sit in the contract and cannot be withdrawn.

The question is whether the external transfer and the cancel can run in that order. The check is a TLA+ model of those steps, model-checked with TLC. TLC is the default model checker for a bad order of steps, it runs on the Java 21 already used by this toolchain, and `tla2tools.jar` 1.7.4 (TLC 2.19) is a single pinned jar a developer can download. A Solidity symbolic executor would re-run one concrete Foundry test; it would not enumerate the entry, the callback, and the write-after-call order as separate steps tied to this source.

## When a change touches this check

For #25 the source adapter follows the two-argument cancellation through
`_cancel`. The model assumes a matching pre-deposit amount (zero in this
fixture) and the Initialized-only two-argument deposit. It makes no claim
about repricing. The historical sync point below remains unchanged.

The covered source is `CONTRACTS/core/NESPCore.sol` at sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`. The functions are `nonReentrant`, `depositEscrow`, `createAndDeposit`, `_depositEscrow`, and `cancelOrder`, plus the `_locked` flag those functions use.

A change touches the check when it edits any of those, or adds another caller of `_depositEscrow`, or adds an external call inside `cancelOrder` or on the zero-fee path of `_createOrder`. Compare the covered file with the sync commit:

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit forward only after you have read the current bodies, confirmed that each TLA+ action is still one external-call-free stretch of those functions, and rerun the check. Do not move it because the check passed on an old reading of the code.

## Run

From the repo root:

```bash
python3 .cursor/skills/verify-deposit-reentrancy/scripts/check_deposit_reentrancy.py
```

The script needs `python3` and `java` on `PATH`. It reads `CONTRACTS/core/NESPCore.sol`, writes `.cursor/skills/verify-deposit-reentrancy/results/DepositReentrancy.cfg` with the four constants below, and runs TLC on `.cursor/skills/verify-deposit-reentrancy/model/DepositReentrancy.tla`. The first run downloads `tla2tools.jar` 1.7.4 into `.cursor/skills/verify-deposit-reentrancy/tools/` and checks sha256 `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`. Later runs reuse that jar. TLC's scratch directory is `.cursor/skills/verify-deposit-reentrancy/results/tlc-meta/`. The log is `.cursor/skills/verify-deposit-reentrancy/results/tlc.txt`.

Constants the script extracts, and what they mean in the source:

- `DepositEscrowGuarded` — `depositEscrow`'s header carries `nonReentrant`, and the modifier still takes `_locked` from 1 to 2 before `_;` and back to 1 after it.
- `CreateAndDepositGuarded` — the same, for `createAndDeposit`.
- `CancelGuarded` — the same, for `cancelOrder`.
- `EscrowWriteAfterTransfer` — inside `_depositEscrow`, `safeTransferFrom` appears before `order.escrow += amount`.

Exit codes:

- `0` and a final line `verdict=pass`: both invariants hold on the extracted constants. The log contains `No error has been found`.
- `1` and `verdict=fail property`: TLC violated `DepositAtomic` or `TerminalEscrow`. This is a failure of the promise on the model of the current source. It is not a modeling error. Do not edit the invariants or hard-code the constants to `TRUE` to make it pass. Do not change product code unless the user asked.
- `2`: the script refused to model the file, or TLC did not reach a verdict. The message starts with `modeling error:` or `tooling error:`. The check did not pass. Update the model from the current source so each action is again one indivisible stretch, then rerun. A missing `safeTransferFrom`, a second `_;` in the modifier, or an external call inside `cancelOrder` is this case.

Removing `nonReentrant` from `depositEscrow` alone makes this command exit 1. The trace from that scratch edit, after the edit was reverted, is `.cursor/skills/verify-deposit-reentrancy/results/removed-deposit-guard.tlc.txt`. `StartDepositEscrow` leaves the lock free, `CallbackCancel` sets `orderState` to `Cancelled` while `escrow` is still 0, and `TransferReturn` then sets `escrow` to 1. That breaks `DepositAtomic`. `.cursor/skills/verify-deposit-reentrancy/results/tlc.txt` is the passing run on the restored source. Do not delete the counterexample log to make the tree look cleaner.

Read every TLC result with the pstack `/statechart` skill. Pass it the log the script just wrote and the spec `.cursor/skills/verify-deposit-reentrancy/model/DepositReentrancy.tla`. `/statechart` names the shortest invariant trace in plain words, and on a pass it draws how the deposit moves. Do not copy `/statechart` command lines from another machine into this skill or into the checker script.

Action names in a TLC trace, in the words of the Solidity:

- `StartDepositEscrow` — `depositEscrow` runs from its header through the start of `IERC20.safeTransferFrom` inside `_depositEscrow`. In that state `entry` is `depositEscrow` and `phase` is `inTransfer`.
- `StartDepositCreateAndDeposit` — `createAndDeposit` reaches that same yield. Zero-fee `_createOrder` has no external call, so it is inside this step. In that state `entry` is `createAndDeposit`.
- `CallbackCancel` — the token calls `cancelOrder`. If the lock is held, storage does not change. If it is not, the order becomes `Cancelled` and `order.escrow` becomes 0.
- `TransferReturn` — `safeTransferFrom` returns, `order.escrow += amount` runs when `EscrowWriteAfterTransfer` is true, and `nonReentrant` releases `_locked` if this entry took it.
- `Done` — the call has returned. This step changes nothing. It exists so a finished deposit is not reported as a deadlock.

## Bounds and assumptions

Checked: one order, one deposit of amount 1, one callback, and that callback is `cancelOrder` by the contractor token. Both `depositEscrow` and `createAndDeposit` are started from `Initialized` with escrow 0. The fee is zero, so `_createOrder` does not call `feeValidator`. The lock is the single `_locked` word in `nonReentrant`.

Not checked: ETH deposits (they do not call `safeTransferFrom`), a second callback, reentering `depositEscrow` or `withdraw`, `acceptOrder` during the callback, fee-validator calls, time windows, signature settlement, and any function that does not use `nonReentrant` (`createOrder`, `extendDue`, `extendReview`, `setGovernance`, `setFeeValidator`). A pass is this model under these bounds, not the whole contract.

## Updating the model on purpose

When the source change is intentional, edit `.cursor/skills/verify-deposit-reentrancy/model/DepositReentrancy.tla` so each action still matches one external-call-free stretch of the functions above. Keep `DepositAtomic` and `TerminalEscrow` unless the promise itself changed, and cite the spec or the code comment that says so. The checker overwrites `results/DepositReentrancy.cfg` from the source on every run; do not hand-edit those four booleans to force a pass. After the new model describes the new code and the check has been run, replace the sync commit in this file with that commit.
