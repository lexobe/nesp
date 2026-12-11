"""Synthetic public API/archive fixture; no network, signer or secret material."""
import base64
import copy
import hashlib
import io
import json
import zipfile

from predecessor_acceptance import digest


def fixture(run_id="old", old=None):
    old = copy.deepcopy(old or {})
    old.update(stage="done", status="done")
    old.setdefault("commit", "c" * 40); old.setdefault("ci_run", 101)
    old.setdefault("contracts", {"core": "0x01", "core2": "0x02"})
    old.setdefault("final", {"block": 100})
    old["jobs"] = [{"actions_run": "https://github.com/lexobe/nesp/actions/runs/900"}]
    current = {"chain_id": 84532, "active": None, "runs": {run_id: old}}
    context = dict(run_id=run_id, chain_id=84532, state_commit="d"*40, run_record_sha256=digest(old), final_block=old["final"]["block"],
        deployment_commit=old["commit"], deployment_ci_run=int(old["ci_run"]), source_workflow_run=900, source_workflow_attempt=1,
        audit_workflow_run=901, audit_workflow_attempt=1, audit_code_commit="e"*40)
    reports = {
        "public-audit.json": {"passed": True, "failures": [], "run_id": run_id, "state_commit": "d"*40,
                              "snapshot_block": old["final"]["block"], "run_stage": "done", "run_status": "done"},
        "public-liabilities.json": {"passed": True, "failures": [], "block": old["final"]["block"], "run":run_id},
        "code-checks.json": {"passed": True, "contracts": [{"address":x} for x in old["contracts"].values()]},
        "replay-report.json": {"passed": True, "core_coverage": " | ".join(["100.00%"]*4)},
        "timelocks.json": {"passed": True, "executions": [{"scheduled_at": 10, "eta": 86410, "executed_at": 86411,"target_paused":True}, {"scheduled_at": 90000, "eta": 176400, "executed_at": 176401,"target_paused":False}]},
        "public-replay.json": {"chainId":84532,"rehearsal": False}, "replay-coverage.txt": "all four100%"}
    files = {k: (v if isinstance(v, str) else json.dumps(v)).encode() for k,v in reports.items()}
    files["bundle.json"] = json.dumps({**context, "passed": True, "sha256": {k:hashlib.sha256(v).hexdigest() for k,v in files.items()}}).encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for k,v in files.items(): z.writestr(k,v)
    raw = stream.getvalue(); body = "Independent final public acceptance: " + run_id + " " + "d"*40 + " https://github.com/lexobe/nesp/actions/runs/901"
    accepted = {**context, "schema": 1, "scope": "final-public", "status": "accepted", "audit_artifact_id": 777,
        "audit_artifact_sha256": hashlib.sha256(raw).hexdigest(), "reviewed_by": "non-author-fixture",
        "review_url": "https://github.com/lexobe/nesp/issues/13#issuecomment-999", "review_body_sha256": hashlib.sha256(body.encode()).hexdigest()}
    encode = lambda value: {"content": base64.b64encode(json.dumps(value).encode()).decode()}
    api = {
        "git/ref/heads/main": {"object": {"sha": "b"*40}},
        "contents/TESTS/onchain/ci/acceptances/"+run_id+".json?ref="+"b"*40: encode(accepted),
        "contents/current.json?ref="+"d"*40: encode(current),
        "compare/"+"d"*40+"...testnet-state": {"status": "identical"},
        "actions/runs/900": {"status": "completed", "conclusion": "failure", "head_branch": "main", "run_attempt": 1},
        "actions/runs/900/jobs?filter=latest&per_page=100": {"jobs": [{"name": k,"conclusion":v} for k,v in [("gate","success"),("run","success"),("report / report","success"),("audit-public","failure")]]},
        "actions/runs/901": {"status":"completed","conclusion":"success","head_branch":"main","event":"workflow_dispatch","head_sha":"e"*40,"run_attempt":1,"path":".github/workflows/testnet.yml"},
        "actions/runs/901/jobs?filter=latest&per_page=100": {"jobs": [{"name":"audit-public","conclusion":"success"},{"name":"gate","conclusion":"skipped"},{"name":"run","conclusion":"skipped"}]},
        "compare/"+"e"*40+"...main": {"status":"ahead"},
        "actions/workflows/ci.yml/runs?branch=main&event=push&head_sha="+"e"*40+"&per_page=100": {"workflow_runs":[{"head_sha":"e"*40,"head_branch":"main","event":"push","status":"completed","conclusion":"success"}]},
        "actions/runs/"+str(old['ci_run']): {"head_sha":old['commit'],"head_branch":"main","event":"push","status":"completed","conclusion":"success"},
        "actions/artifacts/777": {"id":777,"name":"final-public-audit","expired":False,"workflow_run":{"id":901,"head_sha":"e"*40},"digest":"sha256:"+hashlib.sha256(raw).hexdigest()},
        "issues/comments/999": {"html_url":accepted["review_url"],"body":body}}
    return current, accepted, api, raw
