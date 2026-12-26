#!/usr/bin/env python3
"""TEST Base Sepolia. Read-only audit of a sanitized #29 evidence export.

Run from a clean source copy with pinned libraries, solc-0.8.24, forge and
cast on PATH. Set TEST_RPC_A and TEST_RPC_B to two distinct HTTPS hosts.
For an unsigned local rehearsal only, use --local-port with one local Anvil.
No wallet state, signer, node management, Git operations or transaction writes.
"""
import argparse
import copy
import csv
from collections import Counter
import hashlib
from http.client import HTTPConnection, HTTPSConnection, IncompleteRead
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import tempfile
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import TESTJourney
import TESTPublicReplayLedger as ledger
from TESTTransport import (
    MAX_FEE_WEI,
    PRIORITY_FEE_WEI,
    PROBE,
    PROBE_GAS,
    CHAIN,
    CORE,
    TOKEN,
    VALIDATOR,
    ROLES,
    Transport,
    cast,
    number,
    require,
)

READS = {
    "eth_getStorageAt",
    "eth_chainId",
    "eth_getTransactionReceipt",
    "eth_getTransactionByHash",
    "eth_getBlockByNumber",
    "eth_getTransactionCount",
    "eth_getBalance",
    "eth_getCode",
    "eth_call",
}
CONTRACTS = {"core": CORE, "core2": CORE, "token": TOKEN, "validator": VALIDATOR}
ZERO = "0x" + "0" * 40


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")


def address(x):
    return (x or "").lower()


def logs(items):
    return [
        (address(i.get("emitter", i.get("address"))), [t.lower() for t in i["topics"]], i["data"].lower())
        for i in items
    ]


class Reader:
    def __init__(self, url, local):
        self.url = urlsplit(url)
        self.host = self.url.hostname
        if local:
            require(self.host == "127.0.0.1" and self.url.scheme == "http", "local endpoint")
        else:
            require(
                self.host and self.url.scheme == "https" and not self.url.username and not self.url.password,
                "HTTPS endpoint",
            )
        self.local = local

    def batch(self, calls):
        answers = []
        for start in range(0, len(calls), 8):
            chunk = calls[start : start + 8]
            require(all(method in READS for method, _ in chunk), "read-only method")
            requests = [dict(jsonrpc="2.0", id=i, method=m, params=p) for i, (m, p) in enumerate(chunk)]
            for attempt in range(4):
                con = (HTTPConnection if self.local else HTTPSConnection)(self.host, self.url.port, timeout=40)
                try:
                    path = (self.url.path or "/") + ("?" + self.url.query if self.url.query else "")
                    con.request("POST", path, json.dumps(requests), {"Content-Type": "application/json"})
                    res = con.getresponse()
                    require(res.status == 200, "read HTTP status " + str(res.status))
                    reply = json.load(res)
                    require(isinstance(reply, list) and len(reply) == len(chunk), "batch response length")
                    byid = {r["id"]: r for r in reply}
                    require(set(byid) == set(range(len(chunk))), "missing or duplicate RPC id")
                    values = []
                    for i, (method, _) in enumerate(chunk):
                        item = byid[i]
                        if "error" in item:
                            error = item["error"]
                            require(
                                method == "eth_call"
                                and isinstance(error.get("data"), str)
                                and "revert" in error.get("message", "").lower(),
                                "RPC read error " + method,
                            )
                            values.append({"revert": error["data"].lower()})
                        else:
                            require(item.get("result") is not None, "missing data " + method)
                            values.append(item["result"])
                    answers.extend(values)
                    break
                except (TimeoutError, ConnectionError, IncompleteRead):
                    if attempt == 3:
                        raise RuntimeError(f"TEST RPC batch {start} failed") from None
                    time.sleep(2**attempt)
                finally:
                    con.close()
        return answers


class Recorded(Transport):
    """Reconstruct the frozen operation list without calling any transport."""

    def _record(self, kind, label, *args, **kwargs):
        require(label in self.j["rows"], "missing planned row " + label)
        self.labels.append(label)
        return super()._record(kind, label, *args, **kwargs)

    def rpc(self, method, params):
        # setup() checks compilation against this local template. Both real
        # reads at deployment and final height are required independently below.
        if method == "eth_chainId":
            return CHAIN
        require(method == "eth_getCode", "unplanned operation")
        return self.code[params[0]]

    def save(self):
        pass

    def wait(self, timestamp):
        self.waits.append(timestamp)


def prepare(state, artifacts, source, local):
    require(set(state) == {"anchor", "final", "sent", "roles", "journey"}, "only a sanitized state export is accepted")
    j = state["journey"]
    require(j["done"] == list("abc") and not j.get("pending"), "incomplete journal")
    require(
        set(state["roles"]) == set(ROLES) and all(set(v) == {"addr"} for v in state["roles"].values()),
        "public roles only",
    )
    require(set(j["contracts"]) == set(CONTRACTS) and len(set(j["contracts"].values())) == 4, "contract map")
    require(set(j["rows"]) == set(j["sequence"]) and len(j["rows"]) == len(j["sequence"]), "journal row coverage")
    roles = {r: state["roles"][r]["addr"].lower() for r in ROLES}
    run = Recorded(
        {**roles, "market": j["roles"]["market"]}, artifacts, {"journey": copy.deepcopy(j)}, j["run"], local, source
    )
    run.labels, run.waits, run.code = [], [], {}
    for key, name in CONTRACTS.items():
        template = run.art[name]["deployedBytecode"]
        code = bytearray.fromhex(template["object"][2:])
        for refs in template.get("immutableReferences", {}).values():
            for item in refs:
                require(name == VALIDATOR and item["length"] == 32, "immutable layout")
                start = item["start"]
                code[start : start + 32] = int(run.addr("market"), 16).to_bytes(32, "big")
        run.code[run.addr(key)] = "0x" + code.hex()
    run.setup()
    for part in "abc":
        TESTJourney.run(run, part)
    require(run.labels == j["sequence"], "journey sequence")
    for label in run.labels:
        row = j["rows"][label]
        step, request = row["step"], row["request"]
        req = request["call"]
        require(
            step["kind"] == request["kind"]
            and step["label"] == label
            and step["from"] == req["from"] == run.addr(row["role"])
            and row["role"] == request["role"]
            and step["to"] == run.addr(request["target"])
            and step["value"] == number(req["value"])
            and step["ok"] is (request["error"] is None),
            label + " binding",
        )
        if step["kind"] == "probe":
            expected = run.art[PROBE]["bytecode"]["object"].lower() + run.addr("core")[2:].zfill(64)
            require(
                label == "TEST-receipt-check"
                and "to" not in req
                and step["data"] == req["data"] == expected
                and not step["ok"]
                and not step["logs"]
                and row["gasLimit"] == PROBE_GAS
                and row["gasUsed"] < PROBE_GAS
                and step["ret"] == cast("calldata", "TESTVerified(uint256)", 4),
                "receipt check binding",
            )
        elif step["kind"] == "create":
            name = CONTRACTS[request["target"]]
            require(
                req["data"] == run.art[name]["bytecode"]["object"].lower() + step["data"][2:], label + " constructor"
            )
        else:
            require(step["data"] == req["data"] and step["to"] == req["to"], label + " calldata")
    locks = []
    for key in ("pause", "resume"):

        def at(suffix):
            return j["rows"]["TEST-" + key + "-" + suffix]["step"]

        start = at("schedule")["timestamp"]
        eta = number(at("eta")["ret"])
        executed = at("execute")["timestamp"]
        require(start + 86400 == eta <= executed and at("early")["timestamp"] < eta, key + " delay")
        locks.append(dict(name=key, start=start, eta=eta, executed=executed))
    require(
        locks[0]["executed"] <= locks[1]["start"] and run.waits[-2:] == [l["eta"] for l in locks],
        "two governance delays",
    )
    return run, locks


def charges(rc, local, operator=None):
    gas = number(rc["gasUsed"]) * number(rc["effectiveGasPrice"])
    l1 = 0 if local else number(rc["l1Fee"])
    if operator is None:
        require(
            local and not number(rc.get("operatorFeeScalar", 0)) and not number(rc.get("operatorFeeConstant", 0)),
            "missing operator fee check",
        )
        operator = 0
    require(number(rc.get("operatorFee", operator)) == operator and min(gas, l1, operator) >= 0, "fee discrepancy")
    return gas, l1, operator


def operator_fees(reader, receipts):
    if reader.local:
        return [None] * len(receipts)
    from TESTFunds import ORACLE

    # Same oracle as the release budget. Use each actual gas amount and the
    # transaction's block, never the pre-run allowance or today's quote.
    queries = [
        ("eth_call", [{"to": ORACLE, "data": "0x275aedd2" + format(number(rc["gasUsed"]), "064x")}, rc["blockNumber"]])
        for rc in receipts
    ]
    values = reader.batch(queries)
    require(all(isinstance(v, str) and re.fullmatch("0x[0-9a-fA-F]{64}", v) for v in values), "operator fee reads")
    return [number(v) for v in values]


def calls_for_state(run, final):
    checks = []

    def check(name, method, args, want):
        checks.append((name, (method, [*args, final]), want))

    def view(key, sig, args, want):
        check(key + " " + sig, "eth_call", [dict(to=run.addr(key), data=cast("calldata", sig, *args))], want)

    current = {}
    for label in run.j["sequence"]:
        step = run.j["rows"][label]["step"]
        if step["kind"] == "view" and step["data"].startswith("0xd09ef241"):
            current[(step["to"], number("0x" + step["data"][10:]))] = step["ret"]
    token = run.addr("token")
    for key in ("core", "core2"):
        core = run.addr(key)
        primary = key == "core"
        end = 13 if primary else 4
        check(key + " ETH", "eth_getBalance", [core], 4 if primary else 0)
        view("token", "balanceOf(address)", [core], int(primary))
        for getter, expected in dict(
            governance=number(run.addr("gov" if primary else "newgov")),
            pendingGovernance=0,
            paused=0,
            pendingPause=0,
            pauseEta=0,
            feeValidator=number(run.addr("validator")),
            nextOrderId=end,
        ).items():
            view(key, getter + "()", [], expected)
        for asset in (ZERO, token):
            view(key, "donationBalance(address)", [asset], 0)
            view(key, "lockedForfeitBalance(address)", [asset], int(primary))
            for role in (*ROLES, "market"):
                view(
                    key,
                    "withdrawableOf(address,address)",
                    [asset, run.addr(role)],
                    2 if primary and asset == ZERO and role == "market" else 0,
                )
        for oid in range(1, end):
            view(key, "getOrder(uint256)", [oid], current[core, oid])
            view(key, "contractorCanSettle(uint256)", [oid], 0)
    view("validator", "recipient()", [], number(run.addr("market")))
    return checks


def audit_endpoint(reader, state, run, state_checks=calls_for_state):
    j = state["journey"]
    roles = {r: run.addr(r) for r in ROLES}
    account = {v: k for k, v in roles.items()}
    anchor, final = state["anchor"], state["final"]
    require(anchor["block"] < final["block"], "block interval")
    tag = hex(final["block"])
    require(number(reader.batch([("eth_chainId", [])])[0]) == CHAIN, "chain")
    sent = state["sent"]
    rows = j["rows"]
    labels = [k for k in j["sequence"] if rows[k]["step"]["kind"] != "view"]
    require(set(labels) <= set(sent), "missing sent transactions")
    labels += sorted(set(sent) - set(labels))
    hashes = [sent[k]["hash"].lower() for k in labels]
    require(
        len(set(hashes)) == len(hashes) and all(re.fullmatch("0x[0-9a-f]{64}", h) for h in hashes),
        "invalid or duplicate transaction",
    )
    raw = reader.batch([(m, [h]) for h in hashes for m in ("eth_getTransactionByHash", "eth_getTransactionReceipt")])
    heights = {
        anchor["block"],
        final["block"],
        *(s["step"]["block"] for s in rows.values()),
        *(number(rc["blockNumber"]) for rc in raw[1::2]),
    }
    numbers = sorted(heights)
    require(numbers[0] == anchor["block"] and numbers[-1] == final["block"], "snapshot bounds")
    blocks = dict(zip(numbers, reader.batch([("eth_getBlockByNumber", [hex(n), False]) for n in numbers])))
    for n, b in blocks.items():
        require(number(b["number"]) == n, "canonical height")
    for snap in (anchor, final):
        require(
            snap["hash"] == blocks[snap["block"]]["hash"] and set(snap["accounts"]) == set(ROLES), "snapshot identity"
        )
        reads = reader.batch(
            [
                (m, [addr, hex(snap["block"])])
                for addr in roles.values()
                for m in ("eth_getBalance", "eth_getTransactionCount")
            ]
        )
        for i, role in enumerate(roles):
            data = snap["accounts"][role]
            require(
                data["balance"] == number(reads[2 * i]) and data["nonce"] == number(reads[2 * i + 1]),
                role + " snapshot",
            )

    history = []
    for label in j["sequence"]:
        row = rows[label]
        step = row["step"]
        b = blocks[step["block"]]
        require(b["hash"] == row["blockHash"] and number(b["timestamp"]) == step["timestamp"], label + " block")
        if step["kind"] == "view" or not step["ok"]:
            expect = step["ret"] if step["ok"] else {"revert": step["ret"]}
            history.append((label, ("eth_call", [row["request"]["call"], hex(step["block"])]), expect))
    checks = history + state_checks(run, tag)
    reads = reader.batch([query for _, query, _ in checks])
    for (name, _, want), got in zip(checks, reads):
        if isinstance(want, int):
            got = number(got)
        require(got == want, name + " historical or final read")

    code = {}
    for key in CONTRACTS:
        to = run.addr(key)
        deployed = rows["TEST-create-" + key]["step"]["block"]
        pair = reader.batch([("eth_getCode", [to, t]) for t in (hex(deployed), tag)])
        require(pair == [run.code[to]] * 2, key + " code")
        code[key] = sha(bytes.fromhex(pair[0][2:]))
    operators = operator_fees(reader, raw[1::2])
    txs = []
    delta = Counter()
    nonces = {role: [] for role in roles}
    previous = (-1, -1)
    withdraw_eth = cast("calldata", "withdraw(address)", ZERO)
    for index, label in enumerate(labels):
        saved = sent[label]
        h = hashes[index]
        tx, rc = raw[index * 2 : index * 2 + 2]
        role = saved["role"]
        sender = roles[role]
        height = number(rc["blockNumber"])
        pos = number(rc["transactionIndex"])
        block = blocks[height]
        require(
            height > anchor["block"]
            and rc["blockHash"] == block["hash"] == tx["blockHash"]
            and number(tx["blockNumber"]) == height
            and number(tx["transactionIndex"]) == pos
            and tx["hash"] == h == rc["transactionHash"]
            and block["transactions"][pos] == h,
            label + " canonical transaction",
        )
        nonce = number(tx["nonce"])
        gas = number(tx["gas"])
        value = number(tx["value"])
        target = address(tx["to"])
        require(
            address(tx["from"]) == sender == address(rc["from"])
            and target == address(rc["to"]) == address(saved["to"])
            and number(saved["nonce"]) == nonce
            and gas == number(saved["gas"])
            and value == number(saved["value"])
            and number(tx["chainId"]) == CHAIN
            and 0 < number(rc["gasUsed"]) <= gas
            and number(tx["gasPrice"]) == number(rc["effectiveGasPrice"])
            and number(tx["maxPriorityFeePerGas"]) <= PRIORITY_FEE_WEI
            and number(tx["gasPrice"]) <= number(tx["maxFeePerGas"]) <= MAX_FEE_WEI,
            label + " sent binding",
        )
        nonces[role].append((height, pos, nonce))
        fees = charges(rc, reader.local, operators[index])
        delta[role] -= sum(fees)
        status = number(rc["status"])
        if status:
            delta[role] -= value
            if target in account:
                delta[account[target]] += value
        if label in rows:
            row = rows[label]
            step, old = row["step"], row["receipt"]
            require(previous < (height, pos), label + " chronology")
            previous = (height, pos)
            require(
                step["txHash"] == h
                and step["nonce"] == nonce
                and row["role"] == role
                and step["block"] == height
                and row["blockHash"] == rc["blockHash"]
                and number(step["value"]) == value
                and tx["input"] == row["request"]["call"]["data"]
                and target == address(row["request"]["call"].get("to"))
                and row["gasLimit"] == gas
                and row["gasUsed"] == number(rc["gasUsed"])
                and status == int(step["ok"])
                and logs(old["logs"]) == logs(rc["logs"]) == logs(step["logs"]),
                label + " transaction evidence",
            )
            require(charges(old, reader.local, operators[index]) == fees, label + " fees")
            if step["kind"] == "probe":
                predicted = (
                    subprocess.check_output(
                        ["cast", "compute-address", sender, "--nonce", str(nonce)],
                        env={"PATH": os.environ["PATH"]},
                        text=True,
                        timeout=30,
                    )
                    .strip()
                    .lower()
                )
                require(
                    not target
                    and status == 0
                    and not rc["logs"]
                    and value == 0
                    and all(address(x.get("contractAddress")) in ("", predicted) for x in (old, rc)),
                    "reverted CREATE must have no logs or deployed contract",
                )
                before, after, last = reader.batch(
                    [("eth_getCode", [predicted, t]) for t in (hex(height - 1), hex(height), tag)]
                )
                require(before == after == last == "0x", "receipt check left code")
            else:
                require(address(rc["contractAddress"]) == (step["to"] if not target else ""), label + " receipt")
            for k in (
                "transactionHash",
                "blockHash",
                "blockNumber",
                "transactionIndex",
                "status",
                "from",
                "to",
                "gasUsed",
                "effectiveGasPrice",
            ):
                require(str(old[k]).lower() == str(rc[k]).lower(), label + " stored " + k)
            if step["kind"] != "probe":
                require(address(old["contractAddress"]) == address(rc["contractAddress"]), label + " stored CREATE")
            if status and target in (run.addr("core"), run.addr("core2")):
                data = tx["input"]
                if data == withdraw_eth:
                    amount = ledger.words(step["logs"][-1]["data"])[1]
                    delta[role] += amount
                elif data.startswith("0xec99a70d"):
                    asset, to, amount = ledger.words("0x" + data[10:])
                    if asset == 0 and ledger.addr(to) in account:
                        delta[account[ledger.addr(to)]] += amount
        else:
            match = re.fullmatch("TEST-(fund|sweep)-(" + "|".join(ROLES[1:]) + ")", label)
            require(match and value > 0 and status == 1 and tx["input"] == "0x" and not rc["logs"], label + " transfer")
            kind, other = match.groups()
            source, dest = ("gov", other) if kind == "fund" else (other, "gov")
            require(role == source and target == roles[dest], label + " transfer direction")
        txs.append(
            dict(
                label=label,
                hash=h,
                role=role,
                nonce=nonce,
                block=height,
                index=pos,
                blockHash=block["hash"],
                status=status,
                gasUsed=number(rc["gasUsed"]),
                gasLimit=gas,
                fees=list(fees),
                value=value,
                to=target,
            )
        )

    for role in roles:
        start = anchor["accounts"][role]
        end = final["accounts"][role]
        require(
            [n for _, _, n in sorted(nonces[role])] == list(range(start["nonce"], end["nonce"])),
            role + " nonce coverage",
        )
        gap = start["balance"] + delta[role] - end["balance"]
        require(gap == 0, f"{role} final accounting: unexplained delta {gap} wei")
    latest = reader.batch([("eth_getBlockByNumber", [tag, False])])[0]
    require(latest["hash"] == final["hash"], "snapshot changed during read")
    return dict(
        transactions=txs,
        delta={role: delta[role] for role in roles},
        code=code,
        historicalReads=len(history),
        finalChecks=len(checks) - len(history),
        operatorFeeReads=0 if reader.local else len(operators),
        anchor=anchor,
        final=final,
    )


def verify_replay(out, run):
    replay = run.replay()
    write(out / "TEST-replay.json", replay)
    results = ledger.audit(replay, run.art[CORE], run.art[PROBE])
    with (out / "TEST-index.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    with tempfile.TemporaryDirectory(prefix="TEST-evm-", dir=out) as tmp:
        evm_replay(Path(tmp), out, run)
    return {k: replay[k] for k in ("count", "txs", "reverts", "run", "names", "build")}


def evm_replay(app, out, run):
    for folder in ("CONTRACTS/issue29", "lib/forge-std/src", "lib/openzeppelin-contracts/contracts"):
        shutil.copytree(ROOT / folder, app / folder)
    for file in (
        "foundry.toml",
        "remappings.txt",
        "CONTRACTS/interfaces/IFeeValidator.sol",
        "CONTRACTS/mocks/MockERC20.sol",
        "TESTS/issue29/TESTPublicReplay29.sol",
        "TESTS/issue29/TESTBoundary29.t.sol",
        "TESTS/issue29/public/TESTReadChecks.sol",
    ):
        (app / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / file, app / file)
    (app / "out").mkdir()
    shutil.copyfile(out / "TEST-replay.json", app / "out/TEST-replay.json")
    (app / "TESTS/issue29/TESTPublicReplayRun29.t.sol").write_text(
        '// SPDX-License-Identifier: MIT\npragma solidity ^0.8.24;\nimport { TESTPublicReplay29 } from "./TESTPublicReplay29.sol";\n'
        "contract TESTPublicReplayRun29 is TESTPublicReplay29 { function test_TESTReplay() external { replay(); } }\n"
    )
    env = dict(
        PATH=os.environ["PATH"],
        HOME=str(app),
        FOUNDRY_OFFLINE="true",
        FOUNDRY_DISABLE_REMOTE_LOOKUPS="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_CEILING_DIRECTORIES=str(app),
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
            "^TESTPublicReplayRun29$",
            "-vv",
        ],
        cwd=app,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=300,
    )
    (out / "TEST-forge.log").write_text(proc.stdout)
    require(
        proc.returncode == 0 and "[PASS] test_TESTReplay()" in proc.stdout and "0 failed, 0 skipped" in proc.stdout,
        "EVM replay",
    )
    for name in set(CONTRACTS.values()) | {PROBE}:
        file = f"{name}.sol/{name}.json"
        rebuilt = json.loads((app / "out" / file).read_text())
        for key in ("bytecode", "deployedBytecode"):
            require(rebuilt[key]["object"] == run.art[name][key]["object"], name + " rebuilt " + key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--artifacts", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--local-port", type=int, help="rehearsal only, never reports a public pass")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    local = args.local_port is not None
    if local:
        readers = [Reader(f"http://127.0.0.1:{args.local_port}", True)]
    else:
        readers = [Reader(os.environ["TEST_RPC_" + n], False) for n in ("A", "B")]
        require(readers[0].host.rstrip(".") != readers[1].host.rstrip("."), "distinct RPC hosts required")
    raw = args.state.read_bytes()
    state = json.loads(raw)
    run, locks = prepare(state, args.artifacts, args.source, local)
    summary = verify_replay(out, run)
    reports = []
    for name, reader in zip(("A", "B"), readers):
        report = audit_endpoint(reader, state, run)
        write(out / f"TEST-source-{name}.json", report)
        reports.append(report)
        print("TEST source", name, "checked", len(report["transactions"]), flush=True)
    require(all(x == reports[0] for x in reports), "source disagreement")
    files = {path.name: sha(path.read_bytes()) for path in out.iterdir() if path.is_file()}
    write(
        out / "TEST-audit.json",
        dict(
            **summary,
            governance=locks,
            stateSHA256=sha(raw),
            files=files,
            sources=len(readers),
            rehearsal=local,
            publicPassed=not local,
            sourceHostSHA256=[sha(r.host.encode()) for r in readers],
            totalTransactions=len(reports[0]["transactions"]),
        ),
    )
    print("TEST local rehearsal only" if local else "TEST two-source public checks passed")


if __name__ == "__main__":
    main()
