# Formal results for the models and specs at e42a957

Contract code: `CONTRACTS/core/NESPCore.sol`, unchanged since `9a3fd04` (issue #9). Models: `TESTS/formal/generated/`, unchanged since `9a3fd04`. Toolchain: solc 0.8.31, z3 4.13.3 through `TESTS/formal/z3shim`, on a 2-core, 7.5 GB host. Date: 2026-12-08. Summaries and how to read them: `../../README.md` (Chinese) and `.claude/skills/formal-escrow-ledger/SKILL.md`.

Spec files. `EscrowLedgerSpec.sol` at `0f1e641` and at `e42a957` differ only inside `SpecLedgerSettleWithSigs` (`spec-diff-0f1e641-e42a957.txt`). `DirectCreateSpec.sol` is the same at both. A run on `0f1e641` therefore checks the same contract text as a run on `e42a957` for every contract except `SpecLedgerSettleWithSigs`.

| Path | What | Spec file | Command and limits |
|---|---|---|---|
| `ledger/` | Final escrow-ledger logs, one per contract | `0f1e641` for the 8 create, deposit and window contracts and for cancel, forfeit and withdrawDonation. `e42a957` for `ApproveReceipt`, `TimeoutSettle` and `SettleWithSigs` | `.claude/skills/formal-escrow-ledger/scripts/ledger run <Contract>`, 600 s per query, `ulimit -v 2600000` |
| `ledger/SpecLedgerTimeoutSettle.0f1e641.log` | First run of the same `TimeoutSettle` text. It proved P7, the e42a957 run proved P1 | `0f1e641` | same |
| `ledger-superseded/` | `ApproveReceipt` at `0f1e641` under load (P1 case 2 unknown; superseded by the rerun) and `SettleWithSigs` at `0f1e641`, VOID because of the `msg.data[0:0]` vacuity | `0f1e641` | same |
| `focus-settlewithsigs/` | `SpecLedgerSettleWithSigs` with only P1 and P7 kept (`FocusSigsSpec.sol.txt`, the body copied verbatim); both proved | `e42a957` | `run-smtchecker.sh SpecLedgerSettleWithSigsP1P7` with the file copied into `TESTS/formal/`, 1800 s per query |
| `direct/` | `DirectCreateSpec.sol`, all six contracts | `0f1e641` (same file) | `run-smtchecker.sh SpecDirectCreate SpecDirectFunding SpecPartyPermissions SpecCancelPayouts SpecApprovePayouts SpecTimeoutPayouts`, 600 s per query |
| `direct-1800s/` | `SpecApprovePayouts` and `SpecTimeoutPayouts` rerun for D8: approve proved, timeout still unknown | `e42a957` (same file) | same runner, 1800 s per query |
| `direct-3600s/` | `SpecTimeoutPayouts` rerun: both asserts proved | `e42a957` (same file) | same runner, 3600 s per query |
| `pool-frame.txt` | `check_pool_frame.py` on the e42a957 model and spec, plus its 7 injected faults | `e42a957` | `python3 TESTS/formal/check_pool_frame.py` |
| `payouts-split.txt` | `check_payouts_split.py` | `e42a957` | `python3 TESTS/formal/check_payouts_split.py` |
| `mutants/<id>/`, `mutants/<id>-rerun/` | 13 mutants (C1 to C3, L1 to L4, M1 to M6; C is creation, L the forfeit policy and pools, M the escrow ledger), each on a scratch copy restored byte for byte afterwards | `0f1e641`; the M1 and M2 reruns on `e42a957` | runner on the contracts named in `../../README.md`, 60 s per query; reruns 120 s |
| `probe-m1/` | The probes that found the vacuity: `assert(!expired)` after a successful `settleWithSigs`, under M1 (`ProbeSigsSlice` proved, `ProbeSigsParams` and `ProbeSigsOne` counterexample) and on the real code (`real/`: `ProbeSigsOne` and `ProbeSigsSlice` proved) | `ProbeM1Spec.sol.txt` | 120 s per query |
| `split-createorder-pools/` | An experiment, not a result: the three pool asserts of `createOrder` alone at 300 s; P4 proved, both P5 unknown | `SplitSpec.sol.txt` | solc directly, 300 s per query |
| `runner/` | Runner output of each batch. Paths in it point to a scratch directory | | |

Host load. Other sessions ran tests on the same host during the first ledger batch, the mutants and `direct/` (load average up to about 6). The query timeout is wall-clock time, so some unknowns may come from CPU starvation. The `e42a957` reruns, the focused rerun, `direct-1800s/` and `direct-3600s/` ran after the other sessions paused their heavy jobs (load about 2, two solver processes of ours).
