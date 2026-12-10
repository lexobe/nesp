#!/usr/bin/env python3
"""Independently check the public evidence of one existing run, without a signer.

Reads only current.json and public evidence JSON from a Git ref (never state/).
Queries only chain 84532, receipts, transactions, blocks, code and balances.
No writes to the chain or the state branch. Exit 1 on a mismatch or missing data.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import time


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def number(value):
    return int(value, 16) if isinstance(value, str) and value.startswith("0x") else int(value)


def logs(items):
    return [{"address": x.get("address", x.get("emitter", "")).lower(),
             "topics": [t.lower() for t in x["topics"]], "data": x["data"].lower()} for x in items]


class Audit:
    def __init__(self, rpc_url):
        self.rpc_url = rpc_url
        self.failures = []

    def check(self, condition, message):
        if not condition:
            self.failures.append(message)

    def record_receipt(self, receipts, receipt):
        txhash = receipt["transactionHash"].lower()
        if txhash in receipts:
            old = receipts[txhash]
            keys = ("status", "blockHash", "blockNumber", "transactionIndex", "gasUsed", "from", "to", "contractAddress")
            self.check(all(str(old.get(k)).lower() == str(receipt.get(k)).lower() for k in keys)
                       and logs(old["logs"]) == logs(receipt["logs"]), "conflicting stored receipts " + txhash)
        receipts[txhash] = receipt

    def rpc(self, calls):
        # A batch is small enough for the public endpoint; IDs restore request order.
        body = json.dumps([{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
                           for i, (m, p) in enumerate(calls)]).encode()
        for attempt in range(4):
            try:
                response = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--max-time", "45",
                                           self.rpc_url, "-H", "Content-Type: application/json", "--data-binary", "@-"],
                                          input=body, capture_output=True, check=True)
                result = json.loads(response.stdout)
                by_id = {r["id"]: r for r in result}
                return [by_id[i]["result"] for i in range(len(calls))]
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)

    def run(self, ref, run_id):
        read = lambda path: json.loads(git("show", ref + ":" + path))
        state_commit = git("rev-parse", ref).strip()
        current = read("current.json")
        record = current["runs"][run_id]
        self.check(current["chain_id"] == 84532, "state chain ID")
        cid, head = self.rpc([("eth_chainId", []), ("eth_getBlockByNumber", ["latest", False])])
        if number(cid) != 84532:
            raise RuntimeError("RPC is not Base Sepolia 84532")
        block = head["number"]
        prefix = "runs/" + run_id + "/evidence/"
        names = git("ls-tree", "-r", "--name-only", ref, prefix).splitlines()
        receipts, steps, funding, evidence_failures = {}, {}, {}, []
        for name in names:
            base = pathlib.PurePosixPath(name).name
            # Explicit allowlist avoids state files, connection configuration and signatures.
            if not (re.fullmatch(r"(?!000)\d{3,}-[^.]+\.json", base)
                    or base in ("000-broadcast.json", "000-setup-replay.json", "000-funding.json")):
                continue
            data = read(name)
            if base == "000-funding.json":
                funding.update({entry["tx"].lower(): entry for entry in data})
                continue
            if isinstance(data, dict):
                if data.get("pass") is False:
                    evidence_failures.append(name)
                if isinstance(data.get("receipt"), dict):
                    self.record_receipt(receipts, data["receipt"])
                for r in data.get("receipts", []):
                    self.record_receipt(receipts, r)
                replay = data.get("replay")
                entries = [replay] if isinstance(replay, dict) else []
            else:
                entries = data if isinstance(data, list) else []
            for step in entries:
                if step.get("tx"):
                    txhash = step["tx"].lower()
                    if txhash in steps:
                        self.check(steps[txhash] == step, "conflicting replay for " + txhash)
                    steps[txhash] = step
        self.check(not evidence_failures, "failed recorded checks: " + str(evidence_failures))
        self.check(bool(steps), "no recorded transactions")
        hashes = sorted(set(receipts) | set(steps) | set(funding))
        checked, successes, reverts, nonces = [], 0, 0, {}
        for start in range(0, len(hashes), 8):
            batch = hashes[start:start + 8]
            response = self.rpc([(method, [h]) for h in batch
                                 for method in ("eth_getTransactionReceipt", "eth_getTransactionByHash")])
            for i, h in enumerate(batch):
                receipt, tx = response[2 * i:2 * i + 2]
                if not receipt or not tx:
                    self.check(False, "missing transaction or receipt " + h)
                    continue
                self.check(receipt["transactionHash"].lower() == h, "receipt hash " + h)
                self.check(tx["blockHash"] == receipt["blockHash"], "tx/receipt block hash " + h)
                old = receipts.get(h)
                if old:
                    for key in ("status", "blockHash", "blockNumber", "transactionIndex", "gasUsed", "from", "to", "contractAddress"):
                        self.check(str(old.get(key)).lower() == str(receipt.get(key)).lower(), key + " " + h)
                    self.check(logs(old["logs"]) == logs(receipt["logs"]), "stored receipt logs " + h)
                step = steps.get(h)
                if step:
                    self.check(number(receipt["status"]) == int(step["ok"]), "replay status " + h)
                    self.check(number(receipt["blockNumber"]) == step["block"], "replay block " + h)
                    self.check(tx["from"].lower() == step["from"].lower(), "replay sender " + h)
                    self.check(number(tx["value"]) == number(step["value"]), "replay value " + h)
                    self.check(logs(receipt["logs"]) == logs(step["logs"]), "replay logs " + h)
                    if step["kind"] == "create":
                        self.check(tx["to"] is None, "creation target " + h)
                        if step["ok"]:
                            self.check((receipt["contractAddress"] or "").lower() == step["to"].lower(), "created address " + h)
                        elif receipt.get("contractAddress"):
                            # This RPC returns the predicted CREATE address even for
                            # a reverted constructor. It must have no deployed code.
                            failed_code = self.rpc([("eth_getCode", [receipt["contractAddress"], receipt["blockNumber"]])])[0]
                            self.check(failed_code == "0x", "failed constructor left code " + h)
                        self.check(tx["input"].lower().endswith(step["data"].lower()[2:]), "constructor args " + h)
                    else:
                        self.check((tx["to"] or "").lower() == step["to"].lower(), "replay target " + h)
                        self.check(tx["input"].lower() == step["data"].lower(), "replay calldata " + h)
                    if "nonce" in step:
                        self.check(number(tx["nonce"]) == step["nonce"], "replay nonce " + h)
                if h in funding:
                    fund = funding[h]
                    self.check(number(receipt["status"]) == 1, "funding status " + h)
                    self.check(tx["from"].lower() == record["roles"]["gov"].lower(), "funding sender " + h)
                    self.check((tx["to"] or "").lower() == record["roles"][fund["role"]].lower(), "funding recipient " + h)
                    self.check(number(tx["value"]) == number(fund["wei"]), "funding amount " + h)
                ok = number(receipt["status"]) == 1
                nonces.setdefault(tx["from"].lower(), []).append(number(tx["nonce"]))
                successes += int(ok)
                reverts += int(not ok)
                checked.append({"tx": h, "block": number(receipt["blockNumber"]),
                                "block_hash": receipt["blockHash"], "status": number(receipt["status"]),
                                "label": step.get("label") if step else None})
        # Independently establish canonical blocks and timestamps for every recorded tx.
        blocks = sorted({x["block"] for x in checked})
        canonical = {}
        for start in range(0, len(blocks), 10):
            batch = blocks[start:start + 10]
            for n, data in zip(batch, self.rpc([("eth_getBlockByNumber", [hex(n), False]) for n in batch])):
                canonical[n] = data
        for item in checked:
            data = canonical[item["block"]]
            self.check(data is not None and data["hash"] == item["block_hash"], "noncanonical receipt " + item["tx"])
            step = steps.get(item["tx"])
            if data and step:
                self.check(number(data["timestamp"]) == step["timestamp"], "replay timestamp " + item["tx"])
        bytecode = {}
        for name, deployment in record["deployment"]["contracts"].items():
            code = self.rpc([("eth_getCode", [deployment["address"], block])])[0]
            raw = bytes.fromhex(code[2:])
            masked = bytearray(raw)
            for part in record["manifest"]["contracts"][name]["immutables"]:
                masked[part["start"]:part["start"] + part["length"]] = bytes(part["length"])
            actual = hashlib.sha256(raw).hexdigest()
            digest = hashlib.sha256(masked).hexdigest()
            self.check(actual == deployment["runtime_sha256_onchain"], name + " runtime")
            self.check(digest == record["manifest"]["contracts"][name]["runtime_masked_sha256"], name + " CI bytecode")
            bytecode[name] = {"address": deployment["address"], "runtime_sha256": actual, "masked_sha256": digest}
        roles = record["roles"]
        balances = self.rpc([("eth_getBalance", [addr, block]) for addr in roles.values()])
        counts = self.rpc([("eth_getTransactionCount", [addr, block]) for addr in roles.values()])
        # These are this run's dedicated CI roles, whose outbound nonces start at
        # zero. Full nonce coverage also detects a mined tx missing from evidence.
        for role, count in zip(roles, counts):
            self.check(sorted(nonces.get(roles[role].lower(), [])) == list(range(number(count))), "incomplete nonce coverage " + role)
        governance = {}
        selectors = {"governance": "0x5aa6e675", "paused": "0x5c975abb", "pauseEta": "0x723ef9e3", "pendingPause": "0x7ba538b3"}
        for name in ("core", "core2"):
            addr = record["contracts"][name]
            values = self.rpc([("eth_call", [{"to": addr, "data": selector}, block]) for selector in selectors.values()])
            row = dict(zip(selectors, values))
            row["governance"] = "0x" + row["governance"][-40:]
            for key in ("paused", "pauseEta", "pendingPause"):
                row[key] = number(row[key])
            governance[name] = {"address": addr, **row}
            if record["stage"] == "done" and record["status"] == "done":
                expected = roles["gov" if name == "core" else "newgov"].lower()
                self.check(row["governance"].lower() == expected, "final governance " + name)
                self.check(not any(row[k] for k in ("paused", "pauseEta", "pendingPause")), "final pause state " + name)
        return {"run_id": run_id, "chain_id": 84532, "state_commit": state_commit,
                "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "snapshot_block": number(block), "snapshot_timestamp": number(head["timestamp"]),
                "run_stage": record["stage"], "run_status": record["status"],
                "transactions": checked, "transaction_count": len(checked), "successes": successes,
                "expected_reverts": reverts, "bytecode": bytecode,
                "role_balances_wei": {role: number(balance) for role, balance in zip(roles, balances)},
                "role_nonce_counts": {role: number(count) for role, count in zip(roles, counts)},
                "governance": governance,
                "failures": self.failures, "passed": not self.failures,
                "scope": "All recorded transaction receipts and replay tx fields/logs, canonical blocks/timestamps, "
                         "three deployment runtime hashes vs CI manifest, complete dedicated-role nonce coverage, "
                         "governance snapshot (final expectations when done); excludes historical reads and revert "
                         "return data, which require replay verification."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/testnet-state")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--rpc", default="https://sepolia.base.org")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = Audit(args.rpc).run(args.ref, args.run_id)
    pathlib.Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("passed", "transaction_count", "successes", "expected_reverts", "failures")}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
