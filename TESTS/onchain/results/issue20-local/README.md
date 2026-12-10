# Issue #20 local verification (not public-chain acceptance)

Pre-commit working tree based on main 7563208; NESPCore runtime SHA-256
`5feaf6c353f5…` (full value is in the replay build metadata). Public candidate
identity will be the final merged commit and CI manifest, not this base SHA.

- Root Foundry: 301 passed, zero failed/skipped. The stateful invariant campaign
  includes zero-contractor creation, replacement and clearing, retains original
  money assertions and checks immutable client/asset and the frozen contractor.
- `issue20-reh2`: fresh local Anvil 31337; parts a/b/c passed, 346 replay steps,
  288 protocol transactions including 110 expected mined reverts. Core coverage
  lines/statements/branches/functions is 100% in each column.
- `bs-202612101553-7563208`: **disposable loopback Anvil**, chain id 84532,
  `rehearsal=true`, no public transactions or state pushes. Same pipeline driver
  reached done/done, 347 replay steps, 289 protocol transactions, 110 expected
  reverts; core and total four-column replay coverage are 100%. Its label/base
  commit is not a reviewed release. Both 24h pause locks and the remaining local
  phase-3 window were accelerated locally. This proves no real public waiting.
- `budget.json` measures 294 outbound transactions before final sweeps: five
  deployment transactions, five funding transfers and 284 role transactions.
  Deployment gas is 4,064,055. New public gas, balances and pending nonces must
  still be checked after old #13 finishes; no test coins are reserved early.
- The two changed feature recipes ran on separate fresh local Anvils and passed;
  their evidence directories were retained and their own nodes cleaned up.
- Independent access-control harness: 9 passed. Reentrancy harness: 10 passed,
  including an authorized token-client callback. Root tests assert ErrReentrant
  exactly. Source guard/CEI checks passed. **Local TLC did not run: Java is
  absent.** The final CI explicitly requires Java and both independent checkers,
  including the bounded TLC model. Historical TLC output is not reused here.
- Python resume/release guards: 13 + 7 passed; model extraction, pool frame,
  settle-party structure, complete local proof/AST footprint checks passed.
  See `TESTS/formal/results/issue20` for supplementary solver logs and limits.

`TESTS/onchain/runs/local-issue20-*.json` are replayable local evidence, not new
Base Sepolia receipts. Existing #13 remains on original addresses and source.
Its historical replay archive is byte-identical to 7563208. Public #20 deployment,
two real timelocks, public receipt audit/replay, funds/governance reconciliation
and final non-author acceptance remain outstanding. Whole-model D8/P5 unknowns
are not resolved by coverage, structural checks or these local solver results.
