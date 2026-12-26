# TEST #29 · Custody and aggregate credits

[TESTLedgerProof.py](TESTLedgerProof.py) checks a mathematical model of the accounting adapter. It adds a separate induction step to the [pure rule checks](TESTProof29.md). Its scope ends at the contract's accounting boundary. It makes no claim of whole-program equivalence, bytecode verification, public-chain execution or solc CHC coverage.

## Reproduce offline

From the repository root, use the pinned OpenZeppelin sources, Python 3.10 or newer with z3-solver 4.13.3, Z3 CLI 4.13.3 and solc 0.8.31. The optional environment variables `Z3` and `SOLC` select the executables.

```sh
python3 -IB TESTS/issue29/proof/TESTLedgerProof.py
```

Each run writes a fresh directory under `cache/issue29/ledger-proof/`. The script records the source copies and hashes, compiler AST, adapter bindings, tool identities and a plan of all query hashes before solving. Each query has a 120000 ms timeout and separate SMT input, stdout, stderr, exit status and elapsed time. Check `receipts.jsonl`, `exit` and `SHA256SUMS`. Only a complete matching batch exits 0. A failed check or tool error exits 1. A batch with only undecided obligations outstanding exits 3.

| Query family | Required result | Scope |
|---|---:|---|
| `partition-00` through `partition-19` | 20 unsat | Separate price and collateral equations for each permitted action |
| Intake | 3 unsat | Exact receipt, invalid receipt and failed call rollback |
| Postings | 6 unsat | Custody, unaffected orders, credits, pools, capacity and a second order |
| Initial state and external inflows | 4 unsat | Initial surplus, fresh slot, untouched unissued slots and extra assets |
| Personal and governance withdrawals | 6 unsat | Debit, frame, no repeat without a new credit, governance guard and rollback |
| `live-*` | 38 sat | One model per action plus 18 additional consistency witnesses |
| `control-*` | 6 sat | Counterexamples to deliberately incorrect accounting rules |

An unsatisfiable query rules out a violation under the stated assumptions. A satisfiable witness shows that its symbolic constraints can hold. It need not be a full reachable EVM history. The controls alter only the mathematical model. They cover overwriting prior credit, losing a second forfeiture, choosing the wrong pool, counting surplus as credit, and retaining a personal or donation debit after failed payment.

## Induction across orders and assets

Fix any asset `a`, including ETH at the zero address. At completed call boundaries require

```text
balance[a] = held[a] + credits[a] + donated[a] + locked[a] + surplus[a]
held[a]    = sum over orders of ([P=a] E + [G=a] Q)
credits[a] = sum over recipients of withdrawable[a, recipient]
```

All five components are nonnegative. In an initialized order, quoted collateral is excluded until received. An unissued slot has no holding. On deployment the liabilities are zero. Any pre-existing balance is surplus. We assume fresh sequential IDs and the zero-initialized Solidity maps. The fresh-slot checks use successful checked increments. A combined create and deposit composes fresh allocation with action 0.

The induction uses finite support. Every finite history touches finitely many keys. Replacing one slot changes its sum by the new value minus the old value. The model uses this identity for ghost totals, a symbolic array of order holdings and a symbolic recipient array for the selected asset. The sum identity and the lift from one arbitrary asset row to the complete family of maps are mathematical reasoning. The solver verifies the individual updates. The other orders enter the step as an arbitrary nonnegative sum. The key of any other order or recipient is arbitrary.

For a successful action, the separate source equations are

```text
E + price received = new E + buyer refund + seller proceeds + fee + price forfeiture
Q + bond received  = new Q + returned principal + bond forfeiture
```

The library supplies these amounts. The outer model admits any nonnegative split satisfying both equations and valid beneficiary constraints. It applies four additions sequentially to the current credit row. Fees can coincide with proceeds or refunds, and returned principal can share their asset and recipient. The final value at an arbitrary address must equal its former value plus precisely its matching components. The two forfeitures increment the selected pool independently, including when the two assets coincide. Locked balances never fund a withdrawal.

For example, the same-payee witness starts with 8 credited units, adds 90 proceeds, 10 fees and 20 returned principal, and reaches 128. A second order releases 30 more units to that address, reaching 158. The cross-order check also considers distinct recipients and assets. It compares the two posting orders with no intervening withdrawal, provided the second credit is backed by other holdings in the chosen asset. It does not commute arbitrary order actions.

The equations use unbounded integers. Individual successful monetary inputs fit uint256. Custody before and after a receipt must fit uint256. Given the invariant and these constraints, the solver checks that each credit prefix, the aggregate, remaining holdings and the pool balances fit too. There is no bound on cumulative historical deposits.

## Withdrawals, failures and surplus

A personal withdrawal debits that caller's full positive credit before payment. A successful debit leaves zero for that caller and asset. Other credits and both pools are unchanged. Governance may debit only a positive amount within the donation pool. The payout recipient need not be governance. Direct ETH receipts and independent positive asset inflows add surplus without allocating a credit. An ETH payment to the core itself releases a liability into surplus while leaving custody unchanged. A standard positive token self-transfer cannot meet the required debit.

Failure is modeled at the transaction boundary. EVM rollback of tentative storage, transfers and nested actions on revert is a premise. The rollback obligations check that projecting the discarded state restores each modeled component. They do not prove EVM semantics. Gas and sender nonces are outside the invariant.

## Source binding and trust boundary

The script pins the full source bytes of [TESTNESP29.sol](../../../CONTRACTS/issue29/TESTNESP29.sol) and [TESTRules29.sol](../../../CONTRACTS/issue29/TESTRules29.sol). A change requires review and rebinding. It recompiles the AST and reuses `TESTAst29.py` for the pure permission and transition expressions. It reuses `TESTBinding29.py` for routing, funding and posting order. Additional structural checks cover fresh allocation, modifier guards, balance checks, debit-before-payment, the empty receive body and direct writes to the credit, pool and ID roots. The outer transition equations are hand-modeled. Structural checks are narrower than translation of every Solidity statement.

The proof assumes the legal input shapes used by the pure checks, immutable asset tags for an issued order, the indicated storage layout and aliasing, accurate balance observations, exact successful changes in custody, and no unrelated changes to other asset balances. Incoming token checks model the observed delta. Outgoing token completion abstracts successful transfer and the exact debit check. Independent positive receipts may be represented as separate surplus increments. The model assumes atomic calls with no other simultaneous writes to the ledger. It gives no guarantee of token honesty, recipient-side amounts, liveness, future liquidity, behavior under rebases or callbacks, or network finality. The original pure checks, integration runs, and independent audit remain separate evidence.
