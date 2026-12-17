---
name: verify-fund-conservation
description: "Check NESPCore escrow conservation: INV.8 identity with the donation pool, the locked balance and extra assets, per-adjustment refunds, terminal settlement, fee identity, pull withdraw, forfeit isolation, and explicit repricing. Use when a change touches escrow, _balances, donationBalance, lockedForfeitBalance, _settle, withdraw, withdrawDonation, timeoutForfeit, or receive()."
---

# Verify NESP fund conservation

Property (SPEC/zh §4.3 INV.8 after issue #8): for every protocol entry, the contract's token or ETH balance equals the sum of non-terminal `order.escrow`, user `withdrawableOf` balances, `donationBalance`, `lockedForfeitBalance`, and extra assets sent outside every entry point (`receive()` ETH, a plain token transfer). Extra assets are counted apart: they never join the donation pool or the locked balance, and `withdrawDonation` cannot pay them out. A Donate order's forfeit goes to `donationBalance`, which only `withdrawDonation` lowers; a Lock order's forfeit goes to `lockedForfeitBalance`, which nothing lowers. A terminal path clears escrow to 0. A decrease immediately credits the difference. Settlement splits remaining escrow between payout and fee. Reducing positive E to zero ends in Cancelled, as does direct cancellation. Neither action charges a fee. The fuzz check also distinguishes the paid and cancelled terminal states and checks the grant is off. Users are paid only by `withdraw`. Forfeit funds are not user balances.

Harm: escrow is credited twice, a fee round leaves value in the order, a donation withdrawal burns or mints tokens relative to `donationBalance`, or governance withdraws locked forfeits or extra assets.

The check runs the real bytecode, including a 64-run fuzz of the fee identity, from `harness/FundConservation.t.sol`. Fuzz is bounded. A pass is not a proof for every `uint256`.

## When a change touches this check

For #25 use [the canonical specification](../../../SPEC/zh/spec-full.md) and [permissions](../../../SPEC/commons/permissions-25.md) relative to issue #24. Historical sync commit `c19f8de8c17ebfeb0e319af0b49a453174edb39b`.

Functions: `_depositEscrow`, `_cancel`, `_settle`, `_credit`, `withdraw`, `withdrawDonation`, `timeoutForfeit`, `receive`. Storage: `_orders`, `_balances`, `donationBalance`, `lockedForfeitBalance`.

```bash
git diff c19f8de8c17ebfeb0e319af0b49a453174edb39b -- CONTRACTS/core/NESPCore.sol
```

Move the sync commit only after a rerun.

## Run

From the repo root, with `forge` on `PATH` and the committed `lib/` submodules present:

```bash
python3 .cursor/skills/verify-fund-conservation/scripts/check.py
```

The log is `.cursor/skills/verify-fund-conservation/results/issue25/forge.txt`.

Exit `0` and `verdict=pass`: every assertion held.

Exit `1` and `verdict=fail property`: read `results/issue25/forge.txt`. Do not weaken the failing assertion. Do not change `CONTRACTS/` unless the user asked.

History of the two findings this check used to report:

- Audit M-2, `receive()` ETH outside the identity. Before issue #8 the identity had no extra-asset term, so `test_receive_does_not_create_unaccounted_eth` failed on every run; the last failing trace is `results/m2-counterexample-307292f.txt`. Issue #8 puts extra assets in the identity as their own term (SPEC/zh §4.3 INV.8). `test_receive_extra_assets_counted_apart` now checks that term exactly, for ETH and a token, and that `withdrawDonation` cannot pay any of it out. `receive()` is unchanged.
- SPEC/zh §12.1 balance delta on the governance withdrawal. Fixed by PR #2 (dd0f798): a transfer that moves less than `amount` reverts. `test_withdrawDonation_matches_token_delta` checks it.

Exit `2`: the harness did not compile or forge is missing.

## #25 examples

After a 100 to 60 reduction and withdrawal of 40, the harness independently cancels, forfeits 60 or pays 80 after a 20 increase. It checks net 76 and fee 4 at 500 bps in both assets. Two separate 19-unit sales at 500 bps produce zero fees. A one-unit sale at 10000 bps still ends in Settled even when the entire gross is a fee.

## Bounds

ETH and the repo `MockERC20` cover the identity tests. The fee fuzz uses `escrow` in `1 .. 1_000_000`, `feeBps` in `0 .. 10_000`, and `A` in `0 .. escrow`. The exit-fee token charges 1 wei only on `transfer` out of the core, so the deposit path still satisfies INV.7.

Not checked: every token in the world, and the reentrancy interleaving of `withdraw` (`verify-reentrancy`).
