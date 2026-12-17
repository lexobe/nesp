---
name: formal-escrow-ledger
description: Formal proof with the solc SMTChecker (CHC engine) that every NESPCore entry point keeps an order's escrow ledger exact. Escrow plus credits plus forfeits always equals deposits, settled, forfeited and cancelled orders hold nothing, an expired dispute can only be forfeited, an order id that has not been issued holds nothing, a forfeit goes only to the pool its policy names (donation or locked), the policy starts as Donate and only the client's setForfeitPolicy changes it while the order is Initialized, and only governance lowers the donation pool. Use it when a change touches money or lifecycle code in CONTRACTS/core/NESPCore.sol (create, deposit, accept, ready, settle, dispute, timeout settle, decrease, cancel, forfeit, withdraw donation, extend, set forfeit policy), CONTRACTS/core/Types.sol, TESTS/formal/extract_model.py or TESTS/formal/EscrowLedgerSpec.sol, and before moving this skill's sync commit.
---

# NESPCore escrow ledger proof

**Promise.** Every wei paid into an order's escrow ends up in exactly one place. It stays in escrow, is credited to a party's withdrawable balance, or is forfeited to the pool the order's policy names: the donation pool (Donate), which only governance can withdraw from, or the locked balance (Lock), which nothing withdraws.

**Harm if broken.** A user is paid twice or not at all, funds stay stuck in a closed order, someone is paid out of a dispute that has expired, a Lock forfeit becomes withdrawable, or the donation pool changes outside a forfeit or a governance withdrawal.

## What is proved

`TESTS/formal/EscrowLedgerSpec.sol` has one `SpecLedger<EntryPoint>` contract per NESPCore entry point. Each `prove*` function runs that entry point once on order 1. The start state is anything the `env*` setters can build: any parties, state, escrow, windows, timestamps and pause bit. Arguments, sender, ETH value and block timestamp are arbitrary. After the call it asserts these properties.

| Id | Plain sentence | Assert shape |
|---|---|---|
| P1 | The call moves money only between escrow, credits and the two forfeit pools, and adds exactly what it deposits. | `_order.escrow + modelCredited + modelDonated + modelLocked == escrowBefore + modelDeposited` |
| P2 | A Settled, Forfeited or Cancelled order holds no escrow. | `!_closed() \|\| _order.escrow == 0` |
| P0 | An order id that has not been issued has no client and no escrow. | `_unissuedIsEmpty()` |
| P3 | A call that starts on an expired dispute credits nobody and leaves the order Disputing or Forfeited. Checked at settlement, cancellation and forfeiture. Repricing also requires a live window. | `!expired \|\| (...)` |
| P4 | A forfeit goes only to the account the order's policy names. Lock adds nothing to the donated total, Donate adds nothing to the locked total. | `_order.forfeitPolicy == Lock ? modelDonated == 0 : modelLocked == 0` |
| P5 | For any token `probe`, `timeoutForfeit` adds exactly the forfeit to the pool its policy names, in the order's token, and every other entry except `withdrawDonation` leaves both pools of every token unchanged. | `donationBalance[probe] == donBefore (+ amount)`, same for `lockedForfeitBalance` |
| P6 | A create entry stores Donate. `setForfeitPolicy` succeeds only on an Initialized order, for its client, with an input other than Default; it stores the input and moves no funds. Every other entry keeps the policy, so nothing changes it once the order has left Initialized (issue #11). | `_order.forfeitPolicy == policyBefore`, `== ForfeitPolicy.Donate`, or the setter's `stateBefore == Initialized`, `msg.sender == clientBefore`, `policy != Default`, `_order.forfeitPolicy == policy` and the no-funds asserts |
| P7 | An issued order holds Donate or Lock, never Default. Assumed before the call, checked after. | `_issuedHasPolicy()` |
| P8 | `withdrawDonation`: only governance succeeds, the donation pool of its token drops by exactly the amount paid out, and every other pool, every locked balance and the order stay unchanged. | see `SpecLedgerWithdrawDonation` |

`_begin()` assumes P0, P2 and P7 before the call, and every proof asserts them after it. Both hold in the all-zero initial state, so they hold in every reachable state. `_begin()` also zeroes the ghost totals, so P1 is exact per call. Summed over any sequence of calls from the initial state, it gives escrow + all credits + all forfeits == all deposits. Step arithmetic assumes the Solidity amounts are representable and the model abstractions hold. Each proof covers one call, and the induction above covers sequences of any length.

## #25 candidate coverage

For #25, see [the release proof procedure](../../../TESTS/formal/README.md). From the repository root run `.claude/skills/formal-escrow-ledger/scripts/ledger verify-25` to regenerate and verify query hashes. Use `.claude/skills/formal-escrow-ledger/scripts/ledger prove-25 out/fresh-25` to solve the 31 original groups using the pinned strategies and budgets. Keep failed runs in separate directories. The original `ledger run` command checks only the ledger groups.

The working model uses two-argument `depositEscrow` and a model-only alias `topUp` for its three-argument overload. Both share `_depositEscrow`. The historical proof name `SpecLedgerApproveReceipt` now runs `settle`. `SpecLedgerDecrease` includes the full-refund path. Only direct and timeout payments use `_settle`. A positive reduction to zero and an amount-checked cancellation both use `_cancel`, returning the outstanding amount once without fees. The contractor can cancel in an open dispute. `_deadline` and `_checkAmountWindow` affect the adjustment, dispute, payment and extension proofs. See `scripts/ledger` for the exact map. There is no signature oracle in #24. The fee abstraction is conditional on a nonzero recipient, positive bps and positive gross payment. Both creation entries reject rates above 10000 even with a zero recipient. Positive gross with zero net remains a paid sale. Free completion is a distinct Settled outcome. The effective-right view is covered separately by `SpecSettlementRights.proveRight` and tested in the role matrix. See TESTS/formal for results and exclusions.

Current procedure and restrictions are in TESTS/formal/README.md.

## Historical coverage record

Sync commit: `fd772e2`

At that commit the models in `TESTS/formal/generated/` match `CONTRACTS/core/NESPCore.sol`, and every contract below was run. The baseline below says which asserts CHC proved and how the rest are covered.

| NESPCore function | Proved by |
|---|---|
| `createOrder`, `createAndDeposit` | `SpecLedgerCreateOrder`, `SpecLedgerCreateAndDeposit` |
| `_createOrder` | the two create contracts |
| `depositEscrow` | `SpecLedgerDepositEscrow` |
| `_depositEscrow` | `SpecLedgerCreateAndDeposit`, `SpecLedgerDepositEscrow` |
| `acceptOrder`, `markReady`, `raiseDispute`, `extendDue`, `extendReview` | `SpecLedgerAcceptOrder`, `SpecLedgerMarkReady`, `SpecLedgerRaiseDispute`, `SpecLedgerExtendDue`, `SpecLedgerExtendReview` |
| `approveReceipt`, `timeoutSettle`, `settleWithSigs` | `SpecLedgerApproveReceipt`, `SpecLedgerTimeoutSettle`, `SpecLedgerSettleWithSigs` |
| `_settle` | the three settle contracts |
| `_credit` | the three settle contracts and `SpecLedgerCancelOrder` |
| `cancelOrder`, `timeoutForfeit` | `SpecLedgerCancelOrder`, `SpecLedgerTimeoutForfeit` |
| `withdrawDonation` | `SpecLedgerWithdrawDonation` |
| `setForfeitPolicy` | `SpecLedgerSetForfeitPolicy` |
| `setContractor` | `SpecLedgerSetContractor` (issue #20) |
| `nonReentrant`, custom errors, the state variables the model copies, `CONTRACTS/core/Types.sol` | every `SpecLedger*` contract |

Left out on purpose: `withdraw`, `getOrder`, `withdrawableOf`, `setGovernance`, `acceptGovernance`, `schedulePause`, `executePause`, `cancelPause`, `setFeeValidator`. `_verifySignature` is replaced by an oracle. The same map lives in `COVERAGE` and `NOT_COVERED` in `scripts/ledger`.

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
.claude/skills/formal-escrow-ledger/scripts/ledger run                                          # all ledger contracts, hours on this host (see the baseline)
.claude/skills/formal-escrow-ledger/scripts/ledger run SpecLedgerCancelOrder SpecLedgerTimeoutForfeit   # what scope named
```

- `ledger run` gives every contract 600 s per query and a 2.6 GB memory cap (`LIMITS` in `scripts/ledger`; `SMT_TIMEOUT_MS` and `LEDGER_MEM_KB` in the environment override them). The query timeout is wall-clock time, so on a loaded host the solver gets only part of it, and asserts that are proved on an idle host come back unknown. Check `uptime` first. On this 2-core host run at most two contracts at once, and only when nothing else heavy runs.
- A contract with no unknown takes 2 to 6 min. Each unknown assert adds up to the full query timeout, so `SpecLedgerApproveReceipt` and the create contracts take 25 to 40 min.
- The helper picks `~/.local/share/svm/0.8.31/solc-0.8.31`, or `SOLC` when set. It needs solc 0.8.30 or later, because the 0.8.24 and 0.8.28 static builds cannot load libz3 4.13. The runner uses a `z3` on PATH, or `TESTS/formal/z3shim/z3` (libz3 via ctypes) when there is none.
- Called directly, `TESTS/formal/run-smtchecker.sh` uses 120 s per query (`SMT_TIMEOUT_MS`). Logs go to `OUT_DIR` (default `out/smtchecker/<Contract>.log`).
- The runner refuses to start when a model is stale. `TESTS/formal/run-smtchecker.sh` with no arguments also runs the creation, permission and payout proofs in `TESTS/formal/DirectCreateSpec.sol` (see `TESTS/formal/README.md`).
- `python3 TESTS/formal/check_pool_frame.py` checks P4 and P5 for entries that never write a pool (`setForfeitPolicy` included), from the call graph of the same model, in a second. Run it after every model change. It does not replace the CHC run for P1 to P3, P6 to P8, or for `timeoutForfeit` and `withdrawDonation`.

## Reading the result

Each contract prints `proved= unproved= counterexamples= errors=` and the spec lines that failed. Exit 0 means every assert was proved. Exit 1 means a counterexample or a tool error. Exit 3 means some assert is unknown.

- **Counterexample.** Map the line to a property by its assert shape (`rg -n "assert\(" TESTS/formal/EscrowLedgerSpec.sol`). Through the z3shim solc prints no transaction trace. Work out the entry point and the start state (state, escrow, sender, clock, fee choice, signature verdict) that make the assert false. Tell it as steps in the code's words. Then replay it on the real contract with a forge test, or with the verify-nesp skill in `.claude/skills/verify-nesp`.
  - **Real bug.** The replay moves money wrongly on deployed bytecode. Report it, and change product code only if the user asks.
  - **Modeling error.** The start state cannot happen in NESPCore, or the trace depends on a `MODEL` line (signature oracle, fee range, ghost recorders, single order slot). P0 exists because the first version of this spec gave exactly that. It created an order over an id that already held escrow. Fix the spec or the extractor, and write down why.
- **Unknown (exit 3).** Spacer gave up or hit the query timeout. That is not a proof and not a bug, and it never counts as a pass. Results flip with host load, because the timeout is wall-clock time, and when the spec file changes, because AST ids change. Rerun that contract alone on an idle host, then with a longer `SMT_TIMEOUT_MS`. A P4 or P5 unknown on an entry that `check_pool_frame.py` passes is covered by that check. Say so when you report it, and still record the CHC result as unknown. If any other assert stays unknown, try a focused rerun. Copy its `prove*` function verbatim into a scratch spec file next to `EscrowLedgerSpec.sol` (it imports `EscrowLedgerHarness` from there) and delete every other assert. Deleting asserts only lets more paths reach the kept one, so a proof there is a proof of the original assert. Run it with `TESTS/formal/run-smtchecker.sh <Contract>`, keep the copy with the logs under `TESTS/formal/results/<commit>/`, and do not commit it as a spec. If that stays unknown, split the copy into cases whose `require`s together cover every input. `SpecLedgerApproveReceipt` does that in the committed spec, with the client from Executing, the client from other states, and everyone else. Never add a `require` that drops inputs, and never weaken an assert to get a pass.
- **Errors.** "Error during interaction with the solver" happened during setup when `SMT_TIMEOUT_MS=300000` ran into the memory cap. Use a shorter timeout or, if RAM allows, a larger `LEDGER_MEM_KB`.

## Updating it after an intended change

- The extractor stops with `changed near ...`, `signature block changed` or `indexes _orders with ...` when code under an anchor moved. Edit the matching constant in `TESTS/formal/extract_model.py` (`ERC20_BRANCH`, `FEE_CALL`, `CREDIT_LINE`, `DEPOSIT_LINE`, `FORFEIT_LINE`, `FEE_LINE`, `SIG_BLOCK`) so that the transformation stays equivalent. Then regenerate and read the generated diff.
- When a new function takes, moves or releases escrow, or writes a pool, add it to `FUNCTIONS` in `extract_model.py` and to `COVERAGE` in `scripts/ledger`. Write its `SpecLedger<Name>` contract by copying a sibling: `_begin()`, the call, then the P1, P2, P0, P4, P5, P6 and P7 asserts, plus P3 if it can credit. If it writes a pool, also take it out of `ENTRIES` in `TESTS/formal/check_pool_frame.py`.
- After a full pass, update the baseline table below and the sync commit.

## Baseline at the sync commit

Run on 2026-12-09 with `ledger run` (600 s per query, 2.6 GB), solc 0.8.31 and z3 4.13.3 through the z3shim, on a 2-core host that other sessions loaded the whole time (load 4 to 9). Every run used the spec and models at the sync commit. Logs, commands and the focused-rerun files are in `TESTS/formal/results/fd772e2/`. Of 152 asserts, CHC proved 135, 17 were unknown, and there were no counterexamples. Sixteen unknowns are P5 asserts of the seven entries that never write a pool, and `check_pool_frame.py` covers them. The seventeenth is the locked-balance P5 of `timeoutForfeit` (line 434) for a `probe` that is not the order's token, which the frame check does not cover. The full contract ran five times (600 s four times, one of them starting at load 1.5; 1800 s once). Focused reruns proved the donation-pool P5 and the same-token case of the locked-balance P5, but not the other-token case, also when that case was split by policy. Every P0 to P4 and P6 to P8 assert is proved by CHC.

| Contract | Asserts | Proved by CHC | Unknown | Time |
|---|---|---|---|---|
| `SpecLedgerCreateOrder`, `SpecLedgerCreateAndDeposit`, `SpecLedgerDepositEscrow` | 8 each | 6 each | P5 x2 each | 1368 s, 1395 s, 1401 s |
| `SpecLedgerAcceptOrder`, `SpecLedgerMarkReady`, `SpecLedgerRaiseDispute`, `SpecLedgerExtendDue`, `SpecLedgerExtendReview` | 8 each | 8 each | none | 183 to 247 s each |
| `SpecLedgerApproveReceipt` | 27 | 23: 22 in the full run, P1 of case 2 in a focused rerun that keeps only that assert (106 s at 1800 s per query) | P5 x4 | 1640 s |
| `SpecLedgerTimeoutSettle`, `SpecLedgerSettleWithSigs`, `SpecLedgerCancelOrder` | 9 each | 7 each | P5 x2 each | 1422 s, 1539 s, 1381 s |
| `SpecLedgerTimeoutForfeit` | 9 | 8: 7 in the full run (600 s twice, 1800 s once), the donation-pool P5 in a focused rerun | the locked-balance P5 when `probe` is another token | 1415 s |
| `SpecLedgerSetForfeitPolicy` | 14 | 14 | none | 260 s |
| `SpecLedgerWithdrawDonation` | 11 | 11 | none | 213 s |

A failing assert ends the call, so CHC proves each assert on the paths where the asserts before it hold. The unproved asserts that come before a proved one are the frame-checked P5 asserts and line 434 of `proveTimeoutForfeit`, so P6 and P7 of `timeoutForfeit` are proved for the other-token case only where line 434 holds. Before issue #11 (`e42a957`) the same `SpecLedgerTimeoutForfeit` text was proved 9 of 9 in 335 s, and `timeoutForfeit` in the model differs only in a comment, and a run that started on a nearly idle host also left it unknown, so it most likely comes from the solver on this model rather than only from the load (an inference). It is still unknown, not proved. `invariant_LockedIsLockForfeits` samples it for ETH and one ERC-20.

## Shown to fail

Each mutant was applied to a scratch copy of `CONTRACTS/core/NESPCore.sol`. `forge test` ran on the mutant, the models were regenerated and the contract named was run at 60 s per query unless noted. The copy was then restored and checked byte for byte against the repo. A mutant whose first run gave no counterexample was rerun, CHC only, at 300 s per query on a second copy. Logs are in `TESTS/formal/results/fd772e2/mutants/`.

| Mutant | Contract run | Result |
|---|---|---|
| M1. `settleWithSigs` without the dispute-expiry check | `SpecLedgerSettleWithSigs` | 120 s and 300 s: the P1 query ends in a solver interaction error and P3 is unknown, no counterexample. A focused copy that keeps only P3 (`M1-focus-p3/`, 300 s): counterexample on P3 in 114 s |
| M2. `_settle` pays `amountToSeller` without taking the fee off | `SpecLedgerTimeoutSettle` | counterexample on P1 at 120 s |
| M3. `_settle` keeps the escrow after crediting | `SpecLedgerTimeoutSettle` | 60 s: no counterexample (5 proved, 4 unknown). 300 s: counterexample on P2 |
| M4. `_depositEscrow` without `ErrOrderNotFound` | `SpecLedgerDepositEscrow` | counterexample on P0 |
| M5. `timeoutForfeit` keeps the escrow after forfeiting | `SpecLedgerTimeoutForfeit` | counterexamples on P1 and P2 |
| M6. `cancelOrder` keeps the escrow after refunding | `SpecLedgerCancelOrder` | counterexamples on P1 and P2 |
| L1. `timeoutForfeit` sends a Lock order's forfeit to the donation pool | `SpecLedgerTimeoutForfeit` | 60 s: no counterexample (4 proved, 5 unknown). 300 s: counterexample on P4 |
| L2. `withdrawDonation` debits the locked balance instead of the donation pool | `SpecLedgerWithdrawDonation` | counterexample on the P8 donation-pool assert |
| L3. `_createOrder` adds 1 to the donation pool | `SpecLedgerCreateOrder` | counterexample on P5; `check_pool_frame.py` fails too |
| S1. `setForfeitPolicy` without the client check | `SpecLedgerSetForfeitPolicy`, `SpecPartyPermissions` | counterexample on D9 `msg.sender == client` in `SpecPartyPermissions`; all 14 ledger asserts unknown, no counterexample |
| S2. `setForfeitPolicy` without the state check, so it works after acceptance | same | 60 s: no counterexample in either contract. 300 s: counterexample on the P6 assert `stateBefore == Initialized`, the other 13 ledger asserts proved; the same D9 assert in `SpecPartyPermissions` stayed unknown |
| S3. `setForfeitPolicy` adds 1 to the donation pool | `SpecLedgerSetForfeitPolicy` | counterexample on P5; `check_pool_frame.py` fails too |
| S4. a create entry stores Lock | `SpecLedgerCreateOrder`, `SpecDirectCreate` | counterexamples on P6 and on the D1 policy assert |
| S5. `setForfeitPolicy` accepts Default | `SpecLedgerSetForfeitPolicy`, `SpecPartyPermissions` | counterexamples on P7 and on the D9 `policy != Default` assert |

L4 (Default no longer stored as Donate) was retired with issue #11: a create entry takes no policy, so there is no Default to store. S4 checks the stored value instead. The creation mutants C1 to C3 are listed in `TESTS/formal/README.md`. S6 (`setForfeitPolicy` without `nonReentrant`) is outside CHC; only the `.cursor` reentrancy check catches it, and `forge test` passes on it.

## What the model trusts

Supplementary evidence for issue #13 (does not move the sync commit or change the baseline unknown counts):
`TESTS/formal/LocalForfeitSpec.sol` initializes every relevant order/next-ID/pool value from arbitrary calldata and then
keeps the complete original nine-assert `proveTimeoutForfeit` body. A 600 s/query local run proves all nine, including P5
for an arbitrary other-token probe. `LocalTimeoutSpec.sol` similarly proves D8 with arbitrary relevant initial state;
its D8-prime stays unknown. The original specs and models are unchanged. Transfer to the original harness depends on
the explicit state-projection argument in `TESTS/formal/README.md`, whose premises `check_local_state.py` guards with
source fingerprints, exact proof/initializer checks and a compiler-AST storage footprint. That transfer is human
reasoning, not an automatic whole-model equivalence proof. Keep both original CHC unknowns and supplementary results
visible; rerun and independently review the projection argument before changing these premises.

`NESPCoreEscrowModel.sol` is generated from NESPCore by the `escrow` profile of `extract_model.py`. It copies the code with these changes, each checked against an anchor.

- Extracted functions become `internal`, the `Order storage order` alias is inlined, and custom errors become string reverts.
- The ERC-20 pull is a transfer that delivers exactly `amount`. The real code reverts on any other balance change.
- The fee validator is a fixed arbitrary verdict, and the fee in `_settle` is any amount in `[0, amountToSeller]`. The real fee is `amountToSeller * feeBps / 10_000` with `feeBps <= 10_000`.
- The ETH send or ERC-20 push in `withdrawDonation` is a transfer that succeeds and records its amount. The real code reverts when the send fails or the balance drops by anything but `amount`.
- `timeoutForfeit` records the forfeit in the donated or the locked ghost total, by the branch it takes.
- `_credit` adds to a ghost total instead of writing `_balances`. No modelled function reads `_balances`, and dropping its overflow revert only adds executions.
- The order mapping is one slot, `_order`. The extractor fails unless every access is `_orders[orderId]`. The spec passes only order id 1, and every order runs the same code.
- The spec's own sums use checked arithmetic, so a violation that only shows when a sum passes 2^256 - 1 is not reported.

## Not covered

- `withdraw`, that is, whether credits can be withdrawn exactly once. Foundry tests cover it.
- Solvency across orders. The sum of all `_balances`, escrows, donation pools and locked balances is not compared with the tokens and ETH the contract holds. Orders do not interact in this model.
- Signature validity (EIP-712, ECDSA, ERC-1271), governance, the pause timelock, events, reentrancy and the exact fee amount.

## Issue #20: unassigned contractor and pre-acceptance assignment

The current model allows a zero contractor at creation. The client may set, replace or clear it only while Initialized; acceptance requires the nonzero current contractor. Creation no longer proves that every created contractor is nonzero: SpecDirectCreate retains caller/client and self-dealing guarantees, SpecContractorAssignment proves unassigned creation and all other order fields unchanged by assignment, and SpecPartyPermissions proves nonzero current acceptance. Executing and later reachable orders have a fixed nonzero contractor; arbitrary harness states remain explicit abstractions.

SpecLedgerSetContractor retains P0/P1/P2/P3/P5/P6/P7, checks no ghost deposit/credit/forfeit/payout, checks both arbitrary-probe pools and nonce preservation. It does not change signature or epoch semantics. The model scope map and pool-frame checker include this entry. The old fd772e2 baseline is historical, not a claim that the changed creation/acceptance/model is already covered. New model fingerprints and complete positive/negative local-state reruns require review; do not move the sync commit merely because a CI job allows baseline unknowns. Local first new assignment and ledger queries each proved 15 asserts with no unknown/counterexample/tool error; final-commit CI and independent review still required.
