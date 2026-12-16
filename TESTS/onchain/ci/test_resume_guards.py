#!/usr/bin/env python3
"""Safety checks for unattended resumption of a single existing public run."""
import argparse
import contextlib
import io
import json
import pathlib
import tempfile
import unittest
import subprocess
from unittest.mock import patch

import testnet_ci
import predecessor_acceptance
from acceptance_fixture import fixture
from audit_public import Audit, snapshot_tag
from watchdog import decide


class ResumeGuards(unittest.TestCase):
    def test_rehearsal_policy_cannot_bypass_public_predecessor_guard(self):
        with patch.dict(testnet_ci.os.environ, {"TESTNET_REHEARSAL": "1", "TESTNET_STATE_PUSH": "0"}), patch.object(testnet_ci, "RPC", "http://127.0.0.1:18648"):
            self.assertEqual(testnet_ci.release_policy(), {"issue": 25})
        for rpc, push in (("https://sepolia.base.org", "0"), ("http://127.0.0.1:18648", "1")):
            with patch.dict(testnet_ci.os.environ, {"TESTNET_REHEARSAL": "1", "TESTNET_STATE_PUSH": push}), patch.object(testnet_ci, "RPC", rpc):
                with self.assertRaises(SystemExit):
                    testnet_ci.release_policy()

    def test_public_release_requires_final_issue20_acceptance(self):
        with patch.dict(testnet_ci.os.environ, {"TESTNET_REHEARSAL": "0"}):
            policy = testnet_ci.release_policy()
        predecessor = "bs-202612120356-3c68703"
        self.assertEqual(policy["issue"], 25)
        self.assertEqual(policy["predecessor_run"], predecessor)
        self.assertIs(policy["require_predecessor_success"], True)
        self.assertIs(policy["require_predecessor_workflow_success"], True)
        current, _, api, raw = fixture(predecessor)
        old = {"stage": "done", "status": "done"}
        self.assertTrue(testnet_ci.predecessor_blocker(
            {"runs": {"bs-202612091955-8a368eb": old}}, policy))
        with patch.object(predecessor_acceptance, "api", side_effect=KeyError("missing acceptance")):
            self.assertTrue(testnet_ci.predecessor_workflow_blocker(current, policy))
        def read(path, binary=False):
            if binary:
                self.assertEqual(path, "actions/artifacts/777/zip")
                return raw
            return api[path]
        with patch.object(predecessor_acceptance, "api", side_effect=read):
            self.assertEqual(testnet_ci.predecessor_workflow_blocker(current, policy), "")

    def test_finished_run_audit_is_frozen_before_successor_transactions(self):
        self.assertEqual(snapshot_tag({"stage": "done", "final": {"block": 12345}}), hex(12345))
        self.assertEqual(snapshot_tag({"stage": "part-a"}), "latest")
    def test_reused_wallet_nonce_interval_never_reuses_old_receipts(self):
        auditor = Audit("unused")
        auditor.check_nonce_range("client", [80, 81, 82], 80, 83)
        self.assertEqual(auditor.failures, [])
        auditor.check_nonce_range("client", [80, 82], 80, 83)
        self.assertEqual(auditor.failures, ["incomplete nonce coverage client"])
        auditor = Audit("unused")
        auditor.check_nonce_range("client", [79, 80, 81, 82], 80, 83)
        self.assertEqual(auditor.failures, ["incomplete nonce coverage client"])

    def test_legacy_nonce_baseline_remains_zero(self):
        auditor = Audit("unused")
        auditor.check_nonce_range("gov", [0, 1, 2], 0, 3)
        self.assertEqual(auditor.failures, [])

    def test_new_release_waits_for_old_run_success_even_without_active(self):
        policy = {"predecessor_run": "old", "require_predecessor_success": True}
        for status, stage in (("waiting", "part-a"), ("failed", "done"), ("blocked", "part-b")):
            current = {"active": None, "runs": {"old": {"status": status, "stage": stage}}}
            self.assertTrue(testnet_ci.predecessor_blocker(current, policy))
        current["runs"]["old"] = {"status": "done", "stage": "done"}
        self.assertEqual(testnet_ci.predecessor_blocker(current, policy), "")

    def test_predecessor_public_audit_workflow_must_also_succeed(self):
        policy = {"predecessor_run": "old", "require_predecessor_workflow_success": True}
        current, _, responses, archive = fixture()
        def read(path, binary=False):
            return archive if binary else responses[path]
        for status, conclusion in (("in_progress", None), ("completed", "failure")):
            responses["actions/runs/901"].update(status=status, conclusion=conclusion)
            with patch.object(predecessor_acceptance, "api", side_effect=read):
                self.assertTrue(testnet_ci.predecessor_workflow_blocker(current, policy))
        responses["actions/runs/901"].update(status="completed", conclusion="success")
        with patch.object(predecessor_acceptance, "api", side_effect=read):
            self.assertEqual(testnet_ci.predecessor_workflow_blocker(current, policy), "")

    def test_different_candidate_keeps_old_priority_then_starts_exactly_once(self):
        old = "bs-202612120356-3c68703"
        with tempfile.TemporaryDirectory() as root:
            p = pathlib.Path(root, "current.json")
            manifest = pathlib.Path(root, "candidate.json")
            manifest.write_text(json.dumps({"contracts": {"NESPCore": {"runtime_sha256": "new-bytecode"}}}))
            current = {"active": old, "runs": {old: {
                "stage": "part-a", "status": "waiting", "commit": "old-commit", "ci_run": "old-ci",
                "runtime_sha256": "old-bytecode", "contracts": {"core": "0x02", "core2": "0x01"}}}}
            args = argparse.Namespace(state=root, candidate="a" * 40, release_pin="a" * 40, candidate_run="new-ci",
                                      candidate_manifest=str(manifest), force_new=False, resume_run_id="", retry=False)

            def decide(eta=1800):
                p.write_text(json.dumps(current))
                before = p.read_bytes()
                out = io.StringIO()
                with patch.object(testnet_ci, "chain_id", return_value=84532), \
                     patch.object(testnet_ci, "chain_time", return_value=1000), \
                     patch.object(testnet_ci, "pause_eta", return_value=eta), \
                     patch.object(testnet_ci, "predecessor_workflow_blocker", return_value=""), \
                     patch.object(testnet_ci, "MAX_WAIT", 900), contextlib.redirect_stdout(out):
                    testnet_ci.gate(args)
                self.assertEqual(p.read_bytes(), before, "gate must never change or abandon old state")
                return dict(line.split("=", 1) for line in out.getvalue().splitlines())

            result = decide()
            self.assertEqual((result["mode"], result["run_id"], result["commit"]), ("resume", old, "old-commit"))
            self.assertEqual(decide(2000)["act"], "false")
            args.force_new = True
            self.assertEqual(decide()["act"], "false", "force cannot bypass predecessor guard")
            args.force_new = False
            current["active"] = None
            current["runs"][old].update(stage="done", status="failed")
            self.assertEqual(decide()["act"], "false")
            current["runs"][old]["status"] = "done"
            result = decide()
            self.assertEqual((result["mode"], result["commit"], result["ci_run"]), ("new", "a" * 40, "new-ci"))
            self.assertNotEqual(result["run_id"], old)
            current["runs"]["finished-new"] = {"stage": "done", "status": "done", "runtime_sha256": "new-bytecode"}
            self.assertEqual(decide()["act"], "false", "finished new bytecode must not deploy twice")
    def test_conflicting_duplicate_receipts_are_not_hidden(self):
        auditor = Audit("unused")
        receipts = {}
        receipt = {"transactionHash": "0x01", "status": "0x1", "logs": []}
        auditor.record_receipt(receipts, receipt)
        auditor.record_receipt(receipts, {**receipt, "status": "0x0"})
        self.assertEqual(auditor.failures, ["conflicting stored receipts 0x01"])

    def gate(self, active="existing", requested="existing", force=False, eta=2000, stage="part-a"):
        with tempfile.TemporaryDirectory() as root:
            pathlib.Path(root, "current.json").write_text(json.dumps({"active": active, "runs": {
                "existing": {"stage": stage, "status": "waiting", "commit": "abc", "ci_run": "42",
                             "contracts": {"core": "0x02", "core2": "0x01"}}
            }}))
            args = argparse.Namespace(state=root, candidate="", force_new=force, resume_run_id=requested, retry=False)
            out = io.StringIO()
            with patch.object(testnet_ci, "chain_id", return_value=84532), \
                 patch.object(testnet_ci, "chain_time", return_value=1000), \
                 patch.object(testnet_ci, "pause_eta", return_value=eta), \
                 patch.object(testnet_ci, "MAX_WAIT", 900), contextlib.redirect_stdout(out):
                testnet_ci.gate(args)
            return dict(line.split("=", 1) for line in out.getvalue().splitlines())

    def test_stale_or_finished_run_never_deploys(self):
        for active in (None, "replacement"):
            result = self.gate(active=active)
            self.assertEqual(result["act"], "false")
            self.assertEqual(result["mode"], "none")

    def test_resume_request_cannot_force_deployment(self):
        self.assertEqual(self.gate(force=True)["act"], "false")
        for stage in ("new", "done"):
            self.assertEqual(self.gate(stage=stage)["act"], "false")

    def test_same_run_waits_until_close_to_chain_eta(self):
        self.assertEqual(self.gate(eta=2000)["act"], "false")
        result = self.gate(eta=1800)
        self.assertEqual((result["act"], result["mode"], result["run_id"]), ("true", "resume", "existing"))

    def test_watchdog_never_retries_failed_or_changed_run(self):
        for status in ("failed", "blocked"):
            cur = {"active": "existing", "runs": {"existing": {"stage": "part-a", "status": status}}}
            self.assertTrue(decide(cur, "existing", 0, 1000, False).startswith("stop:"))
        cur["active"] = "replacement"
        cur["runs"]["existing"]["status"] = "waiting"
        self.assertTrue(decide(cur, "existing", 0, 1000, False).startswith("stop:"))

    def test_watchdog_deduplicates_and_uses_chain_eta(self):
        cur = {"active": "existing", "runs": {"existing": {"stage": "part-b", "status": "waiting"}}}
        self.assertTrue(decide(cur, "existing", 1800, 1000, True).startswith("wait:"))
        self.assertTrue(decide(cur, "existing", 2000, 1000, False).startswith("wait:"))
        self.assertEqual(decide(cur, "existing", 1800, 1000, False), "dispatch")
        cur["runs"]["existing"]["stage"] = "done"
        self.assertTrue(decide(cur, "existing", 0, 1000, False).startswith("stop:"))


if __name__ == "__main__":
    unittest.main()
