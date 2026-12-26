"""TEST #29. Structural checks of the adapter. These checks are separate from SMT."""
import re
from TESTAst29 import check

ROUTES = {
    "createAndDeposit": "0,amount,true", "depositEscrow/2": "0,amount,true",
    "setContractor": "1,0,true", "setForfeitPolicy": "2,0,true",
    "acceptOrder": "3,0,expected==termsHash(id)", "extendDue": "4,0,true",
    "extendReview": "5,0,true", "markReady": "6,0,true", "raiseDispute": "7,0,true",
    "depositEscrow/3": "8,amount,_orders[id].escrow==expectedE",
    "decreaseAmount": "newE==0?10:9,newE,_orders[id].escrow==expectedE",
    "cancelOrder": "11,0,_orders[id].escrow==expectedE",
    "settle": "msg.sender==_orders[id].client?12:13,0,_orders[id].escrow==expectedE",
    "timeoutSettle": "14,0,true", "timeoutForfeit": "15,0,true",
    "releaseBond": "amount==expectedQ?17:16,amount,_orders[id].bond==expectedQ",
    "timeoutDelivery": "18,0,true", "timeoutRelease": "19,0,true",
}


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    if isinstance(node, list):
        for v in node:
            yield from walk(v)


def verify(adapter, source, rules):
    def text(n):
        start, length, index = map(int, n["src"].split(":"))
        check(index == adapter["id"], n["src"])
        return re.sub(r"\s+", "", source[start:start+length].decode())

    contract, = [n for n in adapter["AST"]["nodes"] if n["nodeType"] == "ContractDefinition"]
    check(contract["name"] == "TESTNESP29" and not contract["baseContracts"], contract["name"])
    guard, = [n for n in contract["nodes"] if n["nodeType"] == "ModifierDefinition" and n["name"] == "guarded"]
    check([text(s) for s in guard["body"]["statements"]] ==
          ["if(busy!=1||msg.sender==address(0))revertInvalid()", "busy=2", "_", "busy=1"], "guarded")
    fns = {}
    for fn in contract["nodes"]:
        if fn["nodeType"] == "FunctionDefinition" and fn["name"]:
            key = fn["name"]
            if key == "depositEscrow":
                key += "/" + str(len(fn["parameters"]["parameters"]))
            check(key not in fns, key)
            fns[key] = fn
    bodies = {name: fn["body"]["statements"] for name, fn in fns.items()}
    rows = {name: [text(s) for s in body] for name, body in bodies.items()}
    links = {}
    targets = {n["id"]: name for name, n in rules.items()}
    for name, fn in fns.items():
        for call in walk(fn):
            if call.get("nodeType") != "FunctionCall":
                continue
            target = call["expression"].get("referencedDeclaration")
            if target in targets:
                links.setdefault(name, []).append(targets[target])
            if target == fns["_run"]["id"]:
                check(name in ROUTES and text(call) == f"_run(id,{ROUTES[name]})", name)
    check(links == {"phaseOf": ["phaseAt"], "_run": ["permitted", "applyRule"]}, links)
    for name, args in ROUTES.items():
        fn = fns[name]
        check(fn["visibility"] == "external" and [text(m) for m in fn["modifiers"]] == ["guarded"]
              and rows[name].count(f"_run(id,{args})") == 1, name)
        payable = name.startswith("depositEscrow") or name in ("createAndDeposit", "acceptOrder")
        check(fn["stateMutability"] == ("payable" if payable else "nonpayable"), name)

    check(rows["_deadline"] == [
        f"if(o.state=={stage})returnuint256(o.{start})+o.{duration}"
        for stage, start, duration in [(1, "startTime", "dueSec"), (2, "readyAt", "revSec"),
                                       (3, "disputeStart", "disSec")]
    ] + ["if(o.state==7)returno.releaseAt", "return0"], "_deadline")
    check(rows["phaseOf"] == ["Orderstorageo=_orders[id]", "if(o.client==address(0))revertInvalid()",
                              "returnRules.phaseAt(o.state,block.timestamp,_deadline(o),o.choiceSec)"], "phaseOf")
    for name, sec, cap in (("extendDue", "dueSec", "maxDueSec"), ("extendReview", "revSec", "maxRevSec")):
        row = rows[name]
        check(len(row) == 5 and row[0] == "Orderstorageo=_orders[id]" and
              row[1] == f"if(seconds_<=o.{sec}||seconds_>o.{cap})revertInvalid()" and
              row[2].startswith("_run(") and row[4] == f"o.{sec}=seconds_", name)
    create = rows["_create"]
    check("t.feeBps>10_000" in create[0] and "o.choiceSec=o.revSec" in create and
          "if(o.maxDueSec<o.dueSec||o.maxRevSec<o.revSec)revertInvalid()" in create, "_create")

    run = rows["_run"]
    inputs = {"phase": "phaseOf(id)", "actor": "msg.sender==o.client?0:msg.sender==o.contractor?1:2",
              "action": "a", "e": "o.escrow", "q": "o.state==0?o.bondRequired:o.bond",
              "amount": "amount", "grant": "_granted[id]", "paused": "paused", "matches": "matches"}
    prefix = ["Orderstorageo=_orders[id]", "Rules.Inputmemoryi"]
    prefix.extend(f"i.{k}={v}" for k, v in inputs.items())
    prefix += ["if(o.feeRecipient!=address(0))i.bps=o.feeBps", "if(!Rules.permitted(i))revertInvalid()",
               "Rules.Outputmemoryout=Rules.applyRule(i)"]
    check(len(run) == 30 and run[:14] == prefix, "kernel inputs / ordering")
    funding = bodies["_run"][14]
    check(text(funding["condition"]) == "a==0||a==8" and
          text(funding["falseBody"]["condition"]) == "a==3", "funding conditions")
    calls = [text(n) for n in walk(fns["_run"]) if n.get("nodeType") == "FunctionCall" and
             n["expression"].get("referencedDeclaration") == fns["_receiveExact"]["id"]]
    deposits = [text(block["statements"][0]) for block in
                (funding["trueBody"], funding["falseBody"]["trueBody"])]
    check(deposits == ["_receiveExact(o.tokenAddr,amount)", "_receiveExact(o.bondToken,i.q)"]
          and sorted(calls) == sorted(deposits), "funding")
    check(run[16].startswith("if(out.stage==7&&o.state!=7){o.releaseAt=_deadline(o);")
          and run[17] == "if(a==3||a==6||a==7){if(block.timestamp>type(uint48).max)revertInvalid();"
                         "if(a==3)o.startTime=uint48(block.timestamp);if(a==6)o.readyAt=uint48(block.timestamp);"
                         "if(a==7)o.disputeStart=uint48(block.timestamp);}", "clock writes")
    check(run[18:22] == ["o.state=out.stage", "o.escrow=out.e", "o.bond=out.q", "_granted[id]=out.grant"],
          "order outputs")
    postings = []
    for amount, who, asset, tag in (("refund","client","tokenAddr",1), ("payout","contractor","tokenAddr",0),
                                    ("fee","feeRecipient","tokenAddr",2), ("releaseQ","contractor","bondToken",3)):
        postings.append(f"if(out.{amount}!=0)_credit(id,o.{who},o.{asset},out.{amount},{tag})")
    for amount, asset, bond in (("forfeitE","tokenAddr","false"), ("forfeitQ","bondToken","true")):
        postings.append(f"if(out.{amount}!=0)_pool(id,o.{asset},out.{amount},o.forfeitPolicy,{bond})")
    check(run[23:29] == postings, "postings")
    check(rows["_credit"][0] == "credits[asset][who]+=amount" and len(rows["_credit"]) == 2, "_credit")
    check(rows["_pool"][0] == "if(policy==LOCK)lockedForfeitBalance[asset]+=amount;elsedonationBalance[asset]+=amount"
          and len(rows["_pool"]) == 2, "_pool")
    return dict(links=links, routes=ROUTES, inputs=inputs, postings=postings, receipts=deposits)
