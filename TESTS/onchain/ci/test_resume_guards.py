#!/usr/bin/env python3
"""Safety checks for unattended resumption of a single existing public run."""
import argparse
import contextlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import testnet_ci
from audit_public import Audit
from watchdog import decide


class ResumeGuards(unittest.TestCase):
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
