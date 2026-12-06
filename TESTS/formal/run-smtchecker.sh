#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Requires: python3; solc >= 0.8.30 (set SOLC); a `z3` executable on PATH. Hosts that only have
# the libz3 shared library can use TESTS/formal/z3shim/z3 (picked automatically when no z3 is found).
#
# Usage:  TESTS/formal/run-smtchecker.sh [Contract ...]      default: every spec contract
# Env:    SOLC (default: solc)  SMT_TIMEOUT_MS per query (default: 120000)  OUT_DIR (default: out/smtchecker)
# Exit:   0 all proved; 1 counterexample or tool error; 3 some assertions unproved (solver unknown/timeout).
set -euo pipefail
cd "$(dirname "$0")/../.."

SOLC="${SOLC:-solc}"
TIMEOUT_MS="${SMT_TIMEOUT_MS:-120000}"
OUT_DIR="${OUT_DIR:-out/smtchecker}"
SPEC=TESTS/formal/CreateOrderForSpec.sol
CONTRACTS=("$@")
if [ ${#CONTRACTS[@]} -eq 0 ]; then
    CONTRACTS=(SpecForCreate SpecForFunding SpecForPermissions SpecForPayouts)
fi

if ! command -v z3 >/dev/null 2>&1; then
    export PATH="$PWD/TESTS/formal/z3shim:$PATH"
    echo "note: no z3 on PATH; using TESTS/formal/z3shim (libz3 via ctypes)"
fi
echo "solc: $("$SOLC" --version | tail -1)"
echo "z3:   $(z3 --version)"

python3 TESTS/formal/extract_model.py --check
mkdir -p "$OUT_DIR"

status=0
for c in "${CONTRACTS[@]}"; do
    log="$OUT_DIR/$c.log"
    start=$(date +%s)
    "$SOLC" --base-path . \
        --model-checker-engine chc \
        --model-checker-targets assert \
        --model-checker-contracts "$SPEC:$c" \
        --model-checker-timeout "$TIMEOUT_MS" \
        --model-checker-show-proved-safe \
        --model-checker-show-unproved \
        "$SPEC" >"$log" 2>&1 || true
    safe=$(grep -c "Assertion violation check is safe" "$log" || true)
    unproved=$(grep -c "Assertion violation might happen" "$log" || true)
    cex=$(grep -c "Assertion violation happens here" "$log" || true)
    errors=$(grep -cE "^Error|Error during interaction|bad_alloc|Uncaught exception" "$log" || true)
    printf '%-20s proved=%-3s unproved=%-3s counterexamples=%-3s errors=%-3s %ss  (%s)\n' \
        "$c" "$safe" "$unproved" "$cex" "$errors" "$(( $(date +%s) - start ))" "$log"
    if [ "$cex" -gt 0 ] || [ "$errors" -gt 0 ] || [ $((safe + unproved)) -eq 0 ]; then
        status=1
    elif [ "$unproved" -gt 0 ] && [ "$status" -eq 0 ]; then
        status=3
    fi
    grep -A1 -E "might happen|happens here" "$log" | grep -- "-->" | sed 's/^ */    unproved or violated at /' || true
done
exit "$status"
