# Issue #20 focused evidence for candidate ca870d2

This branch contains evidence only. It is not a new deployment candidate and
must not replace candidate `ca870d2225765e97dea0ba8f793d43c30c1e8b4c`.
The actual PR test merge is `41ed3e7c33130bf31e7505bfbca3c7cfe44f570e`;
both have tree `69d5306e2766fc49ad11e9484816613919d1406f` before these evidence files.

The final CI matrix remains **218 safe, 24 unknown, 0 counterexamples/errors**
across 28 query contracts, counting repeated properties. Every native result and
solver log is under `native-ci/`; `native-ci-summary.json` lists the unknown
locations. None of those raw results is relabelled by this supplement.

| Focused query | Original property | Safe | Unknown | Counterexamples/errors | Time |
|---|---|---:|---:|---:|---:|
| SpecPartyPermissionsFocused | D6: approveReceipt only client, DirectCreateSpec.sol:153 | 1 | 0 | 0 | 14 s |
| SpecLedgerTimeoutConservationFocused | timeoutSettle P1, EscrowLedgerSpec.sol:356 | 1 | 0 | 0 | 32 s |

solc 0.8.31, z3 4.13.3 via the repository shim, 600000 ms/query, two local
queries at most. Host load before launch was 0.36/0.40/0.42. The original models,
proof bodies, assertion/input coverage and reviewed candidate are unchanged.

The D6 copy retains the complete original source, environments and all
SpecPartyPermissions function bodies/calls. It renames that target contract and
replaces its fourteen other assertion statements with empty blocks, keeping the
exact D6 assertion. The ledger copy inherits the unchanged EscrowLedgerHarness
and retains the complete proveTimeoutSettle inputs/body/calls, replacing only
its eight other assertion statements with empty blocks. No require, amount
bound, party restriction, token case or state assumption is added.

Removing assertions can admit more execution paths and more committed states;
it cannot remove an execution admitted by the original. Thus a safe kept
assertion covers the original assertion. This implication and the source-copy
comparison are explicit reasoning, not an automatic whole-model equivalence
proof. The focused results prove only these two properties, not every unknown.
The nonce-zero and finite-TLC limits in the candidate's README still apply.

The first generated copies used unsupported empty statements. Compilation
failed before solving; those errors are retained separately. They were changed
only to empty blocks before the successful runs. Human-readable logs trim
trailing whitespace; source snapshots and fingerprints are exact.

To reproduce from this evidence branch, install the same solc/z3 tooling and run:

```sh
SOLC=/path/to/solc-0.8.31 python3 TESTS/formal/results/ca870d2-focused/reproduce.py
```

The script checks fingerprints, refuses to overwrite an existing scratch
source, runs each query, and removes only the unchanged scratch files it created.
It sends no transactions and reads no wallet configuration.

Final PR evidence: https://github.com/lexobe/nesp/issues/20#issuecomment-7594061112
CI: https://github.com/lexobe/nesp/actions/runs/48595401039
Formal: https://github.com/lexobe/nesp/actions/runs/48595400667
Rehearsal: https://github.com/lexobe/nesp/actions/runs/48595400801
