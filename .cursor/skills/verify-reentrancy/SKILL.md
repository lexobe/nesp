---
name: verify-reentrancy
description: "Check NESPCore reentrancy on deposit, createAndDeposit, withdraw, withdrawDonation, and the fee validator. Use when a change touches nonReentrant, an external call, or receive()."
---

# Verify NESP reentrancy

Property: while `depositEscrow`, `withdraw`, or `withdrawDonation` is inside its external call, another guarded entry cannot commit. A token callback during deposit cannot `cancelOrder` and cannot `acceptOrder`. An ETH receiver cannot be paid twice and cannot `depositEscrow` a second order during `withdraw`. `validate` is declared `view` on `IFeeValidator`, so the call is static. A validator that attempts `cancelOrder` cannot commit that cancel. On this compiler the static call reverts the create instead of letting the validator swallow the failure. Either way the existing order is unchanged.

Harm: the second pull pays the same credit twice, or a deposit lands on an order while withdraw is still sending ETH.

`verify-deposit-reentrancy` is the TLC model of cancel-then-`escrow += amount`. This skill is the rest of the external calls. TLC checks the shared lock: a withdraw callback completes `depositEscrow` only if one of those two functions lost `nonReentrant`. The bytecode harness uses contracts that call back. No Solidity verifier is installed.

## When a change touches this check

Covered source: `CONTRACTS/core/NESPCore.sol` at sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

Guarded on this commit: `createAndDeposit`, `depositEscrow`, `acceptOrder`, `cancelOrder`, `markReady`, `approveReceipt`, `raiseDispute`, `timeoutSettle`, `settleWithSigs`, `timeoutForfeit`, `withdraw`, `withdrawDonation`, `setForfeitPolicy` (issue #11; `test_deposit_callback_cannot_change_forfeit_policy` makes the token the client, so its call inside `transferFrom` can fail only on the lock).

Issue #20 adds `setContractor` to the required guard list and the bytecode callback harness. The token is the order's client, so the callback passes the normal permission/state checks; only the lock prevents reassignment. The root suite also checks the exact ErrReentrant selector. The historical sync commit is retained. The TLC model still covers its named withdraw/deposit/donation actions; it does not model assignment or prove EVM equivalence.

Not guarded: `createOrder`, `extendDue`, `extendReview`, `setGovernance`, `setFeeValidator`, and `receive`. `extendDue` from the client during that client's `withdraw` callback is allowed by this source. `test_client_can_extend_due_from_withdraw_callback` locks that observation in. It is not a failed property. SPEC/zh §5.3 requires the lock and CEI on withdrawals, which the other tests check.

`withdraw` writes `_balances[token][msg.sender] = 0` before `.call` and before `safeTransfer`. `withdrawDonation` decreases `donationBalance` before its external calls. `lockedForfeitBalance` (issue #8) has no outflow and no external call.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after the guard list still matches and the check has been run.

## Run

From the repo root, with `forge` and `java` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-reentrancy/scripts/check.py
```

Logs: `.cursor/skills/verify-reentrancy/results/forge.txt` and `results/tlc.txt`. The script rewrites `results/Reentrancy.cfg`.

Exit `0` and `verdict=pass`: the harness passed, every function in the guard list still has `nonReentrant`, both CEI orderings hold, and TLC found no nested deposit and no nested donation withdrawal.

Exit `1` and `verdict=fail property`: read `results/forge.txt` and `results/tlc.txt`. Read the TLC log with the pstack `/statechart` skill. Do not change `CONTRACTS/` unless the user asked.

Exit `2`: a named function is missing, or TLC did not finish.

Removing `nonReentrant` from `withdraw` makes `NestedDepositFromWithdraw` enabled and fails `NoNestedDeposit`. The harness test `test_withdraw_callback_cannot_deposit_another_order` then sees `deposited == true`.

Action names:

- `StartWithdraw` — `withdraw` has zeroed the credit or not, and is inside the ETH call.
- `NestedDepositFromWithdraw` — the receiver calls `depositEscrow`.
- `FinishWithdraw` — the ETH call returns.
- `StartDonationWithdraw` — `withdrawDonation` is inside its ETH call.
- `NestedDonationWithdraw` — the receiver calls `withdrawDonation` again. Enabled only when that function lost the lock.
- `FinishDonationWithdraw` — the call returns.
- `Done` — a step that changes nothing.

## Bounds

One callback, one extra order, one unit of value. The fee validator is called through the `view` interface, so the call is static. The model does not include `createOrder`. A pass does not cover a new external call added later until the guard list and the model name it.

## Updating the model on purpose

If a new external call is added, add it to `MUST_GUARD` in `scripts/check.py` when it must take the lock, and add an action that is enabled only when that guard is missing. Keep `NoNestedDeposit` and `NoNestedDonationWithdraw` unless the whitepaper allows the nesting. Rerun, then move the sync commit.
