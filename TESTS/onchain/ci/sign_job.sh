#!/usr/bin/env bash
# One signing job of .github/workflows/testnet.yml (issue #13), run by .github/actions/testnet-sign after it picked the
# checkout. Environment: STATE (state branch worktree), RUN_ID, RUN_COMMIT, MODE, CI_RUN, CI_MANIFEST (new runs), STOP_AFTER,
# RETRY, FORCE_NEW, ACTIONS_RUN, NESP_TESTNET_MNEMONIC (environment secret), NESPV_EXPECT_GOV (environment variable),
# BASE_SEPOLIA_RPC_URL (optional).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
: "${NESP_TESTNET_MNEMONIC:?the base-sepolia environment has no NESP_TESTNET_MNEMONIC secret}"
: "${NESPV_EXPECT_GOV:?the base-sepolia environment has no NESP_TESTNET_GOV variable}"

# the mnemonic goes to a 0600 file in the runner's temp dir for nespv, and nowhere else; the state branch copy never holds it
umask 077
export NESPV_TESTNET_ENV="$RUNNER_TEMP/nesp-testnet.env"
trap 'rm -f "$NESPV_TESTNET_ENV"' EXIT
printf 'NESP_TESTNET_MNEMONIC="%s"\nBASE_SEPOLIA_RPC_URL=%s\n' "$NESP_TESTNET_MNEMONIC" "${BASE_SEPOLIA_RPC_URL:-https://sepolia.base.org}" > "$NESPV_TESTNET_ENV"
unset NESP_TESTNET_MNEMONIC
umask 022
export BASE_SEPOLIA_RPC_URL="${BASE_SEPOLIA_RPC_URL:-https://sepolia.base.org}"

if [[ "${1:-}" == TEST29 ]]; then
    test "$BASE_SEPOLIA_RPC_URL" = https://sepolia.base.org
    test "$GITHUB_WORKFLOW_REF" = lexobe/nesp/.github/workflows/TEST-launch29.yml@refs/heads/main
    umask 077
    python3 -B TESTS/issue29/public/TESTStage.py
    exit 0
fi

forge build
python3 TESTS/onchain/ci/manifest.py "$RUNNER_TEMP/local-manifest.json"
args=(step --state "$STATE" --run-id "$RUN_ID" --commit "$RUN_COMMIT" --manifest "$RUNNER_TEMP/local-manifest.json"
      --actions-run "$ACTIONS_RUN" --scripts-commit "$(git rev-parse HEAD)")
if [ "$MODE" = new ]; then args+=(--ci-manifest "$CI_MANIFEST" --ci-run "$CI_RUN"); fi
if [ -n "${STOP_AFTER:-}" ]; then args+=(--stop-after "$STOP_AFTER"); fi
if [ "${RETRY:-false}" = true ]; then args+=(--retry); fi
if [ "${FORCE_NEW:-false}" = true ]; then args+=(--force-new); fi
python3 TESTS/onchain/ci/testnet_ci.py "${args[@]}"
