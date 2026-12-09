# Formal results for the models and specs at fd772e2

Contract code: `CONTRACTS/core/NESPCore.sol` and `CONTRACTS/core/Types.sol`, unchanged since `df0e33b` (issue #11). Models: `TESTS/formal/generated/`, regenerated at `fd772e2`. Specs: `TESTS/formal/EscrowLedgerSpec.sol` and `TESTS/formal/DirectCreateSpec.sol` at `fd772e2`. Every run below used these files unchanged. Toolchain: solc 0.8.31, z3 4.13.3 through `TESTS/formal/z3shim`, on a 2-core, 7.5 GB host. Dates: 2026-12-09 (Asia/Shanghai). Summaries and how to read them: `../../README.md` (Chinese) and `.claude/skills/formal-escrow-ledger/SKILL.md`.

Exit codes of `run-smtchecker.sh` and `ledger run`: 0 every assert proved, 1 a counterexample or a tool error, 3 some assert unknown. `runner/exits.txt` lists every batch with its exit code, wall time and end time.

| Path | What | Command and limits | Result |
|---|---|---|---|
| `ledger/` | All 15 escrow-ledger contracts | `.claude/skills/formal-escrow-ledger/scripts/ledger run`, 600 s per query, `ulimit -v 2600000` | exit 3. 133 of 152 asserts proved, 19 unknown, no counterexample |
| `ledger-rerun/` | `SpecLedgerTimeoutForfeit` and `SpecLedgerApproveReceipt` again | same | exit 3. The same asserts unknown as in `ledger/` |
| `ledger-1800s/` | `SpecLedgerTimeoutForfeit` again | `ledger run` with `SMT_TIMEOUT_MS=1800000` | exit 3. Both P5 asserts (lines 433, 434) unknown |
| `focus-approve/` | P1 of `proveApproveReceiptByClientFromOtherStates` alone (`FocusApproveSpec.sol.txt`, the body copied verbatim, every other assert deleted) | the file copied into `TESTS/formal/`, `run-smtchecker.sh SpecLedgerApproveReceiptCase2P1`, 1800 s per query | exit 0. Proved in 106 s |
| `focus-forfeit/` | The two P5 asserts of `proveTimeoutForfeit` alone (`FocusForfeitSpec.sol.txt`) | `run-smtchecker.sh SpecLedgerTimeoutForfeitP5`, 1800 s | exit 3. Donation-pool P5 proved, locked-balance P5 unknown |
| `focus-forfeit-locked/` | The locked-balance P5 alone, split into `probe == tokenAddr` and `probe != tokenAddr` (`FocusForfeitLockedSpec.sol.txt`) | 1800 s | exit 3. Same-token case proved in 101 s, other-token case unknown |
| `focus-forfeit-other/` | The other-token case split again on policy Lock and not Lock (`FocusForfeitOtherSpec.sol.txt`) | 1800 s | exit 3. Both unknown |
| `ledger-final/` | `SpecLedgerTimeoutForfeit` once more, the baseline way, at load about 6 | `ledger run`, 600 s per query | exit 3. Both P5 asserts unknown again |
| `ledger-quiet/` | `SpecLedgerTimeoutForfeit` again, started at load 1.5 (load rose to about 4 during the run) | `ledger run`, 600 s per query | exit 3. Both P5 asserts unknown again |
| `direct/` | `DirectCreateSpec.sol`, all six contracts | `run-smtchecker.sh SpecDirectCreate SpecDirectFunding SpecPartyPermissions SpecCancelPayouts SpecApprovePayouts SpecTimeoutPayouts`, 600 s per query | exit 3. 43 of 46 proved: D8' of approve and both D8 and D8' of timeout unknown |
| `direct-1800s/` | `SpecApprovePayouts` | 1800 s | exit 3. D8 proved, D8' unknown |
| `direct-3600s/` | `SpecTimeoutPayouts` | 3600 s | exit 3. D8' proved, D8 unknown |
| `direct-3600s-approve/` | `SpecApprovePayouts` | 3600 s | exit 3. D8 proved, D8' unknown |
| `focus-approve-d8p/` | D8' of approve alone (`FocusPayoutsSpec.sol.txt`) | `run-smtchecker.sh SpecApprovePayoutsEscrow`, 3600 s | exit 0. Proved in 42 s |
| `focus-timeout-d8/` | D8 of timeout alone (`FocusTimeoutPayoutsSpec.sol.txt`) | `run-smtchecker.sh SpecTimeoutPayoutsParties`, 3600 s | exit 3. The solver returned unknown after 187 s, before the limit |
| `direct-7200s/` | `SpecTimeoutPayouts` | 7200 s | exit 3. D8' proved, D8 unknown (10200 s) |
| `d8-decomposition/` | D8 by decomposition (issue #13): lemma C in `TESTS/formal/SettlePartiesSpec.sol` by CHC, the structural check `TESTS/formal/check_settle_parties.py` with the reachable code pinned by hash, its 17 faults and a control, a negative control, and the guard-free `_settle` lemma that did not converge. Details in its README | 600 s per query; the check and the faults need no solver | Lemma C exit 0 (3 of 3, 12 to 13 s each); check exit 0; 17 of 17 faults caught, control passes; negative control counterexample; `_settle` lemma exit 3 |
| `pool-frame.txt` | `check_pool_frame.py` on the final tree, then on 8 scratch copies of the model or spec with one injected fault each (F8, the setter writing a locked balance, is new for issue #11) | `python3 TESTS/formal/check_pool_frame.py [model spec]` | exit 0 on the real model (13 entries ok); exit 1 on each of the 8 faults |
| `payouts-split.txt` | `check_payouts_split.py` on the final tree | `python3 TESTS/formal/check_payouts_split.py` | exit 0 |
| `ledger-scope.txt` | `ledger scope` against the sync commit `fd772e2` | `.claude/skills/formal-escrow-ledger/scripts/ledger scope` | exit 0, covered code changed: none |
| `mutants/<id>/` | 18 mutants (mutation text in `mutants/mutants11.json`, driver `mutants/mutants11.py`, rerun driver `mutants/mutants11-rerun.py`), each on a scratch copy restored byte for byte afterwards: `mutation.diff`, `forge.txt` (`forge test --no-match-path 'TESTS/onchain/*'` on the mutant), `extract.txt`, the CHC logs and `runner.txt`; `pool-frame.txt` for L3 and S3, `cursor-reentrancy.txt` for S6 | 60 s per query, M1 and M2 120 s, `nice -n 19` | `mutants/summary.txt` |
| `mutants/<id>-rerun/` | CHC-only reruns of L1, M3, M1 and S2, whose first run gave no counterexample | 300 s per query, second scratch copy, `nice -n 19` | `mutants/summary-rerun.txt` |
| `mutants/M1-focus-p3/` | M1 again with a focused copy of `proveSettleWithSigs` that keeps only P3 (`FocusSigsP3Spec.sol.txt`), because the full contract ended in a solver interaction error on P1 and an unknown P3 at 120 s and 300 s | `run-smtchecker.sh SpecLedgerSettleWithSigsP3`, 300 s, third scratch copy | exit 1. Counterexample on P3 in 114 s |
| `runner/` | Runner output of each batch and `exits.txt`. Paths in them point to the scratch directory the runs wrote to | | |

Focused reruns. A focused file copies one `prove*` function verbatim and deletes asserts, and a split adds `require`s that together cover every input. Deleting asserts only lets more paths reach the kept ones, so a proof in a focused file implies the same assert in the committed spec. Each focused file was copied into `TESTS/formal/` for the run and removed afterwards. It is kept here as `*.sol.txt` and is not part of the committed spec.

Host load. Other sessions compiled and tested on the same host for the whole run (load average 4 to 10). The query timeout is wall-clock time, so some unknowns may come from CPU starvation. Before issue #11 (`../e42a957/`) `SpecLedgerTimeoutForfeit` was proved 9 of 9 in 335 s and both D8 asserts were proved, on spec text that is the same for those contracts.
