"""TEST Base Sepolia. Read-only primary checkpoint from the archived stage-a journal.

Requires the reviewed build and its independently supplied manifest or gate.
No signing operation, final acceptance, or authorization is produced.
"""

import argparse
from collections import Counter
import concurrent.futures
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUB = HERE
sys.path[:0] = [str(PUB), str(PUB.parent)]
import TESTAudit as A
import TESTJourney as J
import TESTPublicReplayLedger as L
from TESTTransport import (
    ROLES,
    CORE,
    TOKEN,
    VALIDATOR,
    PROBE,
    PROBE_GAS,
    CHAIN,
    MAX_FEE_WEI,
    PRIORITY_FEE_WEI,
    cast,
    number,
    require,
)
from TESTFunds import PROVIDERS, MARKET

CUT = "TEST-main-end-eta"
END = "TEST-pause-early"
RUNTIME = "3122751c47ebfaeb3d4bedd0bde25e8968a2763755d28927da8020e447e1a69b"
TERMINALS = [
    (6, 11),
    (4, 13),
    (4, 12),
    (6, 17),
    (6, 17),
    (8, 18),
    (4, 14),
    (6, 19),
    (5, 15),
    (5, 15),
    (4, 12),
    (8, 11),
]


def digest(obj):
    return A.sha(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def syntax(a):
    return "0x" + "".join(f"{int(x):064x}" for x in a)


def bind(st, source, out, manifest, local):
    require(st["stage"] == "b" and st["source"] == source and not st.get("final"), "expected stage a archive")
    require(
        set(st)
        <= set("source run stage sent journey anchor allocation plan nonce roles waiting intent".split()),
        "unexpected journal fields",
    )
    j = st["journey"]
    require(
        j["rehearsal"] is local
        and j["done"] == ["a"]
        and not j.get("pending")
        and j["run"] == st["run"]
        and j["build"]["runtimeSHA256"] == RUNTIME,
        "journey identity",
    )
    require(
        set(st["roles"]) == set(ROLES) and all(set(x) == {"addr"} for x in st["roles"].values()),
        "public address bindings",
    )
    roles = {k: v["addr"].lower() for k, v in st["roles"].items()}
    if not local:
        require(
            st["run"] == "TEST-bs29-20261226" and int(source, 16) and j["roles"]["market"] == MARKET,
            "wrong public pin, run or designated fee recipient",
        )
    require(
        set(j["contracts"]) == set(A.CONTRACTS) and len(set(j["contracts"].values())) == 4,
        "deployment inventory",
    )
    pin = manifest.get("source", manifest.get("commit"))
    require(pin == source and set(manifest["contracts"]) == {CORE, TOKEN, VALIDATOR, PROBE}, "release manifest")
    if "source" in manifest:
        require(manifest["passed"] is True and manifest["legacy_proofs"] == 307, "gate status")
    run = A.Recorded(
        {**roles, "market": j["roles"]["market"]}, out, {"journey": copy.deepcopy(j)}, st["run"], local, source
    )
    run.labels, run.waits, run.code = [], [], {}
    for name, art in run.art.items():
        raw = (out / f"{name}.sol/{name}.json").read_bytes()
        obj = manifest["contracts"][name]
        require(art["abi"] == obj["abi"] and A.sha(raw) == obj["artifact_sha256"], name + " build / ABI")
        for k, section in (("creation_sha256", "bytecode"), ("runtime_sha256", "deployedBytecode")):
            require(A.sha(bytes.fromhex(art[section]["object"][2:])) == obj[k], name + " bytecode")
    for alias, name in A.CONTRACTS.items():
        template = run.art[name]["deployedBytecode"]
        code = bytearray.fromhex(template["object"][2:])
        for refs in template.get("immutableReferences", {}).values():
            for ref in refs:
                require(name == VALIDATOR and ref["length"] == 32, "unexpected immutable")
                pos = ref["start"]
                code[pos : pos + 32] = int(run.addr("market"), 16).to_bytes(32, "big")
        run.code[run.addr(alias)] = "0x" + code.hex()
    run.setup()
    J.run(run, "a")
    require(
        run.labels == j["sequence"]
        and len(set(run.labels)) == len(run.labels)
        and set(run.labels) == set(j["rows"])
        and run.labels[-1] == END,
        "stage-a operation sequence",
    )
    scheduled = j["rows"]["TEST-pause-schedule"]["step"]
    require(
        st["waiting"] == dict(name="pause", eta=scheduled["timestamp"] + 86400, hash=scheduled["txHash"])
        and scheduled["timestamp"] <= j["rows"][END]["step"]["timestamp"] < st["waiting"]["eta"],
        "first independent schedule",
    )
    txs = set()
    limit = run.labels.index(CUT)
    for offset, label in enumerate(run.labels):
        row = j["rows"][label]
        step, req = row["step"], row["request"]
        call = req["call"]
        kind = req["kind"]
        require(
            step["kind"] == kind
            and step["label"] == label
            and row["role"] == req["role"]
            and step["from"] == call["from"] == run.addr(req["role"])
            and step["to"] == run.addr(req["target"])
            and number(step["value"]) == number(call["value"])
            and step["ok"] is (req["error"] is None),
            label + " binding",
        )
        if kind == "create":
            name = A.CONTRACTS[req["target"]]
            require(
                call["data"] == run.art[name]["bytecode"]["object"].lower() + step["data"][2:]
                and step["artifact"] == {CORE: L.CORE, TOKEN: L.TOKEN, VALIDATOR: L.VALIDATOR}[name],
                label + " constructor",
            )
        else:
            require(
                step["data"] == call["data"] and (kind == "probe" or step["to"] == call["to"]), label + " data"
            )
        if kind == "probe":
            require("to" not in call and row["gasLimit"] == PROBE_GAS, "probe")
        if not step["ok"]:
            require(
                step["ret"]
                == (
                    cast("calldata", "TESTVerified(uint256)", 4)
                    if kind == "probe"
                    else cast("sig", req["error"])
                )
                and not step["logs"],
                label + " rollback",
            )
        if kind != "view":
            txs.add(label)
        if offset > limit:
            require(req["target"] == "core2", label + " late main operation")
    require(
        txs <= set(st["sent"]) and set(st["sent"]) - txs <= {"TEST-fund-" + r for r in ROLES[1:]},
        "unplanned transaction",
    )
    return run


def apply_entry(book, step, methods, events, token, market):
    data = step["data"].lower()
    method = methods[data[2:10]] if data != "0x" else "receive"
    args, now = L.words("0x" + data[10:]), step["timestamp"]
    if step["kind"] == "view":
        require(not step["logs"] and L.words(step["ret"]) == book.view(method, args, now), step["label"])
        return
    actor = number(step["from"])
    if method in ("createOrder", "createAndDeposit") and (args[5] or args[6]):
        require(args[5:7] == [market, 10], "fee policy")
    book.call(method, args, actor, now, step)
    entries, transfers = [], []
    for log in step["logs"]:
        emitter = number(log["emitter"])
        if emitter == book.address:
            entries.append(L.decode(events, log))
        else:
            require(
                emitter == token and log["topics"][0].lower() == L.keccak("Transfer(address,address,uint256)"),
                "unexpected token log",
            )
            _, sender, receiver = log["topics"]
            (amount,) = L.words(log["data"])
            transfers.append((token, number(sender), number(receiver), amount))
    require(entries == book.events and transfers == book.transfers, step["label"] + " postings")


def books(run):
    gov, token, market = [number(run.addr(k)) for k in ("gov", "token", "market")]
    a, b = [L.Ledger(number(run.addr(k)), gov) for k in ("core", "core2")]
    methods = {v: k.split("(")[0] for k, v in run.art[CORE]["methodIdentifiers"].items()}
    events = L.topics(run.art[CORE]["abi"])
    for label in run.labels:
        step = run.j["rows"][label]["step"]
        if not step["ok"] or step["kind"] in ("create", "probe"):
            continue
        to = number(step["to"])
        if to in (a.address, b.address):
            apply_entry(a if to == a.address else b, step, methods, events, token, market)
        else:
            require(to == token, "unexpected destination")
    a.check()
    b.check()
    require(list(a.orders) == list(range(1, 13)) and list(b.orders) == [1, 2, 3], "order counts")
    require([(o.stage, o.terminal[0]) for o in a.orders.values()] == TERMINALS, "12 primary closures")
    require(
        a.state
        == dict(
            governance=gov,
            pendingGovernance=0,
            paused=0,
            pendingPause=0,
            pauseEta=0,
            feeValidator=number(run.addr("validator")),
            nextOrderId=13,
        ),
        "primary governance",
    )
    require(
        a.held == Counter({0: 4, token: 1})
        and a.locked == Counter({0: 1, token: 1})
        and a.credit == Counter({(0, market): 2})
        and not +a.donations
        and a.surplus == Counter({0: 1}),
        "primary custody",
    )
    require(
        b.state["pendingPause"] == 1
        and b.state["paused"] == 0
        and b.held == Counter({0: 89})
        and b.state["governance"] == number(run.addr("newgov")),
        "provisional secondary",
    )
    return a, b


def checks(run, book, block, now):
    tag = hex(block)
    addr = L.addr(book.address)
    result = []

    def check(key, m, args, expected):
        result.append((key, (m, [*args, tag]), expected))

    def view(key, who, sig, args, want):
        data = cast("calldata", sig, *args)
        check(key, "eth_call", [dict(to=who, data=data)], syntax(want if isinstance(want, list) else [want]))

    for alias in A.CONTRACTS:
        who = run.addr(alias)
        check(alias + " code", "eth_getCode", [who], run.code[who])
    for field, value in book.state.items():
        view(field, addr, field + "()", [], value)
    for i, order in book.orders.items():
        for field in ("getOrder", "phaseOf", "contractorCanSettle", "termsHash"):
            view(field + "-" + str(i), addr, field + "(uint256)", [i], book.view(field, [i], now))
    val, token, market = run.addr("validator"), run.addr("token"), run.addr("market")
    view("recipient", val, "recipient()", [], number(market))
    for who, bps, want in [(market, 10, 1), (market, 9, 0), (run.addr("outsider"), 10, 0)]:
        view(f"validate-{who}-{bps}", val, "validate(address,uint16)", [who, bps], want)
    check("ETH", "eth_getBalance", [addr], hex(book.held[0]))
    view("token", token, "balanceOf(address)", [addr], book.held[number(token)])
    for asset in (A.ZERO, token):
        for kind, pool in [("lockedForfeitBalance", book.locked), ("donationBalance", book.donations)]:
            view(kind + "-" + asset, addr, kind + "(address)", [asset], pool[number(asset)])
        for role in (*ROLES, "market"):
            owner = run.addr(role)
            view(
                "credit-" + asset + "-" + role,
                addr,
                "withdrawableOf(address,address)",
                [asset, owner],
                book.credit[number(asset), number(owner)],
            )
    for role in ROLES:
        view("allowance-" + role, token, "allowance(address,address)", [run.addr(role), addr], 0)
    return result


def endpoint(reader, st, run, primary, secondary, head):
    j = run.j
    rows, sent = j["rows"], st["sent"]
    require(number(reader.batch([("eth_chainId", [])])[0]) == CHAIN, "network")
    labels = [l for l in run.labels if l in sent]
    labels.extend(sorted(set(sent) - set(labels)))
    hashes = [sent[l]["hash"] for l in labels]
    require(len(set(hashes)) == len(hashes), "duplicate transactions")
    calls = [(m, [h]) for h in hashes for m in ("eth_getTransactionByHash", "eth_getTransactionReceipt")]
    raw = reader.batch(calls)
    cut = rows[CUT]["step"]["block"]
    end = rows[END]["step"]["block"]
    heights = sorted(
        {
            head,
            st["anchor"]["block"],
            *(r["step"]["block"] for r in rows.values()),
            *(number(rc["blockNumber"]) for rc in raw[1::2]),
        }
    )
    require(heights[-1] == head and heights[0] == st["anchor"]["block"] and cut <= end <= head, "block bounds")
    blocks = dict(zip(heights, reader.batch([("eth_getBlockByNumber", [hex(h), False]) for h in heights])))
    require(
        all(number(b["number"]) == h for h, b in blocks.items())
        and st["anchor"]["hash"] == blocks[heights[0]]["hash"],
        "chain anchors",
    )
    prior = (0, -1)
    receipts = []
    nonces = {r: [] for r in ROLES}
    for i, label in enumerate(labels):
        tx, rc = raw[2 * i : 2 * i + 2]
        r = sent[label]
        sender = run.addr(r["role"])
        h, pos = number(rc["blockNumber"]), number(rc["transactionIndex"])
        require(
            heights[0] < h <= end
            and tx["hash"] == rc["transactionHash"] == r["hash"] == blocks[h]["transactions"][pos]
            and tx["blockHash"] == rc["blockHash"] == blocks[h]["hash"]
            and number(tx["blockNumber"]) == h
            and number(tx["transactionIndex"]) == pos
            and number(r.get("block", h)) == h,
            label + " canonical block",
        )
        require(
            number(tx["chainId"]) == CHAIN
            and A.address(tx["from"]) == A.address(rc["from"]) == sender
            and A.address(tx["to"]) == A.address(rc["to"]) == A.address(r["to"])
            and number(tx["gas"]) == r["gas"]
            and number(tx["value"]) == r["value"]
            and number(tx["nonce"]) == r["nonce"]
            and number(tx["maxFeePerGas"]) <= MAX_FEE_WEI
            and number(tx["maxPriorityFeePerGas"]) <= PRIORITY_FEE_WEI
            and number(rc["effectiveGasPrice"]) == number(tx["gasPrice"]) <= number(tx["maxFeePerGas"]),
            label + " signed fields",
        )
        nonces[r["role"]].append((h, pos, r["nonce"]))
        if label in rows:
            row = rows[label]
            req, step, old = row["request"], row["step"], row["receipt"]
            require(
                prior < (h, pos)
                and row["role"] == r["role"]
                and step["block"] == h
                and number(step["value"]) == r["value"]
                and tx["input"] == req["call"]["data"]
                and A.address(tx["to"]) == A.address(req["call"].get("to"))
                and step["txHash"] == r["hash"]
                and step["nonce"] == r["nonce"]
                and 0 < number(rc["gasUsed"]) == row["gasUsed"] <= r["gas"] == row["gasLimit"]
                and number(rc["status"]) == int(step["ok"])
                and A.logs(rc["logs"]) == A.logs(old["logs"]) == A.logs(step["logs"]),
                label + " receipt",
            )
            prior = h, pos
            for key in (
                "status",
                "blockNumber",
                "blockHash",
                "transactionHash",
                "gasUsed",
                "effectiveGasPrice",
                "from",
                "to",
                "transactionIndex",
            ):
                require(str(old[key]).lower() == str(rc[key]).lower(), label + " stored " + key)
            if step["kind"] == "create":
                require(A.address(rc["contractAddress"]) == step["to"], "contract address")
            elif step["kind"] == "probe":
                require(not rc["logs"] and row["gasUsed"] < PROBE_GAS, "probe reverted")
            else:
                require(not rc.get("contractAddress"), "unexpected creation")
        else:
            role = label.removeprefix("TEST-fund-")
            require(
                r["role"] == "gov"
                and A.address(tx["to"]) == run.addr(role)
                and r["value"] > 0
                and number(rc["status"]) == 1
                and not rc["logs"]
                and tx["input"] == "0x",
                "setup funding",
            )
        receipts.append(
            [label, r["hash"], h, pos, number(rc["status"]), number(rc["gasUsed"]), A.logs(rc["logs"])]
        )
    for r, vals in nonces.items():
        start = st["anchor"]["accounts"][r]["nonce"]
        require([x[2] for x in sorted(vals)] == list(range(start, start + len(vals))), r + " stage nonces")
    history = []
    for label in run.labels:
        row = rows[label]
        step = row["step"]
        b = blocks[step["block"]]
        require(
            row["blockHash"] == b["hash"] and step["timestamp"] == number(b["timestamp"]), label + " history"
        )
        if step["kind"] == "view" or not step["ok"]:
            history.append(
                (
                    label,
                    ("eth_call", [row["request"]["call"], hex(step["block"])]),
                    step["ret"] if step["ok"] else {"revert": step["ret"]},
                )
            )
    for alias in A.CONTRACTS:
        deployed = rows["TEST-create-" + alias]["step"]["block"]
        history.append(
            ("deployed-" + alias, ("eth_getCode", [run.addr(alias), hex(deployed)]), run.code[run.addr(alias)])
        )
    requests = list(history)
    for book, h in [(primary, cut), (secondary, end), (primary, head)]:
        requests.extend(checks(run, book, h, number(blocks[h]["timestamp"])))
    checked = []
    for (name, query, want), got in zip(requests, reader.batch([q for _, q, _ in requests]), strict=True):
        require(got == want, name + " read at " + str(query[1][-1]))
        checked.append((name, query, got))
    confirm = reader.batch([("eth_getBlockByNumber", [hex(h), False]) for h in [cut, end, head]])
    require(all(b["hash"] == blocks[h]["hash"] for h, b in zip([cut, end, head], confirm)), "snapshot changed")
    return dict(
        receipts=receipts,
        checks=checked,
        history=len(history),
        blocks={h: dict(hash=b["hash"], timestamp=number(b["timestamp"])) for h, b in blocks.items()},
    )


def replay(run, out):
    """Run the reviewed stage-a replay on exactly the archived prefix."""
    doc = run.replay()
    A.write(out / "TEST-replay.json", doc)
    with tempfile.TemporaryDirectory(prefix="TEST-evm-", dir=out) as tmp:
        app = Path(tmp)
        for folder in ("CONTRACTS/issue29", "lib/forge-std/src", "lib/openzeppelin-contracts/contracts"):
            shutil.copytree(ROOT / folder, app / folder)
        for file in (
            "foundry.toml",
            "remappings.txt",
            "CONTRACTS/interfaces/IFeeValidator.sol",
            "CONTRACTS/mocks/MockERC20.sol",
            "TESTS/issue29/TESTBoundary29.t.sol",
            "TESTS/issue29/public/TESTReadChecks.sol",
        ):
            (app / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / file, app / file)
        shutil.copyfile(PUB.parent / "TESTPublicReplay29.sol", app / "TESTS/issue29/TESTPublicReplay29.sol")
        (app / "TESTS/issue29/TESTEarly.t.sol").write_text(
            '// SPDX-License-Identifier: MIT\npragma solidity ^0.8.24;\nimport { TESTPublicReplay29 } from "./TESTPublicReplay29.sol";\n'
            "contract TESTEarly is TESTPublicReplay29 { function test_TESTEarly() external { replayStageA(); } }\n"
        )
        (app / "out").mkdir()
        shutil.copyfile(out / "TEST-replay.json", app / "out/TEST-replay.json")
        env = dict(
            HOME=tmp,
            PATH=os.environ["PATH"],
            GIT_ALLOW_PROTOCOL="",
            FOUNDRY_OFFLINE="true",
            FOUNDRY_DISABLE_REMOTE_LOOKUPS="1",
            GIT_CEILING_DIRECTORIES=tmp,
            NESP_REPLAY_FILE="out/TEST-replay.json",
        )
        proc = subprocess.run(
            [
                "forge",
                "test",
                "--offline",
                "--isolate",
                "--use",
                shutil.which("solc-0.8.24"),
                "--match-contract",
                "^TESTEarly$",
                "-vv",
            ],
            env=env,
            cwd=app,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=300,
        )
        (out / "TEST-forge.log").write_text(proc.stdout)
        require(
            proc.returncode == 0
            and "[PASS] test_TESTEarly()" in proc.stdout
            and "0 failed, 0 skipped" in proc.stdout,
            "offline stage-a replay",
        )
        for name in (CORE, TOKEN, VALIDATOR, PROBE):
            rebuilt = json.loads((app / f"out/{name}.sol/{name}.json").read_bytes())
            for field in ("bytecode", "deployedBytecode"):
                require(rebuilt[field]["object"] == run.art[name][field]["object"], name + " rebuilt " + field)
    return {k: doc[k] for k in ("count", "txs", "reverts")}


def execute(st, source, artifacts, manifest, out, readers, local=False):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    require(
        len(readers) == 2 and readers[0].host != readers[1].host and all(r.local is local for r in readers),
        "source independence",
    )
    run = bind(st, source, artifacts, manifest, local)
    first, second = books(run)
    require(second.state["pauseEta"] == st["waiting"]["eta"], "pending eta")
    cut = run.j["rows"][CUT]["step"]["block"]
    end = run.j["rows"][END]["step"]["block"]
    summary = replay(run, out)
    head = min(number(r.batch([("eth_getBlockByNumber", ["latest", False])])[0]["number"]) for r in readers)

    def audit(pair):
        name, reader = pair
        report = endpoint(reader, st, run, first, second, head)
        A.write(out / f"TEST-source-{name}.json", report)
        return report

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        a, b = pool.map(audit, zip(("A", "B"), readers))
    require(a == b, "source disagreement")
    orders = [
        dict(
            order=i,
            stage=o.stage,
            action=o.terminal[0],
            actor=L.addr(o.terminal[1]),
            block=o.terminal[2],
            timestamp=o.terminal[3],
            tx=o.terminal[4],
            orderFields=o.snapshot(),
            entries=dict(o.entries),
        )
        for i, o in first.orders.items()
    ]
    A.write(out / "TEST-orders.json", orders)
    package = dict(
        scope="TEST primary stage a",
        chainId=CHAIN,
        source=source,
        run=st["run"],
        rehearsal=local,
        primaryVerified=not local,
        finalAcceptance=False,
        authorization=False,
        stage="b",
        stageA=summary,
        primaryOrders=12,
        core=run.addr("core"),
        validator=run.addr("validator"),
        token=run.addr("token"),
        market=run.addr("market"),
        feeBps=10,
        governance=run.addr("gov"),
        frozen=dict(height=cut, **a["blocks"][cut]),
        stageEnd=dict(height=end, **a["blocks"][end]),
        observed=dict(height=head, **a["blocks"][head]),
        waiting=st["waiting"],
        runtimeSHA256=RUNTIME,
        receipts=len(a["receipts"]),
        checks=len(a["checks"]),
        custody=dict(ETH=4, lockedETH=1, marketETH=2, extraETH=1, lockedToken=1),
        stageDigest=digest(st),
        manifestDigest=digest(manifest),
        providers=[r.host for r in readers],
        files={p.name: A.sha(p.read_bytes()) for p in sorted(out.iterdir()) if p.is_file()},
    )
    A.write(out / "TEST-early.json", package)
    return package


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("state", "artifacts", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--gate", "--manifest", dest="gate", required=True, type=Path)
    args = parser.parse_args()
    st = json.loads(args.state.read_bytes())
    manifest = json.loads(args.gate.read_bytes())
    result = execute(
        st, args.source, args.artifacts, manifest, args.out, [A.Reader(url, False) for url in PROVIDERS], False
    )
    print(json.dumps(result, indent=2))
