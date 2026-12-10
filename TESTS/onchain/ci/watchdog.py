#!/usr/bin/env python3
"""Durable, signer-free fallback for a missing GitHub schedule, limited to one run.

Run hourly with cron. Read public state and chain ETA; dispatch the main workflow
with resume_run_id only when ready and no testnet job is active. Never retry a
failed/blocked run automatically. The workflow owns all signing and reporting.
No new run, wallet configuration or billing configuration is created here.
"""
import argparse
import base64
import datetime
import fcntl
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from audit_public import Audit


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True, timeout=90)


def decide(current, run_id, eta, chain_time, busy):
    record = current.get("runs", {}).get(run_id)
    if not record:
        return "stop: run absent"
    if record.get("stage") == "done":
        return "stop: run finished " + record.get("status", "unknown")
    if current.get("active") != run_id:
        return "stop: active run changed"
    if record.get("status") in ("failed", "blocked"):
        return "stop: human diagnosis needed for " + record["status"]
    if busy:
        return "wait: testnet workflow active"
    if eta and eta - chain_time > 900:
        return "wait: chain ETA is more than 900 seconds away"
    return "dispatch"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="lexobe/nesp")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--until", required=True, help="ISO UTC deadline; thereafter no dispatch")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = pathlib.Path(args.state_dir)
    root.mkdir(parents=True, exist_ok=True)
    with (root / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        now = datetime.datetime.now(datetime.timezone.utc)
        if now >= datetime.datetime.fromisoformat(args.until):
            print("stop: watchdog deadline reached")
            return 0
        metadata = json.loads(gh("api", "repos/" + args.repo + "/contents/current.json?ref=testnet-state"))
        current = json.loads(base64.b64decode(metadata["content"]))
        record = current.get("runs", {}).get(args.run_id, {})
        runs = json.loads(gh("run", "list", "-R", args.repo, "--workflow", "testnet.yml", "--limit", "20",
                             "--json", "databaseId,status,event,createdAt,conclusion"))
        busy = any(r["status"] != "completed" for r in runs)
        rpc = Audit("https://sepolia.base.org")
        cid, block = rpc.rpc([("eth_chainId", []), ("eth_getBlockByNumber", ["latest", False])])
        if int(cid, 16) != 84532 or current.get("chain_id") != 84532:
            raise RuntimeError("not Base Sepolia 84532")
        eta = 0
        if record.get("stage") in ("part-a", "part-b") and record.get("contracts", {}).get("core2"):
            eta = int(rpc.rpc([("eth_call", [{"to": record["contracts"]["core2"], "data": "0x723ef9e3"}, block["number"]])])[0], 16)
        decision = decide(current, args.run_id, eta, int(block["timestamp"], 16), busy)
        result = {"at": now.isoformat(), "run_id": args.run_id, "stage": record.get("stage"),
                  "status": record.get("status"), "pause_eta": eta, "chain_time": int(block["timestamp"], 16),
                  "decision": decision, "recent_runs": runs[:5], "dry_run": args.dry_run}
        if decision == "dispatch" and not args.dry_run:
            result["dispatch"] = gh("workflow", "run", "testnet.yml", "-R", args.repo, "--ref", "main",
                                    "-f", "resume_run_id=" + args.run_id, "-f", "retry=false", "-f", "force_new=false").strip()
        (root / "latest.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
