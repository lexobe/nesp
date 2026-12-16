"""Regression controls for the legacy timeout-settlement receipt verifier."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import timeout_settle as proof


class TimeoutSettleTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(query=q, full=h, code=0, supplied=proof.FLAGS, used=proof.USED,
                          stdout="sat\n", stderr="") for q, h in proof.PINS.values()]
        self.log = "".join(f"Info: CHC: Assertion violation check is safe!\n   --> {proof.SPEC}:{n}:9:\n"
                           for n in range(356, 365))

    def test_receipt_order_is_irrelevant(self):
        self.assertEqual(proof.audit(self.log, reversed(self.rows)), 0)

    def test_missing_duplicate_and_mismatched_receipts(self):
        for rows in ([], self.rows[1:], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                proof.audit(self.log, rows)
        for key, bad in (("code", -11), ("code", 1), ("stdout", ""), ("stdout", "unknown"),
                         ("stdout", "unsat"), ("stderr", "diagnostic"), ("supplied", []),
                         ("used", proof.FLAGS), ("query", self.rows[1]["query"]), ("full", "0" * 64)):
            with self.subTest(field=key, value=bad), self.assertRaises(ValueError):
                proof.audit(self.log, [dict(self.rows[0], **{key: bad}), *self.rows[1:]])

    def test_native_errors_and_gaps_are_fatal(self):
        for log in ("", self.log + self.log, self.log.replace(":356:", ":365:"),
                    self.log + "Warning: CHC: Error during interaction with the solver."):
            with self.assertRaises(ValueError):
                proof.audit(log, self.rows)

    def test_other_verdicts_require_matching_native_diagnostics(self):
        for message, reply in [("might happen here.", "unknown"), ("happens here.", "unsat")]:
            log = self.log.replace("check is safe!", message, 1)
            with self.assertRaises(ValueError):
                proof.audit(log, self.rows)
            # The shell still reports the original unproved or counterexample count.
            code = proof.audit(log, [dict(self.rows[0], stdout=reply), *self.rows[1:]])
            self.assertEqual(code, 3 if reply == "unknown" else 1)

    def test_subprocess_receipt_and_byte_preservation(self):
        data = proof.PREFIX + b"(check-sat)\n"
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "receipt"
            env = dict(NESP_REAL_Z3="fake", NESP_RECEIPTS=str(trace))
            result = subprocess.CompletedProcess([], -11, b"", b"")
            with patch.dict(os.environ, env), patch.object(proof.subprocess, "run", return_value=result) as run, \
                    patch.object(sys, "stdin") as stream:
                stream.buffer.read.return_value = data
                self.assertNotEqual(proof.dispatch(proof.FLAGS), 0)
                run.assert_called_once_with(["fake", *proof.FLAGS, "fp.spacer.order_children=1"],
                                            input=data, capture_output=True)
                self.assertEqual(json.loads(trace.read_text())["code"], -11)
                stream.buffer.read.return_value = data.replace(b"120000", b"600000")
                with self.assertRaises(ValueError):
                    proof.dispatch(proof.FLAGS)
                run.assert_called_once()

    def test_reject_foreign_contract_and_budget(self):
        for name, ms in ((proof.TARGET, "600000"), ("SpecOther", "120000")):
            with self.assertRaises(ValueError):
                proof.validate(name, ms)
        with patch.object(Path, "exists", return_value=True), self.assertRaisesRegex(ValueError, "native-lock"):
            proof.validate(proof.TARGET, "120000")


if __name__ == "__main__":
    unittest.main()
