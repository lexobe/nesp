"""Offline checks on the inventory and native receipt validation."""
from pathlib import Path
import json
import tempfile
import unittest

import prove_native as native
# Keep the existing CI entry point. unittest also runs these equivalence controls.
from test_cancel_frame import CancelFrameTest  # noqa: F401


class NativeTest(unittest.TestCase):
    def setUp(self):
        self.plan = native.load()
        self.name = "SpecCreditLemmaClient"
        self.spec = native.validate(self.plan)[self.name]
        job = self.plan["contracts"][self.name]
        (n,) = job["targets"]
        h, full = next(iter(job["targets"][n]["queries"].items()))
        self.row = dict(
            contract=self.name,
            line=int(n),
            raw=h,
            full=full,
            supplied=native.args(self.plan, self.name, "default"),
            used=native.args(self.plan, self.name, job["profile"]),
            code=0,
            stdout="sat\n",
            stderr="",
        )
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "solc.log"
        self.receipts = Path(tmp.name) / "z3.jsonl"

    def result(self, rows, diagnosis="check is safe!"):
        self.log.write_text(
            f"Info: CHC: Assertion violation {diagnosis}\n"
            f"  --> {self.spec}:{self.row['line']}:9:\n"
        )
        self.receipts.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return native.audit(self.plan, self.spec, self.name, self.log, self.receipts)

    def test_three_outcomes(self):
        self.assertEqual(self.result([self.row]), 0)
        self.assertEqual(
            self.result([dict(self.row, stdout="unknown")], "might happen here."), 3
        )
        self.assertEqual(
            self.result([dict(self.row, stdout="unsat")], "happens here."), 1
        )

    def test_bad_receipts(self):
        for field, value in (
            ("code", -10),
            ("stdout", ""),
            ("stdout", "unknown"),
            ("stderr", "error"),
            ("raw", "0" * 64),
            ("full", "0" * 64),
            ("supplied", []),
            ("used", []),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.result([dict(self.row, **{field: value})])

    def test_incomplete_or_duplicate(self):
        for rows in ([], [self.row, self.row]):
            with self.assertRaises(ValueError):
                self.result(rows)

    def test_budgets(self):
        jobs = self.plan["contracts"]
        long = {
            "SpecLocalTimeout",
            "SpecLocalForfeit",
            "SpecRepricing",
            "SpecContractorAssignment",
            "SpecLedgerSetContractor",
        }
        for name, job in jobs.items():
            self.assertEqual(job["timeout_ms"], 600000 if name in long else 120000)
            self.assertIn(job["profile"], self.plan["profiles"])


if __name__ == "__main__":
    unittest.main()
