# TEST NESP 33 verification

[Order rules](../../SPEC/en/issue33.md) · [Transitions](../../SPEC/commons/state-33.md) · [Permission matrix](matrix/TEST-matrix.md) · [Proof scope](proof/TESTProof33.md)

This is a versioned reference implementation for new orders. It does not migrate earlier orders. The two source comments that refer to SPEC/zh/issue33.md preserve the compiler input bytes. The rule sheet linked above is the English reference in this tree. The contracts retain their CC0-1.0 notices. Respect individual file licenses and dependency terms. This change does not relicense previous contributions.

## Reproduce on a clean checkout

Use the two pinned Git submodules. Install Forge and Cast 1.10.1, Python 3.10 or later, solc-0.8.24, solc-0.8.31 and z3-solver 4.13.3.0 with its Z3 CLI on PATH. Z3PY can point to a separate interpreter for the proof environment. For Linux x86-64 the [hosted bootstrap](TEST-tools.sh) identifies the exact archive hashes. Use the repository root and a fresh working directory.

```sh
git submodule update --init lib/forge-std lib/openzeppelin-contracts
bash TESTS/issue33/TEST-public.sh
```

The suite first computes v33 permissions and historical projections. It exercises unmodified and deliberately incorrect copies of the rule kernel in disposable directories. It then builds the three targets, runs the full Forge regression suite and measures v33 coverage separately. The completed run checks native assertions, symbolic obligations, witnesses and negative controls. Tool errors and unresolved obligations fail the run. Compiler identities and proof limits are documented in the linked proof scope. Zero-caller and wide timestamp cases are simulated boundaries. Combined guard coverage alone does not demonstrate a callback.

The three ABI, creation and runtime digests in [the build pins](TEST-build-pins.json) constrain each build. ABI hashes cover the pretty-printed UTF-8 ABI JSON plus its trailing newline. Code hashes cover raw bytes. The fee validator runtime is a template before its immutable recipient is set. The local output under cache/TEST-public.*/build includes compiled artifacts, ABI, code, method selectors and event topics. Hosted jobs print the identities and totals without uploading a cache or storing build artifacts on GitHub.

## Version boundary

Use the trusted chain, core address and version before selecting a decoder. The shared getOrder selector returns 22 fields here. The old releaseAt position now contains revision, followed by consent. Read the order and proposal at a single block. The observed commitment covers the version, chain, core, order ID, full order and live offer. Recheck the effective phase. Use the relevant side's exposureHash for an increase. A proposal change alone cannot block an independent receipt, declaration or dispute.

Index BalanceCredited kinds 0 through 4 as seller proceeds, buyer refund, fee, returned bond and buyer compensation. Settlement gives gross price, compensation and fee. Do not add its amounts again. Collect the complete successful receipt. Retain Closed reasons separately and never count zero gross as a paid sale. A projection is not a delivery verdict.

## CI boundary

The public workflow uses a standard GitHub-hosted Ubuntu runner, read-only repository permission and pinned dependencies. It runs for PRs targeting main and pushes to main. It has no deployment, signing, issue-writing or self-hosted job. The historical regressions include prior versions. They are counted separately from v33. The older private formal and rehearsal workflows are guarded against running in a public repository. Their historical results are not public CI results for this change.
