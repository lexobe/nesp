#!/usr/bin/env python3
"""Read fixed replay artifacts with the ABI of their own build, without RPC access."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import csv
import hashlib
import re
import io
import json
import subprocess
import sys

from check_ledger import decode

ROLES = {
    "pre24": ["Client", "Timeout", "Negotiated"],
    "issue24": ["Client", "Timeout", "Contractor", "FullRefund"],
    "issue25": ["Client", "Timeout", "Contractor"],
}

HERE = Path(__file__).resolve().parent
CORE = "CONTRACTS/core/NESPCore.sol:NESPCore"
DIGESTS = {
    "issue24": "b7262a806d563f0e11669c59cd67e94bd68b15e6ee8d069093c9ed2ba9483fe4",
    "issue25": "a8a7f7fa21ab392c2bad9e5fea1337b0543daf6d08142d4e5924df82b50a22c9",
    "pre24": "79bfa1ee562ca3087b7fb4c64bb13a2b1d9d8d29448544f2955868ebc670f8e7",
}
ARCHIVE = "3c68703d2ef604c8d057a341c776738d3d6c01fb"


@lru_cache(None)
def topic(signature):
    return subprocess.check_output(["cast", "keccak", signature], text=True).strip()


def git_blob(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=HERE)


def source_id(commit):
    parts = ("core/NESPCore.sol", "core/Types.sol", "interfaces/INESPEvents.sol")
    return hashlib.sha256(
        b"".join(git_blob(commit, "CONTRACTS/" + f) for f in parts)
    ).hexdigest()[:16]


def abi_versions():
    versions = {}
    for name in ROLES:
        raw = (HERE / "abi" / (name + ".json")).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == DIGESTS[name], name
        obj = json.loads(raw)
        assert obj["actors"] == ROLES[name]
        assert re.fullmatch("[0-9a-f]{16}", obj["fingerprint"])
        if name == "pre24":
            assert source_id(ARCHIVE) == obj["fingerprint"]
        if name == "issue25":
            from check_ledger import helper

            assert helper["source_fingerprint"]() == obj["fingerprint"]
            built = json.loads(
                (HERE.parents[1] / "out/NESPCore.sol/NESPCore.json").read_text()
            )["abi"]
            assert sorted(
                obj["abi"], key=lambda r: json.dumps(r, sort_keys=True)
            ) == sorted(built, key=lambda r: json.dumps(r, sort_keys=True))
        table = {}
        for item in obj["abi"]:
            if item["type"] != "event":
                continue
            signature = (
                item["name"]
                + "("
                + ",".join(arg["type"] for arg in item["inputs"])
                + ")"
            )
            key = topic(signature)
            assert key not in table
            table[key] = item
        assert obj["fingerprint"] not in versions
        versions[obj["fingerprint"]] = (name, table)
    assert len(versions) == 3
    return versions


def outcome(label, actor, gross, escrow):
    assert 0 <= actor < len(ROLES[label]) and 0 <= gross <= escrow
    reason = ROLES[label][actor]
    if reason == "FullRefund":
        assert label == "issue24" and gross == 0 < escrow
    elif reason == "Negotiated":
        assert label == "pre24"
    else:
        assert gross == escrow
    if label == "issue25":
        return reason, "paid" if gross else "free"
    return reason, reason if reason in ("FullRefund", "Negotiated") else "ordinary"


def read_record(path, versions):
    data = json.loads(path.read_bytes())
    fingerprint = data["build"]["fingerprint"]
    assert re.fullmatch("[0-9a-f]{16}", fingerprint) and fingerprint in versions
    label, table = versions[fingerprint]
    assert data["count"] == len(data["steps"])
    if path.parent.name == "3c68703":
        assert label == "pre24"
        assert path.read_bytes() == subprocess.check_output(
            ["git", "show", ARCHIVE + ":TESTS/onchain/runs/" + path.name], cwd=HERE
        )
    elif path.parent.name == "runs":
        assert label == "issue24"
    else:
        assert path.parent.name == label == "issue25"
    steps = [json.loads(row) for row in data["steps"]]
    assert all(
        step["kind"] in {"create", "tx", "view"} and type(step["ok"]) is bool
        for step in steps
    )
    assert sum(step["kind"] in {"create", "tx"} for step in steps) == data["txs"]
    assert sum(not step["ok"] for step in steps) == data["reverts"]
    live = set()
    seen = set()
    assets = {}
    for step in steps:
        if step["kind"] == "create" and step["ok"] and step["artifact"] == CORE:
            live.add(step["to"].lower())
        assert step["ok"] or not step["logs"]
        credits = {}
        negotiated = {}
        for event in step["logs"]:
            address = event["emitter"].lower()
            if address not in live:
                continue
            meta = table[event["topics"][0].lower()]
            name, a = decode(meta, event)
            if "orderId" not in a:
                continue
            key = address, a["orderId"]
            if name == "OrderCreated":
                assert key not in assets
                assets[key] = a["tokenAddr"]
                seen.add(key)
            assert key in seen
            if "tokenAddr" in a:
                assert a["tokenAddr"] == assets[key]
            if name == "AmountSettled":
                assert label == "pre24" and key not in negotiated
                negotiated[key] = a["amountToSeller"]
            if name == "BalanceCredited":
                assert a["amount"] > 0 and a["kind"] in (0, 1, 2)
                credits.setdefault(key, []).append((a["kind"], a["amount"]))
            if name not in ("Settled", "Cancelled", "Forfeited"):
                continue
            seen.remove(key)
            posted = credits.get(key, [])
            refund = sum(value for kind, value in posted if kind == 1)
            sale = sum(value for kind, value in posted if kind in (0, 2))
            who = stage = ""
            if name == "Settled":
                gross, escrow = a["amountToSeller"], a["escrow"]
                reason, category = outcome(label, a["actor"], gross, escrow)
                assert sale == gross and refund == escrow - gross
                if reason == "Negotiated":
                    assert negotiated.pop(key) == gross
            elif name == "Cancelled":
                assert not sale
                who = "0x%040x" % a["cancelledBy"]
                assert a["cancelledBy"] != 0
                if label == "issue25":
                    assert a["viaDecrease"] in (0, 1)
                    assert a["previousState"] in range(4)
                    stage = a["previousState"]
                    assert a["refund"] == refund and posted == (
                        [(1, refund)] if refund else []
                    )
                    if a["viaDecrease"]:
                        assert stage > 0 and refund > 0
                    reason = "Decrease" if a["viaDecrease"] else "Cancel"
                else:
                    assert set(a) == {"orderId", "cancelledBy"}
                    reason = "Cancel"
                gross, escrow = 0, refund
                category = "cancelled" if refund else "cancel-empty"
            else:
                assert not posted
                gross, escrow = 0, a["amount"]
                reason = "Timeout"
                category = "forfeit" if escrow else "forfeit-empty"
            yield [
                label,
                path.name,
                data["chainId"],
                address,
                key[1],
                "0x%040x" % assets[key],
                step["label"],
                name,
                reason,
                category,
                who,
                stage,
                escrow,
                gross,
                refund,
            ]
        assert not negotiated


def index():
    versions = abi_versions()
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(
        (
            "version file chain core order asset step event reason classification "
            "caller previous_state escrow gross refund"
        ).split()
    )
    files = sorted((HERE / "archive/3c68703").glob("*.json")) + sorted(
        list((HERE / "runs").glob("local-issue24-*.json"))
        + list((HERE / "runs/issue25").glob("*.json"))
    )
    tally = Counter()
    for path in files:
        rows = list(read_record(path, versions))
        assert rows, path
        for row in rows:
            out.writerow(row)
            tally[row[0], row[9]] += 1
    for name in sorted(tally):
        print(*name, tally[name])
    assert tally["pre24", "Negotiated"] > 0 and tally["issue24", "FullRefund"] > 0
    assert tally["issue25", "free"] > 0 and not tally["issue25", "FullRefund"]
    print("files", len(files), "terminal events", sum(tally.values()))
    return stream.getvalue()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    results = index()
    output = HERE / "terminal-index.csv"
    if sys.argv[1:] == ["--write"]:
        with output.open("x") as f:
            f.write(results)
    else:
        assert not sys.argv[1:] and output.read_text() == results, "index differs"
