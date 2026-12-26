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

This local candidate adds a private, dispatch-only Base Sepolia workflow. Existing deployments and their state remain separate. The workflow requires a reviewed merge, matching CI artifacts, the historical Formal and rehearsal evidence, registered predecessor acceptance and a reviewed state revision. The release requires all checks, including public verification of every reachable journey operation. A green local test does not permit deployment.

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

The extra creation check must end with TESTVerified(4), zero value, no code and no receipt logs. Any other failure blocks the run. Preserve actual receipts, the zero-sender historical read and the synthetic far-future timestamp case separately. Apply the scoped rule below both before funding and at the end of the public run. Interrupted state with an unresolved nonce or funding intent requires reconciliation before any subsequent attempt. The TEST funding recipient is separate from the fee beneficiary.

### TEST scoped decisions for this release

The user explicitly authorized NESP Manager t14 (Codex AI) to accept the existing independent final25 review (Codex AI) for the #25 predecessor. This is a single documented exception to human review, without a human signature, human audit or personal review claim. The [attestation](https://github.com/lexobe/nesp/issues/25#issuecomment-8087409498) binds the original evidence. Earlier records remain unchanged.

For #29, the user authorized joint acceptance with independent tests for exactly two boundary conditions of this source. The same TESTJoint predicate runs before allocation and at the end of public verification. Each of the three contracts must have full line, statement, branch and function coverage in the combined run. The 133 source and branch keys are pinned. The original receipt-only result, isolated tests, incremental zero-sender read and union remain separate. Statement counts come from Forge. LCOV provides the branch identities. The public run must also pass the two-source receipt audit, code and balance checks, historical reads and actual timelocks.

* Line 95 combines a busy-state check with a zero-sender check. A non-idle guard short-circuits the sender check. A synthetic zero sender exercises only the idle guard's right operand. A historical eth_call with a nonzero control is required from both providers. No signed zero-sender transaction or callback coverage is claimed.
* Line 289 rejects timestamps beyond the uint48 range. Only the isolated far-future test sets a synthetic timestamp of 281474976710656. Real governance time is never changed.

No other missing behavior can be covered by an exception. The decision does not change legacy coverage checks, fee rules, governance delays, production approvals or any deployed contract.

### TEST phase A and appended orders

The only signing stages are deploy, a, b and c. After a, the separate read-only freeze stage verifies the original 12 primary orders, secondary setup, historical reads, fees, governance, chain anchors and both providers. It seals a journal and report in the TEST-29-audit artifact. Recheck the exact successful freeze run and SHA-256 of TEST-freeze/TEST-early.json before b, c and the final audit. A coordinator must separately authorize access to the verified primary. No market write or withdrawal may precede that release. Keep the second core and all six NESP roles isolated.

The final audit accepts an empty market interval only when both sources find no primary events and every original end-state query, balance and liability matches. With appended activity, supply the exact compact public success JSON and its SHA-256. Never include transaction signatures or credentials. The finalThrough integer binds a finalized block covering throughBlock. The final check replays the entire original history, requires the original 21 primary global readings at their frozen height, and independently reconstructs all later primary events, registrations, deposits, payouts, fees, balances, delegated acceptances and clearing. Unknown events or missing transactions fail the run. Core governance, original orders, signer balances, the second core and both timelocks retain their original checks. At both heights the positive control must return the independently established next ID.

CI exercises the frozen prefix, an empty interval and a synthetic registered order with a seller self-call, token bond, settlement and withdrawal. The fixture keeps the two opening wei separate from the ten new fee wei. It also checks the frozen listing hash vector, implementation slot, incorrect intervals, missing transactions, unregistered orders and residual permissions. Synthetic checks cannot authorize live access.

### TEST two separate acceptance checks

The frozen Ravenport 44aa543 helper compares the hash of 28 ABI words. These include the chain, proxy, NESP core, order ID, all 21 pre-acceptance order fields, the registered buyer registry and ID, and the seller identity owner. The inner NESP call compares 24 words covering the chain, core, ID and order. Never substitute one digest for the other.

Use a separate block for acceptance relative to all other joint actions. Confirm registration, assignment, delegation and any approval in earlier blocks, then wait for the acceptance receipt before later actions. Unrelated transactions in the same block are permitted. The verifier checks the parent hash, the exact order at both heights, ownership at both heights, listing consistency, registration, bond allowance when applicable and the independently reconstructed events. Refuse ambiguous histories.

The private TEST-capture.json is an unsigned local fork fixture for CI only. It contains a successful local ETH bond acceptance with a simulated delegation marker. It is not evidence of a public type 4 authorization. TESTCapture.test.py binds the original fixture digest, replays its actual input and checks both incorrect digest substitutions. TESTInterval.test.py separately covers a synthetic token bond, historical mismatches and the two same-block cases. Keep this private fixture out of any public export.

### TEST release identity after merge

The release verifier requires the merged PR number and retained PR head ref, the exact base and head in order on both merge commits, and one identical tree. CI and rehearsal must identify the same test merge, as must all 31 native reports. The real main build must identify the resulting main commit. The workflow IDs, event, repository IDs, branch, revision, attempt, time window, job inventory, required steps, artifacts and their contents are all checked separately. Ambiguous runs or conflicting links fail.

For PR 30, the three Actions records originally included a PR relation. After merge, both the list response and the direct run response contained explicit empty arrays. The fixture TEST-PR30.json contains selected fields from those records and both merge commits. An empty relation does not establish identity. Only the complete independent checks above can establish it. Any nonempty relation must uniquely match the same PR and both sides. Missing or malformed fields fail. The human-review exception applies only to the previously recorded issue 25 acceptance. No signing, coverage, timing or funding rule changes here.

### TEST bounded archive transport

The GET reader uses the existing GitHub CLI and repository identity. Each metadata request has at most three attempts within 95 seconds. ZIP requests have a shared 300-second limit per artifact. Archives above 256 KiB through 8 MiB use consecutive 65,536-byte ranges. Each range allows at most three attempts, with 2 and 6 second backoffs. Partial attempts are discarded. Only a complete HTTP 206 response with exact start, end, total, byte count, encoding and consistent entity tag is appended. Range requests returning 200 fail. A failed response with a visible conflicting header cannot be retried as a transport error. Authorization, trust, identity, hash, CRC and semantic errors stop the check. No write operation is retried by this reader.

The read-only transport stage verifies the exact #31 rehearsal artifact 17903403439, 530632 bytes, SHA-256 84b6a4091bf0706d49ce95229bc5041d4a21c1372e7b509411876db1186de2ef. The two jobs use the same isolated CI and testnet runners as normal work but have no signing environment. Each independently checks historical Base Sepolia reads and a fresh preview, and separately runs the full gate for the current release. Reports are diagnostic only. The real stages must fetch and verify their own complete evidence. Never print a signed redirect URL or authorization header.
