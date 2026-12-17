#!/usr/bin/env python3
"""Regression for reviewed A versus a later main B across every entry point."""
import argparse
import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import testnet_ci
from candidate_pin import new_deployment_blocker, resolve_candidate
from release_watch import PREDECESSOR, select

A, B = "a" * 40, "b" * 40
RUNTIME = "d" * 64


class CanonicalCandidatePin(unittest.TestCase):
    def gate(self, candidate, pin=A, runtime=RUNTIME, active=False, ended=False, force=False):
        predecessor = "bs-202612120356-3c68703"
        old = {"stage": "done", "status": "done", "runtime_sha256": "c" * 64,
               "commit": "c" * 40, "ci_run": "old-ci", "final": {"block": 100}}
        current = {"active": None, "runs": {predecessor: old}}
        if active:
            old.update(stage="part-a", status="waiting", contracts={"core": "0x01", "core2": "0x02"})
            current["active"] = predecessor
        if ended:
            current["runs"]["candidate-A"] = {"commit": A, "runtime_sha256": RUNTIME,
                                               "stage": "done", "status": "done"}
        with tempfile.TemporaryDirectory() as root:
            state = pathlib.Path(root, "current.json")
            state.write_text(json.dumps(current))
            before = state.read_bytes()
            manifest = pathlib.Path(root, "manifest.json")
            manifest.write_text(json.dumps({"contracts": {"NESPCore": {"runtime_sha256": runtime}}}))
            args = argparse.Namespace(state=root, candidate=candidate, candidate_run="ci-" + candidate,
                candidate_manifest=str(manifest), release_pin=pin, force_new=force, resume_run_id="", retry=False)
            out = io.StringIO()
            with patch.object(testnet_ci, "chain_id", return_value=84532), \
                 patch.object(testnet_ci, "chain_time", return_value=1000), \
                 patch.object(testnet_ci, "pause_eta", return_value=1000), \
                 patch.object(testnet_ci, "predecessor_workflow_blocker", return_value=""), contextlib.redirect_stdout(out):
                testnet_ci.gate(args)
            self.assertEqual(before, state.read_bytes())
            return dict(line.split("=", 1) for line in out.getvalue().splitlines())

    def workflow_candidate(self, event, pin=A, requested=""):
        env = {**os.environ, "TESTNET_CANDIDATE_COMMIT": pin,
               "REQUESTED_CANDIDATE": requested if event == "workflow_dispatch" else ""}
        return subprocess.check_output([sys.executable, str(pathlib.Path(__file__).with_name("candidate_pin.py")), B],
                                       env=env, text=True).strip()

    def test_main_B_never_replaces_pinned_A_even_with_identical_bytecode(self):
        for runtime_b in (RUNTIME, "e" * 64):
            for event in ("schedule", "workflow_run", "workflow_dispatch"):
                with self.subTest(runtime_b=runtime_b, event=event):
                    candidate = self.workflow_candidate(event)
                    self.assertEqual(candidate, A)
                    result = self.gate(candidate)
                    self.assertEqual((result["act"], result["mode"], result["commit"]), ("true", "new", A))
                    # A B manifest supplied by an explicit request cannot exploit bytecode equivalence.
                    result = self.gate(B, runtime=runtime_b)
                    self.assertEqual(result["act"], "false")
                    self.assertIn("does not match canonical pin", result["reason"])

    def test_explicit_wrong_pin_missing_pin_and_force_cannot_start_B(self):
        candidate = self.workflow_candidate("workflow_dispatch", requested=B)
        self.assertEqual(candidate, B)  # no silent A deployment in response to a B request
        for force in (False, True):
            self.assertEqual(self.gate(candidate, force=force)["act"], "false")
        for pin in ("", "bad-pin"):
            self.assertEqual(self.workflow_candidate("schedule", pin=pin), B)
            self.assertEqual(self.gate(B, pin=pin)["act"], "false")
        self.assertEqual(new_deployment_blocker(A, A), "")
        self.assertTrue(new_deployment_blocker(B, A))

    def test_old_active_run_recovers_without_waiting_for_any_new_pin(self):
        for pin in ("", A, B):
            result = self.gate(B, pin=pin, active=True)
            self.assertEqual((result["act"], result["mode"], result["run_id"]), ("true", "resume", "bs-202612120356-3c68703"))

    def test_A_is_observed_by_queue_and_never_deployed_twice_after_main_moves(self):
        q = {"status": "queued", "candidate_commit": A, "candidate_runtime_sha256": RUNTIME,
             "ci_run": 1, "review_url": "https://github.com/lexobe/nesp/pull/21"}
        current = {"active": "candidate-A", "runs": {
            PREDECESSOR: {"stage": "done", "status": "done", "runtime_sha256": "c" * 64, "final": {"block": 100}},
            "candidate-A": {"commit": A, "runtime_sha256": RUNTIME, "issue": 20,
                "audit_start_block": 101, "stage": "part-a", "status": "waiting", "contracts": {"core": "0x03"}}}}
        self.assertEqual(select(q, current)["action"], "resume")
        self.assertEqual(resolve_candidate(B, A), A)
        self.assertEqual(self.gate(A, ended=True)["act"], "false")
        self.assertEqual(self.gate(B, ended=True)["act"], "false")


if __name__ == "__main__":
    unittest.main()
