# D8 by decomposition

D8 says that a settlement through `approveReceipt` or `timeoutSettle` credits only the order's client, contractor and feeRecipient (`modelCreditsOutsideParties == 0`, `DirectCreateSpec.sol` lines 231 and 241). CHC proves it for `approveReceipt` at 600 s. For `timeoutSettle` it stays unknown at every budget tried, up to 7200 s (see `../direct-7200s/`, `../focus-timeout-d8/`).

The files here argue D8 for both entries in two parts that leave out the fee arithmetic of `_settle`: a CHC lemma, and a structural check of the code with the reachable code pinned by hash. The step that puts them together is reasoning, written in the header of `TESTS/formal/check_settle_parties.py`, not checked by a tool.

- Model, D8 spec and contract code are the ones at `fd772e2`, unchanged.
- Toolchain: solc 0.8.31 and z3 4.13.3 through the z3shim, 600 s per query, on the same 2-core host.
- Date: 2026-12-10 (Asia/Shanghai).

| Path | What | Command | Result |
|---|---|---|---|
| `lemma-c/` | Lemma C, the three contracts of `TESTS/formal/SettlePartiesSpec.sol`: from any state, a credit to `_orders[orderId].contractor`, `.feeRecipient` or `.client` adds nothing to `modelCreditsOutsideParties` | `SMT_TIMEOUT_MS=600000 TESTS/formal/run-smtchecker.sh 'SpecCreditLemma*'` | exit 0. Each assert proved, in 12 to 13 s |
| `check.txt` | Structural part S (S0 to S4) on the model and `DirectCreateSpec.sol`. S0 pins the reachable code by sha256 | `python3 TESTS/formal/check_settle_parties.py` | exit 0 |
| `faults.txt`, `faults.py` | 17 faults and one control, each applied to a scratch copy of the model or the spec. F1 to F9 are the author's. B1 to B8 are the bypasses that the non-author review of PR #17 found against the pattern checks (tuple and parenthesised assignments, a nested-bracket index, a file-level function with a storage parameter, a payout that writes `_balances` directly, a parenthesised delete); each compiles | `python3 TESTS/formal/results/fd772e2/d8-decomposition/faults.py SCRATCH` | Each fault makes the check exit 1, and the control (comments and whitespace only) passes. F1 to F9 also fail a pattern check (S1 to S4); B1 to B8 fail only S0, the hash pin |
| `negative/` | Negative control for lemma C: the recipient is an arbitrary address (`FocusCreditNegSpec.sol.txt`) | the file copied into `TESTS/formal/`, 120 s | exit 1. Counterexample in 29 s: a credit to `0x01` on an empty order |
| `settle-lemma/` | Attempt that did not converge: `_settle` called exactly as the two entries call it, from any state, with no guard (`FocusSettleLemmaSpec.sol.txt`) | the file copied into `TESTS/formal/`, 600 s | exit 3. Both unknown at the time limit |

## What this shows

The decomposition argues D8 for both entries, within the model, for every input and start state the model admits. Its parts are a CHC lemma, a structural check based on patterns with the reachable code pinned by hash, and a composition step that is human reasoning. It is not a CHC proof of the whole function. `SpecTimeoutPayouts` line 241 is still reported unknown by CHC, and `formal.yml` lists it as unknown.

## Assumptions

D8 is defined by the outside-party counter, so it only observes credits made through `_credit`. A payment that wrote `_balances` directly (B7) would not count, and the whole-function CHC assert would miss it too. The pinned code pays only through `_credit`. S0 fails on any change to that code, and then someone must read the argument against the new code again, rerun `faults.py` and lemma C, and update `PIN`.

The proof assumes the same model and abstractions as the other CHC proofs, together with what the check reads from the code structure:
- the call graph is built from internal calls and modifiers, as in `check_pool_frame.py`;
- storage writes are found by pattern;
- storage pointers and assembly are rejected.
