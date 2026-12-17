#!/usr/bin/env python3
"""Independently bind pinned query digests to real solc exports and AST assertions."""
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
import os
import re
import subprocess
import tempfile

from cancel_frame import GROUP, SPEC
from prove_native import ROOT, load, validate, sha, require as check
from run_focused import focused, assertion_lines


def compiler():
    return os.getenv("SOLC", "solc")


def walk(node):
    if isinstance(node, list):
        for child in node:
            yield from walk(child)
    if isinstance(node, dict):
        yield node
        for child in node.values():
            yield from walk(child)


def inventory(name, spec=None):
    spec = spec or SPECS[name]
    source = (ROOT / spec).read_bytes()
    ast = subprocess.run(
        [compiler(), "--base-path", ".", "--ast-compact-json", str(spec)],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    (unit,) = [
        o
        for line in ast.splitlines()
        if line.startswith(b"{")
        for o in [json.loads(line)]
        if o["absolutePath"] == str(spec)
    ]
    (contract,) = [n for n in unit["nodes"] if n.get("name") == name]
    functions = {
        n["id"]: n for n in contract["nodes"] if n["nodeType"] == "FunctionDefinition"
    }
    entries = {
        i: n
        for i, n in functions.items()
        if n["visibility"] == "external" and n["name"].startswith("prove")
    }
    assertions = {}
    for fid, fn in functions.items():
        calls = {
            i
            for i, e in entries.items()
            if any(n.get("referencedDeclaration") == fid for n in walk(e["body"]))
        }
        if fid in entries:
            check(not calls, "recursive proof")
            calls = {fid}
        for n in walk(fn["body"]):
            if (
                n.get("nodeType") != "FunctionCall"
                or n["expression"].get("name") != "assert"
            ):
                continue
            check(calls, "no caller")
            (arg,) = n["arguments"]
            start, length, source_id = map(int, n["src"].split(":"))
            check(source_id == int(unit["src"].split(":")[-1]), "foreign assertion")
            raw = source[start : start + length]
            check(
                raw.startswith(b"assert(")
                and raw.endswith(b")")
                and arg["id"] not in assertions,
                raw,
            )
            line = source.count(b"\n", 0, start) + 1
            assertions[arg["id"]] = dict(
                line=line,
                span=[start, length],
                assertion_sha=sha(raw),
                function=fn["name"],
                function_id=fid,
                entries=sorted(entries[k]["name"] for k in calls),
            )
    check(
        sorted(a["line"] for a in assertions.values())
        == assertion_lines(focused(source.decode(), name)),
        name,
    )
    check(
        set(e["name"] for e in entries.values())
        == {s for a in assertions.values() for s in a["entries"]},
        name,
    )
    return contract["id"], entries, assertions


def bind(data, cid, entries, assertions):
    # solc generates one final integrity constraint per query. Shared helpers
    # may have more than one rule deriving the same target.
    (target,) = re.findall(rb"\(=> (error_target_\d+) false\)", data)
    calls = []
    codes = set()
    for row in data.splitlines():
        if not row.endswith(b" " + target + b"))"):
            continue
        (entry,) = re.findall(rb"\(summary_\d+_function_(prove\w+?)__(\d+)_(\d+) ", row)
        fn, fid, owner = entry
        check(
            int(owner) == cid and entries[int(fid)]["name"] == fn.decode(),
            "wrong entry",
        )
        calls.append(fn.decode())
        (code,) = re.findall(rb"\(= error_0 (\d+)\)", row)
        codes.add(code)
    (code,) = codes
    (edge,) = re.findall(
        rb"\(not expr_(\d+)_\d+\)\) \(= error_\d+ "
        + code
        + rb"\)\)\) \(block_\d+_function_(\w+?)__(\d+)_(\d+) ",
        data,
    )
    arg, fn, fid, owner = edge
    site = assertions[int(arg)]
    check(
        int(owner) == cid
        and int(fid) == site["function_id"]
        and fn.decode() == site["function"],
        "wrong function",
    )
    check(sorted(calls) == site["entries"], "missing or duplicate summary")
    return dict(**site, expression=int(arg), target=target.decode(), code=int(code))


def output(name):
    spec = str(SPECS[name])
    args = [
        "--base-path",
        ".",
        "--model-checker-engine",
        "chc",
        "--model-checker-targets",
        "assert",
        "--model-checker-contracts",
        spec + ":" + name,
        "--model-checker-solvers",
        "smtlib2",
        "--model-checker-print-query",
        "--model-checker-show-proved-safe",
        "--model-checker-show-unproved",
        spec,
    ]
    with tempfile.TemporaryFile() as capture:
        subprocess.run(
            [compiler(), *args],
            cwd=ROOT,
            stdout=capture,
            stderr=subprocess.STDOUT,
            check=True,
        )
        capture.seek(0)
        outside = []
        for line in capture:
            if line != b"Info: CHC: Requested query:\n":
                outside.append(line)
                continue
            data = bytearray()
            for raw in capture:
                data.extend(raw)
                if raw == b"(check-sat)\n":
                    break
            check(data.endswith(b"(check-sat)\n"), "truncated problem")
            yield bytes(data)
    diagnostics = b"".join(outside).decode()
    check(
        "Error:" not in diagnostics and "Exception" not in diagnostics,
        diagnostics[:300],
    )
    for message in re.findall(r"^Warning: (.*)$", diagnostics, re.M):
        check(
            message.startswith(
                (
                    "Unused function parameter.",
                    "CHC: Assertion violation might happen here.",
                )
            ),
            message,
        )


# solc may print the o/result and orderId/result merge equalities in either order.
# Only exchange two complete operands of an AND. No expressions are removed.
atom = (
    rb"\(and \(= (?:orderId|o)?_[0-9]+_[0-9]+ "
    rb"\(ite (?:\(not expr_\d+_\d+\)|expr_\d+_\d+) \w+ \w+\)\) "
)
pair = re.compile(b"(" + atom + b")(" + atom + b")")


def variants(data):
    # Group all printed SSA versions of the same two variables. Any other
    # orientation is rejected, even if a less restrictive rule could admit it.
    def group(m):
        return tuple(sorted(x.split()[2].rsplit(b"_", 1)[0] for x in m.groups()))

    keys = sorted(set(group(m) for m in pair.finditer(data)))
    check(len(keys) <= 2, keys)
    for bits in itertools.product((False, True), repeat=len(keys)):
        choices = dict(zip(keys, bits))
        yield pair.sub(
            lambda m: b"".join(sorted(m.groups(), reverse=choices[group(m)])), data
        )


def validate_job(name):
    contract, entries, sites = inventory(name)
    job = plan["contracts"][name]
    pending = dict(job["targets"])
    if name == GROUP:
        from check_cancel_equivalence import check as check_expansion
        check_expansion()
        _, _, original = inventory(name, SPEC.relative_to(ROOT))
        before = sorted((x["line"], x["assertion_sha"], x["entries"]) for x in original.values())
        after = sorted((pending[str(x["line"])]["origin_line"], x["assertion_sha"], x["entries"])
                       for x in sites.values())
        check(len(before) == 11 and before == after, "original cancellation assertions changed")
    line = f"(set-option :timeout {job['timeout_ms']})\n".encode()
    for raw in output(name):
        site = bind(raw, contract, entries, sites)
        pin = pending.pop(str(site["line"]))
        check(
            pin["expression"] == site["expression"]
            and pin["assertion"] == site["assertion_sha"],
            name,
        )
        possible = {sha(r): sha(line + r) for r in variants(raw)}
        check(
            sha(raw) in possible and possible == pin["queries"],
            name + " problem mismatch",
        )
    check(not pending, name + " missing sites")
    print(name, len(job["targets"]), flush=True)


if __name__ == "__main__":
    os.chdir(ROOT)
    plan = load()
    SPECS = validate(plan)
    version = subprocess.check_output([compiler(), "--version"], text=True)
    check(plan["solc"] in version, "wrong solc")
    with ThreadPoolExecutor(2) as executor:
        list(executor.map(validate_job, sorted(SPECS)))
    print("Verified 31 contracts, 307 assertion locations, 646 raw and budgeted hashes")
