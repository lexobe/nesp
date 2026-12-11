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


def snapshot_tag(record):
    # Later serial runs advance the same wallet nonces. Re-auditing a completed
    # run must stay at its recorded final block, never absorb a successor's txs.
    final_block = record.get("final", {}).get("block") if record.get("stage") == "done" else None
    return hex(number(final_block)) if final_block is not None else "latest"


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

    def check_nonce_range(self, role, recorded, first, end):
        self.check(end >= first and sorted(recorded) == list(range(first, end)), "incomplete nonce coverage " + role)

    def record_receipt(self, receipts, receipt):
        txhash = receipt["transactionHash"].lower()
        if txhash in receipts:
            old = receipts[txhash]
            keys = ("status", "blockHash", "blockNumber", "transactionIndex", "gasUsed", "from", "to", "contractAddress")
            self.check(all(str(old.get(k)).lower() == str(receipt.get(k)).lower() for k in keys)
                       and logs(old["logs"]) == logs(receipt["logs"]), "conflicting stored receipts " + txhash)
        receipts[txhash] = receipt

    def record_sweeps(self, data, roles, sweeps):
        """The signer records wallet returns as rows, not protocol replays."""
        self.check(data.get("to", "").lower() == roles["gov"].lower(), "sweep destination is not governance")
        seen = set()
        for row in data["rows"]:
            role = row["role"]
            self.check(role in roles and role != "gov" and role not in seen, "invalid/duplicate sweep role " + role)
            seen.add(role)
            if not row.get("tx"):
                self.check(number(row["swept_wei"]) == 0, "missing nonzero sweep transaction " + role)
                continue
            txhash = row["tx"].lower()
            self.check(bool(re.fullmatch(r"0x[0-9a-f]{64}", txhash)), "invalid sweep hash " + role)
            self.check(row.get("ok") is True and txhash not in sweeps, "failed/duplicate sweep " + role)
            sweeps[txhash] = row

    def check_sweep(self, row, tx, receipt, roles):
        role, h = row["role"], receipt["transactionHash"]
        self.check(number(receipt["status"]) == 1, "sweep status " + h)
        self.check(tx["from"].lower() == roles[role].lower(), "sweep sender " + h)
        self.check((tx["to"] or "").lower() == roles["gov"].lower(), "sweep recipient " + h)
        self.check(tx["input"] == "0x", "sweep calldata " + h)
        self.check(number(tx["value"]) == number(row["swept_wei"]), "sweep amount " + h)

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
        cid, head = self.rpc([("eth_chainId", []), ("eth_getBlockByNumber", [snapshot_tag(record), False])])
        if number(cid) != 84532:
            raise RuntimeError("RPC is not Base Sepolia 84532")
        block = head["number"]
        prefix = "runs/" + run_id + "/evidence/"
        names = git("ls-tree", "-r", "--name-only", ref, prefix).splitlines()
        receipts, steps, funding, sweeps, evidence_failures = {}, {}, {}, {}, []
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
                if data.get("label") == "sweep":
                    self.record_sweeps(data, record["roles"], sweeps)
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
        self.check(not (set(sweeps) & (set(steps) | set(funding))), "sweep/protocol transaction overlap")
        hashes = sorted(set(receipts) | set(steps) | set(funding) | set(sweeps))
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
                self.check(tx["hash"].lower() == h, "transaction hash " + h)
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
                if h in sweeps:
                    self.check_sweep(sweeps[h], tx, receipt, record["roles"])
                ok = number(receipt["status"]) == 1
                nonces.setdefault(tx["from"].lower(), []).append(number(tx["nonce"]))
                successes += int(ok)
                reverts += int(not ok)
                checked.append({"tx": h, "block": number(receipt["blockNumber"]),
                                "block_hash": receipt["blockHash"], "status": number(receipt["status"]),
                                "label": step.get("label") if step else "sweep-" + sweeps[h]["role"] if h in sweeps else None,
                                "from": tx["from"], "nonce": number(tx["nonce"])})
        # Independently establish canonical blocks and timestamps for every recorded tx.
        blocks = sorted({x["block"] for x in checked})
        canonical = {}
        for start in range(0, len(blocks), 10):
            batch = blocks[start:start + 10]
            for n, data in zip(batch, self.rpc([("eth_getBlockByNumber", [hex(n), False]) for n in batch])):
                canonical[n] = data
        for item in checked:
            self.check(item["block"] <= number(block), "receipt after this run's snapshot " + item["tx"])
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
        if record.get("final") and record["stage"] == "done":
            for role, balance in zip(roles, balances):
                self.check(number(balance) == number(record["final"]["balances_wei"][role]), "final recorded wallet balance " + role)
        counts = self.rpc([("eth_getTransactionCount", [addr, block]) for addr in roles.values()])
        # Serial runs reuse the dedicated wallets without resetting their nonces.
        # New runs record a public block anchor before signing; legacy #13 starts at zero.
        anchor = record.get("audit_start_block")
        starts = ([number(x) for x in self.rpc([("eth_getTransactionCount", [addr, hex(anchor)]) for addr in roles.values()])]
                  if anchor is not None else [0] * len(roles))
        if anchor is not None:
            self.check(anchor <= number(block), "nonce anchor after run snapshot")
            self.check(all(x["block"] > anchor for x in checked), "receipt predates this run's public nonce anchor")
        for role, first, count in zip(roles, starts, counts):
            self.check_nonce_range(role, nonces.get(roles[role].lower(), []), first, number(count))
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
                "sweep_count": len(sweeps),
                "role_balances_wei": {role: number(balance) for role, balance in zip(roles, balances)},
                "role_nonce_counts": {role: number(count) for role, count in zip(roles, counts)},
                "audit_start_block": anchor,
                "role_nonce_ranges": {role: {"first": first, "end_exclusive": number(count), "count": number(count) - first}
                                      for role, first, count in zip(roles, starts, counts)},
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
