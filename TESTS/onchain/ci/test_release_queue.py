#!/usr/bin/env python3
"""No signer/network: release queue cannot displace the legacy run or mix versions."""
import copy
import unittest

from release_watch import PREDECESSOR, select


class ReleaseQueue(unittest.TestCase):
    def setUp(self):
        self.q = {"status": "queued", "candidate_commit": "a" * 40,
                  "candidate_runtime_sha256": "b" * 64, "ci_run": 123,
                  "review_url": "https://github.com/lexobe/nesp/pull/21#review-fixture"}
        self.state = {"active": PREDECESSOR, "runs": {PREDECESSOR: {
            "stage": "part-a", "status": "waiting", "runtime_sha256": "c" * 64,
            "contracts": {"core": "0x01", "token": "0x02"}, "final": {"block": 100}}}}

    def finish_old(self):
        self.state["active"] = None
        self.state["runs"][PREDECESSOR].update(stage="done", status="done")

    def new_run(self):
        self.finish_old()
        self.state["active"] = "new"
        self.state["runs"]["new"] = {"commit": "a" * 40, "runtime_sha256": "b" * 64,
            "issue": 20, "audit_start_block": 101, "stage": "part-a", "status": "waiting",
            "contracts": {"core": "0x03", "token": "0x04"}}
        return self.state["runs"]["new"]

    def test_preparing_is_inert_and_old_run_is_first(self):
        self.assertEqual(select({"status": "preparing"}, {})["action"], "wait")
        self.assertEqual(select({"status": "review_pending"}, {})["action"], "wait")
        before = copy.deepcopy(self.state)
        self.assertEqual(select(self.q, self.state)["action"], "wait")
        self.assertEqual(self.state, before)

    def test_only_reviewed_pinned_new_bytecode_can_start(self):
        self.finish_old()
        self.assertEqual(select(self.q, self.state)["action"], "deploy")
        self.assertEqual(select(self.q, self.state, busy=True)["action"], "wait")
        self.q["candidate_runtime_sha256"] = "c" * 64
        self.assertEqual(select(self.q, self.state)["reason"], "candidate-is-old-bytecode")
        self.q["review_url"] = ""
        self.assertEqual(select(self.q, self.state)["action"], "blocked")

    def test_old_failed_or_missing_is_not_silently_abandoned(self):
        self.finish_old()
        self.state["runs"][PREDECESSOR]["status"] = "failed"
        self.assertEqual(select(self.q, self.state)["action"], "blocked")
        self.state["runs"].clear()
        self.assertEqual(select(self.q, self.state)["reason"], "predecessor-record-missing")

    def test_existing_new_run_uses_real_eta_and_never_deploys_again(self):
        run = self.new_run()
        self.assertEqual(select(self.q, self.state, eta=2000, chain_time=1000)["action"], "wait")
        self.assertEqual(select(self.q, self.state, eta=1800, chain_time=1000)["action"], "resume")
        run.update(stage="done", status="done")
        self.state["active"] = None
        self.assertEqual(select(self.q, self.state)["action"], "observed-done")
        run["status"] = "failed"
        self.assertEqual(select(self.q, self.state)["reason"], "run-final-acceptance-failed")

    def test_identity_address_and_nonce_baseline_cannot_be_borrowed(self):
        run = self.new_run()
        for field, bad in (("commit", "d" * 40), ("issue", 13), ("audit_start_block", None)):
            original = run[field]
            run[field] = bad
            self.assertEqual(select(self.q, self.state)["action"], "blocked")
            run[field] = original
        run["audit_start_block"] = 99
        self.assertEqual(select(self.q, self.state)["reason"], "nonce-anchor-before-predecessor-final")
        run["audit_start_block"] = 101
        run["contracts"]["core"] = "0x01"
        self.assertEqual(select(self.q, self.state)["reason"], "reused-contract-address")

    def test_failure_or_other_active_run_stops_automatic_signing(self):
        run = self.new_run()
        run["status"] = "failed"
        self.assertEqual(select(self.q, self.state)["action"], "blocked")
        run["status"] = "waiting"
        self.state["active"] = "other"
        self.assertEqual(select(self.q, self.state)["action"], "blocked")
        del self.state["runs"]["new"]
        self.assertEqual(select(self.q, self.state)["action"], "wait")

    def test_changed_roles_require_a_fresh_budget_review(self):
        run = self.new_run()
        self.state["runs"][PREDECESSOR]["roles"] = {"gov": "0x01"}
        run["roles"] = {"gov": "0x02"}
        self.assertEqual(select(self.q, self.state)["reason"], "signing-roles-changed-recheck-budget")


if __name__ == "__main__":
    unittest.main()
