---
name: verify-nesp
description: "Drive NESPCore on a private Anvil the way a client and a contractor do: create an order, escrow ETH, accept, mark ready, settle, cancel, and withdraw. Use when a change touches CONTRACTS/core/NESPCore.sol order flow, escrow, settlement, or withdraw and the proof has to be real transactions, not a forge test."
---

# Verify NESP

NESP's user surface is the `NESPCore` contract. A client and a contractor send the functions in `CONTRACTS/core/NESPCore.sol`. There is no web UI. This skill launches a private Anvil (chain id 31337), deploys that contract, and drives it with `cast` through `control-nesp`.

Other surfaces this skill does not drive: `forge test`, `python3 TESTS/evmbench/runner/run_eval.py`, and `forge script script/DeployBaseSepolia.s.sol`. Do not point `control-nesp` at Base Sepolia or any chain other than the Anvil it started. The keys inside the helper are Anvil's published development mnemonic and are refused unless the chain id is 31337.

This skill drives the client and contractor ETH paths. It does not replace the property skills next to it: `verify-deposit-reentrancy`, `verify-state-machine`, `verify-access-control`, `verify-fund-conservation`, `verify-timing`, `verify-edge-cases`, and `verify-reentrancy`. The source those skills read is `CONTRACTS/core/NESPCore.sol` on this branch, including `nonReentrant` on `depositEscrow` and `createAndDeposit`, and `ErrOrderNotFound` before the transfer in `_depositEscrow`.

Two runs can exist together. Each `NESP_VERIFY_RUN_ID` gets its own Anvil port, pid, and `/tmp/nesp-verify/$NESP_VERIFY_RUN_ID` directory. Do not drive an Anvil this run did not start. If `doctor` is not `doctor=ok`, stop.


## Issue 25

For offline acceptance use the [versioned replay and proof checklist](../../../TESTS/README.md). Run `python3 -B TESTS/onchain/index_versions.py` from the repository root with the fixed local compiler. Index pre-24 negotiated amounts, #24 FullRefund and #25 free, paid or cancelled outcomes separately. Never merge records by order ID alone. Verify historical receipts against their original ABI and source fingerprint.



Use [the fixed table](../../../SPEC/commons/permissions-25.md) for all order writes. Only `cancelOrder(uint256,uint256)` is current. Check the caller, previous phase, actual refund and viaDecrease flag in Cancelled. Both cancellation paths emit one Refund credit if positive and no Settled. Use separate free and paid totals derived from Settled gross. Verify only against a matching fresh build, and retain prior runs with their original ABIs. The local command and replay scope are in [the #25 report](../../../TESTS/README.md).

## Launch

From the repo root, with `forge`, `anvil`, `cast`, `python3`, `lsof`, and `nohup` on `PATH`.

`lib/` is gitignored, but this branch commits the two Foundry dependencies as gitlinks anyway, the same way `main` does. They are `lib/forge-std` at `0844d7e1fc5e60d77b68e469bff60265f236c398` (v1.15.0) and `lib/openzeppelin-contracts` at `5fd1781b1454fd1ef8e722282f86f9293cacf256` (v5.6.1). Check them out with `git submodule update --init --recursive`. Do not use `forge install`. If the gitlinks are absent, clone those exact commits:

```bash
git clone https://github.com/foundry-rs/forge-std.git lib/forge-std
git -C lib/forge-std checkout 0844d7e1fc5e60d77b68e469bff60265f236c398
git clone https://github.com/openzeppelin/openzeppelin-contracts.git lib/openzeppelin-contracts
git -C lib/openzeppelin-contracts checkout 5fd1781b1454fd1ef8e722282f86f9293cacf256
```

`foundry.toml` compiles with `solc_version = "0.8.24"`. CI sets `FOUNDRY_DISABLE_REMOTE_LOOKUPS=1`, so the solc binary has to already be installed and these two checkouts have to be present.

Start one fresh chain. The run id must match `[A-Za-z0-9._-]+`. Pick a new id when `/tmp/nesp-verify/$NESP_VERIFY_RUN_ID` already exists.

```bash
export NESP_VERIFY_RUN_ID=verify-deposit-escrow
.cursor/skills/verify-nesp/scripts/control-nesp launch
```

`launch` starts Anvil on `127.0.0.1` with chain id 31337, ten accounts, and 10000 ETH each, from the mnemonic `test test test test test test test test test test test junk`. It deploys `NESPCore` with `forge create CONTRACTS/core/NESPCore.sol:NESPCore` and constructor argument the governance account `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`. No fee validator is set. No orders exist. `nextOrderId` is 1. Client `0x70997970C51812dc3A010C7d01b50e0d17dc79C8` and contractor `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC` are the next two mnemonic accounts. There is no migration and no seed order.

Ready means all of these, not merely an open port:

- `launch` printed a `listening=` line `Listening on 127.0.0.1:` plus the same port as the `READY` line.
- `launch` printed a `READY ` line with `nextOrderId=1`, the core address, and the two party addresses.
- `doctor` prints `doctor=ok` and `chainId=31337`.

Tear the instance down with Cleanup. A failed launch can leave a pid; run cleanup for that same `NESP_VERIFY_RUN_ID` before starting again.

## Doctor

Run this before every drive and whenever a call looks wrong:

```bash
.cursor/skills/verify-nesp/scripts/control-nesp doctor
```

`doctor=ok` means the recorded pid is alive, its command line is the Anvil this run started (`anvil`, `--port` of this run, `--chain-id 31337`), that pid is the only listener on the port, `cast chain-id` is 31337, `governance()` is the governance account, the core bytecode hash matches the hash recorded at launch, and both party balances are at least 1 ether. Any miss prints `doctor=fail` and one or more `reason=` lines and exits 1. Do not send transactions after `doctor=fail`.

## Drive

The helper is `.cursor/skills/verify-nesp/scripts/control-nesp`. It talks to the core address stored for `NESP_VERIFY_RUN_ID`. Arguments `token:eth`, `party:client`, `party:contractor`, `party:governance`, and `party:core` are resolved to the addresses of this run. `token:eth` is `0x0000000000000000000000000000000000000000`.

```bash
.cursor/skills/verify-nesp/scripts/control-nesp call "nextOrderId()(uint256)"
.cursor/skills/verify-nesp/scripts/control-nesp send --as client --sig "createOrder(address,address,uint48,uint48,uint48,address,uint16)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0
.cursor/skills/verify-nesp/scripts/control-nesp order 1
.cursor/skills/verify-nesp/scripts/control-nesp balance core
.cursor/skills/verify-nesp/scripts/control-nesp withdrawable token:eth party:client
```

`send` prints `status=1`, `tx=`, and `orderId=` when the signature is `createOrder` or `createAndDeposit`. A revert is a non-zero exit and the cast error text. Order state codes from `getOrder` are `0 Initialized`, `1 Executing`, `2 Reviewing`, `3 Disputing`, `4 Settled`, `5 Forfeited`, `6 Cancelled`.

Read `.cursor/skills/verify-nesp/features/README.md` and drive the feature file that matches the change. A proof of one feature does not cover the others.

## Evidence

Capture the transaction and the chain state it left. `send` stores the receipt JSON. Then:

```bash
.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature deposit-escrow --label after-deposit --order 1
```

That writes under `.cursor/skills/verify-nesp/evidence/<feature>/<NESP_VERIFY_RUN_ID>/`:

- `<label>.receipt.json` — the `cast send --json` receipt (`status` `0x1` on success, logs, transaction hash).
- `<label>.order.txt` — `getOrder` fields plus `coreBalanceWei`.
- `<label>.balances.txt` — core, client, and contractor ETH balances in wei.
- `<label>.withdrawable.txt` — `withdrawableOf` for client and contractor on ETH.
- `actions.txt` — the send summaries for this run. The name is `actions.txt` because the repo gitignore drops `*.log`.

The command prints `EVIDENCE=<directory>`. Proof is the receipt of the user transaction together with `getOrder`, the core ETH balance, and `withdrawableOf`. Do not treat an account's ETH balance as the escrow amount: gas changes it. Do not call test-only setters or `forge test` and present that as this proof. This local Anvil is the production path with empty fee fields (`feeRecipient` `token:eth`, `feeBps` `0`), which skips the fee validator. It does not skip escrow accounting. Confirm escrow by `order.escrow` and `coreBalanceWei`, not by the fee fields being zero.

## Cleanup

Stop only the Anvil this run id started, and delete only its scratch directory:

```bash
.cursor/skills/verify-nesp/scripts/control-nesp cleanup
```

`cleanup=ok` removes `/tmp/nesp-verify/<NESP_VERIFY_RUN_ID>`. It does not remove `.cursor/skills/verify-nesp/evidence`. If the recorded pid is alive but its command line is not this run's Anvil, cleanup exits 1 and kills nothing. Run cleanup after a failed launch or a failed drive too.

## Helpers

`.cursor/skills/verify-nesp/scripts/control-nesp` is the only helper. It is executable. The commands in Launch, Doctor, Drive, Evidence, and Cleanup are the full invocation. Feature files under `.cursor/skills/verify-nesp/features/` are the recipes.
