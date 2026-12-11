#!/usr/bin/env python3
"""A precise recovery can accept a failed audit; unrelated successes cannot."""
import base64
import copy
import json
import hashlib
import io
import zipfile
import unittest
from unittest.mock import patch

import predecessor_acceptance as acceptance
import testnet_ci
from acceptance_fixture import fixture


class PredecessorAcceptance(unittest.TestCase):
    def setUp(self):
        self.current, self.accepted, self.api, self.raw = fixture()

    def registry(self):
        self.api["contents/TESTS/onchain/ci/acceptances/old.json?ref="+"b"*40] = {"content":base64.b64encode(json.dumps(self.accepted).encode()).decode()}

    def read(self, path, binary=False):
        if binary:
            self.assertEqual(path, "actions/artifacts/777/zip"); return self.raw
        return copy.deepcopy(self.api[path])

    def check(self):
        self.registry()
        with patch.object(acceptance,"api",side_effect=self.read):
            return acceptance.blocker(self.current,"old")

    def test_exact_audit_recovery_and_review_accept_without_erasing_original_failure(self):
        before=copy.deepcopy(self.current)
        self.assertEqual(self.check(), "")
        self.assertEqual(self.current,before)
        self.assertEqual(self.api["actions/runs/900"]["conclusion"],"failure")
        with patch.object(acceptance,"api",side_effect=self.read):
            self.assertEqual(testnet_ci.predecessor_workflow_blocker(self.current,{"require_predecessor_workflow_success":True,"predecessor_run":"old"}),"")

    def test_success_alone_or_missing_review_is_not_final_acceptance(self):
        self.api["actions/runs/900"]["conclusion"]="success"
        self.accepted["status"]="pending"
        self.assertTrue(self.check())
        self.accepted["status"]="accepted";self.accepted["reviewed_by"]=""
        self.assertTrue(self.check())

    def test_wrong_run_snapshot_parent_or_source_cannot_borrow_success(self):
        for field,bad in [("run_id","other"),("state_commit","f"*40),("source_workflow_run",999),("audit_code_commit","a"*40),("run_record_sha256","0"*64),("audit_workflow_run",902)]:
            with self.subTest(field=field):
                original=self.accepted[field];self.accepted[field]=bad
                self.assertTrue(self.check());self.accepted[field]=original

    def test_wrong_artifact_digest_id_or_reviewer_body_is_rejected(self):
        for field,bad in [("audit_artifact_id",999),("audit_artifact_sha256","0"*64),("review_body_sha256","0"*64)]:
            with self.subTest(field=field):
                original=self.accepted[field];self.accepted[field]=bad
                self.assertTrue(self.check());self.accepted[field]=original

    def test_recovery_signing_jobs_or_non_audit_predecessor_failures_are_rejected(self):
        self.api["actions/runs/901/jobs?filter=latest&per_page=100"]["jobs"][2]["conclusion"]="success"
        self.assertTrue(self.check())
        self.api["actions/runs/901/jobs?filter=latest&per_page=100"]["jobs"][2]["conclusion"]="skipped"
        self.api["actions/runs/900/jobs?filter=latest&per_page=100"]["jobs"][1]["conclusion"]="failure"
        self.assertTrue(self.check())

    def test_pending_failed_expired_changed_attempt_or_state_never_releases(self):
        for path,field,bad in [("actions/runs/901","status","in_progress"),("actions/runs/901","conclusion","failure"),("actions/runs/900","run_attempt",2),("actions/artifacts/777","expired",True)]:
            original=self.api[path][field];self.api[path][field]=bad
            self.assertTrue(self.check());self.api[path][field]=original
        self.current["runs"]["old"]["final"]["block"]+=1
        self.assertTrue(self.check())

    def test_valid_archive_hash_cannot_hide_failed_or_mismatched_reports(self):
        for name,changes in [('public-audit.json',{'passed':False}),('public-audit.json',{'run_id':'other'}),
                             ('public-liabilities.json',{'block':99}),('replay-report.json',{'core_coverage':'100.00%'}),
                             ('code-checks.json',{'contracts':[]}),('timelocks.json',{'executions':[]})]:
            self.setUp()
            with zipfile.ZipFile(io.BytesIO(self.raw)) as z: files={n:z.read(n) for n in z.namelist()}
            report=json.loads(files[name]);report.update(changes);files[name]=json.dumps(report).encode()
            bundle=json.loads(files['bundle.json']);bundle['sha256'][name]=hashlib.sha256(files[name]).hexdigest();files['bundle.json']=json.dumps(bundle).encode()
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,'w') as z:
                for n,v in files.items():z.writestr(n,v)
            self.raw=stream.getvalue();h=hashlib.sha256(self.raw).hexdigest()
            self.accepted['audit_artifact_sha256']=h;self.api['actions/artifacts/777']['digest']='sha256:'+h
            with self.subTest(name=name,changes=changes):self.assertTrue(self.check())


if __name__=="__main__":unittest.main()
