#!/usr/bin/env python3
"""TEST NESP 36. Offline incremental proof and independent permission matrix."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import z3 as z
from z3 import And, Or, Not, Implies, If

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = (
    [str(HERE)] + [str(ROOT / "TESTS" / v / "proof") for v in ("issue33", "issue29")]
)
import TESTModel33 as model
from TESTLedgerProof import prove, witness, mutation
from TESTAccounting36 import account, retry, delivery
from TESTAst29 import bound
from TESTModel33 import uint, one, Call, INPUT, MAX

CORE = "CONTRACTS/issue36/TESTNESP36.sol"
KERNEL = "CONTRACTS/issue33/TESTRules33.sol"
OLD = "CONTRACTS/issue33/TESTNESP33.sol"
TABLE = HERE.parent / "TEST-permissions.csv"
BUDGET = 120000


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compile_ast():
    compiler = shutil.which(os.getenv("SOLC", "solc-0.8.31"))
    require(
        compiler and z.get_version_string() == "4.13.3",
        "solc-0.8.31 and z3-solver 4.13.3 required",
    )
    proc = subprocess.run(
        [
            compiler,
            "--combined-json",
            "ast",
            "@openzeppelin/=lib/openzeppelin-contracts/",
            CORE,
            OLD,
        ],
        cwd=ROOT,
        capture_output=True,
        timeout=45,
    )
    require(proc.returncode == 0, proc.stderr.decode())
    build = json.loads(proc.stdout)
    require(build["version"].startswith("0.8.31+commit.fd3a2265."), "compiler version")
    print("TEST matrix", hashlib.sha256(TABLE.read_bytes()).hexdigest())
    print("TEST tools", build["version"], z.get_full_version())
    for f in (CORE, KERNEL, OLD):
        print("TEST source", f, hashlib.sha256((ROOT / f).read_bytes()).hexdigest())
    return build["sources"]


def shell(units):
    def contract(path):
        buf = (ROOT / path).read_bytes()

        def text(node):
            idx, size, source = map(int, node["src"].split(":"))
            require(source == units[path]["id"], "source mismatch")
            return re.sub(
                r"\s+", "", re.sub(r"//[^\n]*", "", buf[idx : idx + size].decode())
            )

        (c,) = (
            n
            for n in units[path]["AST"]["nodes"]
            if n["nodeType"] == "ContractDefinition"
        )
        require(not c["baseContracts"], "unexpected inheritance")
        f = {}
        for n in c["nodes"]:
            name = n.get("name") or n.get("kind")
            if n["nodeType"] in ("FunctionDefinition", "ModifierDefinition"):
                require(name not in f, "overload")
                f[name] = n
        return c, f, text

    _, prior, oldtext = contract(OLD)
    c, now, text = contract(CORE)
    require(c["name"] == "TESTNESP36", "version")
    require(set(prior) - set(now) == {"setForfeitPolicy", "_pool"}, "obsolete routes")
    require(
        set(now) - set(prior)
        == {
            "setBurn",
            "retryBurn",
            "deliverBurn",
            "_balance",
            "_donate",
            "_attempt",
            "_requireGas",
            "_routeForfeit",
        },
        "new route inventory",
    )
    common = (set(now) & set(prior)) - {"_book"}
    for k in common:
        require(text(now[k]) == oldtext(prior[k]), "unreviewed divergence " + k)
    decl = {n["name"]: text(n) for n in c["nodes"] if n.get("stateVariable")}
    for k, val in [
        ("DONATE", "1"),
        ("BURN", "2"),
        ("VERSION", "36"),
        ("BURN_SINK", "0x000000000000000000000000000000000000dead"),
    ]:
        require(("publicconstant" + k + "=" + val).lower() in decl[k].lower(), k)
    require(
        decl["ATTEMPT_GAS"] == "uint256privateconstantATTEMPT_GAS=240_000"
        and decl["EXIT_GAS"] == "uint256privateconstantEXIT_GAS=60_000",
        "child and reserve amounts",
    )
    require("lockedForfeitBalance" not in decl, "legacy storage")

    def body(k):
        return [text(n) for n in now[k]["body"]["statements"]]

    require("o.forfeitPolicy=DONATE" in body("_create"), "default")
    require(
        body("setBurn")
        == [
            "Orderstorageo=_orders[id]",
            "if(o.state>3||o.forfeitPolicy!=DONATE||observed!=termsHash(id))revertInvalid()",
            "if(msg.sender!=o.client&&(o.state==0||msg.sender!=o.contractor))revertInvalid()",
            "if(offers[id].maker!=address(0)){emitProposalCleared(id,o.revision,2);deleteoffers[id];}",
            "o.forfeitPolicy=BURN",
            "o.revision++",
            "emitRevised(id,o.revision,2,msg.sender)",
            "emitForfeitPolicySet(id,BURN)",
        ],
        "switch effects",
    )
    for k in ["setBurn", "retryBurn"]:
        require(
            [text(m) for m in now[k]["modifiers"]] == ["guarded"]
            and now[k]["visibility"] == "external",
            k,
        )
    prior_posts = [
        oldtext(n)
        for n in prior["_book"]["body"]["statements"]
        if "_pool(" not in oldtext(n)
    ]
    require(
        body("_book")
        == prior_posts
        + [
            "if(out.forfeitE!=0||out.forfeitQ!=0){_routeForfeit(id,o,out);}",
        ],
        "positive forfeiture only",
    )
    require(
        body("_routeForfeit") == [
            "if(o.forfeitPolicy==DONATE){if(out.forfeitE!=0)_donate(id,o.tokenAddr,out.forfeitE,false);"
            "if(out.forfeitQ!=0)_donate(id,o.bondToken,out.forfeitQ,true);return;}",
            "if(out.forfeitE!=0)pendingBurn[id][o.tokenAddr][false]=out.forfeitE",
            "if(out.forfeitQ!=0)pendingBurn[id][o.bondToken][true]=out.forfeitQ",
            "_requireGas(out.forfeitE!=0&&out.forfeitQ!=0?2:1)",
            "if(out.forfeitE!=0)_attempt(id,o.tokenAddr,false,out.forfeitE)",
            "if(out.forfeitQ!=0)_attempt(id,o.bondToken,true,out.forfeitQ)",
        ],
        "postings",
    )
    require(
        body("_donate")
        == [
            "donationBalance[asset]+=amount",
            "emitPoolCredited(id,asset,amount,DONATE,fromBond)",
        ],
        "donation",
    )
    require(
        body("retryBurn")
        == [
            "uint256amount=pendingBurn[id][asset][fromBond]",
            "if(amount==0)revertInvalid()",
            "_requireGas(1)",
            "return_attempt(id,asset,fromBond,amount)",
        ],
        "retry",
    )
    require(
        body("_requireGas")
        == ["if(gasleft()<legs*ATTEMPT_GAS+EXIT_GAS)revertInvalid()"],
        "gas floor",
    )
    require(
        body("_attempt")
        == [
            "bytesmemorydata=abi.encodeCall(this.deliverBurn,(id,asset,fromBond))",
            "uint256budget=ATTEMPT_GAS",
            'assembly("memory-safe"){delivered:=call(budget,address(),0,add(data,32),mload(data),0,0)}',
            "if(!delivered)emitBurnPending(id,asset,fromBond,amount)",
        ],
        "isolation",
    )
    require(
        body("deliverBurn")
        == [
            "uint256amount=pendingBurn[id][asset][fromBond]",
            "if(amount==0||sentBurn[id][asset][fromBond]!=0)revertInvalid()",
            "if(msg.sender!=address(this)||busy!=2)revertInvalid()",
            "uint256beforeCore=_balance(asset,address(this))",
            "uint256beforeSink=_balance(asset,BURN_SINK)",
            'if(asset==address(0)){(boolok,)=BURN_SINK.call{value:amount}("");if(!ok)revertInvalid();}'
            "else{(boolok,bytesmemorydata)=asset.call(abi.encodeCall(IERC20.transfer,(BURN_SINK,amount)));"
            "if(!ok||asset.code.length==0)revertInvalid();"
            "if(data.length!=0&&(data.length!=32||abi.decode(data,(uint256))!=1))revertInvalid();}",
            "if(_balance(asset,address(this))!=beforeCore-amount||_balance(asset,BURN_SINK)!=beforeSink+amount)"
            "{revertInvalid();}",
            "deletependingBurn[id][asset][fromBond]",
            "sentBurn[id][asset][fromBond]=amount",
            "emitBurnDelivered(id,asset,fromBond,amount)",
        ],
        "sink checks",
    )
    require(
        body("_balance")
        == [
            "if(asset==address(0))returnaccount.balance",
            "(boolok,bytesmemorydata)=asset.staticcall(abi.encodeCall(IERC20.balanceOf,(account)))",
            "if(!ok||data.length!=32)revertInvalid()",
            "returnabi.decode(data,(uint256))",
        ],
        "readback",
    )
    print(
        "TEST shell structural comparison",
        len(common),
        f"unchanged functions/modifiers, {len(now)-len(common)} changed or added",
    )


def matrix():
    """Independent authority by effective phase. Input rows order does not matter."""
    columns = [
        "pending_0",
        "delivery_1",
        "review_2",
        "dispute_3",
        "choice_9",
        "delivery_due_10",
        "review_due_11",
        "dispute_due_12",
        "closed_4_5_6_8",
    ]
    accepted = [
        dict(zip([0, 1, 2, 3, 11], ["any", "buyer", "buyer", "seller", "either party"]))
    ]
    for phase in (1, 2, 3):
        choices = {
            2: "either party",
            8: "buyer",
            9: "seller",
            12: "buyer",
            16: "buyer",
            20: "seller",
            21: "either party",
            22: "other party",
            23: "maker",
        }
        if phase == 1:
            choices.update({4: "buyer", 5: "seller", 6: "seller"})
        if phase == 2:
            choices.update({5: "seller", 7: "buyer"})
        accepted.append(choices)
    accepted.extend(
        [
            {2: "either party", 12: "buyer", 24: "buyer"},
            {2: "either party", 18: "any"},
            {2: "either party", 14: "any"},
            {2: "either party", 15: "any"},
            {25: "any"},
        ]
    )
    names = """depositEscrow setContractor setBurn acceptOrder extendDue extendReview markReady
             raiseDispute increasePrice returnPrice retired cancelOrder settle retired timeoutSettle
             timeoutForfeit releaseBond retired timeoutDelivery retired increaseBond propose
             acceptProposal withdrawProposal lateRefund retryBurn""".split()
    cells = []
    with TABLE.open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            a = 25 if row["action"] == "-" else int(row["action"])
            require(row["entry"] == names[a], "entry " + str(a))
            for col, table in zip(columns, accepted, strict=True):
                cells.append((a, col))
                require(row[col] == table.get(a, "-"), str((a, col, row[col])))
            off = a in (0, 8, 10, 13, 17, 19, 20)
            require(
                row["while_paused"]
                == ("no" if off else "zero bond only" if a == 3 else "yes"),
                "paused " + str(a),
            )
    require(
        len(cells) == len(set(cells)) == 26 * len(columns)
        and {a for a, _ in cells} == set(range(26)),
        "table",
    )
    print("TEST table", len(cells), "role/phase cells and 26 pause conditions")


def policy(fn):
    st, t, d, g, actor, choice, rev = z.Ints(
        "state timestamp deadline lateLength actor policy revision"
    )
    seen, paused, has_offer = z.Bools("currentTerms paused hasOffer")
    timer = Call(fn["phaseAt"], [st, t, d, g])
    phase = timer.value
    valid = And(
        one(st, 0, 1, 2, 3, 4, 5, 6, 8),
        uint(t),
        uint(d),
        uint(g),
        g > 0,
        uint(actor, 2),
        one(choice, 1, 2),
        rev > 0,
        rev < MAX,
    )

    # Independent switch equation over the storage guard bound above. 0=B, 1=S, 2=other.
    def permitted(state, policy):
        return And(
            state <= 3, policy == 1, seen, Or(actor == 0, And(state != 0, actor == 1))
        )

    switch = permitted(st, choice)
    target = And(
        choice == 1,
        seen,
        Or(
            And(phase == 0, actor == 0),
            And(one(phase, 1, 2, 3, 9, 10, 11, 12), one(actor, 0, 1)),
        ),
    )
    after = If(switch, 2, choice)
    rev1 = If(switch, rev + 1, rev)
    proposal1 = And(has_offer, Not(switch))
    yield prove("switch-role", valid, And(timer.safe, switch == target))
    yield prove(
        "switch-once",
        valid,
        And(
            after >= choice,
            Implies(
                switch,
                And(
                    after == 2,
                    Not(permitted(st, after)),
                    rev1 == rev + 1,
                    uint(rev1),
                    Not(proposal1),
                ),
            ),
            Implies(
                Not(switch), And(after == choice, rev1 == rev, proposal1 == has_offer)
            ),
        ),
    )
    # A later action may be executed after a natural window change. It cannot go backwards.
    later = z.Int("later")
    clock2 = Call(fn["phaseAt"], [st, later, d, g])
    yield prove(
        "clock-no-reopen",
        And(valid, switch, uint(later), later >= t),
        And(
            clock2.safe,
            Implies(one(phase, 9, 10, 11, 12), Not(one(clock2.value, 1, 2, 3))),
            Implies(one(phase, 10, 11, 12), clock2.value == phase),
        ),
    )
    # Residual actions run through the actual TESTRules33 AST. Action 2 is replaced outside it.
    i = {k: z.Bool(k) if ty == "bool" else z.Int(k) for k, ty in INPUT.items()}
    i["phase"] = phase
    i["paused"] = paused
    active = And(
        valid,
        switch,
        *(uint(i[k], bound(ty)) for k, ty in INPUT.items() if ty != "bool"),
    )
    a = i["action"]

    def permit(**values):
        return Call(fn["permitted"], dict(i, **values)).value

    no_offer = permit(maker=z.IntVal(2))
    same = permit()
    yield prove(
        "exits-stable",
        And(active, one(a, 6, 7, 9, 12, 14, 15, 16, 18, 24)),
        same == no_offer,
    )
    yield prove(
        "expired-exits",
        active,
        And(
            Implies(phase == 9, permit(action=24, actor=0, matches=z.BoolVal(True))),
            Implies(phase == 10, permit(action=18)),
            Implies(phase == 11, permit(action=14)),
            Implies(phase == 12, permit(action=15)),
        ),
    )
    # Exact package matching includes the order revision. No properties of a digest are assumed here.
    yield prove(
        "stale",
        And(active, one(a, 3, 8, 11, 20, 21, 22, 23)),
        Not(permit(maker=z.IntVal(2), matches=And(seen, rev1 == rev))),
    )
    o = Call(fn["applyRule"], i).value
    yield prove(
        "forfeit-only",
        And(active, same, a != 2, i["bps"] <= 10000),
        Implies(
            Or(o["forfeitE"] > 0, o["forfeitQ"] > 0),
            And(one(o["stage"], 5, 8), one(a, 15, 18, 24), o["fee"] == 0),
        ),
    )
    yield prove("closed-no-switch", And(valid, one(st, 4, 5, 6, 8)), Not(switch))
    yield prove(
        "exit-first",
        And(valid, same, one(a, 11, 12, 14, 15, 18, 22, 24)),
        Not(permitted(o["stage"], choice)),
    )
    # Both actors can choose Burn at the equality boundary without reviving ordinary activity.
    for label, n, where in [
        ("delivery", 1, 9),
        ("late", 1, 10),
        ("review", 2, 11),
        ("dispute", 3, 12),
    ]:
        at = d + g if where == 10 else d
        yield witness(
            "due-" + label,
            And(valid, st == n, t == at, phase == where, switch, actor == 1, paused),
        )
    yield witness("buyer-before", And(valid, st == 0, switch, paused))
    yield witness(
        "offer-clear", And(valid, phase == 2, switch, has_offer, Not(proposal1))
    )
    yield mutation(
        "pre-seller", And(valid, st == 0, choice == 1, seen, actor == 1, Not(switch))
    )
    yield mutation("paused-veto", And(valid, switch, paused))
    yield mutation("repeat", And(valid, switch, rev + 2 <= MAX, rev + 2 != rev1))


def cases(fn):
    for name, query, expect in model.cases_kernel(fn):
        if name not in ("step-02", "live-action-02"):
            yield "kernel-" + name, query, expect
    yield from policy(fn)
    yield from account()
    yield from retry()
    yield from delivery()


def main():
    require(__debug__, "assertions required")
    units = compile_ast()
    shell(units)
    matrix()
    fn = model.parse(units[KERNEL]["AST"])
    entries = list(cases(fn))
    require(len(entries) == 105, "unexpected query count")
    require(len(entries) == len({name for name, _, _ in entries}), "duplicate")
    failed, unknown, totals = [], [], {"proof": 0, "witness": 0, "control": 0}
    for name, query, expect in entries:
        s = z.Solver()
        s.set(timeout=BUDGET)
        s.add(query)
        outcome = str(s.check())
        cls = (
            "control"
            if "control-" in name
            else "witness" if "live-" in name else "proof"
        )
        require(expect == ("unsat" if cls == "proof" else "sat"), name)
        print(
            json.dumps(
                dict(
                    name=name,
                    expected=expect,
                    actual=outcome,
                    kind=cls,
                    formulaSHA256=hashlib.sha256(s.sexpr().encode()).hexdigest(),
                    result=str(s.model())
                    if outcome == "sat"
                    else s.reason_unknown() if outcome == "unknown" else "",
                )
            )
        )
        totals[cls] += 1
        if outcome == "unknown":
            unknown.append(name)
        elif outcome != expect:
            failed.append(name)
    require(
        totals == dict(proof=43, witness=49, control=13), "unexpected proof inventory"
    )
    print("TEST #36", totals, "failed", failed, "unknown", unknown)
    return 1 if failed else 3 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
