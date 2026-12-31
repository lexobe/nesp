# TEST NESP 36 · Incremental proof review

## Reproduce offline

Use Python 3.10 or newer with z3-solver 4.13.3.0, the checked-out OpenZeppelin dependency and solc-0.8.31 on PATH. SOLC can select the same compiler by absolute path. From the repository root run

```sh
python3 -IB TESTS/issue36/proof/TESTProof36.py
```

The entry point locates its sources relative to itself. It prints source and matrix hashes, tool versions, individual query hashes, expected and actual outcomes, models for SAT results, and a final count. A nonmatching outcome, malformed inventory, source binding failure or tool exception fails the run. An otherwise complete run with an unknown returns 3. A pass requires all 105 expected outcomes in one run. No node, signing service or network is involved.

## Evidence by layer

| Check | Scope |
|---|---|
| Permission matrix | A separate phase-first reconstruction checks 26 action rows against nine windows each in [TEST-permissions.csv](../TEST-permissions.csv), including the four retired actions and the separate retry. It also checks the 26 pause conditions. These 234 cells are role summaries. Additional guard text needs separate review. |
| Unchanged kernel | The existing scalar AST interpreter is applied afresh to the compiler output of TESTRules33. It checks the library clock, permission relation, unsigned arithmetic, terminal immutability and the 20 ordinary action transitions, including the gross-price fee and both partitions. The library still contains its former selector 2, which has no public route here. Its individual transition and witness are excluded. |
| Adapter | The compiler statement comparison binds 47 common functions and modifiers to v33, checks the changed or added routines and the absence of the old setter and lock pool, and verifies switch ordering, proposal invalidation, both source keys, the hard-coded sink, gas admission, child-only delivery and both balance checks. These are structural checks. |
| Switch relation | A separate projection of the guarded writes checks the effective-phase rule against the stored-stage rule, including pause, the late choice and expiry equality. Switching first changes policy, clears an offer and advances the revision while preserving the available late or public exit. Closing first prevents switching. A prior snapshot cannot authorize a later acceptance. The model assumes exact package comparison, an existing order and an incrementable revision. |
| Custody | For any selected asset, the pre-state cash equals held funds plus outstanding credits, donations, pending burn and surplus. Actual source postings update an arbitrary beneficiary with all matching legs, including overlaps. Cash after the step plus cumulative sent equals cash before plus cumulative sent before plus receipts. A successful delivery decreases cash and increases historical sent by the same amount. A failed delivery leaves cash backing only the undelivered liability. Historical sent measures verified transfers, never token supply or the current balance at the sink. |
| Retry and failure | Order, asset and side form the logical key. A successful retry consumes exactly that pending entry once. A failed attempt leaves it unchanged. Even a same-token second leg has an independent key. The child must succeed and exhibit exact opposite balance changes. A code-bearing token may return either an empty result or a true word. The model includes reverting calls, bad reads, malformed or false results, wrong deltas and exhausted child gas. Complete isolation of failed child writes is an EVM assumption. |

The accounting argument uses mathematical integers with Solidity bounds on balances and individual amounts. It assumes a valid previous partition, exact receipts, accurate reported balances and sufficient capacity. Historical aggregates need not fit one word. A completed withdrawal is already outside current credits and custody. The existing withdrawal and governance logic is checked for source consistency. Separate regression and EVM coverage are required for actual transfers and callbacks.

Gas admission is a conditional inequality. For one or two legs, reserve 240000 gas per attempted leg and 60000 for other work. Given the assumed overhead bound the first leg cannot consume the second leg's budget. The model does not prove instruction costs, gas forwarding, arbitrary token behavior or eventual successful delivery. A caller with insufficient outer gas can fail before delivery begins. An incompatible asset may remain pending indefinitely.

## Measured result

The local campaign on 2ae9d135 (source SHA-256 prefix) returned 43 UNSAT proof obligations, 49 SAT witnesses and 13 SAT sensitivity controls. There were no unknowns, unexpected results or tool errors. Controls cover examples including omission of compensation, reuse of a leg, aliasing of sides, wrong policy, pending counted as sent, ignored child rollback and omitted gas reserve. An earlier matrix comparison rejected a wording change from “both” to “either party”. The final comparison matches the reviewed text exactly. Assertions use direct Z3 formulas, including compiler-AST projections. No native CHC, complete bytecode proof, hosted run, token guarantee or deployment is claimed by this report.
