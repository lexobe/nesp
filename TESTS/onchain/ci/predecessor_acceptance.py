#!/usr/bin/env python3
"""Verify a final predecessor acceptance; never infer it from an unrelated success.

The human review attestation is committed on trusted main. Its comment is bound
by hash, not machine-interpreted as an independent review. The audit artifact
must come from the precise successful public-only recovery of the original run.
"""
import base64
import hashlib
import io
import json
import re
import subprocess
import zipfile

REPO = "lexobe/nesp"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def api(path, binary=False):
    raw = subprocess.check_output(["gh", "api", "repos/" + REPO + "/" + path], timeout=90, stderr=subprocess.PIPE)
    return raw if binary else json.loads(raw)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(current, run_id):
    require(bool(re.fullmatch(r"[A-Za-z0-9_-]+", run_id)), "invalid predecessor ID")
    require(current["chain_id"] == 84532, "not Base Sepolia")
    old = current["runs"][run_id]
    require((old["stage"], old["status"]) == ("done", "done"), "predecessor execution incomplete")
    main = api("git/ref/heads/main")["object"]["sha"]
    registry = api("contents/TESTS/onchain/ci/acceptances/" + run_id + ".json?ref=" + main)
    accepted = json.loads(base64.b64decode(registry["content"]))
    require(accepted.get("schema") == 1 and accepted.get("status") == "accepted"
            and accepted.get("scope") == "final-public", "no final human acceptance on trusted main")
    require(accepted["run_id"] == run_id and accepted["chain_id"] == 84532, "acceptance run/chain mismatch")
    require(accepted["run_record_sha256"] == digest(old), "predecessor record changed")
    state_sha = accepted["state_commit"]
    require(bool(re.fullmatch(r"[0-9a-f]{40}", state_sha)), "invalid audit snapshot")
    snapshot = json.loads(base64.b64decode(api("contents/current.json?ref=" + state_sha)["content"]))
    require(snapshot["chain_id"] == 84532 and digest(snapshot["runs"][run_id]) == digest(old), "audit snapshot differs from predecessor")
    require(api("compare/" + state_sha + "...testnet-state")["status"] in ("identical", "ahead"), "snapshot not on public state history")
    parent = accepted["source_workflow_run"]
    require(old["jobs"][-1]["actions_run"] == "https://github.com/lexobe/nesp/actions/runs/" + str(parent), "wrong original final workflow")
    original = api("actions/runs/" + str(parent))
    require(original["status"] == "completed" and original["head_branch"] == "main"
            and original["run_attempt"] == accepted["source_workflow_attempt"], "original workflow changed")
    jobs = api("actions/runs/%s/jobs?filter=latest&per_page=100" % parent)["jobs"]
    results = {j["name"]: j["conclusion"] for j in jobs}
    require(all(results.get(k) == "success" for k in ("gate", "run", "report / report")), "original execution/report did not succeed")
    require(all(j["conclusion"] in ("success", "skipped") or j["name"] == "audit-public" for j in jobs), "non-audit predecessor failure")
    audit_id = accepted["audit_workflow_run"]
    action = api("actions/runs/" + str(audit_id))
    require(action["status"] == "completed" and action["conclusion"] == "success"
            and action["event"] == "workflow_dispatch" and action["head_branch"] == "main"
            and action["path"].split("@")[0] == ".github/workflows/testnet.yml"
            and action["head_sha"] == accepted["audit_code_commit"]
            and action["run_attempt"] == accepted["audit_workflow_attempt"], "not the accepted public-only audit workflow")
    jobs = api("actions/runs/%s/jobs?filter=latest&per_page=100" % audit_id)["jobs"]
    require(any(j["name"] == "audit-public" and j["conclusion"] == "success" for j in jobs)
            and all(j["name"] == "audit-public" or j["conclusion"] == "skipped" for j in jobs), "audit recovery executed other jobs")
    require(api("compare/" + action["head_sha"] + "...main")["status"] in ("identical", "ahead"), "audit code not on main")
    ci_runs = api("actions/workflows/ci.yml/runs?branch=main&event=push&head_sha=" + action["head_sha"] + "&per_page=100")["workflow_runs"]
    require(any(r["head_sha"] == action["head_sha"] and r["head_branch"] == "main" and r["event"] == "push"
                and r["status"] == "completed" and r["conclusion"] == "success" for r in ci_runs), "audit source main CI missing")
    deployed_ci = api("actions/runs/" + str(old["ci_run"]))
    require(deployed_ci["head_sha"] == old["commit"] and deployed_ci["head_branch"] == "main"
            and deployed_ci["event"] == "push" and deployed_ci["status"] == "completed"
            and deployed_ci["conclusion"] == "success", "deployment CI changed")
    artifact = api("actions/artifacts/" + str(accepted["audit_artifact_id"]))
    require(artifact["name"] == "final-public-audit" and not artifact["expired"]
            and artifact["workflow_run"]["id"] == audit_id
            and artifact["workflow_run"]["head_sha"] == action["head_sha"], "wrong/expired audit artifact")
    raw = api("actions/artifacts/%s/zip" % artifact["id"], binary=True)
    archive_hash = hashlib.sha256(raw).hexdigest()
    require(len(raw) <= 20_000_000 and archive_hash == accepted["audit_artifact_sha256"], "audit archive digest mismatch")
    if artifact.get("digest"):
        require(artifact["digest"] == "sha256:" + archive_hash, "GitHub artifact digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = [x for x in z.infolist() if not x.is_dir()]
        entries = {x.filename: x for x in members}
        require(len(entries) == len(members), "duplicate archive members")
        require(sum(x.file_size for x in entries.values()) <= 20_000_000, "oversized public audit")
        require("bundle.json" in entries, "audit bundle absent")
        bundle = json.loads(z.read("bundle.json"))
        required = {"public-audit.json", "public-liabilities.json", "public-replay.json", "code-checks.json", "replay-report.json", "timelocks.json", "replay-coverage.txt"}
        require(set(bundle["sha256"]) == required and set(entries) == required | {"bundle.json"}, "incomplete public audit manifest")
        for name, want in bundle["sha256"].items():
            require(name in entries and re.fullmatch(r"[A-Za-z0-9_.-]+", name), "invalid report member")
            require(hashlib.sha256(z.read(name)).hexdigest() == want, "report digest mismatch: " + name)
        reports = {name: json.loads(z.read(name)) for name in ("public-audit.json", "public-liabilities.json", "code-checks.json", "replay-report.json", "timelocks.json")}
        replay = json.loads(z.read("public-replay.json"))
    for name in ("run_id", "chain_id", "state_commit", "run_record_sha256", "source_workflow_run", "source_workflow_attempt", "audit_workflow_run", "audit_workflow_attempt", "audit_code_commit"):
        require(bundle[name] == accepted[name], "bundle binding mismatch: " + name)
    require(bundle["passed"] is True and bundle["final_block"] == old["final"]["block"]
            and bundle["deployment_commit"] == old["commit"] and bundle["deployment_ci_run"] == int(old["ci_run"]), "bundle deployment/final block mismatch")
    require(all(r["passed"] is True and not r.get("failures") for r in reports.values()), "one final audit failed")
    receipt = reports["public-audit.json"]
    require(receipt["run_id"] == run_id and receipt["state_commit"] == state_sha
            and receipt["snapshot_block"] == old["final"]["block"]
            and receipt["run_stage"] == receipt["run_status"] == "done", "wrong receipt audit scope")
    require(reports["public-liabilities.json"]["block"] == old["final"]["block"]
            and reports["public-liabilities.json"]["run"] == run_id, "wrong liability scope")
    require(replay["chainId"] == 84532 and replay["rehearsal"] is False, "not a public-chain replay")
    require(reports["replay-report.json"]["core_coverage"].count("100.00%") == 4, "replay coverage incomplete")
    require(len(reports["code-checks.json"]["contracts"]) == len(old["contracts"]), "contract code coverage incomplete")
    require({x["address"].lower() for x in reports["code-checks.json"]["contracts"]} == {x.lower() for x in old["contracts"].values()}, "wrong contract code addresses")
    locks = reports["timelocks.json"]["executions"]
    require(len(locks) == 2 and [x["target_paused"] for x in locks] == [True, False]
            and all(x["eta"] - x["scheduled_at"] == 86400 and x["executed_at"] >= x["eta"] for x in locks), "real timelocks incomplete")
    match = re.fullmatch(r"https://github.com/lexobe/nesp/(?:issues|pull)/\d+#issuecomment-(\d+)", accepted["review_url"])
    require(match and accepted.get("reviewed_by"), "final non-author attestation absent")
    comment = api("issues/comments/" + match[1])
    require(comment["html_url"] == accepted["review_url"] and hashlib.sha256(comment["body"].encode()).hexdigest() == accepted["review_body_sha256"], "review attestation changed")
    require(all(x in comment["body"] for x in (run_id, state_sha, "https://github.com/lexobe/nesp/actions/runs/" + str(audit_id))), "review does not reference this final public audit")
    return accepted


def blocker(current, run_id):
    try:
        verify(current, run_id)
        return ""
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        # No signing configuration is consulted. Missing/incomplete evidence blocks.
        return "predecessor final acceptance unavailable or refused: " + type(error).__name__
