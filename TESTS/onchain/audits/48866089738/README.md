# Immutable legacy public audit evidence (informational)

Original workflow: https://github.com/lexobe/nesp/actions/runs/48866089738

Original failed report: https://github.com/lexobe/nesp/issues/13#issuecomment-7633303256

Immutable snapshot: `aba215e942b21625977c1d08f177e1fab044334d`.
Deployment source: `8a368eb945df3e66aa7ad954b1a859ab2ec47cda`.

The five wallet returns were mined and recorded in `286-sweep.json` but omitted
by the original auditor. `sweep-reconciliation.json` independently compares each
transaction's sender, recipient, value, nonce, execution/L1 fees and before/after
balances with the original final record. No return transaction was repeated.

`local-summary.json` records the real full fixed audit and original-source
creation/runtime checks, offline replay and both real timelocks, including the
exact repair-source fingerprints. It is a local reproduction, not a successful
GitHub recovery job or a non-author final acceptance. The original failure is
preserved. Reproduce with `TESTS/onchain/ci/audit_bundle.py` and the immutable
inputs above; see `TESTS/onchain/ci/AUDIT-RECOVERY.md` for the public-only workflow
and the separate final acceptance procedure. The same original pre-fix auditor
at commit `3c68703` still yields its original 239-transaction nonce failure.

Existing Formal unknowns are unchanged by this transaction audit.
