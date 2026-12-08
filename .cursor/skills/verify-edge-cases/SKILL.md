---
name: verify-edge-cases
description: "Check NESPCore edge cases: zero amounts, ErrOrderNotFound, frozen deposits, ETH msg.value, fee-on-transfer, escrow overflow, fee bps, and a reverting ETH withdraw. Use when a change touches deposit checks, withdraw, or createOrder fee validation."
---

# Verify NESP edge cases

Property: zero amounts revert `ErrZeroAmount`. A deposit to an order with `client == address(0)` reverts `ErrOrderNotFound` and does not create escrow. Deposits into Disputing or a terminal order revert `ErrFrozen`. ETH deposits require `msg.value == amount`. ERC-20 deposits require `msg.value == 0` and a balance increase equal to `amount`. Escrow addition that overflows reverts and leaves the previous escrow. `feeBps > 10_000`, or a fee with no validator, reverts `ErrUnauthorized`. A failed ETH withdraw leaves the credit in place.

Harm: a deposit to a missing id writes escrow onto the zero order, or a fee-on-transfer token credits more than the contract received.

No Solidity verifier is installed. The harness calls the real contract. Overflow is one concrete pair of amounts, `type(uint256).max / 2 + 1` twice, not every input.

## When a change touches this check

Covered source: `CONTRACTS/core/NESPCore.sol` at sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

This commit has `ErrOrderNotFound` at the start of `_depositEscrow`, before the transfer. The fee-on-transfer strings in the source are `Transfer amount mismatch` on the way in and `Fee-on-transfer not supported` on `withdraw`.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after a rerun.

## Run

From the repo root, with `forge` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-edge-cases/scripts/check.py
```

The log is `.cursor/skills/verify-edge-cases/results/forge.txt`.

Exit `0` and `verdict=pass`: every edge assertion held.

Exit `1` and `verdict=fail property`: the trace in `results/forge.txt` is the counterexample. Do not change `CONTRACTS/` unless the user asked.

Exit `2`: the harness did not compile or forge is missing.

Deleting the `order.client == address(0)` check makes `test_missing_order_deposit_reverts_not_found` fail: the call no longer reverts `ErrOrderNotFound`.

## Bounds

The withdraw fee-on-transfer case plants a credit with `vm.store` because a fee-on-transfer deposit is supposed to revert before a credit exists. The slot is `_balances[token][contractor]`, storage slot 7 of `NESPCore` after `pendingGovernance`, `paused`, `pendingPause`, `pauseEta`, and `feeValidator`. If a variable is inserted above `_balances`, this test becomes a modeling error: it will revert `ErrZeroAmount` instead of `Fee-on-transfer not supported`. Treat that as exit 1 until the slot in the harness is updated to the new layout. Do not point the store at a different slot to force a pass without checking `forge inspect NESPCore storage-layout`.

Not checked: governance `withdrawDonation` fee-on-transfer. That assertion lives in `verify-fund-conservation`.
