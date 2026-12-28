# TEST 33 · Permission comparison and finite kernel checks

The [candidate rules](../../../SPEC/en/issue33.md) and the [historical 29 sheet](../../../SPEC/en/issue29.md) use separate order versions. This directory checks the order decision functions locally. It has no account, network or service dependencies.

## Reproduce from the project root

Use Python 3.10+, Forge 1.10.1 and solc 0.8.24 on PATH under the command name `solc-0.8.24`.

```sh
m=TESTS/issue33/matrix
python3 -IB "$m/TESTMatrix33.py"
python3 -IB "$m/TESTControls33.py"
# Optional full CSVs with one row per observation
python3 -IB "$m/TESTMatrix33.py" --cells > candidate-cells.csv
python3 -IB "$m/TESTMatrix33.py" --legacy-cells > historical-projection.csv
```

The first command recalculates the two independent encodings and compares the generated CSV and Solidity vectors to the committed files. Only an explicit `--write` refreshes those two files. The second command checks the unmodified library and test in an empty project. It also builds five separate incorrect library copies and requires each specified mismatch to fail in the expected test. This detects an inclusive old deadline, maker self-acceptance, missing compensation, incorrect fee arithmetic and a spurious matching requirement on dispute. The assembler refuses a changed substitution site. Review a source edit before updating the control.

## Reading TEST-permissions.csv

Each row maps a semantic request. An empty ID means no such action. A phase column lists roles with at least one legal witness for that request. B denotes the buyer, S the current designated seller and O any other caller. A dash in a phase column means no witness. A dash in a guard column means no extra guard listed. The actor list and the stated guards apply together. "Open" denotes unpaused inflows. Ordinary transfer, role, clock and argument validations in the public contract still apply.

I is pending. X, V and D are the three active windows. X= starts the late buyer choice. Y samples its last second. H= begins the public missed-delivery exit. V= and D= begin public review and dispute outcomes. The plus sign samples the following second. Historical W is the waiting period with W= and W+ due. C, L, F and M denote closed states. As an extra comparator the candidate digest suite checks X+ one second after the delivery deadline.

The final seven columns count historical samples. The first four partition the 62,640 inputs by the permission pair. Among both-allowed inputs, money compares each inflow, residual, refund, payout, fee, returned principal, compensation and forfeiture separately. Stage compares the resulting stored stage. Grant counts old results with immediate seller collection permission. An unchanged amount need not imply a preserved future right.

- 3,106 both allowed, 59,212 neither, 322 lost, zero gained on mapped legacy inputs. New requests have blank counts and separate candidate witnesses.
- The 322 losses comprise 168 seller exits, 72 grant collections and 82 W-only actions. The old seller exit and price reduction to zero were distinct actions. Full price return remains possible for positive E, with a different result in all 144 common samples. The candidate stays active.
- Zero common samples differ in immediate money allocation. In 414 the previous grant is created or preserved only in the old version. A top-up still increases exposure to an agreed default.
- The old `matches` bit is normalized to a valid or invalid input for each version. Exact required fields differ as shown in the guard columns. A before/after request with the same raw calldata is outside this projection. Partial requests of one unit apply only if that leaves a positive balance. Whole returns use the distinct full-return row.

The baseline uses the pinned #29 reverse oracle and its original 19 samples, 3 actors, E from 0, 1, 2, 100, Q from 0, 1, 2, 20, grant, pause, seller assignment and match bits, and its original input filter. Each eligible state is paired with 20 historical actions. In I the Q field is a quote. The historical model applies the original 20-unit top-up and 250 bps fee. W and R never become candidate entitlements.

## Candidate vectors

The action-first evaluator and the phase-first rights model compute each decision separately. The former applies a direct output rule. The latter solves residuals from each asset's ledger. Each accepted output also passes explicit conservation, fee scope and compensation checks. They share a test domain and field layout. The Solidity test runs `phaseAt`, `permitted` and, on acceptance, `applyRule`. It checks a rolling SHA-256 over every base input, the ordered action and ten output fields for each success, and a 25-bit decision mask. The mask includes removed IDs 10, 13, 17 and 19 as rejection controls.

| Slice | Cells | Allowed | Denied |
|---|---:|---:|---:|
| 17 clock samples | 178,800 | 7,268 | 171,532 |
| Additional amount and allocation cases | 12,000 | 869 | 11,131 |
| Removed W state controls | 28,800 | 0 | 28,800 |
| Total | 219,600 | 8,137 | 211,463 |

Regular samples use deadline 100 and choice length 10, three actors, two pause and two match values, the original E/Q sets, a unit delta, gross `floor(3E/5)`, compensation `floor(Q/4)` and 250 bps. Maker is buyer, seller or absent, including stale makers outside active time. Pending and closed samples have no maker. Closed samples use zero balances. The extra I and X slices use ten templates covering zero, full, excessive, rounded and maximum-width inputs. The retired state tests inject numeric stage 7 directly at two times. Observations include unreachable or equivalent inputs by design. They measure test scope only.

The two Python encodings are alternative derivations by the same author. The Solidity implementation has a separate author. The match bit stands in for concrete exposure, proposal or balance checks. Time gates use sampled seconds. Storage, revision, transfer exactness, proposal identity, event ordering, extension limits, asset overlap, gas, withdrawals and full transaction sequences require separate contract tests. No claim of exhaustive proof, hosted CI or public execution follows from this matrix.
