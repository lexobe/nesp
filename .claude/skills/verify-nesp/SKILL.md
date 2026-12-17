---
name: verify-nesp
description: Drive the NESP escrow contract (NESPCore) the way its users do and keep proof. Deploys this checkout to a disposable local anvil chain or to Base Sepolia, sends real signed transactions from role accounts (client, contractor, outsider, governance and a second governance account) through the nespv helper, and saves receipts, decoded events and on-chain reads as evidence. Use it to prove order creation and funding, delivery and settlement, cancellation, disputes with direct payment and repricing, forfeits and governance on deployed bytecode, beyond what forge unit tests show. Also runs the on-chain full-coverage journey and replays its transactions under forge coverage.
---

# Verify NESP

NESP has no UI. Its users are wallets and upstream contracts that send transactions to `NESPCore`. This skill deploys the contracts from this checkout to a local anvil chain (`launch`) or to a public testnet (`attach`) and drives them with `cast` through the `nespv` helper. Forge tests use `vm.prank` and cheatcodes. This skill does not. Every action is a signed transaction from a funded account, and every claim rests on a receipt or an on-chain read.

Two modes. A `launch` run refuses any RPC other than the `127.0.0.1` anvil node it started, with chain id 31337. An `attach` run accepts only a network listed in `NETWORKS` inside `nespv` (today only `base-sepolia`, chain 84532) and checks the chain id before every transaction. There is no mainnet entry, and none may be added without the user's explicit approval of the network, budget and scope. Keys never come from the repo's `.env`.

Read `features/README.md` before driving anything, then use the matching feature file as the recipe.


## Issue 25

For offline acceptance use the [versioned replay and proof checklist](../../../TESTS/README.md). Run `python3 -B TESTS/onchain/index_versions.py` from the repository root with the fixed local compiler. Index pre-24 negotiated amounts, #24 FullRefund and #25 free, paid or cancelled outcomes separately. Never merge records by order ID alone. Verify historical receipts against their original ABI and source fingerprint.



Use [the fixed table](../../../SPEC/commons/permissions-25.md) for all order writes. Only `cancelOrder(uint256,uint256)` is current. Check the caller, previous phase, actual refund and viaDecrease flag in Cancelled. Both cancellation paths emit one Refund credit if positive and no Settled. Use separate free and paid totals derived from Settled gross. Verify only against a matching fresh build, and retain prior runs with their original ABIs. The local command and replay scope are in [the #25 report](../../../TESTS/README.md).

## Launch

Needs Foundry (`anvil`, `cast`, `forge`; `nespv` also looks in `~/.foundry/bin`), `python3`, `ss` on Linux or `ps` and `lsof` on macOS and the git submodules under `lib/`.

```bash
NESPV=.claude/skills/verify-nesp/scripts/nespv
$NESPV launch                      # optional run id: $NESPV launch my-run
export NESPV_RUN=<path printed by launch>
source "$NESPV_RUN/state/env.sh"
```

Launch does the following, in order.

1. Creates `$NESPV_ROOT/<run-id>/` (default root `~/.cache/nesp-verify`) with `state/` and `evidence/`.
2. Starts `anvil` on a free loopback port with chain id 31337 and ten funded accounts, and records its pid.
3. Runs `forge build` in the repo (this writes the gitignored `out/` and `cache/`).
4. Deploys what `script/DeployBaseSepolia.s.sol` deploys, using `forge create`. That is `NESPCore(governance = gov)`, `MockERC20("NESP Test Token", "NESP")` and `AlwaysYesValidator`. Then it calls `setFeeValidator`.
5. Mints 1,000,000 tokens (10^24 wei) to `client`, `contractor` and `outsider`.

Ready means launch printed `ready: NESPCore 0x… on http://127.0.0.1:<port>` and exited 0. The node is then usable, with `nextOrderId = 1`. A failed launch stops its own anvil and keeps `evidence/anvil.log`.

`env.sh` exports `NESPV`, `NESPV_RUN`, `RPC`, `ETH_RPC_URL` (so bare `cast` hits the local node), `ETH` and `ZERO` (the zero address), `CORE`, `TOKEN`, `VALIDATOR`, one address per role, and the long ABI signatures `CREATE_ORDER`, `CREATE_AND_DEPOSIT`, `SET_FORFEIT_POLICY`, `WITHDRAW_DONATION` and `SET_CONTRACTOR`. The create signatures take no forfeit policy; every order starts as Donate (issue #11). While the order is Initialized its client switches it with `SET_FORFEIT_POLICY` (`uint8`: 1 Donate, 2 Lock; 0 reverts), and `acceptOrder` freezes the value it finds. The order's client is always the sending wallet; there is no on-behalf entry (issue #9).

| Role | Anvil account | Who it plays |
|---|---|---|
| `gov` | 0 | Deployer and governance |
| `client` | 1 | Buyer |
| `contractor` | 2 | Seller |
| `newgov` | 3 | Second governance account, the target of the two-step governance transfer on the journey's second core |
| `outsider` | 4 | Any third party, also owner of ERC-1271 test wallets |
| `feeto` | 5 | Fee recipient |

Each run has its own port and directory, so two runs can go side by side. Never drive a node that this run did not launch.

## Testnet (attach)

The user approved Base Sepolia test ETH on 2026-12-07. Mainnet is not approved.

Keys live outside the repo in `NESPV_TESTNET_ENV` (default `~/.config/nesp-testnet/base-sepolia.env`, mode 600) with two lines, `NESP_TESTNET_MNEMONIC="<12 words>"` and `BASE_SEPOLIA_RPC_URL=https://sepolia.base.org`. Roles are HD indexes 0 to 5 in the order of the role table. Never print the mnemonic or a key. Only addresses go to the user.

```bash
cast balance 0x11a64514792Fc9726119DE576E5e9bC693D8E216 --rpc-url https://sepolia.base.org -e   # gov
$NESPV attach base-sepolia                 # optional run id: $NESPV attach base-sepolia my-run
export NESPV_RUN=<path printed by attach>
source "$NESPV_RUN/state/env.sh"
```

Attach does the following, in order.

1. Checks the RPC answers as chain 84532, copies the mnemonic into `state/mnemonic.txt` (mode 600) and derives the six role addresses. With `NESPV_EXPECT_GOV` set, it stops unless the mnemonic derives exactly that gov. It records every role's nonce as the baseline for `recover`.
2. Prices the run from `TESTS/onchain/budget.json` (gas, transaction count, largest gas limit and ETH moved per role, measured on a full rehearsal by `TESTS/onchain/measure_budget.py`) at the max fee `NESPV_MAX_FEE_WEI` (default 0.05 gwei) with a 1.3 gas margin, plus the L1 data fee per transaction from the OP gas price oracle (never below `l1_fee_floor_wei`) with a 1.5 margin. It writes the plan to `000-budget.json` and stops with exit 3 while gov holds less than the plan, and with exit 75 while the base fee is above half the max fee. `nespv budget base-sepolia` prints the same plan without a run.
3. Simulates `script/DeployBaseSepolia.s.sol` through its `run(uint256)` entry with that plan as the deployer floor (no broadcast), saves the planned transactions to `state/deploy-plan.json`, then sends each one with its planned nonce through the exactly-once sender below. It checks that each creation lands at the planned address with the runtime code in `out/`.
4. Tops every other role up to its planned funding from gov, then mints 10^24 test tokens to `client`, `contractor` and `outsider`.

Every step of attach is recorded, so `NESPV_RESUME=1 nespv attach base-sepolia <run-id>` finishes a setup that stopped without deploying or funding twice.

Exactly once on a public chain. Every transaction is signed with an explicit nonce and fees (`cast mktx`) and written to `state/pending/<label>.json` before it is published, then published again until its receipt shows up (`NESPV_RECEIPT_WAIT`, default 900 s). Sent labels go to `sent` in `state/run.json`. With `NESPV_RESUME=1`, a step that has evidence is replayed from it (the notice goes to stderr), and a step with a pending or sent transaction waits for that transaction instead of signing a new one. `nespv recover` finds transactions a lost runner sent but never recorded: it compares each role's nonce with the baseline, finds the block of each missing nonce by binary search from the block in `state/persisted_block` (written by `nespv checkpoint`), and queues them in `state/orphans.json`. The next step that sends from that role to the same target and selector adopts the transaction; anything else stops the run. While such transactions remain, reads, preflights and gas estimates run at the block before the earliest of them, so the replayed steps see the chain as it was, and the replay record keeps the calldata that is on chain. `nespv sweep` returns each role's ETH to gov at the end, keeping at most 1e13 wei per role for the transfer.

Differences from a local run.

- `warp SECONDS` and `wait-until UNIX_TIME` wait in real time until a block reaches the target. They refuse a wait longer than `NESPV_MAX_WAIT` (default 1800 s).
- Transactions are signed from the run's mnemonic copy (`--mnemonic`), so no key appears in a command line.
- Doctor skips the anvil checks and checks the network instead.

To rehearse the testnet path without spending anything, start `anvil --chain-id 84532 --block-time 2` and point a scratch env file (anvil's public default mnemonic, `BASE_SEPOLIA_RPC_URL=http://127.0.0.1:<port>`) at it through `NESPV_TESTNET_ENV`. Evidence then records `rehearsal: true`. Delete the rehearsal's `deployments/base-sepolia-*.json` and `broadcast/DeployBaseSepolia.s.sol/84532/` afterwards so they are not mistaken for the testnet deployment.

## Doctor

```bash
$NESPV doctor
```

It is read-only and exits 0 only when every line says `ok`. On a local run it checks that the recorded anvil pid is alive and is our anvil, that it owns the port, and that the RPC is loopback. On an attach run it checks that the network is a known testnet. Both check the chain id, that `NESPCore` has code, that `governance` is still `gov` and the core is not paused, and that the deployed source fingerprint (`NESPCore.sol`, `Types.sol`, `INESPEvents.sol`) matches the checkout. A fingerprint mismatch means the source changed after launch, so relaunch before you trust a result. Run doctor first whenever anything looks off.

## Drive

All commands read `NESPV_RUN`. `ROLE` is one of the six roles. `TO` is `core`, `token`, `validator`, a label given to `nespv deploy`, or an address. Amounts are in wei.

```bash
$NESPV send LABEL ROLE TO SIG [ARGS...] [--value WEI] [--events E1,E2,...] [--expect Event.arg=value]...
$NESPV expect-revert LABEL ERROR ROLE TO SIG [ARGS...] [--value WEI]
$NESPV expect-revert-deploy LABEL ERROR ROLE PATH:CONTRACT [CONSTRUCTOR_ARGS...]
$NESPV check LABEL TO 'fn(types)(rettype)' [ARGS...] --equals VALUE
$NESPV check-order LABEL ORDER_ID [--to TARGET] field=value...
$NESPV order LABEL ORDER_ID
$NESPV balances LABEL [EXTRA_ADDRESS...]
$NESPV call LABEL TO SIG [ARGS...]
$NESPV deploy LABEL ROLE PATH:CONTRACT [CONSTRUCTOR_ARGS...]                       # prints the address
$NESPV now                                                                          # latest block timestamp
$NESPV warp SECONDS                                                                 # local: evm_increaseTime + evm_mine; testnet: real wait
$NESPV wait-until UNIX_TIME                                                          # same, to an absolute block time
$NESPV last EVENT ARG                                                                # an argument of the latest recorded EVENT, e.g. the new orderId
$NESPV field ORDER_ID FIELD                                                          # one field of getOrder
$NESPV export-replay OUT.json                                                        # see On-chain coverage
```

- `send` signs and sends a transaction from the role's key, then prints the outcome and every decoded event. `--events` requires the exact ordered list of event names (token `Transfer` and `Approval` included). `--expect Event.arg=value` requires at least one such event with that argument. It exits non-zero on a revert or a failed expectation.
- `expect-revert` passes only when the transaction reverts with `ERROR`. That is a custom error name such as `ErrSelfDealing`, or a require string such as `ETH mismatch`. It first runs the call with `cast call` to get the revert data. Only if that reverts does it send the transaction with a fixed gas limit, so the revert is mined in a real block (status 0). The check also fails when the transaction ran out of gas. A call that unexpectedly succeeds is never sent. `expect-revert-deploy` does the same for a contract creation.
- `check` and `check-order` compare reads. Values match an address, a role or contract name (`client`, `token`, `wallet`), a number or a state name.
- `warp` is the only node-level cheat allowed, and only on a local run. NESP timeouts are time based, and a real user would wait. Never use `anvil_setStorageAt`, `anvil_impersonateAccount` or `anvil_setBalance` in a proof.

`scripts/run-feature FEATURE_MD` runs a whole feature as a regression. It does a fresh launch, then doctor, then every bash block under the feature's `## Driving it with nespv` heading with `bash -eu -o pipefail`, then cleanup. It prints PASS or FAIL and the evidence path.

```bash
.claude/skills/verify-nesp/scripts/run-feature .claude/skills/verify-nesp/features/create-and-fund.md
```

## On-chain coverage

`journeys/onchain-coverage.sh` exercises transaction and read paths in `NESPCore` and the three mocks as user transactions. It deploys the test contracts from `TESTS/helpers/Fixtures.sol` (a fee validator that rejects, a contract account that cannot take ETH, a token that skims transfers, a token that re-enters on `transferFrom`), a `MockERC1271Wallet` and a second `NESPCore` for governance and pause. It exits with the number of failed steps.

```bash
.claude/skills/verify-nesp/journeys/onchain-coverage.sh a       # everything except a pause taking effect
.claude/skills/verify-nesp/journeys/onchain-coverage.sh b       # executePause and ErrPaused, once pauseEta has passed; schedules the unpause
.claude/skills/verify-nesp/journeys/onchain-coverage.sh c       # executes the unpause once its pauseEta has passed; final governance and pause state
$NESPV export-replay TESTS/onchain/runs/<network>-<run-id>.json
NESP_REPLAY_FILE=TESTS/onchain/runs/<network>-<run-id>.json \
  forge coverage --match-path TESTS/onchain/OnchainReplay.t.sol --no-match-coverage '(TESTS/|lib/|script/)' --report summary
```

- Part a takes about 2 minutes on a local run and about half an hour on Base Sepolia, including one wait of `NESPV_WINDOW` seconds (default 120) for the timed orders.
- `PAUSE_DELAY` is a 1-day constant. On a local run parts b and c warp past it at once. On the testnet, part b and part c exit 100 and print when they can run, about 24 and 48 hours after part a. The GitHub workflow `.github/workflows/testnet.yml` runs a, b and c on Base Sepolia on a schedule (see `TESTS/onchain/ci/README.md`).
- `export-replay` collects every recorded transaction, contract creation and read, in order. It checks that the runtime code at every created address equals this checkout's build, with immutables masked. It writes one JSON file.
- `OnchainReplayTest` re-executes that file on a forge EVM. Each step runs at its block number and timestamp, from its sender, and each creation reuses the deployer's nonce, so every contract lands at its on-chain address. Every success, revert data, emitted log (emitter, topics, data) and read return value must equal what the chain recorded. Without `NESP_REPLAY_FILE` it replays every file in `TESTS/onchain/runs/`, and with none it is skipped.
- The gate is 100% lines, statements, branches and functions on `CONTRACTS/`. The scope excludes `script/` (the deploy script runs for real in `attach` and is covered by `TESTS/unit/DeployScript.t.sol`).
- What the number means. Coverage is measured on forge's unoptimized coverage build replaying the on-chain sequence. The on-chain bytecode is the optimized build. They are tied by the runtime-code check and by the step-by-step equality of outcomes, revert data, logs and reads. It shows which code the on-chain transactions exercised. It is not a security proof.

## Evidence

Everything lands in `$NESPV_RUN/evidence/`, which is `~/.cache/nesp-verify/<run-id>/evidence/` by default.

- `000-launch.json` holds the RPC, contract addresses, role addresses, the git revision and the source fingerprint. An attach run adds the network, `rehearsal` and the role funding.
- `000-setup-replay.json` holds the setup transactions in replay form. An attach run adds `000-deploy-script.log`, `000-broadcast.json`, `000-deployment-record.json` and `000-funding.json`.
- `replay-export.json` is a copy of the last `export-replay` output.
- `NNN-<label>.json` holds one file per command. A transaction file has the action (role, sender, target, signature, arguments, value), the full receipt, decoded events, the decoded revert with its raw data, each check's result and a `replay` entry. A read file has the call, its result and a `replay` entry with the raw return data.
- `journal.md` is the human-readable log of every action and result in order, including warps and cleanup.
- `anvil.log` is the node log. `journey.sh` is the exact script `run-feature` ran.

Proof standards.

- Drive the real user path. Send transactions from the role that would send them in production, against the deployed bytecode. Do not prove behavior with forge tests, test-only setters or storage writes.
- Capture the action and the resulting state. Pair every state-changing `send` with a second read (`check-order`, `check`, `balances`) that shows the new state from outside the transaction.
- Verify side effects. Funds moved (`withdrawableOf`, token `balanceOf`, ETH balance, `donationBalance`, `lockedForfeitBalance`) matter as much as events.
- A revert proof needs the decoded error and a read showing nothing changed.
- Mocks are limited to production boundaries. `MockERC20` stands in for an ERC-20 token, `AlwaysYesValidator` for the fee validator (the repo's deploy script uses the same one), and `MockERC1271Wallet` for a contract wallet. Say so when a proof depends on one.

## Cleanup

```bash
$NESPV cleanup
```

On a local run it stops only the anvil pid this run recorded, and only after checking that the pid is still our anvil on our port. It never kills by process name. On an attach run there is no node to stop. Both delete `state/` (keys or the mnemonic copy, ABI tables, pid) and keep `evidence/`, then prints the evidence path and file count. Run it after every run, failed ones included. To discard old evidence, delete `~/.cache/nesp-verify/<run-id>/` by hand.

## Helpers

- `scripts/nespv` is a Python 3 CLI that wraps `anvil`, `forge create`, `forge script` and `cast`. Run `$NESPV help` for the command list. Usage is shown under Launch, Doctor, Drive and Cleanup above.
- `scripts/run-feature` is a bash script that runs one feature file end to end, as shown under Drive.
- `journeys/onchain-coverage.sh` is the full-coverage journey, shown under On-chain coverage.
