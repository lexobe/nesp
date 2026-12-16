#!/usr/bin/env python3
"""Trace the intact legacy timeout-settlement CHCs and check solc's verdicts."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

SPEC = "TESTS/formal/EscrowLedgerSpec.sol"
TARGET = "SpecLedgerTimeoutSettle"
RUNNER = "TESTS/formal/run-smtchecker.sh"
SOURCES = {
    SPEC: "2e5c7b286ea2a1276939fb808af631088266cffcc9aae3d26025a9c33c0e6b9a",
    "TESTS/formal/generated/NESPCoreEscrowModel.sol": "ad1b74944befbd0f410115eabe0510b32a4b8bbbea7c198fe8ce6d7e41a6ad0a",
    RUNNER: "1170fb231c64cbec4d80da55bb94b2f98f4f6b7980cfd34e8343c314c396487d",
}
PREFIX = b"(set-option :timeout 120000)\n"
FLAGS = ("-in -smt2 -t:120000 rewriter.pull_cheap_ite=true fp.spacer.q3.use_qgen=true "
         "fp.spacer.mbqi=false fp.spacer.ground_pobs=false fp.xform.slice=true "
         "fp.xform.inline_linear=true fp.xform.inline_eager=true").split()
USED = FLAGS + ["fp.spacer.order_children=1"]
# Source line -> SHA-256 without and with the exact solc timeout prefix.
# Bound to the nine original 3c68703 assertions, not to invocation order.
PINS = {
    356: ("663119d19f028c829fe99dbd7536a535ea603c9e28e8404bdfc4cdf6ffa8bbb1",
          "1c33e6315bcfec5d747b005732c528555742b49c0bb6d91e2eeb65d3c8015622"),
    357: ("0648afa364bcb0518800502a93d51b1c9cf2a7248dd70e9631ab233076ac2549",
          "5794a310d76d5f91d774f908c8d61ee5275ccd88b3d712c76924bc4756fa81a8"),
    358: ("5268b4408b1033298ccfc4e94425da1ca62aa4ad2fcaa03cb10c88f511613d22",
          "77260231f1dde5d2226752eead18bc0c0d1cf7462512ddcd948b420e8365161a"),
    359: ("abc3bcdfae75a60d606d9424e93b78e518ca70f321b13febefd198df278e8c97",
          "65e59e744b61deda7b98d28647ce34f00c2105423c64dd771c71c5e901c6ad57"),
    360: ("a7732237888589836945dfd0f32a508ebc5cd7c8c558a0cdaad7e0d2c13adbc7",
          "6e0d575272de3648a7232d81b56c1f7d56c21b68b0fc615e11ab7b6eb69cfab8"),
    361: ("97f7ae7215340e5ed904185b1b919b704bab3a099da34c05e60bd1a55d749534",
          "4ae7485ddec8fb19061119c607ab5ed21f3e3b66b95d117163f5b54e2c888daa"),
    362: ("e4a2bf0554f525616038ef6e8d5f16b6961ec0501084f0fcd59cb0795da80357",
          "09beaea12805fba88c3a1887f690646d311820a44d1744b3165599f4c24f0d45"),
    363: ("8e3648be6a77a3e547aa36b4e814a73976e6903687f3f8010669b38f6ce05a61",
          "41037716006ada701a91db0eaded718588e0e8225b4a8451b5ca38d03be0a046"),
    364: ("b40f99384f618c4f6a633d731f8492cc82f567bee224a75b032241b8753f245b",
          "9c5107f777c9d0df4053d693152810aae6a465665a8062a58d12afeb59ed77a3"),
}
REPLIES = {"check is safe!": "sat", "might happen here.": "unknown", "happens here.": "unsat"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def dispatch(args):
    exe = os.environ["NESP_REAL_Z3"]
    if args == ["--version"]:
        os.execv(exe, [exe, *args])
    data = sys.stdin.buffer.read()
    raw = hashlib.sha256(memoryview(data)[len(PREFIX):]).hexdigest()
    full = hashlib.sha256(data).hexdigest()
    require(args == FLAGS and data.startswith(PREFIX), "unexpected Z3 options or deadline")
    start = time.monotonic()
    proc = subprocess.run([exe, *USED], input=data, capture_output=True)
    receipt = dict(query=raw, full=full, length=len(data), supplied=args, used=USED,
                   code=proc.returncode, stdout=proc.stdout.decode(errors="backslashreplace"),
                   stderr=proc.stderr.decode(errors="backslashreplace"),
                   seconds=round(time.monotonic() - start, 3))
    with open(os.environ["NESP_RECEIPTS"], "a") as trace:
        print(json.dumps(receipt), file=trace)
    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr)
    return proc.returncode if proc.returncode >= 0 else 128 - proc.returncode


def audit(log, rows):
    require(not re.search(r"^Error|Error during interaction|bad_alloc|Uncaught exception", log, re.M),
            "solc reported a tool error")
    diagnostics = re.findall(r"CHC: Assertion violation ([^\n]+)\s+--> ([^:\n]+):(\d+):", log)
    outcomes = {}
    for msg, source, number in diagnostics:
        line = int(number)
        require(source == SPEC and line not in outcomes and msg in REPLIES, "unexpected solc verdict")
        outcomes[line] = REPLIES[msg]
    require(set(outcomes) == set(PINS) == set(range(356, 365)), "incomplete solc diagnostics")
    status = 1 if "unsat" in outcomes.values() else 3 if "unknown" in outcomes.values() else 0
    by_pair = {pair: line for line, pair in PINS.items()}
    for row in rows:
        line = by_pair.get((row["query"], row["full"]))
        require(line is not None, "unexpected Z3 query or budget digest")
        require(line in outcomes and row["supplied"] == FLAGS and row["used"] == USED,
                f"duplicate query or flag mismatch at {line}")
        require(row["code"] == 0 and not row["stderr"] and row["stdout"].strip() == outcomes.pop(line),
                f"solver exit or reply mismatch at {line}")
    require(not outcomes, "missing Z3 receipts")
    return status


def validate(contract, timeout):
    require(contract == TARGET and timeout == "120000", "expected the complete 120000 ms legacy group")
    require(not Path("TESTS/formal/native-lock.json").exists(), "native-lock workflow must use its own driver")
    for source, digest in SOURCES.items():
        require(hashlib.sha256(Path(source).read_bytes()).hexdigest() == digest, f"legacy source drift: {source}")


def main(contract):
    validate(contract, os.environ.get("SMT_TIMEOUT_MS"))
    real = shutil.which("z3")
    solc = shutil.which(os.environ.get("SOLC", "solc"))
    require(real and solc, "missing solc or Z3")
    out = Path(os.environ.get("OUT_DIR", "out/smtchecker")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    trace = out / (TARGET + ".jsonl")
    log = out / (TARGET + ".log")
    exit_file = out / (TARGET + ".solc-exit")
    require(not any(p.exists() for p in (log, trace, exit_file)), "use a fresh output directory")
    with tempfile.TemporaryDirectory() as tmp:
        wrapper = Path(tmp) / "z3"
        wrapper.write_text('#!/bin/sh\nexec "$NESP_PYTHON" -B "$NESP_TRACE_TOOL" --z3 "$@"\n')
        wrapper.chmod(0o700)
        # The historical shell runner counts diagnostics but masks the compiler
        # process status. Preserve it separately without changing that runner.
        recorder = Path(tmp) / "record-solc"
        recorder.write_text('''#!/bin/sh
if [ "$1" = --version ]; then exec "$REAL_SOLC" "$@"; fi
"$REAL_SOLC" "$@"
code=$?
echo "$code" >> "$SOLC_EXIT_FILE"
exit "$code"
''')
        recorder.chmod(0o700)
        env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"],
                   NESP_REAL_Z3=os.path.abspath(real), NESP_PYTHON=sys.executable,
                   NESP_TRACE_TOOL=str(Path(__file__).resolve()), NESP_RECEIPTS=str(trace),
                   SOLC=str(recorder), REAL_SOLC=os.path.abspath(solc), SOLC_EXIT_FILE=str(exit_file))
        proc = subprocess.run([RUNNER, TARGET], env=env)
    require(exit_file.read_text().splitlines() == ["0"], "missing, repeated or failed solc invocation")
    status = audit(log.read_text(), map(json.loads, trace.read_text().splitlines()))
    require(status == proc.returncode, "runner status differs from verified verdicts")
    return status


if __name__ == "__main__":
    if sys.argv[1] == "--z3":
        sys.exit(dispatch(sys.argv[2:]))
    sys.exit(main(sys.argv[1]))
