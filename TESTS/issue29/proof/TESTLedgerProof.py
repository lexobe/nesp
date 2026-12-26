"""TEST #29 offline outer ledger induction. See TESTLedgerProof.md for assumptions."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback

import z3 as z
from z3 import And, If, Implies, Not, Or, Store

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import TESTBinding29
from TESTAst29 import Call, INPUT, bound, check, parse
from TESTProve29 import ROOT, ADAPTER, SOURCE, MAX, TIMEOUT, shape, sha, uint

PINS = {ADAPTER: "d2554663b13c75b3469b9dbb23e67f4592405e1f1ac8f439a2f094c235faa9d2",
        SOURCE: "8cf31a67789f2ac78ebcbaa276ced1049ec44d4907fcadca4af46f045c8d231a"}


def bindings(adapter, source, functions):
    """Bind posting order and guards to solc's declaration and statement boundaries."""
    result = TESTBinding29.verify(adapter, source, functions)

    def text(stmt):
        start, size, file = map(int, stmt["src"].split(":"))
        check(file == adapter["id"], "source unit")
        return re.sub(r"\s+", "", source[start:start+size].decode())

    nodes = adapter["AST"]["nodes"][-1]["nodes"]
    fns = {f.get("name") or f.get("kind"): f for f in nodes
           if f["nodeType"] in ("FunctionDefinition", "ModifierDefinition")}
    expected = {
        "onlyGov": ["if(msg.sender!=governance)revertInvalid()", "_"],
        "withdraw": ["uint256amount=credits[asset][msg.sender]", "if(amount==0)revertInvalid()",
                     "credits[asset][msg.sender]=0", "_pay(asset,msg.sender,amount)",
                     "emitBalanceWithdrawn(msg.sender,asset,amount)"],
        "withdrawDonation": ["if(amount==0||amount>donationBalance[asset])revertInvalid()",
                             "donationBalance[asset]-=amount", "_pay(asset,to,amount)",
                             "emitDonationWithdrawn(asset,to,amount,msg.sender)"],
        "_receiveExact": ["if(asset==address(0)){if(msg.value!=amount)revertInvalid();}"
                          "else{if(msg.value!=0)revertInvalid();if(amount==0)return;IERC20token=IERC20(asset);"
                          "uint256beforeBal=token.balanceOf(address(this));token.safeTransferFrom(msg.sender,address(this),amount);"
                          "if(token.balanceOf(address(this))-beforeBal!=amount)revertInvalid();}"],
        "_pay": ['if(asset==address(0)){(boolok,)=payable(who).call{value:amount}("");if(!ok)revertInvalid();}'
                 'else{IERC20token=IERC20(asset);uint256beforeBal=token.balanceOf(address(this));'
                 'token.safeTransfer(who,amount);if(beforeBal-token.balanceOf(address(this))!=amount)revertInvalid();}'],
        "receive": [],
    }
    for name, want in expected.items():
        check([text(s) for s in fns[name]["body"]["statements"]] == want, name)
    for name, mods in (("withdraw", ["guarded"]), ("withdrawDonation", ["guarded", "onlyGov"])):
        check([text(m) for m in fns[name]["modifiers"]] == mods, name + " modifiers")
    check(fns["receive"]["stateMutability"] == "payable", "receive")
    create = [text(s) for s in fns["_create"]["body"]["statements"]]
    check(create[2:10] == ["id=nextOrderId++", "Orderstorageo=_orders[id]", "o.client=msg.sender",
                            "o.contractor=t.contractor", "o.tokenAddr=t.tokenAddr", "o.bondToken=t.bondToken",
                            "o.bondRequired=t.bondRequired", "o.forfeitPolicy=DONATE"], "fresh order")
    # Count writes to ledger roots by declaration ID, including writes outside the action router.
    roots = {n["id"]: n["name"] for n in nodes if n.get("stateVariable")}
    writes = {k: [] for k in ("credits", "donationBalance", "lockedForfeitBalance", "nextOrderId")}
    for fn in nodes:
        if fn["nodeType"] != "FunctionDefinition":
            continue
        for n in TESTBinding29.walk(fn):
            lhs = n.get("leftHandSide") if n.get("nodeType") == "Assignment" else None
            if n.get("nodeType") == "UnaryOperation" and n["operator"] in ("++", "--", "delete"):
                lhs = n["subExpression"]
            if lhs is None:
                continue
            while lhs["nodeType"] == "IndexAccess":
                lhs = lhs["baseExpression"]
            name = roots.get(lhs.get("referencedDeclaration"))
            if name in writes:
                writes[name].append(fn["name"])
    check(writes == dict(credits=["_credit", "withdraw"], donationBalance=["_pool", "withdrawDonation"],
                         lockedForfeitBalance=["_pool"], nextOrderId=["_create"]), writes)
    return dict(**result, writes=writes, statements=expected)


def prove(name, pre, post):
    return name, And(pre, Not(post)), "unsat"


def witness(name, condition):
    return "live-" + name, condition, "sat"


def mutation(name, violation):
    return "control-" + name, violation, "sat"


def bridge(functions):
    """Re-derive the two source partitions from the translated library, for all actions."""
    i = {k: z.Bool(k) if t == "bool" else z.Int(k) for k, t in INPUT.items()}
    p, n, q = i["phase"], i["amount"], i["q"]
    start = And(*[uint(i[k], bound(t)) for k, t in INPUT.items() if t != "bool"],
                i["bps"] <= 10000, shape(p, i["e"], q, i["grant"]))
    allowed = Call(functions["permitted"], i)
    effect = Call(functions["applyRule"], i)
    x = effect.value
    for action in range(20):
        def fix(expr):
            return z.simplify(z.substitute(expr, (i["action"], z.IntVal(action))))
        price_in = n if action in (0, 8) else 0
        bond_in = q if action == 3 else 0
        condition = fix(And(start, allowed.value))
        split = And(allowed.safe, effect.safe,
                    i["e"] + price_in == x["e"] + x["refund"] + x["payout"] + x["fee"] + x["forfeitE"],
                    If(p == 0, 0, q) + bond_in == x["q"] + x["releaseQ"] + x["forfeitQ"],
                    *[uint(x[k]) for k in ("e", "q", "refund", "payout", "fee", "releaseQ", "forfeitE", "forfeitQ")])
        yield prove(f"partition-{action:02}", condition, fix(split))
        yield witness(f"partition-{action:02}", And(condition, i["actor"] <= 2))


def at(asset, probe, value):
    return If(asset == probe, value, 0)


def invariant(balance, held, credit, donate, locked, extra):
    return And(uint(balance), held >= 0, credit >= 0, donate >= 0, locked >= 0, extra >= 0,
               balance == held + credit + donate + locked + extra)


def intake():
    asset, value, n, initial, final = z.Ints("asset msgValue amount initial observed")
    transferred = z.Bool("tokenTransferCompleted")
    domain = And(uint(asset, 2**160-1), uint(value), uint(n), uint(initial), uint(final),
                 Implies(asset == 0, initial + value <= MAX))
    # Nonzero token transfers measure the change, zero does not call the token.
    token_ok = And(transferred, final >= initial, final - initial == n)
    admitted = If(asset == 0, value == n, And(value == 0, Or(n == 0, token_ok)))
    delta = If(asset == 0, value, If(n == 0, 0, final - initial))
    short = And(asset != 0, n > 0, final >= initial, final - initial < n)
    yield prove("exact-intake", And(domain, admitted), And(delta == n, initial + delta <= MAX,
                Implies(asset != 0, value == 0)))
    yield prove("intake-reject", And(domain, Or(short, And(asset == 0, value != n),
                And(asset != 0, value > 0))), Not(admitted))
    yield witness("token-intake", And(domain, admitted, asset != 0, n > 0))
    yield witness("eth-intake", And(domain, admitted, asset == 0, n > 0))
    yield witness("short-intake", And(domain, short, value == 0, transferred, Not(admitted)))
    yield witness("zero-token", And(domain, admitted, asset != 0, n == 0, Not(transferred)))

    # A failed call may have tentative writes to several assets before it reverts.
    # EVM rollback is an axiom here. Project each component at an arbitrary key.
    names = "cash held credit donation lock surplus"
    prior, pending = z.Ints(names), z.Ints(" ".join("next_" + k for k in names.split()))
    committed = [If(admitted, new, old) for old, new in zip(prior, pending)]
    yield prove("intake-rollback", And(domain, Not(admitted), invariant(*prior)),
                And(*(x == y for x, y in zip(committed, prior)), invariant(*committed)))


def postings():
    # One arbitrary asset row of each map. No inequality assumption on asset or recipient keys.
    a, p, g, b, s, f, who = z.Ints("asset priceAsset bondAsset buyer seller payee who")
    order, probe = z.Ints("order otherId")
    e, q, end_e, end_q, dp, dq = z.Ints("E Q Enew Qnew receivedPrice receivedBond")
    refund, pay, fee, release, fe, fq = z.Ints("refund payout fee releaseQ forfeitE forfeitQ")
    other, total, d, k, extra, bal = z.Ints("heldElsewhere creditsTotal donated locked surplus cash")
    credits = z.Array("creditsRow", z.IntSort(), z.IntSort())
    held = z.Array("heldRow", z.IntSort(), z.IntSort())
    lock = z.Bool("lockPolicy")
    old = at(p, a, e) + at(g, a, q)
    new = at(p, a, end_e) + at(g, a, end_q)
    incoming = at(p, a, dp) + at(g, a, dq)
    before = invariant(bal, other + old, total, d, k, extra)
    valid = And(before, *[uint(addr, 2**160-1) for addr in (a, p, g, b, s, f, who)],
                uint(order), order > 0, b > 0, b != s, Implies(fee > 0, f > 0),
                Implies(Or(pay > 0, release > 0), s > 0), other >= 0, held[order] == old, credits[who] >= 0, credits[who] <= total,
                *[uint(t) for t in (e, q, end_e, end_q, dp, dq, refund, pay, fee, release, fe, fq)],
                e + dp == end_e + refund + pay + fee + fe, q + dq == end_q + release + fq,
                bal + incoming <= MAX)
    # For each single slot replacement, the sum over a finite map changes by new minus old.
    writes = [(p, b, refund), (p, s, pay), (p, f, fee), (g, s, release)]
    row, aggregate = credits, total
    prefixes = []
    for asset, person, amount in writes:
        delta = at(asset, a, amount)
        prior = row[person]
        row = Store(row, person, prior + delta)
        aggregate = aggregate - prior + row[person]
        prefixes.append(uint(row[who]))
    orders = Store(held, order, new)
    held_sum = other + old - held[order] + orders[order]
    # Policy is fixed for both legs. Both use +=, including p == g.
    d1 = d + If(lock, 0, at(p, a, fe)) + If(lock, 0, at(g, a, fq))
    k1 = k + If(lock, at(p, a, fe), 0) + If(lock, at(g, a, fq), 0)
    pools = at(p, a, fe) + at(g, a, fq)
    cash = bal + incoming
    yield prove("custody", valid, invariant(cash, held_sum, aggregate, d1, k1, extra))
    yield prove("order-frame", valid, And(orders[order] == new,
                Implies(probe != order, orders[probe] == held[probe]), held_sum == other + new))
    expected = at(p, a, If(who == b, refund, 0) + If(who == s, pay, 0) + If(who == f, fee, 0))
    expected += at(g, a, If(who == s, release, 0))
    yield prove("credit-frame", valid, And(row[who] == credits[who] + expected,
                aggregate == total + at(p, a, refund + pay + fee) + at(g, a, release)))
    yield prove("pool-frame", valid, And(d1 == d + If(lock, 0, pools),
                k1 == k + If(lock, pools, 0), k1 >= k, uint(k1), uint(d1)))
    yield prove("capacity", valid, And(*prefixes, uint(aggregate), row[who] <= aggregate, uint(held_sum)))
    # A concrete valid partition with non-zero prior credits from another order.
    sale = And(valid, a == p, p == g, b != s, s == f, who == s, e == 100, q == 20,
               pay == 90, fee == 10, release == 20, dp == 0, dq == 0,
               other == 30, total == 8, credits[s] == 8, extra == 1)
    yield witness("same-payee", And(sale, row[who] == 128))
    # Allow another order to credit the same account, possibly on another asset.
    owner, second_asset, amount, other_id = z.Ints("secondOwner secondAsset amount otherOrder")
    credit = at(second_asset, a, amount)
    elsewhere = And(valid, uint(other_id), other_id > 0, other_id != order, uint(amount),
                    uint(owner, 2**160-1), uint(second_asset, 2**160-1), credit <= other)
    both = Store(row, owner, row[owner] + credit)
    reverse = Store(credits, owner, credits[owner] + credit)
    for asset, person, value in writes:
        reverse = Store(reverse, person, reverse[person] + at(asset, a, value))
    yield prove("cross-order", elsewhere, And(both[who] == reverse[who],
                both[who] == credits[who] + expected + If(owner == who, credit, 0),
                invariant(cash, held_sum - credit, aggregate + credit, d1, k1, extra)))
    yield witness("cross-order", And(elsewhere, sale, owner == s, second_asset == p,
                                    amount == 30, both[who] == 158))
    yield witness("different-assets", And(valid, a == p, p != g, fe > 0, fq > 0, other > 0, lock))
    yield witness("both-locked", And(valid, a == p, p == g, lock, fe > 0, fq > 0, k1 > k))
    yield witness("both-donated", And(valid, a == p, p == g, Not(lock), fe > 0, fq > 0, d1 > d))
    yield witness("full-capacity", And(valid, bal == MAX, a == p, p == g, fee > 0, pay > 0, release > 0))
    # Negative controls change the mathematical posting rule only.
    overwrite = Store(row, s, credits[s] + at(g, a, release))
    yield mutation("overwrite-credit", And(sale, overwrite[s] != credits[s] + expected))
    forfeit = And(valid, lock, a == p, a == g, fe == e, fq == q, fe > 0, fq > 0, dp == 0, dq == 0)
    yield mutation("omit-bond", And(forfeit,
                  Not(invariant(cash, held_sum, aggregate, d1, k + at(p, a, fe), extra))))
    yield mutation("wrong-policy", And(forfeit, d + pools != d1))


def global_steps():
    a, asset, who, actor, gov, core, to = z.Ints("probe asset who actor gov core to")
    h, c, d, k, x, cash, n = z.Ints("held total donated locked surplus cash amount")
    row = z.Array("creditRow", z.IntSort(), z.IntSort())
    initial = invariant(cash, h, c, d, k, x)
    yield prove("initial", uint(cash), invariant(cash, 0, 0, 0, 0, cash))
    i, j, next_id = z.Ints("id probeId nextId")
    orders = z.Array("orders", z.IntSort(), z.IntSort())
    # The arbitrary unissued slot is zero before allocation. Composition with
    # action 0 accounts for a combined create-and-fund, with fresh E = Q = 0.
    fresh = And(1 <= next_id, next_id < MAX, j >= next_id, orders[j] == 0, orders[next_id] == 0)
    updated = Store(orders, next_id, n)
    yield prove("fresh-order", And(fresh, uint(n)), And(updated[next_id] == n,
                Implies(j >= next_id + 1, updated[j] == 0),
                Implies(i < next_id, updated[i] == orders[i])))
    yield prove("unissued-frame", And(i >= 1, i < next_id, j >= next_id, orders[j] == 0),
                Store(orders, i, n)[j] == 0)
    incoming = at(asset, a, n)
    ingress = And(initial, uint(n), uint(cash + incoming))
    yield prove("surplus", ingress, invariant(cash + incoming, h, c, d, k, x + incoming))
    yield witness("surplus", And(ingress, a == asset, n > 0, k > 0))
    yield mutation("surplus-as-credit", And(ingress, a == asset, n > 0,
                  Not(invariant(cash + incoming, h, c + incoming, d, k, x + incoming))))

    for donation in (False, True):
        label = "donation" if donation else "withdraw"
        hit = a == asset
        debit = at(asset, a, n)
        # The same address can receive credits, own other orders and be governance.
        auth = actor == gov if donation else z.BoolVal(True)
        bound_ok = n <= d if donation else n == row[actor]
        domain = And(initial, uint(n), actor != 0, core != 0, row[actor] >= 0, row[actor] <= c,
                     *[uint(t, 2**160-1) for t in (a, asset, who, actor, gov, core, to)])
        allowed = And(n > 0, auth, Implies(hit, bound_ok))
        pre = And(domain, allowed)
        receiver = to if donation else actor
        self_eth = And(asset == 0, receiver == core)
        # ETH paid to the contract itself enters its empty receive function.
        # A standard token self-transfer cannot satisfy the positive debit check.
        paid = z.Bool("transferAccepted")
        succeeds = And(paid, Or(asset == 0, receiver != core))
        committed = And(pre, succeeds)
        changed = row if donation else If(hit, Store(row, actor, 0), row)
        c1 = c - row[actor] + changed[actor]
        d1 = d - debit if donation else d
        returned = If(self_eth, debit, 0)
        b1, x1 = cash - debit + returned, x + returned
        yield prove(label, committed, And(invariant(b1, h, c1, d1, k, x1), cash >= debit,
                    c1 == (c if donation else c - debit), d1 == (d - debit if donation else d),
                    changed[who] == If(And(hit, who == actor, not donation), 0, row[who]),
                    Implies(Not(hit), And(b1 == cash, x1 == x, changed == row, c1 == c, d1 == d))))
        # Model EVM atomic rollback explicitly at the transaction boundary.
        post = [If(succeeds, new, old) for new, old in
                [(changed, row), (c1, c), (d1, d), (b1, cash), (x1, x)]]
        failed = And(pre, Not(succeeds))
        yield prove(label + "-rollback", failed, And(*(a1 == a0 for a1, a0 in zip(post, (row, c, d, cash, x)))))
        yield witness(label, And(committed, hit, receiver != core, c > 0, d > 0, k > 0, x > 0))
        yield witness(label + "-failed", And(failed, hit, Not(paid), receiver != core))
        yield mutation(label + "-keep-debit", And(failed, hit, Not(paid),
                      Not(invariant(cash, h, c1, d1, k, x))))
        if donation:
            blocked = And(domain, hit, Or(actor != gov, n == 0, n > d))
            yield prove("donation-guard", blocked, And(Not(allowed), If(allowed, d1, d) == d))
            yield witness("unauthorized", And(blocked, actor != gov, 0 < n, n <= d, paid))
            yield witness("eth-self", And(committed, hit, self_eth, b1 == cash, x1 > x))
            yield witness("token-self-reject", And(failed, hit, paid, asset != 0, receiver == core))
        else:
            yield prove("no-second-payment", And(committed, hit), changed[actor] == 0)


def cases(functions):
    yield from bridge(functions)
    yield from intake()
    yield from postings()
    yield from global_steps()


def run(out):
    solc = shutil.which(os.getenv("SOLC", "solc-0.8.31"))
    cli = shutil.which(os.getenv("Z3", "z3"))
    check(solc and cli, "missing compiler or solver")
    inputs = {p: (ROOT / p).read_bytes() for p in PINS}
    inputs.update({p.relative_to(ROOT): p.read_bytes() for p in HERE.glob("TEST*.py")})
    for p, raw in inputs.items():
        (out / p.name).write_bytes(raw)
    check(all(sha(inputs[p]) == digest for p, digest in PINS.items()), "review sources before rebinding")
    version = subprocess.check_output([cli, "--version"], text=True).strip()
    check(version.startswith("Z3 version 4.13.3 ") and z.get_version_string() == "4.13.3", version)
    cmd = [solc, "--combined-json", "ast", "@openzeppelin/=lib/openzeppelin-contracts/", str(ADAPTER)]
    proc = subprocess.run(cmd, cwd=ROOT, timeout=30, capture_output=True)
    (out / "ast.json").write_bytes(proc.stdout)
    (out / "solc.stderr").write_bytes(proc.stderr)
    meta = dict(sources={str(p): sha(raw) for p, raw in inputs.items()}, timeout_ms=TIMEOUT,
                solc=sha(Path(solc).read_bytes()), compiler_args=cmd[1:], compiler_exit=proc.returncode,
                z3=sha(Path(cli).read_bytes()), z3py=z.get_full_version(), version=version)
    (out / "build.json").write_text(json.dumps(meta, indent=2) + "\n")
    proc.check_returncode()
    compiled = json.loads(proc.stdout)
    check(compiled["version"].startswith("0.8.31+commit.fd3a2265."), compiled["version"])
    functions = parse(compiled["sources"][str(SOURCE)]["AST"])
    binding = bindings(compiled["sources"][str(ADAPTER)], inputs[ADAPTER], functions)
    (out / "binding.json").write_text(json.dumps(binding, indent=2) + "\n")

    plan = {}
    for name, phi, expected in cases(functions):
        solver = z.Solver()
        solver.add(phi)
        raw = f"(set-option :timeout {TIMEOUT})\n{solver.sexpr()}(check-sat)\n"
        if expected == "sat":
            raw += "(get-model)\n"
        check(name not in plan, name)
        (out / f"{name}.smt2").write_bytes(raw.encode())
        plan[name] = dict(sha256=sha(raw.encode()), expected=expected)
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    claims = set("initial fresh-order unissued-frame exact-intake intake-reject intake-rollback custody "
                 "order-frame credit-frame pool-frame capacity cross-order surplus withdraw withdraw-rollback "
                 "no-second-payment donation donation-guard donation-rollback".split())
    claims.update(f"partition-{i:02}" for i in range(20))
    live = set("token-intake eth-intake short-intake zero-token same-payee cross-order different-assets "
               "both-locked both-donated full-capacity surplus withdraw withdraw-failed donation donation-failed "
               "unauthorized eth-self token-self-reject".split())
    live.update(f"partition-{i:02}" for i in range(20))
    controls = set("overwrite-credit omit-bond wrong-policy surplus-as-credit withdraw-keep-debit "
                   "donation-keep-debit".split())
    inventory = {k: "unsat" for k in claims} | {"live-" + k: "sat" for k in live} | {
        "control-" + k: "sat" for k in controls}
    check(inventory == {name: x["expected"] for name, x in plan.items()}, "unexpected proof inventory")
    failed, unknown = [], []
    for name, spec in plan.items():
        raw = (out / f"{name}.smt2").read_bytes()
        check(sha(raw) == spec["sha256"], "query changed")
        begin = time.monotonic()
        try:
            p = subprocess.run([cli, "-smt2", "-in"], input=raw, capture_output=True, timeout=TIMEOUT/1000+10)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            stdout, stderr, code = exc.stdout or b"", exc.stderr or b"", "timeout"
        (out / f"{name}.stdout").write_bytes(stdout)
        (out / f"{name}.stderr").write_bytes(stderr)
        lines = stdout.decode().splitlines()
        status = lines[0] if lines else ""
        receipt = dict(name=name, **spec, seconds=round(time.monotonic()-begin, 4), exit=code, status=status)
        print(name, status, code, receipt["seconds"], flush=True)
        with (out / "receipts.jsonl").open("a") as f:
            print(json.dumps(receipt), file=f)
        if code or stderr or b"(error" in stdout or (status == "sat" and b"define-fun" not in stdout):
            failed.append(name)
        elif status == "unknown":
            unknown.append(name)
        elif status != spec["expected"] or (status == "unsat" and lines != ["unsat"]):
            failed.append(name)
    check(all((ROOT / p).read_bytes() == raw for p, raw in inputs.items()), "inputs changed during run")
    print("failed", failed, "unknown", unknown)
    return 1 if failed else 3 if unknown else 0


if __name__ == "__main__":
    out = ROOT / "cache/issue29/ledger-proof" / (time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}")
    out.mkdir(parents=True, exist_ok=False)
    print(out, flush=True)
    code = 1
    try:
        code = run(out)
    except Exception:
        (out / "error.txt").write_text(traceback.format_exc())
        raise
    finally:
        (out / "exit").write_text(f"{code}\n")
        (out / "SHA256SUMS").write_text("".join(
            f"{sha(f.read_bytes())}  {f.name}\n" for f in sorted(out.iterdir()) if f.is_file()))
    sys.exit(code)
