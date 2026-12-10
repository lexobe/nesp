# Issue #20 local supplementary results

These are pre-commit runs of the exact proof inputs in `source-sha256.json`,
based on main `7563208`. They do not describe the old public deployment.
solc 0.8.31, z3 4.13.3 via the repository's ctypes shim, 600000 ms/query.

| Contract | Safe | Unknown | Counterexamples | Errors | Seconds |
|---|---:|---:|---:|---:|---:|
| SpecContractorAssignment | 15 | 0 | 0 | 0 | 92 |
| SpecLedgerSetContractor | 15 | 0 | 0 | 0 | 291 |
| SpecLocalTimeout | 2 | 0 | 0 | 0 | 13.49 |
| SpecLocalForfeit | 9 | 0 | 0 | 0 | 19.85 |
| SpecNegativeTimeout (mutant) | 0 | 0 | 1 | 0 | 604.72 |
| SpecNegativeForfeit (mutant) | 0 | 0 | 1 | 0 | 7.61 |

Commands:

```sh
SOLC=/path/to/solc-0.8.31 SMT_TIMEOUT_MS=600000 OUT_DIR=out/issue20-new-proofs \
  TESTS/formal/run-smtchecker.sh SpecContractorAssignment SpecLedgerSetContractor
SOLC=/path/to/solc-0.8.31 python3 TESTS/formal/reproduce_local_state.py --out out/issue20-local-state
```

The new setter proof covers arbitrary initialized orders, clients and selected
wallets, unchanged remaining fields, counters and money. The ledger proof keeps
both arbitrary-token pool assertions, original conservation and lifecycle
assertions. Zero contractor is intentionally allowed at creation; the obsolete
creation-nonzero assertion is removed, while self-dealing and nonzero-at-accept
remain required. No original D8 or P5 assertion or input domain is weakened.

These local-state supplementary results do **not** resolve the original whole-
model unknowns. The transfer to the original harness still needs the documented
state projection argument. Fingerprints, exact initializer/body checks and AST
storage footprints are structural checks, not an automated equivalence proof.
The historical sync commit `fd772e2` and historical result counts remain intact.
The final PR CI runs all 28 query contracts with native pinned z3; its results
and the non-author conclusion must be recorded separately.

Nonce scope: SpecLedgerSetContractor has no arbitrary nonce initializer; its
nonce assertion proves preservation from the zero initial nonce states reachable
in that local harness. It is not a CHC proof for arbitrary initial nonces. The
general statement follows separately from the setter's code frame (its only
order write is contractor, and the lock modifier writes only _locked; neither
writes nonces). Ordinary initialized orders have not consumed a settlement nonce.
Do not combine that source argument, zero-initial-state query, and runtime tests
into an asserted arbitrary-state solver result.

Real intermediate failures were corrected before these final runs: the setter
ledger first lacked the `Order` import; the first full local journey read the
primary core while checking a core2 order in part b. The import and explicit
`check-order --to core2` fix were followed by fresh successful runs. No failed
public transaction or old public receipt is replaced by these local results.

Readable logs only trim trailing whitespace/extra EOF blank lines; raw logs remain in the local out directory.
