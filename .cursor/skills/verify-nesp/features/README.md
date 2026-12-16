# NESP verification map

This directory is the maintained source for verifying the user-facing behavior of NESPCore. Read this index before driving the app, then use the matching feature file as the recipe.

## Baseline preconditions

- `forge`, `anvil`, `cast`, `python3`, `lsof`, and `nohup` are on `PATH`.
- `lib/forge-std` at `0844d7e1fc5e60d77b68e469bff60265f236c398` and `lib/openzeppelin-contracts` at `5fd1781b1454fd1ef8e722282f86f9293cacf256` are present, as Launch describes.
- Export a fresh `NESP_VERIFY_RUN_ID` and run `.cursor/skills/verify-nesp/scripts/control-nesp launch`.
- Launch has printed `READY` with `nextOrderId=1`.
- `.cursor/skills/verify-nesp/scripts/control-nesp doctor` prints `doctor=ok`, `chainId=31337`, and `nextOrderId=1`.
- Never drive an Anvil that was not started by this `NESP_VERIFY_RUN_ID`.

The fresh chain has no orders. Governance is the Anvil account `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`. The client is `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`. The contractor is `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`. ETH is `token:eth`. No fee validator is configured, so every recipe keeps `feeRecipient` at `token:eth` and `feeBps` at `0`.

## Driving conventions

- Start every recipe from a new launch. Do not reuse a run whose `nextOrderId` is no longer 1.
- Treat every command as literal. Keep signatures, party tokens, and amounts unchanged.
- Run every transaction through `.cursor/skills/verify-nesp/scripts/control-nesp send`.
- Run every read through `order`, `balance`, `withdrawable`, or `call` on that same helper.
- The order id in these recipes is `1` because a fresh core's `nextOrderId` is 1.
- Restore nothing on the chain. Capture proof with `evidence`, then `cleanup`. Cleanup must leave the evidence directory in place.

## Proof and skip reporting

- Capture the user transaction receipt and the resulting `getOrder`, core balance, and `withdrawableOf`. An account ETH balance includes gas and is not the escrow proof.
- Record the feature id and the `EVIDENCE=` directory with the artifacts.
- If `nextOrderId` is not 1, or `doctor` is not ok, report that recipe as not run and name the unmet precondition.
- Do not report a skipped entry point as verified through a different function.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order.

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with control-nesp` starts with `Preconditions:` and uses labeled bullets that pair each user action with an exact command and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

For timeout, dispute, forfeiture, extension and governance use the [current feature map](../../../../.claude/skills/verify-nesp/features/README.md). Signature settlement belongs only to the pre-24 archive. Do not report them as verified through one of the recipes below.

## Features

The [#25 closeout](../../../../TESTS/README.md) documents the current local replay set. Historical feature receipts remain tied to their own deployments. The full replay test checks all three #25 files under `TESTS/onchain/runs/issue25`.

- [Deposit escrow](./deposit-escrow.md) covers creating an ETH order and funding it with `depositEscrow`.
- [Create and deposit](./create-and-deposit.md) covers funding a new ETH order in the single `createAndDeposit` transaction.
- [Accept and mark ready](./accept-and-mark-ready.md) covers the contractor accepting an order and marking it ready for review.
- [Settle and withdraw](./approve-and-withdraw.md) covers the client settling the checked amount and the contractor pulling the payout.
- [Cancel and refund](./cancel-and-refund.md) covers the client cancelling a funded initialized order and pulling the refund.
