# Final public audit recovery (informational)

An execution report saying `done/done` is not final acceptance. Workflow
48866089738 successfully executed the original Base Sepolia journey and swept
the five role wallets, but its public auditor omitted `sweep.rows[].tx`.
The original 239-transaction report therefore correctly failed complete nonce
coverage. Its failure and the original state/history must remain visible.

For immutable snapshot `aba215e942b21625977c1d08f177e1fab044334d` and run
`bs-202612091955-8a368eb`, the fixed auditor checks 244 transactions: 151 success,
93 expected reverts. The five added transactions were already recorded and
mined, not newly sent. Complete exclusive nonce ends are gov39/client87/
contractor51/newgov6/outsider58/feeto3, starting at zero for this legacy run.
For later runs the original public nonce anchor remains mandatory. Completed
audits stay at the recorded final block, never at a successor's latest nonce.

## Public-only rerun

After this repair's fixed source is reviewed, merged and its main CI succeeds:

```sh
gh workflow run testnet.yml -R lexobe/nesp --ref main \
  -f audit_run_id=bs-202612091955-8a368eb \
  -f audit_state_commit=aba215e942b21625977c1d08f177e1fab044334d \
  -f audit_source_workflow=48866089738
```

The gate is skipped for this mode. Every deployment, signing journey and
execution report job must also be skipped; only `audit-public` runs. It has no
signing environment or secret access, and cannot push the state branch.
An explicit immutable public snapshot and original final workflow are required.
The original successful execution/report and trusted deployment CI are checked
before the deployed source is used for offline verification.

The `final-public-audit` artifact contains a context-bound bundle and hashes of:

- All receipts including wallet sweeps, complete nonce ranges, canonical blocks
  and timestamps, exact final balances and governance.
- Separate escrow/claim/donation/locked liabilities and historical surplus.
- Original-source creation/runtime comparison for all nine successful creates.
- The public replay, its offline test and four exact NESPCore coverage measures.
- Both real 86400-second schedules and their actual execution timestamps.

Local reproduction uses `audit_bundle.py` from the repair checkout, with
`--ref`, `--run-id`, `--source-workflow`, `--context`, `--source` pointing to a
checkout of the deployed commit, and `--out`. It never calls `nespv load`, signs,
replays funds on chain, or changes the historical snapshot. Local reports are
not GitHub workflow acceptance artifacts.

## Explicit final acceptance

After the actual recovery job succeeds and a non-author reviews the **final
public** evidence, add `TESTS/onchain/ci/acceptances/<run-id>.json` through a
reviewed main commit. No accepted record is supplied by this repair itself.
The record is a maintainer's explicit attestation of the human review; the
verifier does not infer a non-author conclusion by interpreting comment text.

Required fields are the bundle's `run_id`, `chain_id`, `state_commit`,
`run_record_sha256`, `source_workflow_run`, `source_workflow_attempt`,
`audit_workflow_run`, `audit_workflow_attempt`, `audit_code_commit`, plus:

- `schema: 1`, `status: "accepted"`, `scope: "final-public"`.
- The actual `audit_artifact_id` and SHA256 of its downloaded ZIP as
  `audit_artifact_sha256`.
- `reviewed_by`, the exact GitHub `review_url` of the final non-author conclusion,
  and SHA256 of that comment's exact body as `review_body_sha256`.

That final comment must explicitly reference this run ID, immutable state SHA
and the successful audit workflow URL. An earlier source-only review cannot
serve as the public final review, even with a self-consistent comment hash.

Both the Actions gate and local successor queue use `predecessor_acceptance.py`.
They independently require the trusted-main attestation, unchanged old run,
original workflow, immutable public snapshot, exact successful public-only audit
source/attempt/artifact, report hashes and successful final results. An unrelated
success, altered state, changed review, missing or expired artifact, signing job
in the recovery, incomplete replay or failed report blocks the new release.
The failed original workflow is never relabelled as successful.

The reviewed deployment candidate remains pinned independently of this ops fix.
The repair's later main commit must not become a substitute deployment candidate
even when its bytecode is identical. Remove the local repair hold only after
the same predecessor acceptance verifier succeeds; then run fresh public nonce
and budget checks before requesting the protected deployment workflow.

This process does not resolve or relabel the existing Formal unknowns.
