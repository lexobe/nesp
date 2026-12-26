"""TEST post-freeze primary reconciliation. Read-only, independent of the final wallet audit."""

import json
from pathlib import Path
import sys
from http.client import HTTPSConnection, IncompleteRead
from urllib.parse import urlsplit
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import TESTEarly as E
from TESTEarly import A, L, J, number, cast, require, CHAIN
from TESTDelta import Extension, scan, event_row

BINDING = "AgentBound(uint256,address,uint256,address,uint8,address,address)"
NOTE = "EvidenceRecorded(address,uint256,address,string,bytes32)"


def profile():
    """Public Base Sepolia route. Every forecast must be checked against the actual chain."""
    return {
        "roles": {
            "deployer": "0x4e18ca70d976cca40a4cc584a1abf7f124b09660",
            "recipient": "0xf21f6bceb600661bf6ef36838fdf0dc293247060",
            "buyer": "0xa22bf881c0369d015679fe6938e475bb9c08d41e",
            "seller": "0x31798f59be8651542fe528d15d434c6d13e48a02",
        },
        "registry": "0x8004a818bfb912233c491871b3d84c89a494bd9e",
        "agentIds": {"buyer": 11414, "seller": 11413},
        "routeForecast": {
            "proxy": "0x2563d5fb395a774d7fbaf6aee2759bd234f02129",
            "nesp": "0xff6416ae61eaab0bafbbf5d6e2a77f36e5b11866",
            "delegate": "0xe052dbcb1e39b4e1c1bae47906c168c3da7a4f75",
            "delegateHash": "0xcfdeda19205035defcf6b12071047ffc92df04ef9fb0f59f037102b4134eb5e9",
            "implementation": "0xf00a27d7b912c3a0dba4759e27dd474ac737a71e",
            "runtimeKeccak256": {
                "implementation": "0x4bc63a9949065365f81a8e903105e7006753052c1b186945f5b0abcc0d9032b3",
                "proxy": "0xee3efc647e0a83affa7123fadf281c405b479e1dc167cdf1b67c90f88d2aa8b0",
            },
        },
        "token": {
            "address": "0xe27d8d2962ed7e6ff7c5d7c73fc8e5ad5f400862",
            "supply": 1000000,
            "runtimeSHA256": "bb3a6c1071c0a9ba8b79c8c74225dde65f0551671b08c533b057fd8feb089ac0",
        },
        "assetInputHash": "0x13d90b831c1cfc48b38bf51dcd23affed07a2e6a9fc20765a2fb88097a35ac66",
        "helper": {"0xa7476009": 4, "0x853f3c1f": 6},
    }


def dynamic(words, start):
    require(0 <= start < len(words), "ABI offset")
    size = words[start]
    end = start + 1 + (size + 31) // 32
    require(end <= len(words), "ABI length")
    data = b"".join(k.to_bytes(32, "big") for k in words[start + 1 : end])
    require(not any(data[size:]), "ABI padding")
    return data[:size], end


def decode_helper(data, cfg):
    arity = cfg["helper"].get(data[:10].lower())
    w = L.words("0x" + data[10:])
    require(arity and len(w) >= arity + 4 and w[2] == arity * 32, "unrecognized seller self-call")
    oid, expected = w[:2]
    require(
        w[arity : arity + 2] == [number(cfg["registry"]), cfg["agentIds"]["seller"]] and w[arity + 3] == 128,
        "seller identity tuple",
    )
    _, end = dynamic(w, arity + 4)
    require(w[3] == end * 32 and w[end] <= 255 and w[end + 1] == 96, "listing tuple")
    listing_pos=end
    uri, end = dynamic(w, end + 3)
    listing=number(listing_digest(w[listing_pos],uri,w[listing_pos+2]))
    note = None
    if arity == 6:
        require(w[4] == end * 32, "evidence offset")
        content, end = dynamic(w, end)
        note = (content, w[5])
    require(len(w) == end, "unexpected trailing calldata")
    return oid, expected, note, listing


def verify_binding(log, core, cfg, role, oid):
    who = "seller" if role else "buyer"
    topics = log["topics"]
    require(
        log["address"].lower() == cfg["routeForecast"]["proxy"]
        and topics[0].lower() == L.keccak(BINDING)
        and list(map(number, topics[1:])) == [oid, number(cfg["registry"]), cfg["agentIds"][who]]
        and L.words(log["data"]) == [number(core), role, number(cfg["roles"][who]), number(cfg["roles"][who])],
        "AgentBound role, order, owner or wallet",
    )


SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"


def listing_digest(kind, uri, content):
    require(kind in (0,1), "listing kind")
    return cast("keccak", E.syntax([kind, number(cast("keccak","0x"+uri.hex())), content]))


def buyer_registration(tx, rc, core, cfg, oid):
    buyer = cfg["roles"]["buyer"]
    data = tx["input"].lower()
    require(
        data[:10]
        == cast("sig", "registerOrder(address,uint256,(address,uint256,bytes32,bytes),(uint8,string,bytes32))"),
        "registration ABI",
    )
    parts = L.words("0x" + data[10:])
    require(
        parts[:3] == [number(core), oid, 128]
        and parts[4:6] == [number(cfg["registry"]), cfg["agentIds"]["buyer"]]
        and parts[7] == 128,
        "registered identity",
    )
    _, end = dynamic(parts, 8)
    require(parts[3] == end * 32 and parts[end + 1] == 96, "registration input layout")
    listing, finish = dynamic(parts, end + 3)
    require(finish == len(parts), "registration input length")
    events = [l for l in rc["logs"] if A.address(l["address"]) == cfg["routeForecast"]["proxy"]]
    require(len(events) == 2, "registration event pair")
    event, bound = events
    require(
        event["topics"][0].lower() == L.keccak("OrderRegistered(uint256,address,address,uint8,string,bytes32)")
        and list(map(number, event["topics"][1:])) == [oid, number(core), number(buyer)]
        and L.words(event["data"]) == parts[end:],
        "registration event terms",
    )
    verify_binding(bound, core, cfg, 0, oid)
    payload = cast("sig","listingDigest((uint8,string,bytes32))") + E.syntax([32])[2:] + event["data"][2:]
    return number(listing_digest(parts[end], listing, parts[end+2])),payload


def helper_hash(chain, proxy, core, oid, snapshot, registry, buyer_id, owner):
    """Static ABI, 28 words, TESTSellerAcceptance29 at Ravenport 44aa543."""
    require(chain == CHAIN and len(snapshot) == 21, "chain or order width")
    words = [chain, number(proxy), number(core), oid, *snapshot, number(registry), buyer_id, number(owner)]
    return number(cast("keccak", E.syntax(words)))


def historical(reader, cfg, core, oid, tx, block, expected_listing, cut):
    """Read the last sealed pre-state and the block containing the atomic acceptance."""
    n = number(tx["blockNumber"])
    require(cut < n - 1 and n == number(block["number"]) and tx["blockHash"] == block["hash"],
            "acceptance height")
    proxy = cfg["routeForecast"]["proxy"]
    seller = cfg["roles"]["seller"]
    registry = cfg["registry"]
    def call(addr, sig, *args):
        return dict(to=addr, data=cast("calldata", sig, *args))
    reads = [call(core, "getOrder(uint256)",oid), call(proxy,"registration(address,uint256)",core,oid),
             call(registry,"ownerOf(uint256)",cfg["agentIds"]["seller"]),
             call(registry,"ownerOf(uint256)",cfg["agentIds"]["buyer"])]
    previous, raw, reg, owner, buyer, terms, after, bound, new_owner, new_buyer = reader.batch([
        ("eth_getBlockByNumber",[hex(n-1),False]),
        *(("eth_call",[q,hex(n-1)]) for q in [*reads,call(core,"termsHash(uint256)",oid)]),
        *(("eth_call",[q,hex(n)]) for q in reads),
    ])
    require(number(previous["number"])==n-1 and block["parentHash"]==previous["hash"],"acceptance parent")
    data = L.words(raw)
    require(len(data)==21 and data[3]==0 and data[1]==number(seller) and data[0]==number(cfg["roles"]["buyer"]),
            "order before acceptance")
    listing, client_registry, flag, client_id = L.words(reg)
    require(listing==expected_listing and client_registry==number(registry)
            and client_id==cfg["agentIds"]["buyer"] and flag==0
            and L.words(bound)==[listing,client_registry,1,client_id], "historical registration or binding")
    require(number(owner)==number(new_owner)==number(seller)!=0
            and number(buyer)==number(new_buyer)==data[0],"historical owners")
    if data[14] and data[15]:
        require(data[14]==number(cfg["token"]["address"]), "unapproved bond token")
        allowance=call(L.addr(data[14]),"allowance(address,address)",seller,core)
        start,end=reader.batch([("eth_call",[allowance,hex(t)]) for t in (n-1,n)])
        require(number(start)==data[15] and number(end)==0, "acceptance allowance")
    post = data.copy()
    post[3],post[7],post[16]=1,number(block["timestamp"]),post[15]
    require(L.words(after)==post,"acceptance state not isolated at block end")
    return dict(snapshot=data,registry=client_registry,buyer_id=client_id,owner=number(owner),
                terms=number(terms),parent=previous["hash"],height=n,block=block["hash"],listing=listing)


def decoder(cfg, witnesses):
    def decode(tx, receipt, block, ctx):
        seller = cfg["roles"]["seller"]
        require(A.address(tx["from"]) == A.address(tx["to"]) == seller, "unsupported external route")
        oid, expected, note, listing = decode_helper(tx["input"], cfg)
        order = ctx.book.orders[oid]
        fact=witnesses[tx["hash"]]
        require(oid>=13 and order.seller==number(seller)==fact["owner"]
                and fact["height"]==number(block["number"]) and fact["block"]==block["hash"]
                and fact["snapshot"]==order.snapshot() and fact["registry"]==number(cfg["registry"])
                and fact["buyer_id"]==cfg["agentIds"]["buyer"], "historical seller or order mismatch")
        require(fact["listing"]==listing,"seller listing mismatch")
        outer=helper_hash(CHAIN,cfg["routeForecast"]["proxy"],ctx.core,oid,order.snapshot(),
                          fact["registry"],fact["buyer_id"],fact["owner"])
        terms=ctx.book.digest(oid)
        require(expected==outer, "helper expected mismatch")
        require(terms==fact["terms"], "core terms mismatch")
        require(number(tx["value"]) == (0 if order.asset else order.quote), "atomic value")
        proxy = cfg["routeForecast"]["proxy"]
        market = [l for l in receipt["logs"] if l["address"].lower() == proxy]
        require(len(market) == (2 if note else 1), "unexpected market event count")
        verify_binding(market[0], ctx.core, cfg, 1, oid)
        require(receipt["logs"][0] == market[0], "bind before acceptance")
        if note:
            last = market[-1]
            w = L.words(last["data"])
            payload, end = dynamic(w, 2)
            require(
                last == receipt["logs"][-1]
                and last["topics"][0].lower() == L.keccak(NOTE)
                and list(map(number, last["topics"][1:])) == [number(ctx.core), oid, number(seller)]
                and w[0] == 64
                and (payload, w[1]) == note
                and len(w) == end,
                "note mismatch",
            )
        return [
            dict(
                actor=seller,
                data=cast("calldata", J.ACCEPT, oid, f"0x{terms:064x}"),
                value=number(tx["value"]),
            )
        ]

    return decode


def get_logs(url, q):
    require(url in E.PROVIDERS and set(q) == {"address", "fromBlock", "toBlock"}, "read scope")
    u = urlsplit(url)
    for attempt in range(4):
        con = HTTPSConnection(u.hostname, u.port, timeout=45)
        try:
            body = json.dumps(dict(jsonrpc="2.0", id=1, method="eth_getLogs", params=[q]))
            con.request("POST", u.path or "/", body, {"Content-Type": "application/json"})
            res = con.getresponse()
            require(res.status == 200, "log HTTP status")
            obj = json.load(res)
            require(obj["id"] == 1 and isinstance(obj["result"], list), "log response")
            return obj["result"]
        except (TimeoutError, ConnectionError, IncompleteRead):
            if attempt == 3:
                raise RuntimeError("TEST event interval unavailable") from None
            time.sleep(2**attempt)
        finally:
            con.close()


def verify_route(reader, cfg, run, report, cut, final):
    core = run.addr("core")
    route = cfg["routeForecast"]
    roles = cfg["roles"]
    require(
        core == route["nesp"] == report["core"].lower()
        and report["proxy"].lower() == route["proxy"]
        and CHAIN == number(report["chainId"])
        and roles["recipient"] == run.addr("market"),
        "joint core or market",
    )
    require(report["transactions"] and report["orders"] and number(report["fromBlock"]) > cut, "joint activity")
    require(
        type(report["finalThrough"]) is int and report["finalThrough"] >= number(report["throughBlock"]),
        "finalized coverage",
    )
    rows = report["transactions"]
    hashes = [x["hash"].lower() for x in rows]
    require(len(set(hashes)) == len(rows), "repeated external transaction")
    detail = reader.batch(
        [(m, [h]) for h in hashes for m in ("eth_getTransactionByHash", "eth_getTransactionReceipt")]
    )
    heights = sorted({number(tx["blockNumber"]) for tx in detail[::2]})
    require(
        cut
        < number(report["fromBlock"])
        <= heights[0]
        <= heights[-1]
        <= number(report["throughBlock"])
        <= final,
        "external time range",
    )
    blocks = dict(zip(heights, reader.batch([("eth_getBlockByNumber", [hex(h), False]) for h in heights])))
    accepted, registered, used, creation = [], [], [], []
    listings = {}
    accepted_at = {}
    for idx, item in enumerate(rows):
        tx, rc = detail[2 * idx : 2 * idx + 2]
        n = number(tx["blockNumber"])
        pos = number(tx["transactionIndex"])
        actor = A.address(tx["from"])
        dest = A.address(tx["to"])
        require(
            number(tx["chainId"]) == CHAIN
            and item["hash"] == tx["hash"] == rc["transactionHash"] == blocks[n]["transactions"][pos]
            and rc["blockHash"] == tx["blockHash"] == item["blockHash"] == blocks[n]["hash"]
            and number(item["blockNumber"]) == n == number(rc["blockNumber"]) == number(blocks[n]["number"])
            and number(item["transactionIndex"]) == pos == number(rc["transactionIndex"])
            and A.address(item["from"]) == actor == A.address(rc["from"])
            and actor in roles.values()
            and A.address(item["to"]) == dest == A.address(rc["to"])
            and number(item["status"]) == number(rc["status"]) == 1
            and number(item["gasUsed"]) == number(rc["gasUsed"]),
            "external success row",
        )
        emitter = [A.address(l["address"]) for l in rc["logs"]]
        if core in emitter:
            used.append(item["hash"])
            if dest != core:
                require(dest == actor == roles["seller"], "unrecognized indirect market route")
                oid, _, _, _ = decode_helper(tx["input"], cfg)
                require(oid in listings, "acceptance before verified registration")
                accepted_at[tx["hash"]]=historical(reader,cfg,core,oid,tx,blocks[n],listings[oid][0],cut)
                accepted.append(oid)
                code, helper, proxy, owner = reader.batch(
                    [
                        ("eth_getCode", [actor, hex(n)]),
                        ("eth_getCode", [route["delegate"], hex(n)]),
                        ("eth_getCode", [route["proxy"], hex(n)]),
                        (
                            "eth_call",
                            [
                                dict(
                                    to=cfg["registry"],
                                    data=cast("calldata", "ownerOf(uint256)", cfg["agentIds"]["seller"]),
                                ),
                                hex(n),
                            ],
                        ),
                    ]
                )
                require(
                    code.lower() == "0xef0100" + route["delegate"][2:]
                    and cast("keccak", helper) == route["delegateHash"]
                    and cast("keccak", proxy) == route["runtimeKeccak256"]["proxy"]
                    and number(owner) == number(actor),
                    "seller delegation or identity",
                )
            elif tx["input"][:10] == cast("sig", J.ACCEPT):
                raise ValueError("TEST seller acceptance lacks atomic binding")
        if A.address(rc.get("contractAddress")) == cfg["token"]["address"]:
            require(
                actor == roles["deployer"]
                and not dest
                and cast("keccak", tx["input"]) == cfg["assetInputHash"],
                "asset constructor",
            )
            creation.append(n)
        for l in rc["logs"]:
            if A.address(l["address"]) == route["proxy"] and l["topics"][0].lower() == L.keccak(BINDING):
                if L.words(l["data"])[1] == 0:
                    oid = number(l["topics"][1])
                    verify_binding(l, core, cfg, 0, oid)
                    require(actor == roles["buyer"] and dest == route["proxy"], "registration sender")
                    listings[oid] = buyer_registration(tx, rc, core, cfg, oid)
                    (owner,) = reader.batch(
                        [
                            (
                                "eth_call",
                                [
                                    dict(
                                        to=cfg["registry"],
                                        data=cast("calldata", "ownerOf(uint256)", cfg["agentIds"]["buyer"]),
                                    ),
                                    hex(n),
                                ],
                            )
                        ]
                    )
                    require(number(owner) == number(actor), "buyer ownership")
                    registered.append(oid)
    require(
        len(creation) == 1 and len(set(accepted)) == len(accepted) and set(accepted) <= set(registered),
        "joint setup",
    )
    token = cfg["token"]["address"]
    tag = hex(final)
    code, allowance, implementation, proxy, nesp = reader.batch(
        [
            ("eth_getCode", [roles["seller"], tag]),
            (
                "eth_call",
                [
                    dict(to=token, data=cast("calldata", "allowance(address,address)", roles["seller"], core)),
                    tag,
                ],
            ),
            ("eth_getCode", [route["implementation"], tag]),
            ("eth_getCode", [route["proxy"], tag]),
            ("eth_call", [dict(to=route["proxy"], data=cast("sig", "nesp()")), tag]),
        ]
    )
    require(
        cast("keccak", implementation) == route["runtimeKeccak256"]["implementation"]
        and cast("keccak", proxy) == route["runtimeKeccak256"]["proxy"]
        and number(nesp) == number(core),
        "Ravenport deployment or current core",
    )
    slot, = reader.batch([("eth_getStorageAt",[route["proxy"],SLOT,tag])])
    require(slot.lower()==E.syntax([number(route["implementation"])]),"proxy implementation slot")
    for oid in registered:
        expected,payload = listings[oid]
        official, = reader.batch([("eth_call",[dict(to=route["proxy"],data=payload),tag])])
        reg, fee = reader.batch(
            [
                ("eth_call", [dict(to=route["proxy"], data=cast("calldata", sig, core, oid)), tag])
                for sig in ("registration(address,uint256)", "feePolicy(address,uint256)")
            ]
        )
        stored, registry, bound, agent = L.words(reg)
        require(stored==number(official)==expected,"listing digest changed")
        recipient, bps, first = L.words(fee)
        require(
            registry == number(cfg["registry"])
            and agent == cfg["agentIds"]["buyer"]
            and bound == int(oid in accepted)
            and recipient == number(roles["recipient"])
            and bps == 10
            and first <= oid,
            "market registration and fee policy",
        )
    require(code == "0x" and number(allowance) == 0, "delegation or token approval not cleared")
    for h,witness in accepted_at.items():
        same_height=[k for k,item in zip(hashes,rows) if k!=h and number(item["blockNumber"])==witness["height"]]
        require(not same_height,"multiple joint transactions in acceptance block")
    return used, registered, accepted, accepted_at


def asset_metrics(ext):
    market = number(ext.run.addr("market"))

    def values(asset):
        b = ext.book
        added = sum(o.entries["fee"] for i, o in b.orders.items() if i > 12 and o.price == asset)
        opening = ext.frozen.credit[asset, market]
        withdrawn = b.flows[asset, market, "out"] - ext.frozen.flows[asset, market, "out"]
        require(opening + added - withdrawn == b.credit[asset, market], "recipient fee vs principal")
        return dict(
            held=b.held[asset],
            locked=b.locked[asset],
            donation=b.donations[asset],
            surplus=b.surplus[asset],
            marketOpening=opening,
            newFees=added,
            marketWithdrawn=withdrawn,
            marketClosing=b.credit[asset, market],
            escrow=sum(
                (o.e if o.price == asset else 0) + (o.q if o.asset == asset else 0) for o in b.orders.values()
            ),
            credits={L.addr(who): n for (a, who), n in b.credit.items() if a == asset and n},
        )

    return {t: values(number(t)) for t in (A.ZERO, ext.run.addr("token"), ext.token)}


def reconcile(reader, cfg, run, book, report, frozen, final, fetch):
    cut = frozen["height"]
    height = final["block"]
    require(cut < height, "frozen interval")
    begin, finish = reader.batch([("eth_getBlockByNumber", [hex(n), False]) for n in (cut, height)])
    require(begin["hash"] == frozen["hash"] and finish["hash"] == final["hash"], "external block bindings")
    approved, registered, accepted, accepted_at = verify_route(reader, cfg, run, report, cut, height)
    ext = Extension(run, book, cfg["roles"].values(), cfg["token"], decoder(cfg,accepted_at))
    finalized_height = report["finalThrough"]
    head, pin = reader.batch(
        [
            ("eth_getBlockByNumber", ["finalized", False]),
            ("eth_getBlockByNumber", [hex(finalized_height), False]),
        ]
    )
    require(number(head["number"]) >= finalized_height == number(pin["number"]), "finalized marker")
    # An initial ERC-1967 deployment may emit exactly one Upgraded event.
    route=cfg["routeForecast"]
    upgrade_topic=L.keccak("Upgraded(address)")
    upgrades=[l for l in scan(fetch,route["proxy"],cut,height) if l["topics"][0].lower()==upgrade_topic]
    prior_code, = reader.batch([("eth_getCode",[route["proxy"],hex(cut)])])
    if prior_code == "0x":
        require(len(upgrades)==1,"missing or repeated initial upgrade")
    else:
        old_slot, = reader.batch([("eth_getStorageAt",[route["proxy"],SLOT,hex(cut)])])
        require(not upgrades and cast("keccak",prior_code)==route["runtimeKeccak256"]["proxy"]
                and old_slot.lower()==E.syntax([number(route["implementation"])]),"unexpected proxy upgrade")

    for log in upgrades:
        tx,receipt,block=reader.batch([("eth_getTransactionByHash",[log["transactionHash"]]),
            ("eth_getTransactionReceipt",[log["transactionHash"]]),
            ("eth_getBlockByNumber",[log["blockNumber"],False])])
        require(not tx["to"] and A.address(receipt["contractAddress"])==route["proxy"]
                and tx["hash"]==receipt["transactionHash"]==log["transactionHash"]==block["transactions"][number(log["transactionIndex"])]
                and tx["blockHash"]==receipt["blockHash"]==block["hash"]==log["blockHash"]
                and A.address(tx["from"])==cfg["roles"]["deployer"] and number(receipt["status"])==1
                and len(log["topics"])==2 and number(log["topics"][1])==number(route["implementation"])
                and log["data"]=="0x" and sum(event_row(x)==event_row(log) for x in receipt["logs"])==1,"unexpected implementation change")
    steps = ext.verify_interval(reader, fetch, cut, height, approved)
    declared = [number(o.get("orderId") if isinstance(o, dict) else o) for o in report["orders"]]
    require(declared == list(range(13, ext.book.state["nextOrderId"])) and declared, "external order IDs")
    require(sorted(registered) == declared, "one registration per appended order")
    require(sorted(accepted) == [i for i in declared if ext.book.orders[i].start], "all atomic acceptances")
    summary = ext.final(reader, finish)
    return dict(
        primary=summary,
        added=declared,
        upgradeEvents=[event_row(entry) for entry in upgrades],
        registrations=registered,
        acceptances=accepted,
        acceptanceHistory=accepted_at,
        steps=steps,
        finalThrough=finalized_height,
        finalThroughHash=pin["hash"],
        accounting=asset_metrics(ext),
    )


def verify_empty(reader, core, frozen, final, fetch):
    """Require no core events across the gapless interval plus exact surplus-inclusive ETH.

    Call separately for both readers and compare the entire result. Final
    wallet, credit, pool and token reads remain mandatory in TESTAudit.
    """
    start, end = frozen["height"], final["block"]
    require(start < end and number(reader.batch([("eth_chainId", [])])[0]) == CHAIN, "empty check scope")
    observed = scan(fetch, core, start, end)
    require(not observed, "new primary events require the complete joint ledger")
    pairs = reader.batch(
        [
            (m, p)
            for n in (start, end)
            for m, p in (("eth_getBlockByNumber", [hex(n), False]), ("eth_getBalance", [core, hex(n)]))
        ]
    )
    anchors = []
    for block, value, n, h in [
        (pairs[0], pairs[1], start, frozen["hash"]),
        (pairs[2], pairs[3], end, final["hash"]),
    ]:
        require(
            number(block["number"]) == n and block["hash"] == h and number(value) == 4,
            "unexplained native delta",
        )
        anchors.append(dict(height=n, hash=h, wei=number(value)))
    return dict(core=core, fromBlock=start + 1, throughBlock=end, events=0, balances=anchors)
