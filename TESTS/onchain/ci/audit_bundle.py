#!/usr/bin/env python3
"""Public-only final audit recovery. No signer, state push, or fund operation."""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess

from audit_public import Audit

REPO = "lexobe/nesp"
HERE = pathlib.Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def command(args, **kw):
    return subprocess.check_output([str(x) for x in args], text=True, timeout=600, **kw).strip()


def api(path):
    return json.loads(command(["gh", "api", "repos/" + REPO + "/" + path]))


def prepare(ref, run_id, parent):
    assert re.fullmatch(r"[a-zA-Z0-9_-]+", run_id)
    sha = command(["git", "rev-parse", ref])
    assert re.fullmatch(r"[0-9a-f]{40}", sha)
    state = json.loads(command(["git", "show", sha + ":current.json"]))
    r = state["runs"][run_id]
    assert state["chain_id"] == 84532 and (r["stage"], r["status"]) == ("done", "done")
    assert r["jobs"][-1]["actions_run"] == "https://github.com/lexobe/nesp/actions/runs/" + str(parent)
    original = api("actions/runs/" + str(parent))
    assert original["status"] == "completed" and original["head_branch"] == "main"
    jobs = api("actions/runs/%s/jobs?filter=latest&per_page=100" % parent)["jobs"]
    results = {j["name"]: j["conclusion"] for j in jobs}
    assert all(results.get(k) == "success" for k in ("gate", "run", "report / report"))
    assert all(j["conclusion"] in ("success", "skipped") or j["name"] == "audit-public" for j in jobs)
    ci = api("actions/runs/" + str(r["ci_run"]))
    assert (ci["head_sha"], ci["head_branch"], ci["event"], ci["status"], ci["conclusion"]) == (r["commit"], "main", "push", "completed", "success")
    assert api("compare/" + r["commit"] + "...main")["status"] in ("identical", "ahead")
    assert api("compare/" + sha + "...testnet-state")["status"] in ("identical", "ahead")
    return {"run_id": run_id, "chain_id": 84532, "state_commit": sha,
            "run_record_sha256": digest(r), "final_block": int(r["final"]["block"]),
            "deployment_commit": r["commit"], "deployment_ci_run": int(r["ci_run"]),
            "source_workflow_run": int(parent), "source_workflow_attempt": original["run_attempt"]}


def timelocks(replay):
    pending, executions = {}, []
    scheduled = "0x6fc2dde90f57135849fda0fed517e20802fd1df1e51396afa28bac6d27b1da25"
    executed = "0x5003b8954aad40d560353e735356ddbb0ecd238e67b5053275b16a37f6dc683f"
    for raw in replay["steps"]:
        s = json.loads(raw)
        if not s["ok"]:
            continue
        for log in s["logs"]:
            topic = log["topics"][0].lower()
            address = log.get("emitter", log.get("address")).lower()
            words = log["data"].removeprefix("0x")
            if topic == scheduled:
                target, eta = int(words[:64], 16), int(words[64:128], 16)
                assert eta - s["timestamp"] == 86400
                pending[address] = (target, eta, s["timestamp"])
            elif topic == executed:
                target, eta, at = pending.pop(address)
                assert target == int(words[:64], 16) and s["timestamp"] >= eta
                executions.append({"address": address, "target_paused": bool(target), "scheduled_at": at,
                                   "eta": eta, "executed_at": s["timestamp"], "label": s["label"]})
    assert len(executions) == 2 and [x["target_paused"] for x in executions] == [True, False]
    return {"passed": True, "executions": executions, "scope": "canonical replay timestamps independently checked by receipt audit"}


def build_bundle(context, source, out):
    out.mkdir(parents=True, exist_ok=True)
    assert command(["git", "-C", source, "rev-parse", "HEAD"]) == context["deployment_commit"]
    r = Audit("https://sepolia.base.org").run(context["state_commit"], context["run_id"])
    (out / "public-audit.json").write_text(json.dumps(r, indent=2) + "\n")
    assert r["passed"] and r["snapshot_block"] == context["final_block"]
    command(["python3", HERE / "reconcile_public.py", "--ref", context["state_commit"], "--run-id", context["run_id"],
             "--block", context["final_block"], "--out", out / "public-liabilities.json"])
    replay = json.loads(command(["git", "show", context["state_commit"] + ":runs/" + context["run_id"] + "/evidence/replay-export.json"]))
    assert replay["chainId"] == 84532 and replay.get("rehearsal") is False
    (out / "public-replay.json").write_text(json.dumps(replay, indent=2) + "\n")
    command(["forge", "build"], cwd=source)
    rpc = Audit("https://sepolia.base.org")
    checks = []
    for raw in replay["steps"]:
        step = json.loads(raw)
        if step["kind"] != "create" or not step["ok"]:
            continue
        path, name = step["artifact"].split(":")
        assert re.fullmatch(r"[A-Za-z0-9_/.-]+\.sol", path) and re.fullmatch(r"\w+", name)
        art = json.loads((source / "out" / pathlib.Path(path).name / (name + ".json")).read_text())
        code = rpc.rpc([("eth_getCode", [step["to"], hex(context["final_block"])])])[0]
        a, b = bytearray.fromhex(code[2:]), bytearray.fromhex(art["deployedBytecode"]["object"].removeprefix("0x"))
        for refs in art["deployedBytecode"].get("immutableReferences", {}).values():
            for ref in refs:
                for buf in (a, b):
                    buf[ref["start"]:ref["start"] + ref["length"]] = bytes(ref["length"])
        assert a == b, name + " runtime differs from deployed source"
        matches = [x["tx"] for x in r["transactions"] if x["block"] == step["block"]
                   and x["from"].lower() == step["from"].lower() and x["nonce"] == step["nonce"]]
        assert len(matches) == 1
        tx = rpc.rpc([("eth_getTransactionByHash", [matches[0]])])[0]
        assert tx["input"].removeprefix("0x") == (art["bytecode"]["object"].removeprefix("0x") + step["data"].removeprefix("0x")), name + " creation code differs"
        checks.append({"address": step["to"], "artifact": step["artifact"], "masked_sha256": hashlib.sha256(a).hexdigest()})
    assert len(checks) == 9
    (out / "code-checks.json").write_text(json.dumps({"passed": True, "contracts": checks}, indent=2) + "\n")
    local = source / "out" / "public-final-replay.json"
    shutil.copyfile(out / "public-replay.json", local)
    coverage = command(["forge", "coverage", "--match-contract", "OnchainReplayTest"], cwd=source,
                       env={**os.environ, "NESP_REPLAY_FILE": str(local)})
    (out / "replay-coverage.txt").write_text(coverage + "\n")
    row = next(x for x in coverage.splitlines() if "| CONTRACTS/core/NESPCore.sol " in x)
    assert row.count("100.00%") == 4 and "[PASS]" in coverage and "[FAIL" not in coverage
    (out / "replay-report.json").write_text(json.dumps({"passed": True, "steps": replay["count"], "transactions": replay["txs"], "reverts": replay["reverts"], "core_coverage": row}, indent=2) + "\n")
    (out / "timelocks.json").write_text(json.dumps(timelocks(replay), indent=2) + "\n")
    files = ["public-audit.json", "public-liabilities.json", "public-replay.json", "code-checks.json", "replay-report.json", "timelocks.json", "replay-coverage.txt"]
    bundle = {**context, "passed": True, "audit_code_commit": os.environ.get("GITHUB_SHA", command(["git", "-C", HERE, "rev-parse", "HEAD"])),
              "audit_workflow_run": int(os.environ.get("GITHUB_RUN_ID", "0")), "audit_workflow_attempt": int(os.environ.get("GITHUB_RUN_ATTEMPT", "1")),
              "sha256": {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in files}}
    (out / "bundle.json").write_text(json.dumps(bundle, indent=2) + "\n")
    return bundle


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ref", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--source-workflow", type=int, required=True)
    p.add_argument("--context", required=True)
    p.add_argument("--source")
    p.add_argument("--out")
    a = p.parse_args()
    context = prepare(a.ref, a.run_id, a.source_workflow)
    pathlib.Path(a.context).write_text(json.dumps(context, indent=2) + "\n")
    if a.source:
        build_bundle(context, pathlib.Path(a.source).resolve(), pathlib.Path(a.out).resolve())
    else:
        print("deployment_commit=" + context["deployment_commit"])


if __name__ == "__main__":
    main()
