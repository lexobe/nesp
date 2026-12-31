# TEST NESP 36 · Delivery and regression checks

[English rules](../../SPEC/en/issue36.md) · [Chinese source](../../SPEC/zh/issue36.md) · [State table](../../SPEC/commons/state-36.md) · [Permission matrix](TEST-permissions.csv) · [ABI](TESTNESP36.abi.json) · [Proof boundaries](proof/TESTProof36.md)

Use the exact chain, deployed core, code and VERSION before decoding an order. This release defines no live address. The old Base Sepolia script creates another implementation and test assets. Do not use it for v36. The compiler inputs include the unchanged v33 scalar rules and the fixed fee validator from the issue29 directory. The v36 core handles policy changes separately. Historical orders stay on their original cores.

## Reproduce

Start from a clean checkout with the pinned submodules. Use Foundry 1.10.1, solc-0.8.24, solc-0.8.31, Python 3.10 or newer, Z3 and z3-solver 4.13.3. Supply the executables through PATH and optionally set Z3PY to the interpreter carrying the solver. The hosted job installs the checked versions with the existing pinned bootstrap. Neither verification command requires a blockchain RPC or a wallet.

```sh
bash TESTS/issue33/TEST-public.sh
bash TESTS/issue36/TEST-public.sh
```

The first command preserves the historical acceptance suite. The second prints its artifact directory on the first line. Use build/TEST-manifest.json for the tested commit, ABI references, selectors, event topics and bytecode hashes. Build/ABI consistency, the shared rules, the new core, both invariant and fuzz campaigns, and separate proof checks must all pass. Coverage is measured over the designated production files. It cannot establish all execution cases or the behavior of arbitrary assets.

- TESTReplay36.py checks two source digests and carries every named flow and governance test into a fresh temporary directory. It changes the version-specific expectations and verifies that the previous policy selector fails. Both original suites remain in the historical run.
- TESTPolicy36.t.sol exercises races, versioned consent and all effective windows. TESTDelivery36.t.sol verifies exact receipt, rollback, empty and malformed return behavior, native transfers, exhausted child calls, callbacks, failed retries and later delivery. TESTInvariant36.t.sol tracks six orders in three denominations, including shared assets, credit withdrawal and outstanding legs.
- The ABI contains an external isolation helper. Never route a user action to deliverBurn. It has a self-call and busy guard. The public retry is retryBurn(id,asset,fromBond). Only the same fixed destination can receive that leg.

## Reader and transaction semantics

Read the full 22-field order and its termsHash at the same height. Recompute with version 36. A numeric policy value of 2 means Burn only in this version. Use setBurn(id,observed) for a single irreversible transition. The seller may require a Burn snapshot before accepting. Switching after acceptance invalidates both old proposals and prior exposure commitments. Do not silently resubmit a stale intent.

Order logs must be interpreted in transaction and log-index order, scoped by chain, core, order, asset and source. A successful receipt and Closed do not prove delivery. PoolCredited reports a donation only. BurnPending reports the current outstanding amount, including after a failed retry. Do not add repeated pending messages. BurnDelivered confirms successful delivery. Reconcile against pendingBurn and sentBurn. Price uses false and bond uses true. Do not merge the keys for a common token. The recipient is a conventional public sink. Supply reduction is not guaranteed.

Allow for 240000 gas per positive leg plus a shared 60000 reserve **at the admission check**, in addition to all earlier transaction costs. A Donate estimate alone may be insufficient if another party switches first. Estimate the applicable Burn path and recheck the snapshot and budget immediately before authorization. An insufficient outer budget can revert the transaction. A failing child does not reopen a closed order. Observe receipts and canonical state before any independent retry. An unknown result requires reconciliation. Never replay a payment, delay a refund for delivery, or create real losses to test a failure mode.
