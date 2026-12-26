<!-- Derived from SPEC/zh/issue29.md on the local d70448d7 baseline. -->
# TEST NESP 29 · Local verification

[Candidate rules](../../SPEC/zh/issue29.md) · [English summary](../../SPEC/en/issue29.md) · [State machine](../../SPEC/commons/state-29.md) · [Symbolic checks and assumptions](proof/TESTProof29.md)

From the repository root with Bash, local pinned libraries at lib/forge-std and lib/openzeppelin-contracts, Forge 1.10.1, solc-0.8.24, solc-0.8.31, Python 3.10+ with z3-solver 4.13.3 and Z3 CLI 4.13.3 on PATH:

```sh
bash TESTS/issue29/TEST-run.sh
```

Use a clean environment. The wrapper creates a fresh source copy and HOME under cache/issue29. It requires no wallet, signing, environment file, broadcast, RPC or remote CI. It writes the truth table into that copy and records separate logs, compiler artifacts, ABI and proof inputs. The standalone comparison script expects a sibling TEST-25-baseline.csv or the original fixed checkout. The wrapper provides that CSV from the committed baseline and verifies its digest.

The 19 matrix cases recompute permission masks and digests of all allowed kernel outputs against the independently written reference. The 62,640 cells use representative amounts, not all possible histories. Integration scenarios cover both assets, collisions, role checks, clocks, ordinary rollback and same-wallet credits. The legacy selection contains 108 ordinary tests from nine files. It excludes deployment, public journeys, attack scenarios, replayed callbacks and unrelated historical tooling. It does not replace an existing release gate.

The symbolic checks operate on the real pure Solidity library via a restricted compiler-AST translator. Structural checks bind adapter statements to those rules. ERC-20 behavior, external calls, aggregate custody across all tokens and complete bytecode correctness are not universally proved. Historical #25 proofs and coverage never count as new results.

## TEST release candidate and local checks

This local candidate adds a private, dispatch-only Base Sepolia workflow. Existing deployments and their state remain separate. The workflow requires a reviewed merge, matching CI artifacts, the historical Formal and rehearsal evidence, registered predecessor acceptance and a reviewed state revision. Until those checks and the public coverage rule are resolved, keep the release closed. A green local test does not permit deployment.

Run from a clean offline checkout with pinned dependencies and an empty Forge output directory. Use a new output directory on every run.

```sh
forge build --offline
forge test --offline
python3 -IB TESTS/issue29/proof/TESTLedgerProof.py
python3 -B TESTS/issue29/public/TESTCheck.test.py
python3 -B TESTS/issue29/public/TESTGuards.test.py
python3 -B TESTS/issue29/public/TESTJourney.test.py
python3 -B TESTS/issue29/public/TESTLocal.py --artifacts out --out cache/TEST-local29
python3 -B TESTS/issue29/TESTPublicReplayLedger.py cache/TEST-local29/TEST-replay.json --index cache/TEST-local29/TEST-index.csv
```

[Ledger proof scope](proof/TESTLedgerProof.md) describes the model of the outer ledger. The historical 307 proofs apply to the earlier core. Only an independent check of the current release can establish public acceptance.

The main TEST contract may be shared only after the exact final snapshot is fixed. Governance exercises use a second isolated instance. No unrelated orders or claims may change the measured balances before that snapshot. The fee validator permits one fixed nonzero beneficiary at 10 bps. Explicitly validate the order rate and recipient on both sides. A zero recipient or zero rate is a fee-free order.

The extra creation check must end with TESTVerified(4), zero value, no code and no receipt logs. Any other failure blocks the run. Preserve actual receipts, the zero-sender historical read and the synthetic far-future timestamp case separately. The strict receipt-only criterion remains active. Interrupted state with an unresolved nonce or funding intent requires reconciliation before any subsequent attempt. The TEST funding recipient is separate from the fee beneficiary.
