---
name: formal-escrow-ledger
description: Formal proof with the solc SMTChecker (CHC engine) that every NESPCore entry point keeps an order's escrow ledger exact. Escrow plus credits plus forfeits always equals deposits, settled, forfeited and cancelled orders hold nothing, an expired dispute can only be forfeited, and an order id that has not been issued holds nothing. Use it when a change touches money or lifecycle code in CONTRACTS/core/NESPCore.sol (create, deposit, accept, ready, approve, dispute, timeout settle, signed settle, cancel, forfeit, extend), CONTRACTS/core/Types.sol, TESTS/formal/extract_model.py or TESTS/formal/EscrowLedgerSpec.sol, and before moving this skill's sync commit.
---

# NESPCore escrow ledger proof

**Promise.** Every wei paid into an order's escrow ends up in exactly one place. It stays in escrow, is credited to a party's withdrawable balance, or goes to the forfeit pool.

**Harm if broken.** A user is paid twice or not at all, funds stay stuck in a closed order, or someone is paid out of a dispute that has expired and belongs to the forfeit pool.

## What is proved

`TESTS/formal/EscrowLedgerSpec.sol` has one `SpecLedger<EntryPoint>` contract per NESPCore entry point. Each `prove*` function runs that entry point once on order 1. The start state is anything the `env*` setters can build: any parties, state, escrow, windows, timestamps and pause bit. Arguments, sender, ETH value and block timestamp are arbitrary. After the call it asserts these properties.

| Id | Plain sentence | Assert shape |
|---|---|---|
| P1 | The call moves money only between escrow, credits and the forfeit pool, and adds exactly what it deposits. | `_order.escrow + modelCredited + modelForfeited == escrowBefore + modelDeposited` |
| P2 | A Settled, Forfeited or Cancelled order holds no escrow. | `!_closed() \|\| _order.escrow == 0` |
| P0 | An order id that has not been issued has no client and no escrow. | `_unissuedIsEmpty()` |
| P3 | A call that starts on an expired dispute credits nobody and leaves the order Disputing or Forfeited. Checked for approve, timeout settle, signed settle, cancel and forfeit. | `!expired \|\| (...)` |

`_begin()` assumes P0 and P2 before the call, and every proof asserts them after it. Both hold in the all-zero initial state, so they hold in every reachable state. `_begin()` also zeroes the ghost totals, so P1 is exact per call. Summed over any sequence of calls from the initial state, it gives escrow + all credits + all forfeits == all deposits. Values are unbounded uint256. Each proof covers one call, and the induction above covers sequences of any length.

## Coverage record

Sync commit: `bb824c0`

At that commit the models in `TESTS/formal/generated/` match `CONTRACTS/core/NESPCore.sol`, and every contract below passed.

| NESPCore function | Proved by |
|---|---|
| `createOrder`, `createOrderFor`, `createAndDeposit`, `createAndDepositFor` | `SpecLedgerCreateOrder`, `SpecLedgerCreateOrderFor`, `SpecLedgerCreateAndDeposit`, `SpecLedgerCreateAndDepositFor` |
| `_createOrder` | the four create contracts |
| `depositEscrow` | `SpecLedgerDepositEscrow` |
| `_depositEscrow` | `SpecLedgerCreateAndDeposit`, `SpecLedgerCreateAndDepositFor`, `SpecLedgerDepositEscrow` |
| `acceptOrder`, `markReady`, `raiseDispute`, `extendDue`, `extendReview` | `SpecLedgerAcceptOrder`, `SpecLedgerMarkReady`, `SpecLedgerRaiseDispute`, `SpecLedgerExtendDue`, `SpecLedgerExtendReview` |
| `approveReceipt`, `timeoutSettle`, `settleWithSigs` | `SpecLedgerApproveReceipt`, `SpecLedgerTimeoutSettle`, `SpecLedgerSettleWithSigs` |
| `_settle` | the three settle contracts |
| `_credit` | the three settle contracts and `SpecLedgerCancelOrder` |
| `cancelOrder`, `timeoutForfeit` | `SpecLedgerCancelOrder`, `SpecLedgerTimeoutForfeit` |
| `nonReentrant`, custom errors, the state variables the model copies, `CONTRACTS/core/Types.sol` | every `SpecLedger*` contract |

Left out on purpose: `withdraw`, `withdrawForfeit`, `getOrder`, `withdrawableOf`, `setGovernance`, `acceptGovernance`, `schedulePause`, `executePause`, `cancelPause`, `setFeeValidator`. `_verifySignature` is replaced by an oracle. The same map lives in `COVERAGE` and `NOT_COVERED` in `scripts/ledger`.

Move the sync commit forward only when `scripts/ledger scope` at the new commit prints `covered code changed: none` and no new functions. Otherwise, first read the regenerated model diff against the code and rerun every contract that scope names. Move it only after they all pass.

## Does a change touch it?

```bash
.claude/skills/formal-escrow-ledger/scripts/ledger scope         # compare with the sync commit
.claude/skills/formal-escrow-ledger/scripts/ledger scope main    # compare with another base
python3 TESTS/formal/extract_model.py --check                    # exit 1 when a generated model is stale
```

`scope` prints the covered functions whose text changed and the changed functions outside coverage. It also prints the exact `ledger run` command to use. It exits 1 when NESPCore has a function the map does not know. Decide its coverage before you trust a pass.

## Run it

```bash
python3 TESTS/formal/extract_model.py --check || python3 TESTS/formal/extract_model.py
git diff -- TESTS/formal/generated/          # read it: every change must mirror the code change
.claude/skills/formal-escrow-ledger/scripts/ledger run                                          # all 15 contracts, about 25 min
.claude/skills/formal-escrow-ledger/scripts/ledger run SpecLedgerCancelOrder SpecLedgerTimeoutForfeit   # what scope named
```

- Each contract takes 45 to 125 s and peaked around 0.6 GB when last measured. The helper caps memory at `LEDGER_MEM_KB` (default 1300000). `SpecLedgerApproveReceipt` is the exception. `ledger run` gives it 600 s per query and a 2.6 GB cap through `SLOW` in `scripts/ledger`, and it takes about 11 min. Run contracts one after another on this host, not in parallel.
- The helper picks `~/.local/share/svm/0.8.31/solc-0.8.31`, or `SOLC` when set. It needs solc 0.8.30 or later, because the 0.8.24 and 0.8.28 static builds cannot load libz3 4.13. The runner uses a `z3` on PATH, or `TESTS/formal/z3shim/z3` (libz3 via ctypes) when there is none.
- `SMT_TIMEOUT_MS` sets the per-query limit (runner default 120000). Logs go to `out/smtchecker/<Contract>.log`.
- The runner refuses to start when a model is stale. `TESTS/formal/run-smtchecker.sh` with no arguments also runs the older `SpecFor*` lifecycle proofs in `CreateOrderForSpec.sol`, about 22 min in total.

## Reading the result

Each contract prints `proved= unproved= counterexamples= errors=` and the spec lines that failed. Exit 0 means every assert was proved. Exit 1 means a counterexample or a tool error. Exit 3 means some assert is unknown.

- **Counterexample.** Map the line to a property by its assert shape (`rg -n "assert\(" TESTS/formal/EscrowLedgerSpec.sol`). Through the z3shim solc prints no transaction trace. Work out the entry point and the start state (state, escrow, sender, clock, fee choice, signature verdict) that make the assert false. Tell it as steps in the code's words. Then replay it on the real contract with a forge test, or with the verify-nesp skill in `.claude/skills/verify-nesp`.
  - **Real bug.** The replay moves money wrongly on deployed bytecode. Report it, and change product code only if the user asks.
  - **Modeling error.** The start state cannot happen in NESPCore, or the trace depends on a `MODEL` line (signature oracle, fee range, ghost recorders, single order slot). P0 exists because the first version of this spec gave exactly that. It created an order over an id that already held escrow. Fix the spec or the extractor, and write down why.
- **Unknown (exit 3).** Spacer gave up or hit `SMT_TIMEOUT_MS`. That is not a proof and not a bug. At `bb824c0`, which widened the window sums to uint256, the two P1 asserts of `SpecLedgerApproveReceipt` went unknown at 120 s per query and were proved at 600 s. That is why it is in `SLOW`. Results can flip when the spec file changes, because AST ids change, or when the host is loaded. Rerun that contract alone, then with `SMT_TIMEOUT_MS=180000`. If it stays unknown, split its `prove*` function into cases whose `require`s together cover every input. `SpecLedgerApproveReceipt` does that, with the client from Executing, the client from other states, and everyone else. Never add a `require` that drops inputs, and never weaken an assert to get a pass.
- **Errors.** "Error during interaction with the solver" happened during setup when `SMT_TIMEOUT_MS=300000` ran into the memory cap. Use a shorter timeout or, if RAM allows, a larger `LEDGER_MEM_KB`.

## Updating it after an intended change

- The extractor stops with `changed near ...`, `signature block changed` or `indexes _orders with ...` when code under an anchor moved. Edit the matching constant in `TESTS/formal/extract_model.py` (`ERC20_BRANCH`, `FEE_CALL`, `CREDIT_LINE`, `DEPOSIT_LINE`, `FORFEIT_LINE`, `FEE_LINE`, `SIG_BLOCK`) so that the transformation stays equivalent. Then regenerate and read the generated diff.
- When a new function takes, moves or releases escrow, add it to `FUNCTIONS` in `extract_model.py` and to `COVERAGE` in `scripts/ledger`. Write its `SpecLedger<Name>` contract by copying a sibling: `_begin()`, the call, then the P1, P2 and P0 asserts, plus P3 if it can credit.
- After a full pass, update the baseline table below and the sync commit.

## Baseline at the sync commit

Run on 2026-12-08 with `ledger run`, solc 0.8.31 and z3 4.13.3 through the z3shim, on a host shared with other work. All 58 asserts were proved, with no unknowns and no counterexamples, in about 1,550 s. Every contract ran at 120 s per query except `SpecLedgerApproveReceipt`, which ran at 600 s.

| Contract | Proved | Time |
|---|---|---|
| `SpecLedgerCreateOrder`, `SpecLedgerCreateOrderFor`, `SpecLedgerCreateAndDeposit`, `SpecLedgerCreateAndDepositFor`, `SpecLedgerDepositEscrow` | 3/3 each | 49 to 75 s each |
| `SpecLedgerAcceptOrder`, `SpecLedgerMarkReady`, `SpecLedgerRaiseDispute`, `SpecLedgerExtendDue`, `SpecLedgerExtendReview` | 3/3 each | 46 to 57 s each |
| `SpecLedgerApproveReceipt` | 12/12 at 600 s per query (10/12 at 120 s) | 687 s |
| `SpecLedgerTimeoutSettle`, `SpecLedgerSettleWithSigs` | 4/4 each | 123 s, 74 s |
| `SpecLedgerCancelOrder`, `SpecLedgerTimeoutForfeit` | 4/4 each | 60 s, 59 s |

## Shown to fail

Each mutant was applied to the real `CONTRACTS/core/NESPCore.sol`. The models were regenerated and the contract named was run. The source was then restored byte for byte.

| Mutant | Contract run | Result |
|---|---|---|
| M1. `settleWithSigs` without the dispute-expiry check | `SpecLedgerSettleWithSigs` | counterexample on P3 |
| M2. `_settle` pays `amountToSeller` without taking the fee off | `SpecLedgerTimeoutSettle` | counterexample on P1 |
| M3. `_settle` keeps the escrow after crediting | `SpecLedgerTimeoutSettle` | counterexamples on P1 and P2 |
| M4. `_depositEscrow` without `ErrOrderNotFound` | `SpecLedgerDepositEscrow` | counterexample on P0 |
| M5. `timeoutForfeit` keeps the escrow after forfeiting | `SpecLedgerTimeoutForfeit` | counterexamples on P1 and P2 |
| M6. `cancelOrder` keeps the escrow after refunding, as a run of this skill end to end | `SpecLedgerCancelOrder` | counterexamples on P1 and P2 |

## What the model trusts

`NESPCoreEscrowModel.sol` is generated from NESPCore by the `escrow` profile of `extract_model.py`. It copies the code with these changes, each checked against an anchor.

- Extracted functions become `internal`, the `Order storage order` alias is inlined, and custom errors become string reverts.
- The ERC-20 pull is a transfer that delivers exactly `amount`. The real code reverts on any other balance change.
- The fee validator is a fixed arbitrary verdict, and the fee in `_settle` is any amount in `[0, amountToSeller]`. The real fee is `amountToSeller * feeBps / 10_000` with `feeBps <= 10_000`.
- The EIP-712 digest and both signature checks in `settleWithSigs` become one arbitrary verdict. The state, expiry, deadline, amount, party and nonce checks are kept.
- `_credit` adds to a ghost total instead of writing `_balances`. No modelled function reads `_balances`, and dropping its overflow revert only adds executions.
- The order mapping is one slot, `_order`. The extractor fails unless every access is `_orders[orderId]`. The spec passes only order id 1, and every order runs the same code.
- The spec's own sums use checked arithmetic, so a violation that only shows when a sum passes 2^256 - 1 is not reported.

## Not covered

- `withdraw` and `withdrawForfeit`, that is, whether credits and the forfeit pool can be withdrawn exactly once. Foundry tests cover these.
- Solvency across orders. The sum of all `_balances`, escrows and forfeit pools is not compared with the tokens and ETH the contract holds. Orders do not interact in this model.
- Signature validity (EIP-712, ECDSA, ERC-1271), governance, the pause timelock, events, reentrancy and the exact fee amount.
