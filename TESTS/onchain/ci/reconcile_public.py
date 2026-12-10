#!/usr/bin/env python3
"""Read-only liability reconciliation for this one existing Base Sepolia run.

The fixed deployed source credits only order clients/contractors/fee recipients;
these plus all recorded roles/contracts form the claimant set. Layout is the
unchanged 14-static-field Order ABI, checked below. No signer state is read.
"""
import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from audit_public import Audit

ZERO = "0x" + "0" * 40


def word(value):
    return (value.removeprefix("0x") if isinstance(value, str) and value.startswith("0x") else hex(value)[2:]).zfill(64)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default="origin/testnet-state")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--block", type=int, help="Fixed public snapshot block")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    current = json.loads(subprocess.check_output(["git", "show", args.ref + ":current.json"], cwd=pathlib.Path.cwd()))
    r = current["runs"][args.run_id]
    rpc = Audit("https://sepolia.base.org")
    cid, head = rpc.rpc([("eth_chainId", []), ("eth_getBlockByNumber", [hex(args.block) if args.block is not None else "latest", False])])
    assert int(cid, 16) == current["chain_id"] == 84532
    block = head["number"]
    report = {"run": args.run_id, "chain_id": 84532, "block": int(block, 16), "block_hash": head["hash"],
              "timestamp": int(head["timestamp"], 16), "cores": {}, "failures": []}
    for name in ("core", "core2"):
        core = r["contracts"][name]
        def calls(payloads):
            return rpc.rpc([("eth_call", [{"to": core, "data": data}, block]) for data in payloads])
        next_id = int(calls(["0x2a58b330"])[0], 16)
        assert 1 <= next_id <= 10000
        orders = []
        for start in range(1, next_id, 10):
            ids = list(range(start, min(start + 10, next_id)))
            for oid, raw in zip(ids, calls(["0xd09ef241" + word(i) for i in ids])):
                data = raw.removeprefix("0x")
                assert len(data) == 14 * 64, "Order ABI changed"
                fields = [data[i:i + 64] for i in range(0, len(data), 64)]
                assert int(fields[3], 16) <= 6 and int(fields[13], 16) <= 2
                orders.append({"id": oid, "client": "0x" + fields[0][-40:], "contractor": "0x" + fields[1][-40:],
                               "token": "0x" + fields[2][-40:], "state": int(fields[3], 16),
                               "escrow": int(fields[6], 16), "fee_recipient": "0x" + fields[11][-40:]})
        people = set(a.lower() for a in r["roles"].values()) | set(a.lower() for a in r["contracts"].values())
        for order in orders:
            people.update(order[k] for k in ("client", "contractor", "fee_recipient"))
        people.discard(ZERO)
        people = sorted(people)
        tokens = {ZERO} | {o["token"] for o in orders} | {r["contracts"][k].lower() for k in ("token", "skim", "probe")}
        assets = {}
        for token in sorted(tokens):
            donated, locked = map(lambda x: int(x, 16), calls(["0x3b8a5e27" + word(token), "0x5b250a3c" + word(token)]))
            balances = []
            for start in range(0, len(people), 10):
                balances.extend(int(x, 16) for x in calls(["0x4ee629d3" + word(token) + word(p) for p in people[start:start + 10]]))
            if token == ZERO:
                actual = int(rpc.rpc([("eth_getBalance", [core, block])])[0], 16)
            else:
                actual = int(rpc.rpc([("eth_call", [{"to": token, "data": "0x70a08231" + word(core)}, block])])[0], 16)
            escrow = sum(o["escrow"] for o in orders if o["token"] == token)
            claims = sum(balances)
            liability = escrow + claims + donated + locked
            assets[token] = {"actual": actual, "escrow": escrow, "withdrawable": claims, "donation": donated,
                             "locked": locked, "liability": liability, "surplus": actual - liability,
                             "claims": {p: b for p, b in zip(people, balances) if b}}
            if actual < liability:
                report["failures"].append(name + " insolvent for " + token)
        report["cores"][name] = {"address": core, "orders": orders, "assets": assets}
    report["passed"] = not report["failures"]
    pathlib.Path(args.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": report["passed"], "block": report["block"], "assets": {n: c["assets"] for n, c in report["cores"].items()}}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
