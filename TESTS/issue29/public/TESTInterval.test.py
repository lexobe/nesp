"""TEST offline replay adapter regression. No live RPC or signature material."""

import sys
from pathlib import Path
import tempfile
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
import argparse
import copy
import TESTEarly as E

import TESTJointDelta as D
import TESTDelta
from TESTEarly import A, L, J, cast, number, require


def key(m, p):
    return json.dumps([m, p], sort_keys=True)


class Tape:
    local = True

    def __init__(self, rows):
        self.rows = rows

    def batch(self, calls):
        return [self.rows[key(m, p)] for m, p in calls]


def refused(fn, reason):
    try:
        fn()
    except (ValueError, KeyError):
        print("TEST rejected", reason)
        return
    raise RuntimeError("TEST unexpected pass " + reason)


def encoded_event(sig, addr, indexed, data):
    return dict(address=addr, topics=[L.keccak(sig), *[E.syntax([i]) for i in indexed]], data=E.syntax(data))


def fake_hash(n):
    return "0x" + format(n, "064x")


def candidate(ext, cfg, n, note=False):
    # Deliberately independent standard ABI encoder, using the complete static tuple.
    fields = ext.book.orders[13].snapshot()
    shape = "(address,address,address,uint8,uint48,uint48,uint256,uint48,uint48,uint48,uint48,address,uint16,uint8,address,uint256,uint256,uint48,uint48,uint48,uint256)"
    args = ",".join(L.addr(v) if i in (0,1,2,11,14) else str(v) for i,v in enumerate(fields))
    raw=cast("abi-encode","x(uint256,address,address,uint256,"+shape+",address,uint256,address)",
             84532,cfg["routeForecast"]["proxy"],ext.core,13,"("+args+")",cfg["registry"],
             cfg["agentIds"]["buyer"],cfg["roles"]["seller"])
    expected = number(cast("keccak",raw))
    require(expected!=ext.book.digest(13),"test vector must distinguish domains")
    sig = (
        "bindAndAccept"
        + ("WithNote" if note else "")
        + "(uint256,bytes32,(address,uint256,bytes32,bytes),(uint8,string,bytes32)"
        + (",string,bytes32)" if note else ")")
    )
    slot = f"({cfg['registry']},{cfg['agentIds']['seller']},{fake_hash(9)},0x)"
    listing = f'(1,"TEST",{fake_hash(8)})'
    data = cast(
        "calldata", sig, 13, fake_hash(expected), slot, listing, *(["test", fake_hash(7)] if note else [])
    )
    return data


def synthesized(run, a, cfg):
    buyer = cfg["roles"]["buyer"]
    seller = cfg["roles"]["seller"]
    market = run.addr("market")
    q = cfg["token"]["address"]
    core = run.addr("core")
    cfg["routeForecast"]["nesp"] = core
    cfg["roles"]["recipient"] = market
    actors = {buyer, seller, market}
    cfg["token"]["runtimeSHA256"] = A.sha(bytes.fromhex("6000"))
    cfg["assetInputHash"] = cast("keccak", "0x6001")
    route = cfg["routeForecast"]
    route["runtimeKeccak256"] = dict(proxy=cast("keccak", "0x6002"), implementation=cast("keccak", "0x6003"))
    route["delegateHash"] = cast("keccak", "0x6004")
    witnesses = {}
    ext = TESTDelta.Extension(run, a, actors, cfg["token"], D.decoder(cfg, witnesses))
    proxy = cfg["routeForecast"]["proxy"]
    sigmap = {}
    tape = {}
    corelogs = []
    approved = []
    for x in run.art[E.CORE]["abi"]:
        if x["type"] == "event":
            sigmap[x["name"]] = (x["name"] + "(" + ",".join(f["type"] for f in x["inputs"]) + ")", x["inputs"])

    def event(x):
        sig, fields = sigmap[x[0]]
        idx = [v for f, v in zip(fields, x[1:]) if f["indexed"]]
        data = [v for f, v in zip(fields, x[1:]) if not f["indexed"]]
        return encoded_event(sig, core, idx, data)

    def post(n, actor, sig, args, value=0, compound=False):
        data = cast("calldata", sig, *args)
        h = fake_hash(n)
        s = dict(block=n, txHash=h, value=value)
        ref = copy.deepcopy(ext.book)
        ref.call(sig.split("(")[0], L.words("0x" + data[10:]), number(actor), n, s)
        logs = list(map(event, ref.events))
        for _, src, dst, amt in ref.transfers:
            logs.insert(0, encoded_event(TESTDelta.TRANSFER, q, [src, dst], [amt]))
        if compound:
            data = candidate(ext, cfg, n)
            D.decode_helper(candidate(ext, cfg, n, True), cfg)
            logs.insert(
                0,
                encoded_event(
                    D.BINDING,
                    proxy,
                    [13, number(cfg["registry"]), cfg["agentIds"]["seller"]],
                    [number(core), 1, number(actor), number(actor)],
                ),
            )
        common = dict(
            blockNumber=hex(n),
            transactionIndex="0x0",
            blockHash=fake_hash(n + 1000),
            gasUsed="0xbeef",
            contractAddress=None,
        )
        tx = dict(
            common, chainId="0x14a34", hash=h, input=data, to=actor if compound else core, value=hex(value)
        )
        tx["from"] = actor
        rc = dict(tx, transactionHash=h, logs=logs, status="0x1")
        for i, entry in enumerate(logs):
            entry.update(common, transactionHash=h, logIndex=hex(i))
        block = dict(number=hex(n), timestamp=hex(n), hash=common["blockHash"], transactions=[h])
        if compound:
            inner=ext.book.digest(13)
            witnesses[h]=dict(snapshot=ext.book.orders[13].snapshot(),terms=inner,registry=number(cfg["registry"]),
                              owner=number(seller),buyer_id=cfg["agentIds"]["buyer"],listing=number(D.listing_digest(1,b"TEST",8)),height=n,block=block["hash"])
            outer=D.decode_helper(data,cfg)[1]
            calls=D.decoder(cfg,witnesses)(tx,rc,block,ext)
            require(calls[0]["data"]==cast("calldata",J.ACCEPT,13,fake_hash(inner)), "actual inner terms")
            bad=dict(tx,input=data[:74]+fake_hash(inner)[2:]+data[138:])
            refused(lambda: D.decoder(cfg,witnesses)(bad,rc,block,ext),"inner used as outer")
            refused(lambda: copy.deepcopy(ext.book).call("acceptOrder",[13,outer],number(actor),n,s),"outer used as inner")
            wrong = copy.deepcopy(rc)
            wrong["logs"][0]["topics"][1] = fake_hash(99)
            try:
                ext.observe(tx, wrong, block)
            except ValueError as err:
                require("AgentBound" in str(err), str(err))
            else:
                raise ValueError("incorrect binding passed")
        ext.observe(tx, rc, block)
        approved.append(h)
        corelogs.extend(x for x in logs if x["address"] == core)
        tape[key("eth_getTransactionByHash", [h])] = tx
        tape[key("eth_getTransactionReceipt", [h])] = rc
        tape[key("eth_getBlockByNumber", [hex(n), False])] = block

    terms = f"({A.ZERO},{seller},3600,3600,86400,{market},10,{q},37,7200,7200)"
    post(150, buyer, J.FUND, [terms, 10000], 10000)
    post(152, seller, J.ACCEPT, [13, fake_hash(ext.book.digest(13))], compound=True)
    post(153, buyer, J.SETTLE, [13, 10000])
    post(154, market, J.WITHDRAW, [A.ZERO])
    fresh = TESTDelta.Extension(run, a, actors, cfg["token"], D.decoder(cfg, witnesses))
    reader = Tape(tape)
    fresh.verify_interval(reader, lambda q: corelogs, 128, 154, approved)
    require(E.digest(fresh.applied) == E.digest(ext.applied), "event stream differs")
    try:
        TESTDelta.Extension(run, a, actors, cfg["token"], D.decoder(cfg, witnesses)).verify_interval(
            reader, lambda q: corelogs[1:], 128, 154, approved
        )
    except ValueError:
        pass
    else:
        raise RuntimeError("missing event escaped")
    slot = f"({cfg['registry']},{cfg['agentIds']['buyer']},{fake_hash(9)},0x)"
    listing = f'(1,"TEST",{fake_hash(8)})'
    sig = "registerOrder(address,uint256,(address,uint256,bytes32,bytes),(uint8,string,bytes32))"
    entry = encoded_event(
        "OrderRegistered(uint256,address,address,uint8,string,bytes32)",
        proxy,
        [13, number(core), number(buyer)],
        [],
    )
    entry["data"] = cast("abi-encode", "x(uint8,string,bytes32)", 1, "TEST", fake_hash(8))
    bound = encoded_event(
        D.BINDING,
        proxy,
        [13, number(cfg["registry"]), cfg["agentIds"]["buyer"]],
        [number(core), 0, number(buyer), number(buyer)],
    )
    calculated,payload=D.buyer_registration(
        {"input": cast("calldata", sig, core, 13, slot, listing)}, {"logs": [entry, bound]}, core, cfg, 13
    )
    metrics = D.asset_metrics(ext)
    require(
        metrics[A.ZERO]["marketOpening"] == 2
        and metrics[A.ZERO]["newFees"] == 10
        and metrics[A.ZERO]["marketWithdrawn"] == 12
        and metrics[A.ZERO]["marketClosing"] == 0
        and metrics[q]["credits"] == {seller: 37},
        "fee allocation",
    )
    print("TEST synthetic composite, 2 + 10 = 12, token bond 37, wrong binding rejected")

    def extra(n, actor, dest, data, logs, created=None):
        h = fake_hash(n)
        tx = dict(
            chainId=hex(84532),
            hash=h,
            to=dest,
            input=data,
            value="0x0",
            blockNumber=hex(n),
            transactionIndex="0x0",
            blockHash=fake_hash(n + 1000),
        )
        tx["from"] = actor
        tape[key("eth_getTransactionByHash", [h])] = tx
        tape[key("eth_getTransactionReceipt", [h])] = dict(
            tx, transactionHash=h, logs=logs, status="0x1", gasUsed="0xbeef", contractAddress=created
        )
        tape[key("eth_getBlockByNumber", [hex(n), False])] = dict(
            number=hex(n), timestamp=hex(n), hash=tx["blockHash"], transactions=[h]
        )

    extra(149, cfg["roles"]["deployer"], None, "0x6001", [], q)
    extra(151, buyer, proxy, cast("calldata", sig, core, 13, slot, listing), [entry, bound])
    rows = []
    for n in range(149, 155):
        tx = tape[key("eth_getTransactionByHash", [fake_hash(n)])]
        item = {k: tx[k] for k in ("hash", "blockHash", "blockNumber", "transactionIndex", "from", "to")}
        rows.append(dict(item, status=1, gasUsed=0xBEEF))
    success = dict(
        core=core,
        proxy=proxy,
        chainId=84532,
        fromBlock=149,
        throughBlock=154,
        finalThrough=155,
        orders=[13],
        transactions=rows,
    )
    primary = dict(height=128, hash=fake_hash(1128))
    final = dict(block=156, hash=fake_hash(1156))
    for n in (128, 155, 156):
        tape[key("eth_getBlockByNumber", [hex(n), False])] = dict(
            number=hex(n), timestamp=hex(n), hash=fake_hash(n + 1000)
        )
    tape[key("eth_getBlockByNumber", ["finalized", False])] = dict(number=hex(156))
    for addr, block, code in [
        (seller, 152, "0xef0100" + route["delegate"][2:]),
        (route["delegate"], 152, "0x6004"),
        (proxy, 152, "0x6002"),
        (seller, 156, "0x"),
        (proxy, 156, "0x6002"),
        (route["implementation"], 156, "0x6003"),
        (q, 156, "0x6000"),
    ]:
        tape[key("eth_getCode", [addr, hex(block)])] = code

    def view(addr, sig, args, block, want):
        tape[key("eth_call", [dict(to=addr, data=cast("calldata", sig, *args)), hex(block)])] = E.syntax(want)

    for role, block, addr in [("buyer", 151, buyer), ("seller", 152, seller)]:
        view(cfg["registry"], "ownerOf(uint256)", [cfg["agentIds"][role]], block, [number(addr)])
    prior=witnesses[fake_hash(152)]
    tape[key("eth_getBlockByNumber",[hex(152),False])]["parentHash"]=fake_hash(1151)
    view(core,"getOrder(uint256)",[13],151,prior["snapshot"])
    view(core,"termsHash(uint256)",[13],151,[prior["terms"]])
    after=prior["snapshot"].copy()
    after[3],after[7],after[16]=1,152,after[15]
    view(core,"getOrder(uint256)",[13],152,after)
    for n in (151,152):
        view(proxy,"registration(address,uint256)",[core,13],n,
             [calculated,number(cfg["registry"]),n-151,cfg["agentIds"]["buyer"]])
        for r in ("seller","buyer"):
            view(cfg["registry"],"ownerOf(uint256)",[cfg["agentIds"][r]],n,[number(cfg["roles"][r])])
    view(q, "allowance(address,address)", [seller, core], 151, [37])
    view(q, "allowance(address,address)", [seller, core], 152, [0])
    view(q, "allowance(address,address)", [seller, core], 156, [0])
    tape[key("eth_getCode",[proxy,hex(128)])]="0x6002"
    tape[key("eth_getStorageAt",[proxy,D.SLOT,hex(128)])]=E.syntax([number(route["implementation"])])
    view(proxy, "nesp()", [], 156, [number(core)])
    tape[key("eth_getStorageAt",[proxy,D.SLOT,hex(156)])] = E.syntax([number(route["implementation"])])
    official=key("eth_call",[dict(to=proxy,data=payload),hex(156)])
    tape[official]=E.syntax([calculated])
    view(
        proxy,
        "registration(address,uint256)",
        [core, 13],
        156,
        [calculated, number(cfg["registry"]), 1, cfg["agentIds"]["buyer"]],
    )
    view(proxy, "feePolicy(address,uint256)", [core, 13], 156, [number(market), 10, 13])
    for _, (m, p), v in ext.final_checks(156, 156):
        tape[key(m, p)] = v
    for person in cfg["roles"].values():
        for currency in (A.ZERO, q, run.addr("token")):
            view(
                core,
                "withdrawableOf(address,address)",
                [currency, person],
                156,
                [ext.book.credit[number(currency), number(person)]],
            )

    def audit(s=success):
        return D.reconcile(reader, cfg, run, a, s, primary, final, lambda query: corelogs if query["address"]==core else [])

    # A public block may contain unrelated transactions. Only a second
    # transaction from this joint run makes the pre/post pair ambiguous.
    accept_block=tape[key("eth_getBlockByNumber",[hex(152),False])]
    accept_block["transactions"].append(fake_hash(50001))
    result = audit()
    print("TEST unrelated transaction in acceptance block permitted")
    extra_hash=fake_hash(50002)
    accept_block["transactions"].append(extra_hash)
    row=dict(hash=extra_hash,blockHash=accept_block["hash"],blockNumber=hex(152),
             transactionIndex=hex(2),to=q,status=1,gasUsed=41000)
    row["from"]=seller
    tape[key("eth_getTransactionByHash",[extra_hash])]=dict(row,chainId=hex(84532),
        input=cast("calldata","approve(address,uint256)",core,0),value="0x0")
    tape[key("eth_getTransactionReceipt",[extra_hash])]=dict(row,transactionHash=extra_hash,
        logs=[],contractAddress=None)
    augmented=sorted([*rows,row],key=lambda x:(number(x["blockNumber"]),number(x["transactionIndex"])))
    try:
        audit(dict(success,transactions=augmented))
    except ValueError as exc:
        require(str(exc)=="TEST multiple joint transactions in acceptance block",str(exc))
        print("TEST rejected multiple joint transactions in acceptance block")
    else:
        raise AssertionError("joint transaction in acceptance block accepted")
    accept_block["transactions"].pop()
    require(
        result["added"] == [13] and result["primary"]["nextId"] == 14 and result["accounting"] == metrics,
        "synthetic extension",
    )
    for who,method,args,tag,position in [
            (cfg["registry"],"ownerOf(uint256)",[cfg["agentIds"]["seller"]],151,0),
            (cfg["registry"],"ownerOf(uint256)",[cfg["agentIds"]["buyer"]],152,0),
            (q,"allowance(address,address)",[seller,core],151,0),
            (q,"allowance(address,address)",[seller,core],152,0),
            (core,"getOrder(uint256)",[13],151,20),
            (core,"termsHash(uint256)",[13],151,0),
            (proxy,"registration(address,uint256)",[core,13],151,3)]:
        k=key("eth_call",[dict(to=who,data=cast("calldata",method,*args)),hex(tag)])
        before=tape[k]
        words=L.words(before)
        words[position]^=1
        tape[k]=E.syntax(words)
        refused(audit,"historical mismatch "+method)
        tape[k]=before
    tape[key("eth_getCode",[proxy,hex(128)])]="0x"
    refused(audit,"missing initial Upgraded")
    tape[key("eth_getCode",[proxy,hex(128)])]="0x6002"
    tape[official]=E.syntax([calculated ^ 1])
    refused(audit, "listing digest mismatch")
    tape[official]=E.syntax([calculated])
    slot_key=key("eth_getStorageAt",[proxy,D.SLOT,hex(156)])
    tape[slot_key]=E.syntax([0])
    refused(audit,"wrong implementation")
    tape[slot_key]=E.syntax([number(route["implementation"])])
    refused(lambda: audit(dict(success, orders=[])), "missing registration inventory")
    refused(lambda: audit(dict(success, finalThrough=True)), "non-integer finality")
    refused(lambda: audit(dict(success, finalThrough=153)), "insufficient finality")
    missing = dict(success, transactions=[r for r in rows if r["hash"] != fake_hash(154)])
    refused(lambda: audit(missing), "hidden fee withdrawal")
    tape[key("eth_getCode", [seller, hex(156)])] = "0xef0100" + route["delegate"][2:]
    refused(audit, "uncleared delegation")
    tape[key("eth_getCode", [seller, hex(156)])] = "0x"
    tape[key("eth_chainId", [])] = hex(84532)
    tape[key("eth_getBalance", [core, hex(128)])] = hex(4)
    refused(lambda: D.verify_empty(reader, core, primary, final, lambda q: corelogs), "false empty")
    refused(lambda: D.verify_empty(reader, core, primary, final, lambda q: []), "unexplained ETH")
    tape[key("eth_getBalance", [core, hex(156)])] = hex(4)
    D.verify_empty(reader, core, primary, final, lambda q: [])
    print("TEST nonempty and empty routes checked")


def main():
    require(D.listing_digest(0,b"https://test.invalid/TEST-29",0)=="0x1c6bf2e911994cf23f5383a3971ab67cb5df395ae8ad01602c1ec6071fb9ca54","frozen listing vector")
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--replay", type=Path, required=True)
    args = parser.parse_args()
    s = json.loads(args.replay.with_name("TEST-state.json").read_bytes())
    replay = json.loads(args.replay.read_bytes())
    j = s["journey"]
    require(
        replay["rehearsal"] is True
        and replay["chainId"] == 84532
        and [json.loads(x) for x in replay["steps"]] == [j["rows"][k]["step"] for k in j["sequence"]],
        "local source",
    )
    j["sequence"] = j["sequence"][: j["sequence"].index(E.END) + 1]
    j["rows"] = {k: j["rows"][k] for k in j["sequence"]}
    j["done"] = ["a"]
    schedule = j["rows"]["TEST-pause-schedule"]["step"]
    st = dict(
        stage="b",
        source=j["build"]["source"],
        run=j["run"],
        journey=j,
        sent={k: {} for k in j["sequence"] if j["rows"][k]["step"]["kind"] != "view"},
        waiting=dict(name="pause", eta=schedule["timestamp"] + 86400, hash=schedule["txHash"]),
        roles={r: dict(addr=j["roles"][r]) for r in E.ROLES},
    )
    m = dict(commit=st["source"], contracts={})
    for name in (E.CORE, E.TOKEN, E.VALIDATOR, E.PROBE):
        raw = (args.artifacts / f"{name}.sol/{name}.json").read_bytes()
        art = json.loads(raw)
        m["contracts"][name] = dict(
            abi=art["abi"],
            artifact_sha256=A.sha(raw),
            creation_sha256=A.sha(bytes.fromhex(art["bytecode"]["object"][2:])),
            runtime_sha256=A.sha(bytes.fromhex(art["deployedBytecode"]["object"][2:])),
        )
    run = E.bind(st, st["source"], args.artifacts, m, True)
    with tempfile.TemporaryDirectory(prefix="TEST-interval-") as tmp:
        E.replay(run, Path(tmp))
    primary, _ = E.books(run)
    synthesized(run, primary, D.profile())
    print("TEST offline synthetic only, no public release authority")


if __name__ == "__main__":
    main()
