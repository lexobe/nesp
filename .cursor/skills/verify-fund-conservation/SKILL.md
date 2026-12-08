---
name: verify-fund-conservation
description: "Check NESPCore escrow conservation: INV.8 identity, single credit, A ≤ E, fee identity, pull withdraw, forfeit isolation, and escrow that only grows until a terminal clear. Use when a change touches escrow, _balances, forfeitBalance, _settle, withdraw, or receive()."
---

# Verify NESP fund conservation

Property: for every protocol entry, the contract's token or ETH balance equals the sum of non-terminal `order.escrow`, user `withdrawableOf` balances, and `forfeitBalance`. A terminal path clears escrow to 0. Approve and timeout settlement pay the full escrow. A signature settlement pays `A` with `A ≤ escrow`, and `payout + refund + fee = escrow`. Users are paid only by `withdraw`. Forfeit funds are not user balances.

Harm: escrow is credited twice, a fee round leaves value in the order, or a forfeit withdrawal burns or mints tokens relative to `forfeitBalance`.

No Solidity verifier is installed. The check runs the real bytecode, including a 64-run fuzz of the fee identity, from `harness/FundConservation.t.sol`. Fuzz is bounded. A pass is not a proof for every `uint256`.

## When a change touches this check

Covered source: `CONTRACTS/core/NESPCore.sol` at sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

Functions: `_depositEscrow`, `_settle`, `_credit`, `withdraw`, `withdrawForfeit`, `timeoutForfeit`, `receive`. Storage: `_orders`, `_balances`, `forfeitBalance`.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after a rerun.

## Run

From the repo root, with `forge` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-fund-conservation/scripts/check.py
```

The log is `.cursor/skills/verify-fund-conservation/results/forge.txt`.

Exit `0` and `verdict=pass`: every assertion held, including the two that this source currently breaks.

Exit `1` and `verdict=fail property`: read `results/forge.txt`. Do not weaken the failing assertion. Do not change `CONTRACTS/` unless the user asked.

Two assertions fail on this source. They are findings:

- `test_receive_does_not_create_unaccounted_eth`. `receive()` accepts ETH that is not escrow, not a withdrawable balance, and not `forfeitBalance`. That breaks INV.8. Audit M-2 records this as an accepted risk. The trace is the counterexample. Leave `receive()` as it is.
- `test_withdrawForfeit_matches_token_delta`. SPEC/zh §12.1 says a governance withdrawal's `forfeitBalance` decrease equals the tokens sent. `withdraw` checks the token balance delta. `withdrawForfeit` does not. An exit-fee token delivers `amount - 1` while `forfeitBalance` falls by `amount`.

Exit `2`: the harness did not compile or forge is missing.

## Bounds

ETH and the repo `MockERC20` cover the identity tests. The fee fuzz uses `escrow` in `1 .. 1_000_000`, `feeBps` in `0 .. 10_000`, and `A` in `0 .. escrow`. The exit-fee token charges 1 wei only on `transfer` out of the core, so the deposit path still satisfies INV.7.

Not checked: every token in the world, and the reentrancy interleaving of `withdraw` (`verify-reentrancy`).
