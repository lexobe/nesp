# D8 by decomposition

D8 says that a settlement through `approveReceipt` or `timeoutSettle` credits only the order's client, contractor and feeRecipient (`modelCreditsOutsideParties == 0`, `DirectCreateSpec.sol` lines 231 and 241). CHC proves it for `approveReceipt` at 600 s. For `timeoutSettle` it stays unknown at every budget tried, up to 7200 s (see `../direct-7200s/`, `../focus-timeout-d8/`).

The files here prove D8 for both entries in two parts that leave out the fee arithmetic of `_settle`. The argument is in the header of `TESTS/formal/check_settle_parties.py`.

- Model, D8 spec and contract code are the ones at `fd772e2`, unchanged.
- Toolchain: solc 0.8.31 and z3 4.13.3 through the z3shim, 600 s per query, on the same 2-core host.
- Date: 2026-12-10 (Asia/Shanghai).

| Path | What | Command | Result |
|---|---|---|---|
| `lemma-c/` | Lemma C, the three contracts of `TESTS/formal/SettlePartiesSpec.sol`: from any state, a credit to `_orders[orderId].contractor`, `.feeRecipient` or `.client` adds nothing to `modelCreditsOutsideParties` | `SMT_TIMEOUT_MS=600000 TESTS/formal/run-smtchecker.sh 'SpecCreditLemma*'` | exit 0. Each assert proved, in 12 to 13 s |
| `check.txt` | Structural part S (S1 to S4) on the model and `DirectCreateSpec.sol` | `python3 TESTS/formal/check_settle_parties.py` | exit 0 |
| `faults.txt`, `faults.py` | Nine faults, each applied to a scratch copy of the model or the spec | `python3 TESTS/formal/results/fd772e2/d8-decomposition/faults.py SCRATCH` | Each fault makes the check exit 1. The faults: a credit to `msg.sender`, `_settle` rewriting the contractor, a weaker recorder condition, `_credit` reassigning `to`, a second writer of the counter, a storage pointer, a credit to another order, the spec clearing the counter, and a whole-order assignment |
| `negative/` | Negative control for lemma C: the recipient is an arbitrary address (`FocusCreditNegSpec.sol.txt`) | the file copied into `TESTS/formal/`, 120 s | exit 1. Counterexample in 29 s: a credit to `0x01` on an empty order |
| `settle-lemma/` | Attempt that did not converge: `_settle` called exactly as the two entries call it, from any state, with no guard (`FocusSettleLemmaSpec.sol.txt`) | the file copied into `TESTS/formal/`, 600 s | exit 3. Both unknown at the time limit |

## What this shows

The decomposition proves D8 for both entries for every input and start state that the CHC model admits. It does not prove D8 by CHC on the whole function. `SpecTimeoutPayouts` line 241 is still reported unknown by CHC, and `formal.yml` lists it as unknown.

## Assumptions

The proof assumes the same model and abstractions as the other CHC proofs, together with what the check reads from the code structure:
- the call graph is built from internal calls and modifiers, as in `check_pool_frame.py`;
- storage writes are found by pattern;
- storage pointers and assembly are rejected.
