# NESP verification map

This directory is the maintained source for verifying what NESP users can do. Read this index before driving, then use the matching feature file as the recipe. The helper and its commands are described in `../SKILL.md`.

## Baseline preconditions

- Every feature starts from a fresh `nespv launch`. Order ids in the recipes assume `nextOrderId = 1`.
- `nespv doctor` passes, and the fingerprint line matches the checkout.
- `source "$NESPV_RUN/state/env.sh"` has run in the driving shell.
- Never drive a node that this run did not launch.

## Driving conventions

- Run recipe blocks in order. Later blocks use orders and shell variables from earlier ones.
- Send each action from the role that would send it in production. Anyone may call `timeoutSettle`, `timeoutForfeit` and `executePause`, so the recipes use `outsider` for them.
- Treat every command as literal, including labels, amounts and signatures.
- Use `nespv warp` to pass time. Never write storage or impersonate accounts.
- To rerun a whole feature as a regression, use `scripts/run-feature <feature file>`.

## Proof and skip reporting

- A transaction proof is the `nespv send` output with its decoded events, plus a second read of the resulting state.
- A revert proof is the `nespv expect-revert` PASS line with the decoded error.
- Funds proof comes from `withdrawableOf`, `balanceOf`, ETH balances, `donationBalance` or `lockedForfeitBalance`, not from events alone.
- Cite evidence by run id and `NNN-label` file name.
- Report an unreachable step with the command you ran and the unmet precondition. Do not report a skipped entry point as verified through another path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order.

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with nespv` starts with `Preconditions:`, then uses labeled bullets. Each bullet pairs a user action with an exact bash block and its observable result. `run-feature` executes these blocks, so keep them runnable.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

Keep implementation details out of the map. Name only user paths, required state, commands and observable proof.

## Features

The [#25 closeout](../../../../TESTS/README.md) documents the current local replay set. Historical feature receipts remain tied to their own deployments. The full replay test checks all three #25 files under `TESTS/onchain/runs/issue25`.

Results predating #25 apply only to their historical build. Run the recipes on a fresh matching build.

| Feature | Covers | Last full run |
|---|---|---|
| [Create and fund an order](./create-and-fund.md) | Creation by EOAs and contract wallets (client is the sender), forfeit policy, ETH and ERC-20 funding, gifts, creation guards | 2026-12-10 UTC #20 working tree PASS (`issue20-create`); runtime SHA-256 5feaf6c353f5…; final public acceptance pending |
| [Select a contractor](./select-contractor.md) | Unassigned funding, client selection/replacement/clearing, current-wallet rights, unchanged funds, freezing at accept/cancel | 2026-12-10 UTC #20 working tree PASS (`issue20-select`); same runtime; final public acceptance pending |
| [Delivery and settlement](./delivery-and-settlement.md) | Accept, mark ready, settle, review timeout, fee split, window extensions, withdraw | 2026-12-09 at e42a957, PASS (run `proof10-delivery-and-settlement`) |
| [Cancel and refund](./cancel-and-refund.md) | Who may cancel in each state, refunds to the client, withdraw | 2026-12-09 at e42a957, PASS (run `proof10-cancel-and-refund`) |
| [Dispute and repricing](./dispute-and-repricing.md) | Explicit increase, partial refund, withdrawal, dispute and contractor collection | #25 local recipe |
| [Governance](./governance.md) | Donation withdrawal (never the locked total), pause timelock, fee validator, two-step governance transfer | 2026-12-09 at e42a957, PASS (run `proof10-governance`) |
