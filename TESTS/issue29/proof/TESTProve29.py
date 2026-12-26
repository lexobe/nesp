#!/usr/bin/env python3
"""TEST #29. Offline refinement of the compiled pure rules against the action table."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

import z3 as z
from z3 import And, If, Not, Or, Implies

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import TESTBinding29
from TESTAst29 import INPUT, OUTPUT, Call, bound, check, parse

ROOT = HERE.parents[2]
SOURCE = Path("CONTRACTS/issue29/TESTRules29.sol")
ADAPTER = Path("CONTRACTS/issue29/TESTNESP29.sol")
MAX = bound("uint256")
TIMEOUT = 120_000
I, X, V, D, L, F, C, W, M, Y, H, VD, DD, WD = range(14)


def one(x, *values):
    return Or(*[x == v for v in values])


def uint(x, top=MAX):
    return And(x >= 0, x <= top)


def clock(stage, now, deadline, g):
    late = If(stage == X, If(now >= deadline + g, H, Y),
              If(stage == V, VD, If(stage == D, DD, If(stage == W, WD, stage))))
    return If(now >= deadline, late, stage)


def table(phase, actor, action, e, q, amount, grant, paused, matches, bps):
    """SPEC/zh/issue29.md section 1. Indices match the twenty rows."""
    buyer, seller = actor == 0, actor == 1
    live = one(phase, X, V, D)
    incoming = And(Not(paused), amount > 0, e + amount <= MAX)
    release = And(Or(live, phase == W), buyer, matches, amount > 0)
    rows = [
        And(phase == I, incoming),
        And(phase == I, buyer),
        And(phase == I, buyer),
        And(phase == I, seller, matches, Not(And(paused, q > 0))),
        And(phase == X, buyer),
        And(one(phase, X, V), seller),
        And(phase == X, seller),
        And(phase == V, buyer),
        And(live, buyer, matches, incoming),
        And(live, seller, matches, 0 < amount, amount < e),
        And(live, seller, matches, e > 0, amount == 0),
        And(matches, Or(And(phase == I, Or(buyer, seller)),
                        And(live, seller), And(phase == Y, buyer))),
        And(Or(live, phase == Y), buyer, matches),
        And(live, seller, matches, grant),
        phase == VD,
        phase == DD,
        And(release, amount < q),
        And(release, amount == q),
        phase == H,
        phase == WD,
    ]
    return Or(*[And(action == k, ok) for k, ok in enumerate(rows)])


def shape(p, e, q, grant):
    """The stored grant can still be set after expiry. A quote is not held."""
    return And(Implies(one(p, W, WD), And(e == 0, q > 0)),
               Implies(grant, And(e > 0, one(p, X, V, D, Y, H, VD, DD))),
               Implies(one(p, L, F, C, M), And(e == 0, q == 0)))


def properties(i, o, a):
    p, e, q, n = (i[key] for key in ("phase", "e", "q", "amount"))
    held = If(p == I, 0, q)
    paid = a in (12, 13, 14)
    missed = Or(a == 18, And(a == 11, p == Y))
    stop = a in (10, 11)
    price_in = n if a in (0, 8) else 0
    bond_in = q if a == 3 else 0
    fee = e * i["bps"] / 10000 if paid else 0
    refund = e if a in (10, 11, 18) else (e - n if a == 9 else 0)
    release = held if paid or a in (17, 19) else (n if a == 16 else 0)
    stage = If(missed, M, If(paid, L, If(a == 15, F,
               If(stop, If(held > 0, W, C),
                  If(Or(a == 19, And(a == 17, p == W)), C,
                     {3: X, 6: V, 7: D}.get(a, p))))))
    grant = Or(a == 8, And(i["grant"], a in (4, 5, 6, 7, 16, 17)))
    expected = dict(stage=stage, grant=grant, refund=refund, payout=e-fee if paid else 0,
                    fee=fee, releaseQ=release, forfeitE=e if a == 15 else 0,
                    forfeitQ=If(Or(a == 15, missed), held, 0))
    # Residual balances follow from both equalities and all eight fields above.
    price = o["e"] + o["refund"] + o["payout"] + o["fee"] + o["forfeitE"]
    bond = o["q"] + o["releaseQ"] + o["forfeitQ"]
    P, G, probe = z.Ints("P G probe")
    # Arbitrary asset tags, including ETH and P == G. No modular wrap in totals.
    before = If(P == probe, e + price_in, 0) + If(G == probe, held + bond_in, 0)
    after = If(P == probe, price, 0) + If(G == probe, bond, 0)
    return And(*[o[k] == v for k, v in expected.items()],
               price == e + price_in, bond == held + bond_in, before == after,
               shape(o["stage"], o["e"], o["q"], o["grant"]), uint(o["stage"], M),
               *[uint(o[k]) for k in OUTPUT if OUTPUT[k] == "uint256"])


def cases(functions):
    stage, now, deadline, g = z.Ints("stage now deadline g")
    timing = Call(functions["phaseAt"], [stage, now, deadline, g])
    times = And(uint(stage, 255), uint(now), uint(deadline), uint(g))
    yield "clock", And(times, Or(Not(timing.safe), timing.value != clock(stage, now, deadline, g))), False

    i = {k: z.Bool(k) if t == "bool" else z.Int(k) for k, t in INPUT.items()}
    types = And(*[uint(i[k], bound(t)) for k, t in INPUT.items() if t != "bool"])
    access = Call(functions["permitted"], i)
    yield "permissions", And(types, Or(Not(access.safe), access.value != table(**i))), False

    p, e, q, grant = (i[k] for k in ("phase", "e", "q", "grant"))
    start = And(types, i["bps"] <= 10000, shape(p, e, q, grant))
    apply = Call(functions["applyRule"], i)
    # Price and bond can be zero or maximal independently. No sum-of-balances cap.
    yield "arithmetic", And(types, i["bps"] <= 10000, access.value, Not(apply.safe)), False
    yield "phase-invariant", And(times, types, stage <= M, shape(stage, e, q, grant),
                                 Not(shape(timing.value, e, q, grant))), False
    allowed = And(start, access.value)
    witnesses = {
        0: And(e == MAX-1, i["amount"] == 1),
        3: And(q == 0, i["paused"]),
        8: And(e == 0, q == 0, i["amount"] == MAX),
        11: And(p == Y, grant),
        12: And(e == MAX, q == MAX, i["bps"] == 10000),
        13: And(e == MAX, i["bps"] == 9999),
        14: And(e == 0, q == 0),
        15: And(e == MAX, q == MAX),
        16: And(p == W, q == MAX, i["amount"] == MAX-1),
        17: And(q == MAX, grant),
        18: And(e == 0, q == 0),
    }
    for a in range(20):
        def fix(expr):
            return z.simplify(z.substitute(expr, (i["action"], z.IntVal(a))))
        valid = fix(allowed)
        yield f"enabled-{a:02}", And(valid, i["actor"] <= 2, witnesses.get(a, True)), True
        claim = And(apply.safe, properties(i, apply.value, a))
        yield f"transition-{a:02}", And(valid, Not(fix(claim))), False

    # Full release before / after the seller's exit in the same live window.
    paths = []
    for actions in ((17, 11), (11, 17)):
        phase, price, bond, right = p, e, q, grant
        refund = released = 0
        path = []
        for a in actions:
            j = dict(i, phase=phase, e=price, q=bond, grant=right, matches=z.BoolVal(True),
                     actor=z.IntVal(int(a == 11)), action=z.IntVal(a), amount=bond if a == 17 else z.IntVal(0))
            guard = Call(functions["permitted"], j)
            effect = Call(functions["applyRule"], j)
            path.extend((guard.safe, guard.value, effect.safe))
            o = effect.value
            phase, price, bond, right = (o[k] for k in ("stage", "e", "q", "grant"))
            refund += o["refund"]
            released += o["releaseQ"]
            path.extend(o[k] == 0 for k in ("fee", "payout", "forfeitE", "forfeitQ"))
        paths.append(And(*path, phase == C, price == 0, bond == 0, Not(right),
                         refund == e, released == q))
    yield "bilateral", And(start, one(p, X, V, D), q > 0, Not(And(*paths))), False


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(out):
    solc = shutil.which(os.environ.get("SOLC", "solc-0.8.31"))
    cli = shutil.which(os.environ.get("Z3", "z3"))
    check(solc and cli, "Set SOLC and Z3 or add solc-0.8.31 and z3 to PATH")
    sources = {name: (ROOT / name).read_bytes() for name in (SOURCE, ADAPTER)}
    for name, data in sources.items():
        (out / name.name).write_bytes(data)
    for code in HERE.glob("TEST*.py"):
        shutil.copyfile(code, out / code.name)
    version = subprocess.check_output([cli, "--version"]).decode().strip()
    check(version.startswith("Z3 version 4.13.3 ") and z.get_version_string() == "4.13.3", version)
    cmd = [solc, "--combined-json", "ast", "@openzeppelin/=lib/openzeppelin-contracts/", str(ADAPTER)]
    comp = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=30)
    (out / "ast.json").write_bytes(comp.stdout)
    (out / "solc.stderr").write_bytes(comp.stderr)
    meta = dict(sources={str(k): sha(v) for k, v in sources.items()}, solc=sha(Path(solc).read_bytes()),
                command=cmd[1:], exit=comp.returncode, z3=sha(Path(cli).read_bytes()),
                version=version, python_z3=z.get_full_version(), timeout_ms=TIMEOUT)
    (out / "build.json").write_text(json.dumps(meta, indent=2) + "\n")
    comp.check_returncode()
    result = json.loads(comp.stdout)
    check(result["version"].startswith("0.8.31+commit.fd3a2265."), result["version"])
    functions = parse(result["sources"][str(SOURCE)]["AST"])
    adapter = result["sources"][str(ADAPTER)]
    binding = TESTBinding29.verify(adapter, sources[ADAPTER], functions)
    (out / "binding.json").write_text(json.dumps(binding, indent=2) + "\n")
    plan = {}
    for name, formula, witness in cases(functions):
        solver = z.Solver()
        solver.add(formula)
        raw = f"(set-option :timeout {TIMEOUT})\n{solver.sexpr()}(check-sat)\n"
        if witness:
            raw += "(get-model)\n"
        check(name not in plan, name)
        (out / f"{name}.smt2").write_text(raw)
        plan[name] = dict(sha256=sha(raw.encode()), expected="sat" if witness else "unsat")
    required = {"clock", "permissions", "arithmetic", "phase-invariant", "bilateral"}
    required.update(f"{kind}-{k:02}" for kind in ("enabled", "transition") for k in range(20))
    check(set(plan) == required and all((plan[k]["expected"] == "sat") == k.startswith("enabled-")
                                        for k in plan), "incomplete plan")
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    failed, unknown = [], []
    for name, spec in plan.items():
        raw = (out / f"{name}.smt2").read_bytes()
        check(sha(raw) == spec["sha256"], name)
        begin = time.monotonic()
        try:
            r = subprocess.run([cli, "-smt2", "-in"], input=raw, capture_output=True,
                               timeout=TIMEOUT/1000 + 10)
            stdout, stderr, code = r.stdout, r.stderr, r.returncode
        except subprocess.TimeoutExpired as err:
            stdout, stderr, code = err.stdout or b"", err.stderr or b"", "timeout"
        (out / f"{name}.stdout").write_bytes(stdout)
        (out / f"{name}.stderr").write_bytes(stderr)
        lines = stdout.decode().splitlines()
        status = lines[0] if lines else ""
        receipt = dict(name=name, **spec, seconds=round(time.monotonic()-begin, 4),
                       exit=code, status=status)
        print(name, status, code, receipt["seconds"], flush=True)
        with (out / "receipts.jsonl").open("a") as log:
            print(json.dumps(receipt), file=log)
        if code or stderr or b"(error" in stdout or (status == "sat" and b"define-fun" not in stdout):
            failed.append(name)
        elif status == "unknown":
            unknown.append(name)
        elif status != spec["expected"] or (status == "unsat" and lines != ["unsat"]):
            failed.append(name)
    check(all((ROOT / k).read_bytes() == v for k, v in sources.items()), "source changed during run")
    print("failed", failed, "unknown", unknown)
    return 1 if failed else 3 if unknown else 0


if __name__ == "__main__":
    out = ROOT / "cache/issue29/proof" / (time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}")
    out.mkdir(parents=True, exist_ok=False)
    print(out, flush=True)
    exit_code = 1
    try:
        exit_code = run(out)
    except Exception:
        (out / "error.txt").write_text(traceback.format_exc())
        raise
    finally:
        (out / "exit").write_text(f"{exit_code}\n")
        (out / "SHA256SUMS").write_text("".join(
            f"{sha(f.read_bytes())}  {f.name}\n" for f in sorted(out.iterdir()) if f.is_file()))
    sys.exit(exit_code)
