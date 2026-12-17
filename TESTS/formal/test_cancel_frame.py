"""Checks on the published cancellation proof, including fail-closed controls."""
import copy
import unittest
from unittest.mock import patch

import cancel_frame as cf
import check_cancel_equivalence as ce
import prove_native as native


class CancelFrameTest(unittest.TestCase):
    def test_generation_and_joint_proof(self):
        ce.check()

    def test_source_position_binding(self):
        plan = native.load()
        self.assertEqual(native.validate(plan)[cf.GROUP], cf.FRAME.relative_to(cf.ROOT))
        targets = plan["contracts"][cf.GROUP]["targets"]
        self.assertEqual([r["origin_line"] for r in targets.values()], list(range(438, 449)))
        first = next(iter(targets.values()))
        first["origin_line"] += 1
        with self.assertRaisesRegex(ValueError, "source mapping"):
            native.validate(plan)

    def test_stale_frame_rejected(self):
        with patch.object(ce, "render", return_value="stale"), self.assertRaisesRegex(ValueError, "stale"):
            ce.check()

    def test_unsupported_addition_rejected(self):
        ast = cf.compile_ast(cf.FRAME)
        proof = cf.functions(cf.contract(ast, cf.FRAME, cf.GROUP))["proveCancelOrder"]
        block = copy.deepcopy(proof["body"]["statements"][4])
        block["statements"].append({"nodeType": "InlineAssembly"})
        with self.assertRaisesRegex(ValueError, "unsupported statement"):
            ce.Call(ast, cf.FRAME, cf.GROUP).execute(
                block, {"ID": ce.z.IntVal(1), "expectedE": ce.EXPECTED}, ce.z.BoolVal(True))

    def test_guard_and_effect_drift_fail(self):
        ast = cf.compile_ast(cf.FRAME)
        proof = cf.functions(cf.contract(ast, cf.FRAME, cf.GROUP))["proveCancelOrder"]
        block = proof["body"]["statements"][4]
        for key in ("guard", "refund", "lock"):
            with self.subTest(key=key):
                machine = ce.Call(ast, cf.FRAME, cf.GROUP)
                machine.execute(block, {"ID": ce.z.IntVal(1), "expectedE": ce.EXPECTED}, ce.z.BoolVal(True))
                if key == "guard":
                    machine.status = ce.z.IntVal(0)
                elif key == "refund":
                    credit = next(v for tag, _, v in machine.trace if tag == "BalanceCredited")
                    credit[1] = ce.SELLER
                else:
                    machine.lock = ce.z.IntVal(2)
                with self.assertRaises(ValueError):
                    ce.verify_transition(machine)

    def test_missing_effect_fails(self):
        ast = cf.compile_ast(cf.FRAME)
        proof = cf.functions(cf.contract(ast, cf.FRAME, cf.GROUP))["proveCancelOrder"]
        block = proof["body"]["statements"][4]
        for lost in ("deleteGrant", "credit", "BalanceCredited", "Cancelled", "lock"):
            with self.subTest(lost=lost):
                machine = ce.Call(ast, cf.FRAME, cf.GROUP)
                machine.execute(block, {"ID": ce.z.IntVal(1), "expectedE": ce.EXPECTED}, ce.z.BoolVal(True))
                machine.trace = [e for e in machine.trace if e[0] != lost]
                with self.assertRaisesRegex(ValueError, "number of effects"):
                    ce.verify_transition(machine)


if __name__ == "__main__":
    unittest.main()
