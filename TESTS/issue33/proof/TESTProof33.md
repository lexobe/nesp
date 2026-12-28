# TEST NESP 33 · Local proof review

The executable rule sheet is [issue33](../../../SPEC/en/issue33.md). This check concerns new orders only. Run it from the repository root with the pinned OpenZeppelin dependency, Python 3.10+ and z3-solver 4.13.3, the z3 CLI 4.13.3 and solc-0.8.31 on PATH. The optional SOLC and Z3 variables select the executables. The compiler front end here is 0.8.31. Release build evidence for 0.8.24 is separate.

```sh
python3 -IB TESTS/issue33/proof/TESTProof33.py
```

Each invocation creates a fresh cache/proof33 directory with source copies, solc AST, input and tool hashes, queried formulas and their pinned expectations, solver outputs and exit codes, assertion locations, native compiler diagnostics, summary.json and SHA256SUMS. Verify the manifest from inside that run with `shasum -a 256 -c SHA256SUMS`. Use a single completed batch. Every individual query and native assertion has a 120000 ms budget. Exit 0 requires the planned results. Exit 1 flags errors or unexpected findings. Exit 3 reports unresolved obligations in an otherwise matching run.

## What is checked

| Layer | Evidence and limits |
|---|---|
| Native solc CHC with Z3 | TESTSafety33.sol.in imports the exact library. Twelve assertions cover deadline equality, guards and joint acceptance outputs. Native targets here are assertions only. |
| solc AST and direct Z3 | TESTModel33 adapts the existing TESTAst29 scalar interpreter to the new structures and checked compound writes. It interprets the actual three pure functions. Unknown syntax fails. Independent per-action predicates cover all uint8 selectors and actors, including removed actions. Clock arithmetic covers unsigned inputs and uses mathematical integers for the reference late deadline. Every permitted action has a satisfiable witness. Each transition checks outputs, bounds and both conservation equations at an arbitrary asset, including identical assets. Price and bond can independently span uint256. The validated effective fee is at most 10000 bps. The claim uses the mathematical floor of gross times rate divided by 10000. |
| Adapter structure | TESTShell33 checks compiler declaration links, normalized source statements and field writes for the action routes, two clocks, offer lifecycle, revision, order effects, postings, payments and selected guards. These checks tie model assumptions to the reviewed source. They are structural, without general control-flow or alias analysis. |
| Proposal and time model | Non-reused revisions, invalidation, rollback, independent rights, supersession and revocation races, unchanged clocks during negotiation, exclusive expiry paths and terminal immutability. These are one-step induction arguments and paired interleavings over the interpreted guard with a mathematical projection of successful adapter writes. The actual order commitment is modeled as exact equality of relevant fields. Other orders use distinct IDs. A failed call restores state. A revision at uint256 maximum cannot advance under checked arithmetic. The model has no claim of liveness at exhaustion. |
| Custody model | An arbitrary asset row, order and credit recipient are quantified. Two source partitions feed five ordered credit postings and two possible pool postings, including shared assets and overlapping recipients. The invariant is cash equal to held funds plus aggregate credits, donated, locked and extra funds. Distinct-order effects and prior credit are preserved. A finite-map update changes its sum by the new slot minus the old slot. Existing intake and global-step formulas from TESTLedgerProof.py are rerun with new obligations for this accounting boundary. No earlier results are inherited. |

The projected arithmetic assumes exact asset receipts and debits, transactional EVM rollback, accurate calls and the stated hash comparison abstraction. It does not prove arbitrary token behavior, compiler or bytecode correctness, digest security, complete adapter equivalence, eventual execution, actual delivery or bargaining fairness. The native assertions and the AST checks overlap. Do not add their counts as unique properties.

## Results and controls

The local campaign checks 58 universal obligations by requiring unsatisfiability of their negations, 47 satisfiable witnesses and 13 deliberate negative controls. Controls expose modeled boundary errors such as deadline equality assigned to the old window, self-acceptance, fee on all escrow, omitted compensation, wrong credit overwrite, changed unrelated order, ignored revision, wrong content or domain, and keeping a debit after a failed transfer. Controls operate on formulas only. See results.jsonl and the .stdout files for the corresponding models. A witness is a valid symbolic input under the stated assumptions, without guaranteeing reachability from an actual deployment.
