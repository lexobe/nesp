#!/usr/bin/env python3
"""Read-only Actions gate: decide recovery before inspecting any new candidate.

Every signing source is independently bound to main, a successful push CI and
that CI's manifest. This helper never loads wallet configuration or broadcasts.
"""
import argparse
import base64
import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys

import testnet_ci
from candidate_pin import full_sha, new_deployment_blocker, resolve_candidate

ROOT = pathlib.Path(__file__).resolve().parents[3]


class Refused(RuntimeError):
    pass


class WorkflowGate:
    def __init__(self):
        self.repo = os.environ.get("GITHUB_REPOSITORY", "lexobe/nesp")
        self.tmp = pathlib.Path(os.environ["RUNNER_TEMP"])
        self.state = self.tmp / "gate-state"
        self.state.mkdir(parents=True, exist_ok=True)
        self.current = {}
        self.main_sha = ""

    def run(self, args, check=True):
        p = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True, timeout=120)
        if check and p.returncode:
            raise Refused((p.stderr or p.stdout or "command failed").strip())
        return p

    def gh(self, *args):
        return json.loads(self.run(["gh", *args]).stdout)

    def read_state(self):
        refs = self.gh("api", "repos/" + self.repo + "/git/matching-refs/heads/testnet-state")
        refs = [r for r in refs if r["ref"] == "refs/heads/testnet-state"]
        if len(refs) > 1:
            raise Refused("ambiguous testnet-state ref")
        if refs:
            sha = refs[0]["object"]["sha"]
            if not full_sha(sha):
                raise Refused("invalid state ref")
            data = self.gh("api", "repos/" + self.repo + "/contents/current.json?ref=" + sha)
            raw = base64.b64decode(data["content"])
            self.current = json.loads(raw)
            if self.current.get("chain_id") != 84532:
                raise Refused("state is not Base Sepolia 84532")
            (self.state / "current.json").write_bytes(raw)
        else:
            (self.state / "current.json").unlink(missing_ok=True)

    def decide(self, candidate="", ci_run="", manifest="", policy=""):
        args = argparse.Namespace(state=str(self.state), candidate=candidate, candidate_run=str(ci_run),
            candidate_manifest=str(manifest), release_policy=str(policy),
            release_pin=os.environ.get("TESTNET_CANDIDATE_COMMIT", ""),
            resume_run_id=os.environ.get("RESUME_RUN_ID", ""),
            retry=os.environ.get("RETRY") == "true", force_new=os.environ.get("FORCE_NEW") == "true")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            testnet_ci.gate(args)
        return dict(line.split("=", 1) for line in output.getvalue().splitlines())

    def trusted(self, commit):
        if not full_sha(commit):
            raise Refused("signing source is not a full commit SHA")
        self.run(["bash", ROOT / "TESTS/onchain/ci/trusted_commit.sh", commit])

    def manifest(self, commit, ci_run, label):
        action = self.gh("api", "repos/%s/actions/runs/%s" % (self.repo, ci_run))
        if not (action.get("head_sha") == commit and action.get("event") == "push"
                and action.get("head_branch") == "main" and action.get("status") == "completed"
                and action.get("conclusion") == "success"):
            raise Refused("CI %s is not a successful main push of %s" % (ci_run, commit))
        dest = self.tmp / label
        dest.mkdir(parents=True, exist_ok=True)
        self.run(["gh", "run", "download", str(ci_run), "-R", self.repo,
                  "-n", "bytecode-manifest", "-D", dest])
        path = dest / "bytecode-manifest.json"
        data = json.loads(path.read_text())
        if data.get("commit") != commit:
            raise Refused("CI manifest commit mismatch")
        return path, data

    def execute(self):
        result = {"act": "false", "mode": "none", "run_id": "", "commit": "", "stage": "",
                  "ci_run": "", "reason": "", "code_ref": "", "main_sha": "", "gate_error": "false"}
        phase = "read-state"
        try:
            self.run(["gh", "auth", "setup-git"])
            self.main_sha = self.run(["git", "rev-parse", "HEAD"]).stdout.strip()
            result["main_sha"] = self.main_sha
            # Crucially, no resolution, trust check or download for a new pin precedes this read/decision.
            self.read_state()
            if self.current.get("active") or os.environ.get("RESUME_RUN_ID"):
                phase = "recovery"
                result.update(self.decide())
                if result["act"] == "true":
                    record = self.current["runs"][result["run_id"]]
                    if record["manifest"].get("commit") != result["commit"]:
                        raise Refused("active record and manifest commit differ")
                    self.trusted(result["commit"])
                    _, ci = self.manifest(result["commit"], record["ci_run"], "recovery-ci")
                    if testnet_ci.manifest_diff(record["manifest"], ci):
                        raise Refused("active run manifest differs from its trusted CI build")
                    if record["runtime_sha256"] != ci["contracts"]["NESPCore"]["runtime_sha256"]:
                        raise Refused("active run runtime differs from trusted CI")
                    result["code_ref"] = result["commit"]
                return result

            phase = "new-candidate"
            pin = os.environ.get("TESTNET_CANDIDATE_COMMIT", "")
            candidate = resolve_candidate(self.main_sha, pin, os.environ.get("REQUESTED_CANDIDATE", ""))
            blocker = new_deployment_blocker(candidate, pin)
            if blocker:
                raise Refused(blocker)
            self.trusted(candidate)
            runs = self.gh("run", "list", "-R", self.repo, "--workflow", "ci.yml", "--branch", "main",
                           "--event", "push", "--commit", candidate, "--status", "success", "--limit", "1",
                           "--json", "databaseId")
            if not runs:
                raise Refused("new candidate has no successful main push CI")
            ci_run = runs[0]["databaseId"]
            manifest, _ = self.manifest(candidate, ci_run, "candidate-ci")
            obj = candidate + ":TESTS/onchain/ci/release.json"
            exists = self.run(["git", "cat-file", "-e", obj], check=False).returncode == 0
            policy = self.tmp / "candidate-release.json"
            policy.write_text(self.run(["git", "show", obj]).stdout if exists else "{}\n")
            result.update(self.decide(candidate, ci_run, manifest, policy))
            if result["act"] == "true":
                result["code_ref"] = candidate
        except Refused as error:
            result.update(act="false", mode="none", code_ref="", reason=phase + ": signing refused: " + str(error),
                          gate_error="false" if phase == "new-candidate" else "true")
        except (subprocess.SubprocessError, OSError, ValueError, KeyError) as error:
            result.update(act="false", mode="none", code_ref="", reason=phase + ": " + str(error), gate_error="true")
        return result


if __name__ == "__main__":
    result = WorkflowGate().execute()
    testnet_ci.emit(result)
    sys.exit(1 if result["gate_error"] == "true" else 0)
