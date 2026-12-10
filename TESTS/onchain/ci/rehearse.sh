#!/usr/bin/env bash
# Rehearse the Base Sepolia pipeline of testnet.yml on a local anvil that answers as chain 84532, with the public anvil test
# mnemonic: gate, the deploy job (stop after attached), the run job, then two 24-hour clock jumps for the pause timelocks.
# Each step is the same testnet_ci.py call the workflow makes; the state branch is a local repo and nothing is pushed.
#
#   TESTS/onchain/ci/rehearse.sh [WORK_DIR]
#
# Exits 0 when the run reaches stage done with status done.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
WORK="${1:-$(mktemp -d)}"
PORT="${REHEARSE_PORT:-18646}"
mkdir -p "$WORK/state"
RPC="http://127.0.0.1:$PORT"

anvil --chain-id 84532 --base-fee 5000000 --block-time 1 --port "$PORT" --silent &
ANVIL=$!
trap 'kill "$ANVIL" 2>/dev/null || true' EXIT
for _ in $(seq 50); do cast chain-id --rpc-url "$RPC" >/dev/null 2>&1 && break; sleep 0.2; done

umask 077
printf 'NESP_TESTNET_MNEMONIC="test test test test test test test test test test test junk"\nBASE_SEPOLIA_RPC_URL=%s\n' "$RPC" > "$WORK/ci.env"
umask 022
export NESPV_TESTNET_ENV="$WORK/ci.env" BASE_SEPOLIA_RPC_URL="$RPC" NESPV_ROOT="$WORK/runs" TESTNET_STATE_PUSH=0 TESTNET_REHEARSAL=1 PERSIST_EVERY=60 \
       NESPV_EXPECT_GOV=0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266
git -C "$WORK/state" init -q -b testnet-state

forge build
python3 TESTS/onchain/ci/manifest.py "$WORK/manifest.json" >/dev/null
SHA=$(git rev-parse HEAD)
export TESTNET_CANDIDATE_COMMIT="$SHA"  # disposable local candidate, never a repository-variable write
gate() { python3 TESTS/onchain/ci/testnet_ci.py gate --state "$WORK/state" --candidate "$SHA" --candidate-run local --candidate-manifest "$WORK/manifest.json"; }
out=$(gate); echo "$out"
RUN_ID=$(sed -n 's/^run_id=//p' <<<"$out")
step() {
  python3 TESTS/onchain/ci/testnet_ci.py step --state "$WORK/state" --run-id "$RUN_ID" --commit "$SHA" --manifest "$WORK/manifest.json" \
    --ci-manifest "$WORK/manifest.json" --ci-run local --actions-run rehearsal --scripts-commit "$SHA" "$@"
}
status() { python3 -c 'import json,sys; r=json.load(open(sys.argv[1]))["runs"][sys.argv[2]]; print(r["stage"], r["status"])' "$WORK/state/current.json" "$RUN_ID"; }

step --stop-after attached; echo "after deploy: $(status)"
step; echo "after run: $(status)"
for part in b c; do
  gate | grep -E '^(act|reason)='
  cast rpc --rpc-url "$RPC" evm_increaseTime 86400 >/dev/null
  cast rpc --rpc-url "$RPC" evm_mine >/dev/null
  gate | grep -E '^(act|reason)='
  step || true
  echo "after part $part window: $(status)"
done
python3 TESTS/onchain/ci/testnet_ci.py report --state "$WORK/state" --run-id "$RUN_ID" --actions-run rehearsal --job-result success --out "$WORK/report.md"
cat "$WORK/report.md"
[ "$(status)" = "done done" ]
python3 TESTS/onchain/measure_budget.py "$WORK/runs/$RUN_ID" "$RPC" > "$WORK/budget.json"
