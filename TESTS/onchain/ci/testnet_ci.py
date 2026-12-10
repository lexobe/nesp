#!/usr/bin/env python3
"""GitHub Actions driver for the public Base Sepolia run (issue #13).

    testnet_ci.py gate   --state DIR [--candidate SHA --candidate-run ID --candidate-manifest FILE] [--force-new] [--retry]
    testnet_ci.py step   --state DIR --run-id ID --commit SHA --manifest FILE [--ci-manifest FILE --ci-run ID]
                         --actions-run URL [--stop-after STAGE] [--force-new] [--retry]
    testnet_ci.py report --state DIR --actions-run URL --job-result RESULT [--gate-result RESULT] [--run-id ID] --out FILE
    testnet_ci.py check-build --state DIR --run-id ID --manifest FILE
    testnet_ci.py block --state DIR --run-id ID --reason TEXT --actions-run URL

The state lives on the orphan branch testnet-state, checked out at DIR: current.json (the runs and which one is active) and
runs/<run-id>/ (the nespv run directory without state/mnemonic.txt: run state, signed transactions waiting for a receipt,
evidence, status.json, deployment.json).

gate needs no secret. It picks what the signing job does and prints GitHub outputs (act, mode, run_id, commit, stage, ci_run,
reason): resume the active run, start a run for a main build whose NESPCore no finished run deployed, or nothing. While the
active run waits on a pause timelock it reads pauseEta and the chain time and starts nothing until the ETA is close.

step runs in the protected base-sepolia environment, the only place the signing mnemonic exists. It checks that this
checkout rebuilds the bytecode the CI build recorded, restores the run from DIR, lets 'nespv recover' find transactions a lost
runner sent but never recorded, and moves the run through as many stages as the chain allows:

    new -> attached -> part-a -> part-b -> part-c -> replayed -> swept -> done

part b and part c need the 1-day pause timelock to have passed: the journey reads pauseEta on chain and exits 100 when it is
more than NESPV_MAX_WAIT seconds away; the run then waits for a later scheduled job. The run is pushed to the state branch
after every stage and every PERSIST_EVERY seconds inside one, without the mnemonic.

check-build exits 0 when FILE (this checkout's build) has the bytecode the run deployed. The signing job then runs the
scripts of the newest main, so a fix to the journey or the driver reaches a run that waits on its timelock; otherwise it
checks out the run's own commit.

report renders the run's latest event as a markdown comment for issue #13 and prints key=<event key>; the workflow posts it
only when no comment on the issue carries that key yet.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from candidate_pin import new_deployment_blocker

REPO = pathlib.Path(__file__).resolve().parents[3]
NESPV = REPO / ".claude" / "skills" / "verify-nesp" / "scripts" / "nespv"
JOURNEY = REPO / ".claude" / "skills" / "verify-nesp" / "journeys" / "onchain-coverage.sh"
NETWORK, CHAIN_ID = "base-sepolia", 84532
RPC = os.environ.get("BASE_SEPOLIA_RPC_URL") or "https://sepolia.base.org"
EXPLORER = "https://sepolia.basescan.org"
STAGES = ["new", "attached", "part-a", "part-b", "part-c", "replayed", "swept", "done"]
PERSIST_EVERY = int(os.environ.get("PERSIST_EVERY", "120"))
MAX_WAIT = int(os.environ.get("NESPV_MAX_WAIT", "1800"))
MAX_ATTEMPTS = int(os.environ.get("TESTNET_MAX_ATTEMPTS", "4"))
PAUSE_ETA_SELECTOR = "0x723ef9e3"  # pauseEta()
EX_WAIT, EX_TEMPFAIL, EX_SHORT = 100, 75, 3
DEPLOYED = {"core": "NESPCore", "token": "MockERC20", "validator": "AlwaysYesValidator"}
# the steps a reviewer checks first, in run order; every transaction is in the evidence
KEY_PREFIXES = ("deploy-", "fund-", "core2-schedule", "core2-cancel-pause", "core2-execute", "core2-set-governance", "core2-accept-governance",
                "core2-deposit-after", "op-", "sweep-")
KEY_WORDS = ("set-policy", "withdraw", "forfeit", "settle", "1271", "approve", "accept")
BT = chr(96)


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def utc(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def die(msg):
    print("testnet_ci: " + msg, file=sys.stderr)
    raise SystemExit(2)


def sh(args, check=True, env=None, timeout=None):
    p = subprocess.run([str(x) for x in args], cwd=REPO, env=env, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        die("command failed (%d): %s\n%s" % (p.returncode, " ".join(map(str, args)), (p.stdout + p.stderr)[-3000:]))
    return p


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(RPC, body, {"Content-Type": "application/json", "User-Agent": "nesp-testnet-ci"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                out = json.loads(resp.read())
            if "error" in out:
                raise RuntimeError(out["error"])
            return out["result"]
        except Exception as e:  # noqa: BLE001 - public RPC hiccups are retried, then reported
            last = e
            time.sleep(2 ** attempt)
    die("%s on %s failed: %s" % (method, RPC, last))


def chain_time():
    return int(rpc("eth_getBlockByNumber", ["latest", False])["timestamp"], 16)


def chain_id():
    return int(rpc("eth_chainId", []), 16)


def pause_eta(addr):
    return int(rpc("eth_call", [{"to": addr, "data": PAUSE_ETA_SELECTOR}, "latest"]), 16)


def load_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError, TypeError):
        return default


def write_json(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(tmp, path)


def manifest_diff(a, b):
    keys = ("creation_sha256", "runtime_sha256", "runtime_masked_sha256")
    return [n for n in sorted(set(a["contracts"]) | set(b["contracts"]))
            if any(a["contracts"].get(n, {}).get(k) != b["contracts"].get(n, {}).get(k) for k in keys)]


class State:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.cur = load_json(self.root / "current.json") or {"network": NETWORK, "chain_id": CHAIN_ID, "active": None, "runs": {}}

    def save(self):
        self.cur["updated"] = now_iso()
        write_json(self.root / "current.json", self.cur)


# ---------------------------------------------------------------------------------------------------------------- gate

def emit(out):
    for k, v in out.items():
        print("%s=%s" % (k, str(v).replace("\n", " ")))
    return 0


def release_policy():
    if os.environ.get("TESTNET_REHEARSAL") == "1":
        # A fresh disposable node has no public predecessor. This exception is
        # confined to loopback RPC and disabled state pushes, never public CI/CD.
        from urllib.parse import urlparse
        if urlparse(RPC).hostname not in ("localhost", "127.0.0.1", "::1") or os.environ.get("TESTNET_STATE_PUSH") != "0":
            die("rehearsal policy requires loopback RPC and disabled state pushes")
        return {"issue": 20}
    return load_json(REPO / "TESTS/onchain/ci/release.json", {})


def predecessor_blocker(current, policy):
    predecessor = policy.get("predecessor_run")
    if not predecessor:
        return ""
    old = current.get("runs", {}).get(predecessor, {})
    if old.get("stage") != "done" or (policy.get("require_predecessor_success") and old.get("status") != "done"):
        return "queued behind predecessor %s, stage=%s status=%s; no replacement or new deployment" % (
            predecessor, old.get("stage", "absent"), old.get("status", "absent"))
    return ""


def predecessor_workflow_blocker(current, policy):
    if not policy.get("require_predecessor_workflow_success"):
        return ""
    old = current.get("runs", {}).get(policy["predecessor_run"], {})
    jobs = old.get("jobs", [])
    url = jobs[-1].get("actions_run", "") if jobs else ""
    match = re.fullmatch(r"https://github.com/([^/]+/[^/]+)/actions/runs/(\d+)", url)
    if not match or match[1] != os.environ.get("GITHUB_REPOSITORY", "lexobe/nesp"):
        return "predecessor final workflow evidence missing; do not start another release"
    action = json.loads(sh(["gh", "api", "repos/%s/actions/runs/%s" % (match[1], match[2])]).stdout)
    if action.get("status") != "completed" or action.get("conclusion") != "success":
        return "predecessor final workflow %s is %s/%s; public audit/report must succeed before a new release" % (
            url, action.get("status"), action.get("conclusion"))
    return ""


def gate(a):
    st = State(a.state)
    out = {"act": "false", "mode": "none", "run_id": "", "commit": "", "stage": "", "ci_run": "", "reason": ""}
    cand = None
    if a.candidate:
        man = load_json(a.candidate_manifest)
        if not man:
            out["reason"] = "the CI run %s of %s left no bytecode manifest" % (a.candidate_run, a.candidate)
            return emit(out)
        cand = {"commit": a.candidate, "ci_run": a.candidate_run, "core": man["contracts"]["NESPCore"]["runtime_sha256"]}
    if chain_id() != CHAIN_ID:
        die("%s is not chain %d" % (RPC, CHAIN_ID))
    active = st.cur.get("active")
    # External watchdogs must be able to resume exactly one existing run, even if
    # another actor changes current.json between their read and this gate.
    resume_run = getattr(a, "resume_run_id", "")
    if resume_run:
        existing = st.cur.get("runs", {}).get(resume_run, {})
        if (a.force_new or active != resume_run or existing.get("stage") in (None, "new", "done")
                or not existing.get("contracts", {}).get("core")):
            out["reason"] = "resume-only request for %s refused: active=%s, stage=%s, force_new=%s" % (
                resume_run, active, existing.get("stage"), a.force_new)
            return emit(out)
    if active and not a.force_new:
        r = st.cur["runs"][active]
        out.update(run_id=active, commit=r["commit"], stage=r["stage"], ci_run=r.get("ci_run", ""))
        later = ""
        if cand and cand["core"] != r["runtime_sha256"]:
            later = "; candidate %s builds a different NESPCore; new deployment still requires this run to end and the canonical pin/CI gates" % cand["commit"][:7]
        if r.get("status") in ("failed", "blocked"):
            if not a.retry:
                out["reason"] = "run %s is %s at %s; dispatch the workflow with retry to continue it or force_new to replace it%s" % (
                    active, r["status"], r["stage"], later)
                return emit(out)
            out.update(act="true", mode="retry", reason="retry run %s from %s%s" % (active, r["stage"], later))
            return emit(out)
        core2 = (r.get("contracts") or {}).get("core2")
        if r["stage"] in ("part-a", "part-b") and core2:
            eta, now = pause_eta(core2), chain_time()
            if eta and eta - now > MAX_WAIT:
                left = eta - now
                out["reason"] = "run %s waits for the pause timelock before part %s: pauseEta %d (%s), chain time %d, %dh%02dm left%s" % (
                    active, "b" if r["stage"] == "part-a" else "c", eta, utc(eta), now, left // 3600, left % 3600 // 60, later)
                return emit(out)
        out.update(act="true", mode="resume", reason="run %s continues from %s%s" % (active, r["stage"], later))
        return emit(out)
    if not cand:
        out["reason"] = "no active run, and main has no successful CI build to deploy"
        return emit(out)
    policy_path = getattr(a, "release_policy", "")
    policy = load_json(policy_path) if policy_path else release_policy()
    if policy is None:
        die("missing candidate release policy: " + policy_path)
    blocker = new_deployment_blocker(cand["commit"], getattr(a, "release_pin", ""))
    if blocker:
        out["reason"] = blocker
        return emit(out)
    blocker = predecessor_blocker(st.cur, policy)
    if blocker:
        out["reason"] = blocker
        return emit(out)
    # a finished run of the same bytecode, passed or failed, is never redeployed on its own: a failed acceptance needs a
    # person to look, and a schedule that redeployed it every two hours would spend the budget on the same failure
    ended = [(rid, r.get("status")) for rid, r in st.cur["runs"].items() if r["runtime_sha256"] == cand["core"] and r.get("stage") == "done"]
    if ended and not a.force_new:
        rid, status = ended[-1]
        out["reason"] = "NESPCore runtime %s of main %s was already deployed by run %s, which ended %s%s" % (
            cand["core"][:12], cand["commit"][:7], rid, status, "" if status == "done" else "; dispatch with force_new to deploy it again")
        return emit(out)
    blocker = predecessor_workflow_blocker(st.cur, policy)
    if blocker:
        out["reason"] = blocker
        return emit(out)
    rid = "bs-%s-%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M"), cand["commit"][:7])
    out.update(act="true", mode="new", run_id=rid, commit=cand["commit"], stage="new", ci_run=cand["ci_run"],
               reason="deploy main %s (NESPCore runtime sha256 %s, CI run %s)%s" % (
                   cand["commit"][:7], cand["core"][:12], cand["ci_run"], "; replaces run %s" % active if active else ""))
    return emit(out)


# ---------------------------------------------------------------------------------------------------------------- step

def role_keys(mnemonic, count=6):
    """Hex private keys of the HD roles 0..count-1, only to make sure none of them reaches the state branch."""
    # cast reads the mnemonic from a 0600 file, so the phrase never appears in the process list
    fd, path = tempfile.mkstemp(dir=os.environ.get("RUNNER_TEMP") or None)
    keys = []
    try:
        with os.fdopen(fd, "w") as f:
            f.write(mnemonic + "\n")
        for i in range(count):
            p = subprocess.run(["cast", "wallet", "private-key", "--mnemonic", path, "--mnemonic-index", str(i)], capture_output=True, text=True)
            k = p.stdout.strip().lower()
            if p.returncode != 0 or not k.startswith("0x"):
                die("cannot derive role key %d to guard the state branch" % i)
            keys.append(k[2:].encode())
    finally:
        os.unlink(path)
    return keys


def push_state(root, msg):
    g = ["git", "-C", str(root)]
    sh(g + ["add", "-A"])
    if sh(g + ["diff", "--cached", "--quiet"], check=False).returncode == 0:
        return
    sh(g + ["-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-q", "-m", msg])
    if os.environ.get("TESTNET_STATE_PUSH", "1") != "1":
        return
    for attempt in range(4):
        if sh(g + ["push", "-q", "origin", "HEAD:refs/heads/testnet-state"], check=False).returncode == 0:
            return
        time.sleep(5 * (attempt + 1))
    die("pushing the state branch failed")


def block(a):
    """Record that a signing job refused to run (untrusted code, for example), so the schedule stops retrying it."""
    st = State(a.state)
    r = st.cur["runs"].get(a.run_id)
    if not r:
        die("no run %s" % a.run_id)
    r["status"] = "blocked"
    r["last_error"] = {"stage": r["stage"], "kind": "blocked", "attempt": 0, "at": now_iso(), "actions_run": a.actions_run, "detail": a.reason}
    r["event"] = {"key": "%s:blocked:%s:%s" % (a.run_id, r["stage"], a.actions_run), "summary": "blocked at %s: %s" % (r["stage"], a.reason),
                  "at": now_iso(), "actions_run": a.actions_run}
    st.save()
    push_state(st.root, "%s: blocked: %s" % (a.run_id, a.reason))
    print("run %s blocked: %s" % (a.run_id, a.reason))
    return 0


def read_mnemonic():
    env = os.environ.get("NESPV_TESTNET_ENV")
    if env and os.path.exists(env):
        for line in open(env):
            if line.startswith("NESP_TESTNET_MNEMONIC="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


class Runner:
    def __init__(self, a):
        self.a = a
        self.state = State(a.state)
        self.rid = a.run_id
        if self.rid not in self.state.cur["runs"]:
            blocker = new_deployment_blocker(a.commit, a.release_pin)
            if blocker:
                die(blocker)
            # Identity consistency for direct CLI calls; remote source authority
            # is established separately by the Actions recovery/new-release gate.
            actual = sh(["git", "rev-parse", "HEAD"]).stdout.strip()
            if actual != a.commit:
                die("new deployment checkout %s does not equal requested commit %s" % (actual, a.commit))
        self.root = pathlib.Path(os.environ.get("NESPV_ROOT") or pathlib.Path.home() / ".cache" / "nesp-verify")
        self.rdir = self.root / self.rid
        self.env = dict(os.environ, NESPV_ROOT=str(self.root), NESPV_RUN=str(self.rdir), NESPV_RESUME="1", NESPV_MAX_WAIT=str(MAX_WAIT))
        self.lock = threading.Lock()
        self.mnemonic = read_mnemonic()
        if len(self.mnemonic.split()) < 12:
            die("NESPV_TESTNET_ENV holds no NESP_TESTNET_MNEMONIC")
        self.keys = role_keys(self.mnemonic)
        if chain_id() != CHAIN_ID:
            die("%s is not chain %d" % (RPC, CHAIN_ID))
        local = load_json(a.manifest)
        if not local:
            die("no manifest of this checkout's build at %s" % a.manifest)
        cur = self.state.cur
        runs = cur["runs"]
        if self.rid not in runs:
            blocker = new_deployment_blocker(a.commit, a.release_pin)
            if blocker:
                die(blocker)
            policy = release_policy()
            blocker = predecessor_blocker(cur, policy)
            if blocker:
                die(blocker)
            ci = load_json(a.ci_manifest)
            if not ci:
                die("a new run needs the bytecode manifest of the CI build (--ci-manifest)")
            bad = manifest_diff(local, ci)
            if bad:
                die("this checkout of %s does not rebuild the bytecode CI run %s built: %s" % (a.commit, a.ci_run, ", ".join(bad)))
            if ci.get("commit") != a.commit:
                die("the CI manifest is for %s, not %s" % (ci.get("commit"), a.commit))
            old = cur.get("active")
            if old and old != self.rid:
                if not a.force_new:
                    die("run %s is still active" % old)
                runs[old]["status"] = "abandoned"
                runs[old]["abandoned"] = {"at": now_iso(), "by": a.actions_run, "for": self.rid}
            runs[self.rid] = {"commit": a.commit, "ci_run": a.ci_run, "runtime_sha256": ci["contracts"]["NESPCore"]["runtime_sha256"],
                              "manifest": ci, "stage": "new", "status": "running", "started": now_iso(), "attempts": {}, "history": [],
                              "jobs": [], "issue": policy.get("issue", 13),
                              # Public anchor before this run sends anything. Shared roles keep their real nonces.
                              "audit_start_block": int(rpc("eth_blockNumber", []), 16)}
            cur["active"] = self.rid
        self.r = runs[self.rid]
        if self.r["commit"] != a.commit:
            die("run %s belongs to %s; this job checked out %s" % (self.rid, self.r["commit"], a.commit))
        bad = manifest_diff(local, self.r["manifest"])
        if bad:
            die("this checkout does not rebuild the bytecode run %s deployed: %s" % (self.rid, ", ".join(bad)))
        if self.r.get("status") in ("failed", "blocked"):
            if not a.retry:
                die("run %s is %s; dispatch with retry to continue it" % (self.rid, self.r["status"]))
            self.r["status"] = "running"
            self.r["attempts"] = {}
        if self.r.get("status") == "abandoned":
            die("run %s was abandoned" % self.rid)
        self.r["jobs"].append({"actions_run": a.actions_run, "started": now_iso(), "stage": self.r["stage"], "scripts_commit": a.scripts_commit})

    # -- persistence ------------------------------------------------------------------------------------------------
    def restore(self):
        src = self.state.root / "runs" / self.rid
        if src.is_dir() and not self.rdir.exists():
            shutil.copytree(src, self.rdir)
        if (self.rdir / "state").is_dir():
            os.chmod(self.rdir / "state", 0o700)

    def persist(self, msg):
        with self.lock:
            if (self.rdir / "state" / "run.json").exists():
                sh([NESPV, "checkpoint"], check=False, env=self.env)
            dst = self.state.root / "runs" / self.rid
            if self.rdir.is_dir():
                for f in sorted(self.rdir.rglob("*")):
                    rel = f.relative_to(self.rdir)
                    if f.is_dir() or rel.as_posix() == "state/mnemonic.txt" or f.name.endswith(".tmp"):
                        continue
                    data = f.read_bytes()
                    if f.suffix == ".json":
                        try:
                            json.loads(data)
                        except ValueError:
                            continue  # caught mid-write; the next copy takes it
                    out = dst / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    if not out.exists() or out.read_bytes() != data:
                        out.write_bytes(data)
                for f in list(dst.rglob("*")):
                    rel = f.relative_to(dst)
                    if f.is_file() and rel.parts[0] == "state" and not (self.rdir / rel).exists():
                        f.unlink()  # a pending transaction that got its receipt
            self.r["updated"] = now_iso()
            self.state.save()
            write_json(dst / "status.json", self.status())
            self.secret_scan()
            push_state(self.state.root, "%s: %s" % (self.rid, msg))

    def secret_scan(self):
        """The mnemonic, or the hex private key of any role, anywhere in the state branch stops the push."""
        needle = " ".join(self.mnemonic.split()).encode()
        for f in self.state.root.rglob("*"):
            if ".git" in f.parts or not f.is_file():
                continue
            data = f.read_bytes()
            if f.name == "mnemonic.txt" or needle in data:
                die("refusing to persist: %s holds the mnemonic" % f)
            low = data.lower()
            if any(k in low for k in self.keys):
                die("refusing to persist: %s holds a role's private key" % f)

    def keep_persisting(self, stop):
        while not stop.wait(PERSIST_EVERY):
            try:
                self.persist("checkpoint during %s" % self.r["stage"])
            except SystemExit as e:
                print("checkpoint failed: %s" % e, file=sys.stderr)

    # -- events -----------------------------------------------------------------------------------------------------
    def event(self, key, summary):
        self.r["event"] = {"key": "%s:%s" % (self.rid, key), "summary": summary, "at": now_iso(), "actions_run": self.a.actions_run}

    def advance(self, stage, note):
        self.r["stage"] = stage
        self.r["status"] = "done" if stage == "done" else "running"
        self.r["history"].append({"stage": stage, "at": now_iso(), "actions_run": self.a.actions_run, "note": note})
        self.r.pop("waiting", None)
        self.event("stage:" + stage, note)
        self.persist("%s: %s" % (stage, note))

    def fail(self, kind, detail):
        stage = self.r["stage"]
        att = self.r["attempts"].get(stage, 0) + 1
        self.r["attempts"][stage] = att
        if kind == "blocked":
            self.r["status"] = "blocked"
        elif kind in ("tempfail", "retry") and att < MAX_ATTEMPTS:
            self.r["status"] = "retry"
        else:
            self.r["status"] = "failed"
        self.r["last_error"] = {"stage": stage, "kind": kind, "attempt": att, "at": now_iso(), "actions_run": self.a.actions_run,
                                "detail": detail[-3000:]}
        if self.r["status"] == "retry":
            self.event("error:%s:%s" % (stage, kind), "%s at %s, attempt %d of %d; the next scheduled job retries" % (kind, stage, att, MAX_ATTEMPTS))
        else:
            self.event("%s:%s:%d" % (self.r["status"], stage, att), "%s at %s after %d attempt(s): %s" % (self.r["status"], stage, att, kind))
        self.persist("%s at %s (attempt %d): %s" % (self.r["status"], stage, att, kind))
        return 1

    # -- stages -----------------------------------------------------------------------------------------------------
    def nespv(self, *args, timeout=None):
        return sh([NESPV] + list(args), check=False, env=self.env, timeout=timeout)

    def journey(self, part):
        stop = threading.Event()
        t = threading.Thread(target=self.keep_persisting, args=(stop,), daemon=True)
        t.start()
        log = self.rdir / "evidence" / ("journey-%s-%s.log" % (part, datetime.datetime.now().strftime("%Y%m%dT%H%M%S")))
        try:
            with open(log, "w") as fh:
                p = subprocess.run(["bash", str(JOURNEY), part], cwd=REPO, env=self.env, stdout=fh, stderr=subprocess.STDOUT)
        finally:
            stop.set()
            t.join()
        return p.returncode, log.read_text()[-3000:], log.name

    def contracts(self):
        rs = load_json(self.rdir / "state" / "run.json", {})
        self.r["contracts"] = rs.get("contracts", self.r.get("contracts", {}))
        self.r["roles"] = {k: v["addr"] for k, v in rs.get("roles", {}).items()} or self.r.get("roles", {})
        return rs

    def step(self):
        self.restore()
        if (self.rdir / "state" / "run.json").exists():
            p = self.nespv("recover")
            (self.rdir / "evidence").mkdir(exist_ok=True)
            (self.rdir / "evidence" / ("recover-%s.json" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))).write_text(p.stdout + p.stderr)
            if p.returncode != 0:
                return self.fail("retry", "nespv recover failed:\n" + p.stdout + p.stderr)
        if self.r["status"] in ("retry", "waiting"):
            self.r["status"] = "running"
        self.persist("job %s starts at %s" % (self.a.actions_run, self.r["stage"]))
        while self.r["stage"] != "done":
            s = self.r["stage"]
            if self.a.stop_after and STAGES.index(s) >= STAGES.index(self.a.stop_after):
                return 0
            if s == "new":
                p = self.nespv("attach", NETWORK, self.rid, timeout=3600)
                (self.rdir / "evidence").mkdir(parents=True, exist_ok=True)
                with open(self.rdir / "evidence" / "attach.log", "a") as fh:
                    fh.write("--- %s %s\n%s\n" % (now_iso(), self.a.actions_run, p.stdout + p.stderr))
                if p.returncode != 0:
                    return self.fail("blocked" if p.returncode == EX_SHORT else "tempfail", p.stdout + p.stderr)
                self.contracts()
                self.r["deployment"] = self.deployment()
                self.advance("attached", "deployed NESPCore %s at block %s and funded the roles" % (
                    self.r["contracts"]["core"], self.r["deployment"]["contracts"]["NESPCore"]["block"]))
            elif s in ("attached", "part-a", "part-b"):
                part = {"attached": "a", "part-a": "b", "part-b": "c"}[s]
                rc, tail, logname = self.journey(part)
                self.contracts()
                if rc == 0:
                    self.advance("part-" + part, "journey part %s passed (%s)" % (part, logname))
                elif rc == EX_WAIT:
                    eta, now = pause_eta(self.r["contracts"]["core2"]), chain_time()
                    self.r["status"] = "waiting"
                    self.r["waiting"] = {"part": part, "pause_eta": eta, "chain_time": now, "at": now_iso()}
                    self.event("waiting:%s:%d" % (part, eta), "part %s waits for pauseEta %d (%s); chain time %d" % (part, eta, utc(eta), now))
                    self.persist("waiting for pauseEta %d before part %s" % (eta, part))
                    return 0
                else:
                    kind = "tempfail" if rc == EX_TEMPFAIL else "steps"
                    return self.fail(kind, "journey part %s exited %d (%s); last output:\n%s" % (part, rc, logname, tail))
            elif s == "part-c":
                ok, detail = self.replay()
                self.r["replay"] = detail
                if not ok:
                    self.r["acceptance_failed"] = "the replay of the run under forge coverage did not pass"
                self.advance("replayed", "replay under forge coverage: %s" % (detail.get("total") or "FAILED"))
            elif s == "replayed":
                p = self.nespv("sweep")
                (self.rdir / "evidence" / "sweep.log").write_text(p.stdout + p.stderr)
                if p.returncode != 0:
                    return self.fail("tempfail", p.stdout + p.stderr)
                self.advance("swept", p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "swept")
            elif s == "swept":
                self.r["final"] = self.final_state()
                self.state.cur["active"] = None
                failed = self.r.get("acceptance_failed")
                self.r["stage"] = "done"
                self.r["status"] = "failed" if failed else "done"
                self.r["history"].append({"stage": "done", "at": now_iso(), "actions_run": self.a.actions_run, "note": failed or "final state recorded"})
                self.event("done", failed or "all stages passed")
                self.persist("done: %s" % (failed or "all stages passed"))
                return 1 if failed else 0
        return 0

    def deployment(self):
        """The deployment record: what was sent, where it landed, and that the code there is the CI build of the commit."""
        rs = load_json(self.rdir / "state" / "run.json", {})
        plan = load_json(self.rdir / "state" / "deploy-plan.json", {})
        man = self.r["manifest"]["contracts"]
        out = {"network": NETWORK, "chain_id": CHAIN_ID, "commit": self.r["commit"], "ci_run": self.r.get("ci_run"),
               "actions_run": self.a.actions_run, "deployer": rs["roles"]["gov"]["addr"], "hash": "sha256 of the decoded bytes",
               "contracts": {}, "calls": []}
        for i, tx in enumerate(plan.get("transactions", [])):
            sent = rs.get("sent", {}).get("deploy-%d" % i, {})
            if tx["kind"] != "create":
                out["calls"].append({"function": tx.get("function"), "to": tx["to"], "tx": sent.get("hash"), "block": sent.get("block")})
                continue
            name = tx["contractName"]
            init = bytes.fromhex(tx["input"][2:])
            size = man[name]["creation_size"]
            code = bytes.fromhex(rpc("eth_getCode", [tx["address"], "latest"])[2:])
            masked = bytearray(code)
            for im in man[name]["immutables"]:
                masked[im["start"]:im["start"] + im["length"]] = bytes(im["length"])
            c = {"address": tx["address"], "tx": sent.get("hash"), "block": sent.get("block"), "nonce": tx["nonce"],
                 "creation_sha256_sent": hashlib.sha256(init[:size]).hexdigest(), "creation_sha256_build": man[name]["creation_sha256"],
                 "constructor_args": "0x" + init[size:].hex(), "runtime_size": len(code), "runtime_sha256_onchain": hashlib.sha256(code).hexdigest(),
                 "runtime_sha256_build": man[name]["runtime_sha256"], "runtime_masked_sha256_onchain": hashlib.sha256(bytes(masked)).hexdigest(),
                 "runtime_masked_sha256_build": man[name]["runtime_masked_sha256"]}
            c["matches_build"] = c["creation_sha256_sent"] == c["creation_sha256_build"] and c["runtime_masked_sha256_onchain"] == c["runtime_masked_sha256_build"]
            out["contracts"][name] = c
        write_json(self.rdir / "evidence" / "deployment.json", out)
        bad = [n for n, c in out["contracts"].items() if not c["matches_build"]]
        if bad or "NESPCore" not in out["contracts"]:
            die("the deployed code does not match the CI build: %s" % (", ".join(bad) or "NESPCore missing"))
        return out

    def replay(self):
        path = REPO / "TESTS" / "onchain" / "runs" / ("testnet-%s.json" % self.rid)
        p = self.nespv("export-replay", path)
        if p.returncode != 0:
            return False, {"error": (p.stdout + p.stderr)[-1500:]}
        shutil.copy(path, self.rdir / "evidence" / "replay-export.json")
        env = dict(self.env, NESP_REPLAY_FILE=str(path.relative_to(REPO)))
        c = sh(["forge", "coverage", "--match-path", "TESTS/onchain/OnchainReplay.t.sol", "--no-match-coverage", "(TESTS/|lib/|script/)",
                "--report", "summary"], check=False, env=env)
        (self.rdir / "evidence" / "replay-coverage.txt").write_text(c.stdout + c.stderr)
        total = [line for line in c.stdout.splitlines() if line.startswith("| Total")]
        core = [line for line in c.stdout.splitlines() if "NESPCore.sol" in line]
        ok = c.returncode == 0 and bool(core) and core[0].count("100.00%") == 4
        return ok, {"export": p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "", "core": core[0] if core else None,
                    "total": total[0] if total else None, "exit": c.returncode}

    def final_state(self):
        c, roles = self.r["contracts"], self.r.get("roles", {})
        out = {"chain_time": chain_time(), "block": int(rpc("eth_blockNumber", []), 16), "balances_wei": {}}
        for name in ("core", "core2"):
            if c.get(name):
                out[name] = {"address": c[name]}
                for fn in ("governance()(address)", "paused()(bool)", "pauseEta()(uint256)", "pendingPause()(bool)"):
                    out[name][fn.split("(")[0]] = sh(["cast", "call", "--rpc-url", RPC, c[name], fn]).stdout.split()[0]
        for r, addr in roles.items():
            out["balances_wei"][r] = str(int(rpc("eth_getBalance", [addr, "latest"]), 16))
        return out

    def status(self):
        r = {k: v for k, v in self.r.items() if k != "manifest"}
        return {"run_id": self.rid, **r}


# ---------------------------------------------------------------------------------------------------------------- report

def link_tx(h):
    return "[%s](%s/tx/%s)" % (h[:12] + "…", EXPLORER, h)


def link_addr(a):
    return "[%s](%s/address/%s)" % (a, EXPLORER, a)


def code(s):
    return BT + str(s) + BT


def key_transactions(rundir):
    sent = load_json(rundir / "state" / "run.json", {}).get("sent", {})
    rows = [(lab, s) for lab, s in sent.items() if lab.startswith(KEY_PREFIXES) or any(w in lab for w in KEY_WORDS)]
    return sorted(rows, key=lambda kv: (kv[1].get("block") or 0, kv[1].get("nonce") or 0))


def report(a):
    st = State(a.state)
    runs = st.cur.get("runs", {})
    rid = a.run_id or st.cur.get("active") or (max(runs, key=lambda k: runs[k].get("updated", "")) if runs else "")
    lines = []
    if a.gate_result and a.gate_result not in ("success", "skipped"):
        key = "gate-failed:%s" % datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        lines += ["### Base Sepolia gate job failed", "", "The job that decides what to run failed before any signing: %s. Later failures today are not posted again." % a.actions_run]
        return finish(a, key, lines)
    if rid not in runs:
        if a.job_result in ("failure", "cancelled"):
            return finish(a, "job:%s" % a.actions_run, ["### Base Sepolia signing job %s before recording a run" % a.job_result, "", "See %s." % a.actions_run])
        print("key=")
        return 0
    r = runs[rid]
    ev = r.get("event") or {}
    key = ev.get("key", "")
    stale = ev.get("actions_run") != a.actions_run
    if a.job_result in ("failure", "cancelled") and stale:
        key = "job:%s:%s" % (a.actions_run, a.job_result)
        lines += ["### Base Sepolia run %s: signing job %s" % (code(rid), a.job_result), "",
                  "The job %s ended (%s) without recording why; the state branch keeps the last checkpoint and the next scheduled job "
                  "recovers from it. Stage %s." % (a.actions_run, a.job_result, code(r["stage"])), ""]
    elif not key or stale:
        print("key=")
        return 0
    else:
        lines += ["### Base Sepolia run %s: %s" % (code(rid), ev.get("summary", "")), ""]
    rundir = st.root / "runs" / rid
    lines += ["- Status %s, stage %s. This job: %s" % (code(r.get("status")), code(r.get("stage")), a.actions_run),
              "- Commit %s, CI run %s, NESPCore runtime sha256 %s (decoded bytes)" % (code(r["commit"]), r.get("ci_run"), code(r["runtime_sha256"]))]
    dep = r.get("deployment")
    if dep:
        for name, c in dep["contracts"].items():
            lines.append("- %s %s, %s in block %s, constructor args %s, on-chain runtime sha256 %s, immutables zeroed %s, matches the CI build %s" % (
                name, link_addr(c["address"]), link_tx(c["tx"]) if c.get("tx") else "?", c.get("block"), code(c["constructor_args"]),
                code(c["runtime_sha256_onchain"]), code(c["runtime_masked_sha256_onchain"]), c["matches_build"]))
    w = r.get("waiting")
    if r.get("status") == "waiting" and w:
        lines.append("- Waiting before part %s for pauseEta %d (%s); chain time was %d. A scheduled job continues once it is within %d s." % (
            w["part"], w["pause_eta"], utc(w["pause_eta"]), w["chain_time"], MAX_WAIT))
    e = r.get("last_error")
    if e and r.get("status") in ("retry", "failed", "blocked"):
        lines += ["- Error at %s: %s, attempt %d, %s" % (code(e["stage"]), e["kind"], e["attempt"], e.get("actions_run")), "", "~~~", e["detail"][-2000:], "~~~", ""]
    if r.get("replay"):
        lines.append("- Replay under forge coverage, NESPCore row: %s" % code(r["replay"].get("core")))
    f = r.get("final")
    if f:
        for name in ("core", "core2"):
            if f.get(name):
                v = f[name]
                lines.append("- Final %s %s: governance %s, paused %s, pauseEta %s, pendingPause %s" % (
                    name, link_addr(v["address"]), v["governance"], v["paused"], v["pauseEta"], v["pendingPause"]))
        lines.append("- Balances at the end (wei), chain time %d (%s): %s" % (f["chain_time"], utc(f["chain_time"]),
                                                                             ", ".join("%s %s" % kv for kv in f["balances_wei"].items())))
    hist = r.get("history") or []
    if hist:
        lines += ["", "| stage | at | job | note |", "|---|---|---|---|"]
        lines += ["| %s | %s | %s | %s |" % (h["stage"], h["at"], h.get("actions_run", ""), h.get("note", "").replace("|", "/")) for h in hist]
    rows = key_transactions(rundir)
    if rows:
        lines += ["", "<details><summary>%d key transactions (all are in the evidence)</summary>" % len(rows), "",
                  "| step | role | tx | block |", "|---|---|---|---|"]
        lines += ["| %s | %s | %s | %s |" % (lab, s["role"], link_tx(s["hash"]), s.get("block", "")) for lab, s in rows]
        lines += ["", "</details>"]
    lines += ["", "State and evidence: branch %s, %s." % (code("testnet-state"), code("runs/%s/" % rid))]
    return finish(a, key, lines)


def finish(a, key, lines):
    body = "\n".join(lines + ["", "<!-- nesp-testnet:%s -->" % key])
    pathlib.Path(a.out).write_text(body + "\n")
    print("key=%s" % key)
    return 0


def check_build(a):
    st = State(a.state)
    r = st.cur["runs"].get(a.run_id)
    local = load_json(a.manifest)
    if not r or not local:
        die("no run %s or no manifest %s" % (a.run_id, a.manifest))
    bad = manifest_diff(local, r["manifest"])
    print("same bytecode as run %s" % a.run_id if not bad else "differs from run %s in %s" % (a.run_id, ", ".join(bad)))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["gate", "step", "report", "check-build", "block"])
    ap.add_argument("--reason", default="")
    ap.add_argument("--state", required=True)
    ap.add_argument("--candidate", default="")
    ap.add_argument("--candidate-run", default="")
    ap.add_argument("--candidate-manifest", default="")
    ap.add_argument("--release-policy", default="", help="Policy from the trusted candidate's own commit")
    ap.add_argument("--release-pin", default=os.environ.get("TESTNET_CANDIDATE_COMMIT", ""),
                    help="Canonical public repository candidate SHA; mandatory for every new deployment")
    ap.add_argument("--force-new", action="store_true")
    ap.add_argument("--resume-run-id", default="", help="Only resume this active run; never start a new deployment")
    ap.add_argument("--retry", action="store_true")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--commit", default="")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--ci-manifest", default="")
    ap.add_argument("--ci-run", default="")
    ap.add_argument("--stop-after", default="", choices=[""] + STAGES)
    ap.add_argument("--actions-run", default="")
    ap.add_argument("--scripts-commit", default="")
    ap.add_argument("--job-result", default="")
    ap.add_argument("--gate-result", default="")
    ap.add_argument("--out", default="report.md")
    a = ap.parse_args()
    if a.cmd == "gate":
        return gate(a)
    if a.cmd == "report":
        return report(a)
    if a.cmd == "check-build":
        return check_build(a)
    if a.cmd == "block":
        return block(a)
    return Runner(a).step()


if __name__ == "__main__":
    sys.exit(main())
