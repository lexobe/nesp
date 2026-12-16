#!/usr/bin/env python3
"""Run solc CHC on one proof contract per compilation, preserving every assert and source line.

Only sibling concrete Spec* contracts are omitted by default. Pass Contract.proveName
to additionally omit other proof methods, preserving all helpers and environment setters. No change to imports, inherited harnesses, model
functions, parameters, preconditions or assertions. A missing or duplicate solver result is an error.
Use separate output directories for reruns so unknowns and errors are preserved.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from extract_model import ROOT, block_end

FORMAL = ROOT / "TESTS/formal"
DECL = re.compile(r"^contract (Spec\w+) is ", re.M)


def focused(source, name, pattern=DECL):
    parts = []
    start = 0
    for m in pattern.finditer(source):
        if m[1] != name:
            end = block_end(source, m.start())
            parts.extend([source[start:m.start()], "\n" * source.count("\n", m.start(), end)])
            start = end
    return "".join(parts) + source[start:]


def assertion_lines(source):
    return [i for i, line in enumerate(source.splitlines(), 1) for _ in re.finditer(r"\bassert\s*\(", line)]


def verify_full_log(path, name, log):
    """Validate the source locations of the unmodified CLI run, including unknowns."""
    source = path.read_text()
    expected = assertion_lines(focused(source, name))
    locations = re.findall(r"CHC: Assertion violation (?:check is safe!|might happen here\.|happens here\.)"
                           r"\s+--> ([^:\n]+):(\d+):", log.read_text())
    if not expected or sorted((p, int(line)) for p, line in locations) != [(str(path), i) for i in expected]:
        sys.exit(f"{name}: incomplete CHC results or unexpected assertion locations: {locations}, expected {expected}")


def prove(target, specs, out, budget):
    c, _, method = target.partition(".")
    path = specs[c]
    # A derived spec may import AnyStateHarness from DirectCreateSpec.sol.
    rel = str(path.relative_to(ROOT))
    source = focused(path.read_text(), c)
    if method:
        methods = re.compile(r"^    function (prove\w+)\(", re.M)
        if methods.findall(source).count(method) != 1:
            raise ValueError("not a unique proof method: " + target)
        source = focused(source, method, methods)
    sources = {rel: {"content": source}}
    if "DirectCreateSpec.sol" in source:
        dep = FORMAL / "DirectCreateSpec.sol"
        sources[str(dep.relative_to(ROOT))] = {"content": focused(dep.read_text(), c)}
    targets = assertion_lines(source)
    model = dict(engine="chc", targets=["assert"], contracts={rel: [c]}, timeout=budget,
                 showProvedSafe=True, showUnproved=True, showUnsupported=True)
    request = dict(language="Solidity", sources=sources, settings=dict(modelChecker=model))
    p = subprocess.run([os.getenv("SOLC", "solc"), "--base-path", ".", "--standard-json"],
                       cwd=ROOT, input=json.dumps(request), capture_output=True, text=True)
    result = dict(contract=target, timeout_ms=budget, safe=[], unknown=[], counterexamples=[], errors=[])
    lines = [p.stderr]
    if p.returncode:
        result["errors"].append("solc exit %s" % p.returncode)
    try:
        diagnostics = json.loads(p.stdout).get("errors", [])
    except ValueError:
        result["errors"].append("invalid compiler output")
        lines.append(p.stdout)
        diagnostics = []
    kinds = {"CHC: Assertion violation check is safe!": "safe",
             "CHC: Assertion violation might happen here.": "unknown",
             "CHC: Assertion violation happens here.": "counterexamples"}
    for d in diagnostics:
        lines.append(d["formattedMessage"])
        kind = kinds.get(d["message"].split("\n")[0])
        if not kind:
            if d.get("errorCode") != "5667":  # Unused parameter after single-order extraction.
                result["errors"].append(d["message"])
            continue
        loc = d["sourceLocation"]
        if loc["file"] != rel:
            result["errors"].append("unexpected assertion in " + loc["file"])
        result[kind].append(source.encode()[:loc["start"]].count(b"\n") + 1)
    if not targets or sorted(result["safe"] + result["unknown"] + result["counterexamples"]) != targets:
        result["errors"].append("solver did not classify exactly the expected assertions " + str(targets))
    result["exit"] = 1 if result["errors"] or result["counterexamples"] else 3 if result["unknown"] else 0
    (out / (target + ".log")).write_text("".join(lines))
    (out / (target + ".json")).write_text(json.dumps(result, sort_keys=True) + "\n")
    print(target, "proved", len(result["safe"]), "unknown", result["unknown"], "counterexamples", result["counterexamples"],
          "errors", result["errors"], flush=True)
    return result["exit"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--timeout-ms", type=int, default=120000)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("contracts", nargs="*")
    args = parser.parse_args()
    subprocess.run([sys.executable, str(FORMAL / "extract_model.py"), "--check"], check=True)
    specs = {c: p for p in FORMAL.glob("*Spec.sol") for c in DECL.findall(p.read_text())}
    names = args.contracts or sorted(specs)
    if not specs or len(names) != len(set(names)) or {n.partition(".")[0] for n in names} - set(specs):
        parser.error("empty suite or unknown/duplicate contract")
    args.out.mkdir(parents=True, exist_ok=False)
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
        codes = list(executor.map(lambda c: prove(c, specs, args.out, args.timeout_ms), names))
    return 1 if 1 in codes else max(codes)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--verify-full-log":
        verify_full_log(pathlib.Path(sys.argv[2]), sys.argv[3], pathlib.Path(sys.argv[4]))
    else:
        sys.exit(main())
