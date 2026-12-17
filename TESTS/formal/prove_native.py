#!/usr/bin/env python3
"""Prove native CHCs with one fixed Z3 profile per contract and audit replies."""
import argparse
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

from cancel_frame import GROUP, FRAME, SPEC
from run_focused import DECL, FORMAL, ROOT, assertion_lines, focused, verify_full_log

LOCK = FORMAL / "native-lock.json"
DIGEST = "b9edec278540c3e0491305fd8745b4cfc7733aa4ea1d43cbd8d91e109f363301"
WORKFLOW = ROOT / ".github/workflows/formal.yml"
LOCAL = {"SpecLocalTimeout", "SpecLocalForfeit"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load():
    raw = LOCK.read_bytes()
    require(sha(raw) == DIGEST, "native lock changed")
    plan = json.loads(raw)
    for rel, digest in plan["sources"].items():
        require(sha((ROOT / rel).read_bytes()) == digest, "source changed: " + rel)
    return plan


def validate(plan):
    specs = {}
    for path in FORMAL.glob("*Spec.sol"):
        source = path.read_text()
        for name in DECL.findall(source):
            require(name not in specs, f"duplicate contract: {name}")
            rows = plan["contracts"][name]["targets"]
            expected = assertion_lines(focused(source, name))
            target = path
            if name == GROUP:
                require(path == SPEC and len(expected) == 11, "original cancellation inventory")
                generated = assertion_lines(focused(FRAME.read_text(), name))
                require(len(generated) == 11 and
                        [rows[str(n)]["origin_line"] for n in generated] == expected,
                        "cancellation source mapping")
                target, expected = FRAME, generated
            specs[name] = target.relative_to(ROOT)
            require(
                expected and sorted(map(int, rows)) == expected, name + " locations"
            )
    jobs = plan["contracts"]
    matrix = re.findall(r"^          - (Spec\w+)$", WORKFLOW.read_text(), re.M)
    require(
        len(matrix) == 31 and sorted(matrix) == sorted(specs) == sorted(jobs), "matrix"
    )
    sites = [row for job in jobs.values() for row in job["targets"].values()]
    pairs = [item for row in sites for item in row["queries"].items()]
    require(len(sites) == 307 and all(r["queries"] for r in sites), "target inventory")
    require(
        len(pairs) == len(dict(pairs)) == len({y for _, y in pairs}) == 646,
        "query inventory",
    )
    return specs


def args(plan, name, profile):
    ms = plan["contracts"][name]["timeout_ms"]
    return ["-in", "-smt2", f"-t:{ms}", *plan["profiles"][profile]]


def dispatch(original):
    exe = os.environ["NESP_Z3"]
    if original == ["--version"]:
        os.execv(exe, [exe, *original])
    plan = load()
    name = os.environ["NESP_CONTRACT"]
    job = plan["contracts"][name]
    require(original == args(plan, name, "default"), "unexpected solc flags")
    data = sys.stdin.buffer.read()
    prefix = f"(set-option :timeout {job['timeout_ms']})\n".encode()
    require(data.startswith(prefix), "missing native deadline")
    raw, full = sha(data[len(prefix) :]), sha(data)
    matches = [
        n for n, row in job["targets"].items() if row["queries"].get(raw) == full
    ]
    require(len(matches) == 1, f"{name}: unrecognised query {raw} / {full}")
    used = args(plan, name, job["profile"])
    started = time.monotonic()
    result = subprocess.run([exe, *used], input=data, capture_output=True)
    record = dict(
        contract=name,
        line=int(matches[0]),
        raw=raw,
        full=full,
        supplied=original,
        used=used,
        code=result.returncode,
        stdout=result.stdout.decode(errors="replace"),
        stderr=result.stderr.decode(errors="replace"),
        seconds=round(time.monotonic() - started, 3),
    )
    with open(os.environ["NESP_TRACE"], "a") as trace:
        print(json.dumps(record), file=trace)
    sys.stdout.buffer.write(result.stdout)
    sys.stderr.buffer.write(result.stderr)
    return result.returncode


def audit(plan, spec, name, log, receipts):
    verify_full_log(spec, name, log)
    messages = {
        "check is safe!": "sat",
        "might happen here.": "unknown",
        "happens here.": "unsat",
    }
    diagnostics = re.findall(
        r"CHC: Assertion violation ([^\n]+)\s+--> [^:\n]+:(\d+):", log.read_text()
    )
    outcomes = {int(line): messages[message] for message, line in diagnostics}
    job = plan["contracts"][name]
    pending = {int(k): v for k, v in job["targets"].items()}
    require(
        len(outcomes) == len(diagnostics) and pending.keys() == outcomes.keys(),
        "diagnostics",
    )
    for text in receipts.read_text().splitlines():
        row = json.loads(text)
        line = row["line"]
        require(line in pending, "unknown or duplicate receipt")
        pin = pending.pop(line)
        require(
            row["contract"] == name
            and row["raw"] in pin["queries"]
            and pin["queries"][row["raw"]] == row["full"],
            "receipt binding",
        )
        require(
            row["supplied"] == args(plan, name, "default")
            and row["used"] == args(plan, name, job["profile"]),
            "receipt flags",
        )
        require(
            row["code"] == 0
            and not row["stderr"]
            and row["stdout"].strip() == outcomes[line],
            f"{name}:{line} solver mismatch",
        )
    require(not pending, "missing receipt")
    if "unsat" in outcomes.values():
        return 1
    return 3 if "unknown" in outcomes.values() else 0


def prove(plan, name, spec, out):
    job = plan["contracts"][name]
    ms = str(job["timeout_ms"])
    require(os.getenv("SMT_TIMEOUT_MS", ms) == ms, "budget differs from native lock")
    solc = os.getenv("SOLC", "solc")
    z3 = shutil.which("z3")
    require(z3, "missing Z3 command")
    versions = [
        subprocess.check_output([exe, "--version"], text=True).strip()
        for exe in (solc, z3)
    ]
    require(
        plan["solc"] in versions[0]
        and versions[1].startswith("Z3 version " + plan["z3"] + " "),
        "toolchain",
    )
    out.mkdir(parents=True, exist_ok=True)
    log = out / (name + ".log")
    trace = out / (name + ".jsonl")
    require(
        not log.exists() and not trace.exists(), f"{name}: use a fresh output directory"
    )
    print(f"{name}: {job['profile']} at {ms} ms, native lock {DIGEST}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "z3"
        exe.write_text('#!/bin/sh\nexec "$NESP_PY" -B "$NESP_DRIVER" --dispatch "$@"\n')
        exe.chmod(0o700)
        env = dict(
            os.environ,
            NESP_PY=sys.executable,
            NESP_DRIVER=str(Path(__file__).resolve()),
            NESP_CONTRACT=name,
            NESP_TRACE=str(trace),
            NESP_Z3=z3,
            PATH=tmp + os.pathsep + os.environ["PATH"],
            SMT_TIMEOUT_MS=ms,
            OUT_DIR=str(out),
        )
        proc = subprocess.run([str(FORMAL / "run-smtchecker.sh"), name], env=env)
    status = audit(plan, spec, name, log, trace)
    require(
        status == proc.returncode, f"{name}: unexpected prover exit {proc.returncode}"
    )
    if name in LOCAL:
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(FORMAL / "reproduce_local_state.py"),
                "--verify-log",
                str(log),
                "--contract",
                name,
            ],
            check=True,
        )
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", nargs="?")
    parser.add_argument("--out", type=Path, default=Path("out/smtchecker"))
    ns = parser.parse_args()
    out = ns.out.resolve()
    os.chdir(ROOT)
    plan = load()
    specs = validate(plan)
    if ns.contract:
        return prove(plan, ns.contract, specs[ns.contract], out)
    codes = [prove(plan, name, spec, out) for name, spec in sorted(specs.items())]
    return 1 if 1 in codes else max(codes)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--dispatch"]:
        sys.exit(dispatch(sys.argv[2:]))
    sys.exit(main())
