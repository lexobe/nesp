# Local arbitrary-state supplementary queries

These queries use the **unchanged full generated models** from base `7bc40bb` (the model content is still the `fd772e2` baseline). The new local specs are introduced by this PR, not claimed to exist at that base. `result.json` records their exact source hashes. No original spec, assert, model, contract or input partition is changed.

Solc 0.8.31, z3 4.13.3, 600000 ms per query. Date: 2026-12-10 UTC. `positive/` contains the final formatted-source runs: timeout D8 safe, D8-prime unknown (exit 3, 30 s); forfeit all nine safe (exit 0, 22 s). The earlier same-tokenized-source run took 32/23 s. Original whole-model unknown counts remain unchanged.

```bash
export SOLC=/path/to/solc-0.8.31
# Put z3 4.13.3 on PATH, or use the existing CHC z3shim with matching libz3.
python3 TESTS/formal/check_local_state.py
SMT_TIMEOUT_MS=600000 OUT_DIR=/tmp/local-state-positive TESTS/formal/run-smtchecker.sh SpecLocalTimeout SpecLocalForfeit
# Combined runner exits 3 because local timeout D8-prime is unknown; inspect each assertion.
python3 TESTS/formal/reproduce_local_state.py --out /tmp/local-state-reproduction
```

The reproduction script checks the synchronization/pinning/AST premises, preserves both original proof bodies and every assert, and runs both positive queries plus two concrete negative controls. It fails if timeout D8 itself is not proved, forfeit is not 9/9, or either negative does not yield a counterexample. It does not relabel the original whole-model results.

## Coverage transfer (human reasoning)

The complete argument is in `TESTS/formal/README.md`. For each original initial state, choose `initial` as that state's entire order and choose each balance/pool parameter as the corresponding value from that state. If addresses alias, choose equal values for aliased keys: the last write still restores the original value. The private lock is 1 throughout successful harness transactions; the original resets erase all relevant old ghosts. The original sender, clock and proof parameters remain unconstrained. The current pinned reachable code reads no other mapping entries. This is a state-projection argument, **not an automatic equivalence proof**. `check_local_state.py` checks the exact original proof body, initializer, signature, helper functions, source fingerprints and compiler-AST storage footprint; it guards premises, not the transfer theorem.

## Negative evidence

- `negative/d8-concrete-chc.txt`: mutate the contractor payout target to `msg.sender`. A concrete allowed Reviewing order has escrow 1, contractor 0x01, client 0x02, fee recipient 0x00, sender 0x03, fee zero and an expired review window. CHC gives a counterexample with `modelCreditsOutsideParties = 1` and the call trace. This is a concrete sensitivity control; the positive query has none of these restrictions.
- `negative/p5-concrete-chc.txt`: mutate the Lock pool index to address 0 rather than the order token. A concrete Lock forfeit of token 0x01 changes token 0x00's locked balance. CHC gives a counterexample. Again the positive query leaves both tokens and every amount arbitrary.
- `negative/p5-full-body-chc.txt` also finds a counterexample at the original locked-pool P5 predicate using the full arbitrary-state initializer and all nine asserts; `p5-full-body.sol.txt` is the exact tested source before formatting.
- Only the scratch model copies are mutated. Exact anchors and the concrete controls are in `reproduce_local_state.py`; the original generated models are never edited.

## Attempts with no new proof

- Deleting only unreachable internal functions preserved the selected contracts' optimized runtime bytes, with metadata hash omitted (`attempts/*runtime-equivalence.json`, including comparison to the original full spec). Nevertheless CHC at 300000 ms still gave timeout 1 safe/1 unknown and forfeit 7 safe/2 unknown. These are not counted as new proofs. Generate those scratch trees with `python3 TESTS/formal/results/7bc40bb/local-state/attempts/slice_attempt.py d8 /tmp/slice-d8` (or `p5`).
- A full arbitrary-state timeout mutant at 120000 ms left D8 unknown; see `attempts/d8-full-negative-unknown.txt`. The concrete control above does produce a counterexample.
- BMC attempts did not return a useful conclusion before termination; the final concrete negative BMC attempt hit a 90 s overall limit (exit 124). No BMC proof is credited.

The result applies within the existing model abstractions, including the `_credit` observer for D8, and depends on review of the state-projection argument. It is not a proof of the deployed system or a change of the baseline CHC statuses.
