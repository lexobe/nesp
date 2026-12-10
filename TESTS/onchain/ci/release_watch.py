#!/usr/bin/env python3
"""Local durable queue for one reviewed public-testnet release; never a signer.

Installed alongside the local #13 continuation, outside a build directory. It
uses only public GitHub state/RPC reads and the protected main workflow. No
wallet configuration is read; the budget subprocess explicitly uses /dev/null.
"""
import base64
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import subprocess

from audit_public import Audit
from candidate_pin import new_deployment_blocker

REPO = "lexobe/nesp"
ISSUE = "https://github.com/lexobe/nesp/issues/20"
RPC = "https://sepolia.base.org"
PREDECESSOR = "bs-202612091955-8a368eb"


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True, timeout=60))


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def select(queue, current, busy=False, eta=0, chain_time=0):
    """Pure scheduling policy. It never edits state or overrides an active run."""
    if queue.get("status") in ("preparing", "review_pending", "cancelled", "complete"):
        return {"action": "wait", "reason": queue["status"]}
    if not (re.fullmatch(r"[0-9a-f]{40}", queue.get("candidate_commit") or "")
            and re.fullmatch(r"[0-9a-f]{64}", queue.get("candidate_runtime_sha256") or "")
            and queue.get("review_url") and queue.get("ci_run")):
        return {"action": "blocked", "reason": "candidate-not-reviewed-and-pinned"}
    old = current.get("runs", {}).get(PREDECESSOR, {})
    if not old:
        return {"action": "blocked", "reason": "predecessor-record-missing"}
    if old.get("stage") != "done":
        return {"action": "wait", "reason": "predecessor-still-running"}
    if old.get("status") != "done":
        return {"action": "blocked", "reason": "predecessor-not-successful"}
    if queue["candidate_runtime_sha256"] == old.get("runtime_sha256"):
        return {"action": "blocked", "reason": "candidate-is-old-bytecode"}
    matches = [(rid, r) for rid, r in current.get("runs", {}).items()
               if r.get("runtime_sha256") == queue["candidate_runtime_sha256"]]
    if any(r.get("commit") == queue["candidate_commit"] and r.get("runtime_sha256") != queue["candidate_runtime_sha256"]
           for r in current.get("runs", {}).values()):
        return {"action": "blocked", "reason": "candidate-bytecode-mismatch"}
    if len(matches) > 1:
        return {"action": "blocked", "reason": "duplicate-candidate-runs"}
    active = current.get("active")
    if matches:
        rid, run = matches[0]
        if run.get("commit") != queue["candidate_commit"] or run.get("issue") != 20 or rid == PREDECESSOR:
            return {"action": "blocked", "reason": "candidate-version-or-issue-mismatch", "run_id": rid}
        if run.get("audit_start_block") is None:
            return {"action": "blocked", "reason": "missing-new-run-nonce-anchor", "run_id": rid}
        if run.get("roles") and old.get("roles") and {k: v.lower() for k, v in run["roles"].items()} != {k: v.lower() for k, v in old["roles"].items()}:
            return {"action": "blocked", "reason": "signing-roles-changed-recheck-budget", "run_id": rid}
        if run["audit_start_block"] < old.get("final", {}).get("block", 0):
            return {"action": "blocked", "reason": "nonce-anchor-before-predecessor-final", "run_id": rid}
        for name, addr in run.get("contracts", {}).items():
            if old.get("contracts", {}).get(name, "").lower() == addr.lower():
                return {"action": "blocked", "reason": "reused-contract-address", "run_id": rid}
        if run.get("stage") == "done":
            return {"action": "observed-done" if run.get("status") == "done" else "blocked",
                    "reason": "execution-finished-not-final-review" if run.get("status") == "done" else "run-final-acceptance-failed", "run_id": rid}
        if active != rid:
            return {"action": "blocked", "reason": "candidate-not-active", "run_id": rid}
        if run.get("status") in ("failed", "blocked"):
            return {"action": "blocked", "reason": "run-" + run["status"], "run_id": rid}
        if busy or (eta and eta - chain_time > 900):
            return {"action": "wait", "reason": "busy-or-real-timelock", "run_id": rid}
        return {"action": "resume", "reason": "existing-run-ready", "run_id": rid}
    if active or busy:
        return {"action": "wait", "reason": "another-run-or-workflow-active"}
    return {"action": "deploy", "reason": "predecessor-success-new-candidate-only"}


def poll(root, emit, hc_env):
    root = pathlib.Path(root)
    path = root / "queue.json"
    with (root / "queue.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        q = json.loads(path.read_text())
        if q.get("status") in ("preparing", "cancelled", "complete"):
            print("#20 queue:", q["status"])
            return
        q.setdefault("events", {})
        q.setdefault("dispatches", {})

        def announce(key, message, wake=True):
            key = "issue20:" + key
            entry = q["events"].get(key)
            if entry is None:
                # Save intent first; never blindly duplicate an ambiguous post.
                entry = {"status": "publication-attempted"}
                q["events"][key] = entry
                save(path, q)
                body = root / ("event-" + hashlib.sha256(key.encode()).hexdigest()[:16] + ".md")
                body.write_text("## Tony #20 持久队列/阶段记录（非最终验收）\n\n" + message + "\n\n<!-- nesp-release-watch:" + key + " -->\n")
                try:
                    entry["url"] = subprocess.check_output([
                        "gh", "issue", "comment", "20", "-R", REPO, "--body-file", str(body)], text=True, timeout=60).strip()
                    entry["status"] = "published"
                finally:
                    save(path, q)
            if not entry.get("url"):
                print("#20 publication uncertain; coordinator must reconcile", key)
                return
            emit(key, message + " 证据：" + entry["url"] + "；" + ISSUE)
            if wake and not entry.get("wake_attempted"):
                entry["wake_attempted"] = True
                save(path, q)
                terminal = json.loads(subprocess.check_output([
                    q["hc_binary"], "get", q["terminal"], "--json"], text=True, timeout=30, env=hc_env))
                if not (terminal.get("state") == "live" and terminal.get("name") == q["terminal_name"]
                        and terminal.get("parent") == q["coordinator"] and terminal.get("cwd") == q["terminal_workspace"]):
                    raise RuntimeError("original Tony terminal identity changed; no replacement launch")
                prompt = ("Tony，#20持久队列有新事件：" + message + " 证据：" + entry["url"]
                          + "。继续本线程已授权的#20实施/验收，先读#20最新记录及独立工作树，按真实链上ETA完成；"
                          "旧#13继续独立保护，不force_new、不复用地址/回执，不动主网/付费/凭据。"
                          "先核实公开状态再处理，阶段记录不是最终验收。所有关键结果向mac/t1去重回报。")
                r = subprocess.run([q["hc_binary"], "send", q["terminal"], prompt],
                                   capture_output=True, text=True, timeout=90, env=hc_env)
                entry["wake_exit"] = r.returncode
                save(path, q)
                if r.returncode:
                    emit(key + ":wake-refused", "#20原Tony唤醒被拒绝或不确定，停止重试/不force，请协调者订阅并恢复原终端。证据：" + entry["url"])

        if q.get("status") == "review_pending":
            # Read-only handoff phase: never fall through to deployment selection.
            pr = gh("repos/" + REPO + "/pulls/" + str(int(q["pr"])))
            head = pr["head"]["sha"]
            if head != q["review_head"]:
                announce("review-head-changed:" + head, "#20 PR的HEAD发生变化，须重新固定版本/CI/复核；尚未启动新版。证据：" + pr["html_url"])
            else:
                checks = []
                for workflow in ("ci.yml", "formal.yml", "testnet-rehearsal.yml"):
                    events = "" if workflow == "formal.yml" else "event=pull_request&"
                    found = gh("repos/" + REPO + "/actions/workflows/" + workflow + "/runs?" + events + "head_sha=" + head + "&per_page=20")["workflow_runs"]
                    found = [r for r in found if r["head_sha"] == head]
                    if found:
                        latest = max(found, key=lambda r: (r["run_number"], r.get("run_attempt", 1)))
                        checks.append(latest)
                        if latest["status"] == "completed" and latest["conclusion"] != "success":
                            announce("pr-ci-result:%s:%s" % (latest["id"], latest.get("run_attempt", 1)), "#20 PR固定HEAD %s 的%s实际结束为%s，需要处理具体结果；不是验收完成。证据：%s" % (head, workflow, latest["conclusion"], latest["html_url"]))
                if len(checks) == 3 and all(r["status"] == "completed" for r in checks):
                    key = ":".join(str(r["id"]) + "-" + str(r.get("run_attempt", 1)) for r in checks)
                    announce("pr-ci-all-ended:" + key, "#20 PR固定HEAD %s 的三类工作流均已返回：%s。须逐项核对safe/unknown、TLC范围及非作者结论；未自动合并或上链。" % (head, "；".join(r["html_url"] + "=" + str(r["conclusion"]) for r in checks)))
            # A comment/review arriving is an event, never an acceptance verdict.
            for kind, endpoint in (("comment", "issues/%d/comments" % q["pr"]), ("review", "pulls/%d/reviews" % q["pr"])):
                for item in gh("repos/" + REPO + "/" + endpoint + "?per_page=100"):
                    key = "%s:%s" % (kind, item["id"])
                    if key not in q.setdefault("seen_pr_items", []) and not item.get("body", "").startswith("## Tony"):
                        announce("pr-" + key, "#20 PR收到新的%s，需核对固定HEAD与实际复核范围，收到不等于复核通过。证据：%s" % (kind, item["html_url"]))
                    if key not in q["seen_pr_items"]:
                        q["seen_pr_items"].append(key)
            q["last_check"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "action": "read-only-pr-watch", "head": head}
            save(path, q)
            print("#20 queue: review_pending (read-only, no dispatch)")
            return

        pin_read = subprocess.run(["gh", "api", "repos/" + REPO + "/actions/variables/TESTNET_CANDIDATE_COMMIT"],
                                  capture_output=True, text=True, timeout=60)
        if pin_read.returncode and "HTTP 404" not in pin_read.stderr:
            raise RuntimeError("canonical repository pin read failed; no dispatch")
        release_pin = json.loads(pin_read.stdout)["value"] if pin_read.returncode == 0 else ""
        blocker = new_deployment_blocker(q.get("candidate_commit"), release_pin)
        if blocker:
            announce("blocked:canonical-candidate-pin", "#20队列暂不派发：" + blocker + "。需在审核合入/main CI成功后核对同一公开仓库候选pin，不能用main新tip替代。")
            q["last_check"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "action": "blocked", "reason": "canonical-candidate-pin"}
            save(path, q)
            return

        state_ref = gh("repos/" + REPO + "/git/ref/heads/testnet-state")["object"]["sha"]
        blob = gh("repos/" + REPO + "/contents/current.json?ref=" + state_ref)
        current = json.loads(base64.b64decode(blob["content"]))
        if current.get("chain_id") != 84532:
            raise RuntimeError("not Base Sepolia 84532")
        runs = gh("repos/" + REPO + "/actions/workflows/testnet.yml/runs?per_page=20")["workflow_runs"]
        busy = any(r["status"] != "completed" for r in runs)
        result = select(q, current, busy=busy)
        if result["action"] == "deploy":
            jobs = current["runs"][PREDECESSOR].get("jobs", [])
            url = jobs[-1].get("actions_run", "") if jobs else ""
            match = re.fullmatch(r"https://github.com/lexobe/nesp/actions/runs/(\d+)", url)
            if not match:
                announce("blocked:old-workflow-evidence", "#20排队：旧run最终Actions证据缺失，需要先核实旧审计/报告，未派发新版。")
                result = {"action": "wait", "reason": "old-workflow-evidence-missing"}
            else:
                old_action = gh("repos/" + REPO + "/actions/runs/" + match[1])
                if old_action.get("status") != "completed":
                    result = {"action": "wait", "reason": "old-audit-workflow-still-running"}
                elif old_action.get("conclusion") != "success":
                    announce("blocked:old-workflow-failed", "#20排队：旧run最后工作流未成功，须先处理旧验收具体结果，不派发新版。证据：" + url)
                    result = {"action": "wait", "reason": "old-audit-workflow-not-successful"}
        rid = result.get("run_id")
        record = current.get("runs", {}).get(rid, {})
        sent_after = min((x["at"] for x in q["dispatches"].values()), default="")
        if sent_after:
            sent_time = datetime.datetime.fromisoformat(sent_after.replace("Z", "+00:00"))
            for action in runs:
                started = datetime.datetime.fromisoformat(action["created_at"].replace("Z", "+00:00"))
                if action.get("conclusion") in ("failure", "cancelled", "timed_out") and started >= sent_time:
                    announce("workflow-failure:" + str(action["id"]), "#20排队/续跑请求之后有测试网作业%s，需核对归属及真实失败，不当作完成。证据：%s" % (action["conclusion"], action["html_url"]))
            if not rid and not busy and datetime.datetime.now(datetime.timezone.utc) - sent_time > datetime.timedelta(hours=1):
                announce("dispatch-stalled", "#20请求已记录超过一小时但尚未找到匹配候选的独立run，停止盲目重复派发，需检查实际gate/部署结果。证据：https://github.com/lexobe/nesp/actions/workflows/testnet.yml")
        if rid and result["action"] != "blocked":
            q["run_id"] = rid
            event = rid + ":" + str(record.get("stage")) + ":" + str(record.get("status"))
            core = record.get("contracts", {}).get("core")
            msg = ("#20新版候选%s，独立run %s，记录阶段%s/%s。尚需核验回执、完整回放、资金/治理和非作者结论，非整轮完成。"
                   " 公共状态：https://github.com/lexobe/nesp/blob/%s/current.json" % (
                       q["candidate_commit"], rid, record.get("stage"), record.get("status"), state_ref))
            if core:
                msg += "；新版core：https://sepolia.basescan.org/address/" + core
            if record.get("jobs"):
                msg += "；Actions：" + record["jobs"][-1].get("actions_run", "")
            announce("stage:" + event, msg)
            q["status"] = "executed_pending_review" if record.get("stage") == "done" else "running"
        if result["action"] == "blocked":
            announce("blocked:" + result["reason"], "#20队列/执行需要协调：" + result["reason"] + "。保留旧run，不自动替换或重试失败。状态证据：https://github.com/lexobe/nesp/blob/" + state_ref + "/current.json")
        elif result["action"] in ("deploy", "resume"):
            rpc = Audit(RPC)
            cid, head = rpc.rpc([("eth_chainId", []), ("eth_getBlockByNumber", ["latest", False])])
            if int(cid, 16) != 84532:
                raise RuntimeError("RPC chain mismatch")
            eta = 0
            if record.get("stage") in ("part-a", "part-b") and record.get("contracts", {}).get("core2"):
                eta = int(rpc.rpc([("eth_call", [{"to": record["contracts"]["core2"], "data": "0x723ef9e3"}, head["number"]])])[0], 16)
            result = select(q, current, busy=busy, eta=eta, chain_time=int(head["timestamp"], 16))
            if result["action"] == "deploy":
                ci = gh("repos/" + REPO + "/actions/runs/" + str(q["ci_run"]))
                if not (ci["head_sha"] == q["candidate_commit"] and ci["conclusion"] == "success"
                        and ci["event"] == "push" and ci["head_branch"] == "main"):
                    raise RuntimeError("candidate CI is not the successful main push")
                worktree = q["worktree"]
                sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=worktree, text=True).strip()
                clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "CONTRACTS", "TESTS/onchain/budget.json", ".claude/skills/verify-nesp/scripts/nespv"], cwd=worktree).returncode == 0
                if sha != q["candidate_commit"] or not clean:
                    raise RuntimeError("budget checkout must match the pinned clean candidate")
                roles = current["runs"][PREDECESSOR]["roles"]
                values = rpc.rpc([(method, [addr, tag]) for addr in roles.values()
                                  for method, tag in (("eth_getTransactionCount", "latest"), ("eth_getTransactionCount", "pending"))])
                q["last_nonce_preflight"] = {role: {"address": addr, "latest": int(values[2 * i], 16), "pending": int(values[2 * i + 1], 16)} for i, (role, addr) in enumerate(roles.items())}
                if any(int(values[i], 16) != int(values[i + 1], 16) for i in range(0, len(values), 2)):
                    announce("blocked:pending-nonce", "#20暂不启动：共享角色有pending nonce差距，需先核对；没有发送新交易。")
                    result = {"action": "wait", "reason": "pending-nonce"}
                else:
                    home = pathlib.Path.home()
                    env = {"HOME": str(home), "PATH": str(home / ".foundry/bin") + ":/usr/local/bin:/usr/bin:/bin",
                           "NESPV_TESTNET_ENV": "/dev/null", "NESPV_EXPECT_GOV": roles["gov"]}
                    p = subprocess.run([str(pathlib.Path(worktree) / ".claude/skills/verify-nesp/scripts/nespv"), "budget", "base-sepolia"],
                                       capture_output=True, text=True, timeout=90, env=env, cwd=worktree)
                    if p.returncode not in (0, 3):
                        raise RuntimeError("public budget read failed; no wallet config loaded")
                    plan = json.loads(p.stdout)
                    q["last_budget"] = plan
                    if p.returncode or plan["base_fee_wei"] + plan["priority_fee_wei"] > plan["max_fee_wei"]:
                        announce("blocked:budget", "#20暂不启动：实时公开预算或fee cap预检不足；需核对现有测试币。预算缺口%s wei，没有采购或新部署。" % plan.get("shortfall_wei", 0))
                        result = {"action": "wait", "reason": "budget-or-fee-cap"}
            if result["action"] in ("deploy", "resume"):
                key = ("new:" + q["candidate_commit"] if result["action"] == "deploy"
                       else "resume:%s:%s:%s" % (rid, record.get("stage"), eta))
                if key not in q["dispatches"]:
                    q["dispatches"][key] = {"status": "attempted", "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
                    save(path, q)
                    args = ["gh", "workflow", "run", "testnet.yml", "-R", REPO, "--ref", "main",
                            "-f", "candidate_commit=" + q["candidate_commit"], "-f", "retry=false", "-f", "force_new=false"]
                    if result["action"] == "resume" and record.get("stage") != "new":
                        args += ["-f", "resume_run_id=" + rid]
                    p = subprocess.run(args, capture_output=True, text=True, timeout=60)
                    q["dispatches"][key]["status"] = "accepted" if p.returncode == 0 else "refused-or-uncertain"
                    save(path, q)
                    plan = q.get("last_budget", {})
                    budget = ("；公开预检gov=%s wei，测量预算最低=%s wei，maxFee=%s wei" % tuple(plan.get(k) for k in ("gov_balance_wei", "gov_min_wei", "max_fee_wei"))) if result["action"] == "deploy" else ""
                    announce("dispatch:" + key, "#20仅向既有受保护main工作流提交%s请求，候选%s，exit=%s%s；送达不是部署/验收完成，不重复提交同键。" % (result["action"], q["candidate_commit"], p.returncode, budget), wake=p.returncode != 0)
        q["last_check"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "state_commit": state_ref, **result}
        save(path, q)
        print("#20 queue:", json.dumps(result))
