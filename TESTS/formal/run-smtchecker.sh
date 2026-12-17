#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Requires: python3; solc >= 0.8.30 (set SOLC); a `z3` executable on PATH. Hosts that only have
# the libz3 shared library can use TESTS/formal/z3shim/z3 (picked automatically when no z3 is found).
#
# Usage:  TESTS/formal/run-smtchecker.sh [Contract|'Pattern*' ...]   default: every Spec* contract in TESTS/formal/*Spec.sol
# Env:    SOLC (default: solc)  SMT_TIMEOUT_MS per query (default: 120000)  OUT_DIR (default: out/smtchecker)
# Exit:   0 all proved; 1 counterexample or tool error; 3 some assertions unproved (solver unknown/timeout).
set -euo pipefail
cd "$(dirname "$0")/../.."

SOLC="${SOLC:-solc}"
TIMEOUT_MS="${SMT_TIMEOUT_MS:-120000}"
OUT_DIR="${OUT_DIR:-out/smtchecker}"
ALL=($(grep -ho "^contract Spec[A-Za-z0-9_]*" TESTS/formal/*Spec.sol | cut -d' ' -f2))
CONTRACTS=()
for arg in "${@:-Spec*}"; do
    matched=0
    for c in "${ALL[@]}"; do
        # shellcheck disable=SC2053
        if [[ $c == $arg ]]; then CONTRACTS+=("$c"); matched=1; fi
    done
    [ "$matched" -eq 1 ] || CONTRACTS+=("$arg")
done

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
    SPEC=$(grep -l "^contract $c " TESTS/formal/*Spec.sol | head -1 || true)
    if [ "$c" = SpecLedgerCancelOrder ]; then
        # Check the generated unit against the live canonical spec and model.
        # A failed check must never fall back to the unexpanded compilation.
        python3 -B TESTS/formal/check_cancel_equivalence.py
        SPEC=TESTS/formal/generated/CancelFrame.sol
    fi
    if [ -z "$SPEC" ]; then
        echo "$c: no contract of that name in TESTS/formal/*Spec.sol"
        status=1
        continue
    fi
    log="$OUT_DIR/$c.log"
    start=$(date +%s)
    compiler_exit=0
    "$SOLC" --base-path . \
        --model-checker-engine chc \
        --model-checker-targets assert \
        --model-checker-contracts "$SPEC:$c" \
        --model-checker-timeout "$TIMEOUT_MS" \
        --model-checker-show-proved-safe \
        --model-checker-show-unproved \
        "$SPEC" >"$log" 2>&1 || compiler_exit=$?
    safe=$(grep -c "Assertion violation check is safe" "$log" || true)
    unproved=$(grep -c "Assertion violation might happen" "$log" || true)
    cex=$(grep -c "Assertion violation happens here" "$log" || true)
    errors=$(grep -cE "^Error|Error during interaction|bad_alloc|Uncaught exception" "$log" || true)
    if [ "$compiler_exit" -ne 0 ] || ! python3 TESTS/formal/run_focused.py --verify-full-log "$SPEC" "$c" "$log"; then
        errors=$((errors + 1))
    fi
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
