---
name: verify-access-control
description: "Check who may call each NESPCore entry: client, contractor, governance, or anyone. Use when a change touches msg.sender checks, depositEscrow, setForfeitPolicy, timeoutSettle, timeoutForfeit, setGovernance, setFeeValidator, or withdrawDonation."
---

# Verify NESP access control

Property: each entry accepts only the caller the whitepaper names, except where this source is intentionally wider. Two-argument `depositEscrow` is permissionless before acceptance. `timeoutSettle` and `timeoutForfeit` are permissionless. After acceptance only the client can increase escrow and only the contractor can decrease it. Governance entries reject every other caller.

Harm: a stranger accepts an order, cancels it, or withdraws another account's credit.

This is a property of the compiled function for every caller in the harness, not an ordering question. The check is the Foundry harness in `harness/AccessControl.t.sol`. A hand model of `msg.sender` would not show what the bytecode does.

## When a change touches this check

For #25 use [the canonical specification](../../../SPEC/zh/spec-full.md) and [permissions](../../../SPEC/commons/permissions-25.md) relative to issue #24. Historical sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

This source uses two-step governance (`setGovernance` then `acceptGovernance`) and a timelocked pause (`schedulePause`, `executePause`, `cancelPause`, `PAUSE_DELAY`). Pause blocks `createOrder`, `createAndDeposit`, and `depositEscrow` with `ErrPaused`. It does not block `withdraw`. SPEC/zh §6.1 says `setFeeValidator` rejects the zero address. This source allows zero, which is how §2.6 expresses an unset validator: a later fee-bearing `createOrder` reverts `ErrUnauthorized`. The harness treats that zero write as the behavior of this source, not as a failure.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after you have re-read the caller checks and rerun the command. Do not delete the two-step or timelock assertions to keep a pass on an older reading.

## Run

From the repo root, with `forge` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-access-control/scripts/check.py
```

The log is `.cursor/skills/verify-access-control/results/issue25/forge.txt`. The script also prints whether the source text contains `schedulePause` or `pendingGovernance`.

Exit `0` and `verdict=pass`: every caller assertion in the harness held.

Exit `1` and `verdict=fail property`: a caller succeeded or failed against the assertion. The counterexample is the forge trace. Do not change `CONTRACTS/` unless the user asked.

Exit `2`: `NESPCore.sol` is missing.

Removing the contractor check in `acceptOrder` makes `test_party_gates_on_live_orders` fail: the client prank expects `ErrUnauthorized` and the call succeeds.

## Bounds

Callers in the harness: client, contractor, governance, and one stranger. The check does not model ERC-2771 or ERC-4337. This source has neither. Direct calls use `msg.sender`.

## What the harness asserts

- `createOrder` is open to any caller who is not the contractor and reverts `ErrSelfDealing` otherwise. Issue #20 allows a zero contractor, which is unassigned and cannot accept.
- `setContractor` accepts only the existing order's client in Initialized, including a funded order; self-selection is rejected. Replacing the contractor removes the old wallet's accept/cancel authority; successful acceptance fixes the new wallet. The #20 supplement was added without moving the historical sync commit.
- Two-argument `depositEscrow` in Initialized accepts the client, the contractor, and a stranger. The client and contractor fields do not change.
- `acceptOrder` and `markReady` are contractor-only. Only the client may raise a dispute during review. A contractor may collect only with a live grant.
- `cancelOrder(id,expectedE)` requires an exact match for every sender. The client may cancel in Initialized or after missed delivery. The current seller may cancel before acceptance, during execution including expiry, or before review or dispute expiry. Neither an old seller nor a fee recipient acquires a seller right.
- The stale-amount test checks ErrInvalidAmount, no logs, the order tuple, the effective grant and the buyer credit. A return to the original amount permits cancellation only under the then-current rights.
- `timeoutSettle` and `timeoutForfeit` accept a stranger once the window is open.
- A stranger cannot settle a dispute. The client can pay the current amount after a reduction.
- `setForfeitPolicy` accepts only the client while the order is Initialized. The contractor, governance and a stranger get `ErrUnauthorized`, as does the client on an unknown order id. After `acceptOrder` the client gets `ErrInvalidState` and the value stays (WP §3.2 SIA4, issue #11).
- `extendDue` accepts only the client. `extendReview` accepts only the contractor. `disSec` does not change.
- `setGovernance`, `setFeeValidator`, `withdrawDonation`, `schedulePause`, and `cancelPause` accept only governance. `setGovernance(address(0))` reverts. `setGovernance` stores `pendingGovernance` and does not replace `governance` until `acceptGovernance` is called by that pending address.
- `executePause` is permissionless once `pauseEta` is set and `block.timestamp >= pauseEta`. Before that it reverts `ErrTimelockNotReady`. After it executes, `paused` blocks create and deposit.
- `withdraw` pays only the credited account.
