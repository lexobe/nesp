#!/usr/bin/env python3
"""Exercise row collection and original checks through a complete public audit."""
import copy
import json
import unittest
from unittest.mock import patch

import audit_public
from audit_bundle import timelocks

G, C, N = ["0x" + x * 40 for x in "123"]
CORE, CORE2 = "0x" + "4" * 40, "0x" + "5" * 40
H1, H2 = "0x" + "a" * 64, "0x" + "b" * 64
RUN, REF = "old", "d" * 40


class SweepAudit(unittest.TestCase):
    def setUp(self):
        self.roles = {"gov": G, "client": C, "newgov": N}
        self.record = {"stage": "done", "status": "done", "roles": self.roles,
            "contracts": {"core": CORE, "core2": CORE2}, "deployment": {"contracts": {}},
            "final": {"block": 11, "balances_wei": {"gov": "20", "client": "100", "newgov": "50"}}}
        self.state = {"chain_id": 84532, "runs": {RUN: self.record}}
        self.txs, self.receipts = {}, {}
        for h, nonce, block, to, value, data in [(H1, 0, 10, CORE, 0, "0x1234"), (H2, 1, 11, G, 100, "0x")]:
            self.txs[h] = {"hash": h, "from": C, "to": to, "value": hex(value), "input": data,
                           "nonce": hex(nonce), "blockHash": "block" + str(block)}
            self.receipts[h] = {"transactionHash": h, "status": "0x1", "blockNumber": hex(block),
                "blockHash": "block" + str(block), "gasUsed": "0x5208", "from": C, "to": to, "logs": []}
        self.protocol = {"receipt": copy.deepcopy(self.receipts[H1]), "replay": {"tx": H1, "kind": "tx", "label": "protocol",
            "from": C, "to": CORE, "value": "0", "data": "0x1234", "nonce": 0, "ok": True, "block": 10, "timestamp": 100, "logs": []}}
        self.sweep = {"label": "sweep", "to": G, "pass": True, "rows": [
            {"role": "client", "tx": H2, "swept_wei": "100", "balance_wei": "200", "ok": True},
            {"role": "newgov", "swept_wei": "0", "balance_wei": "50"}]}
        self.end = 2

    def audit(self, include_sweep=True):
        prefix = "runs/old/evidence/"
        records = {prefix + "001-protocol.json": self.protocol}
        if include_sweep:
            records[prefix + "002-sweep.json"] = self.sweep
        def git(*args):
            if args[0] == "rev-parse": return REF
            if args[0] == "ls-tree": return "\n".join(records)
            if args[0] == "show":
                name = args[1].split(":", 1)[1]
                return json.dumps(self.state if name == "current.json" else records[name])
            raise AssertionError(args)
        def rpc(calls):
            out = []
            for method, params in calls:
                if method == "eth_chainId": value = hex(84532)
                elif method == "eth_getBlockByNumber":
                    n = int(params[0], 16); value = {"number": hex(n), "hash": "block" + str(n), "timestamp": hex(90 + n)}
                elif method == "eth_getTransactionReceipt": value = self.receipts.get(params[0])
                elif method == "eth_getTransactionByHash": value = self.txs.get(params[0])
                elif method == "eth_getBalance": value = hex({G: 20, C: 100, N: 50}[params[0]])
                elif method == "eth_getTransactionCount": value = hex(self.end if params[0] == C else 0)
                elif method == "eth_call":
                    value = "0x" + (G if params[0]["to"] == CORE else N)[2:].zfill(64) if params[0]["data"] == "0x5aa6e675" else "0x0"
                else: raise AssertionError(method)
                out.append(value)
            return out
        a = audit_public.Audit("no-network")
        with patch.object(audit_public, "git", side_effect=git), patch.object(a, "rpc", side_effect=rpc):
            return a.run(REF, RUN)

    def test_recorded_sweep_completes_nonce_coverage_without_weakening_original_check(self):
        missing = self.audit(include_sweep=False)
        self.assertFalse(missing["passed"])
        self.assertIn("incomplete nonce coverage client", missing["failures"])
        fixed = self.audit()
        self.assertTrue(fixed["passed"], fixed["failures"])
        self.assertEqual((fixed["transaction_count"], fixed["sweep_count"]), (2, 1))

    def test_wrong_sweep_fields_and_failed_receipts_are_rejected(self):
        for field, bad in (("from", N), ("to", N), ("input", "0x1234"), ("value", "0x65")):
            with self.subTest(field=field):
                original = self.txs[H2][field]; self.txs[H2][field] = bad
                self.assertFalse(self.audit()["passed"]); self.txs[H2][field] = original
        self.receipts[H2]["status"] = "0x0"
        self.assertIn("sweep status " + H2, self.audit()["failures"])

    def test_duplicate_role_missing_receipt_and_amount_are_rejected(self):
        self.sweep["rows"].append(copy.deepcopy(self.sweep["rows"][0]))
        self.assertFalse(self.audit()["passed"]); self.sweep["rows"].pop()
        self.receipts.pop(H2)
        self.assertFalse(self.audit()["passed"])

    def test_nonce_gaps_and_final_balance_mismatch_still_fail(self):
        self.end = 3
        self.assertIn("incomplete nonce coverage client", self.audit()["failures"])
        self.end = 2; self.record["final"]["balances_wei"]["client"] = "101"
        self.assertIn("final recorded wallet balance client", self.audit()["failures"])


class RealTimelockBounds(unittest.TestCase):
    def replay(self):
        rows = []
        for target, at in ((1, 100), (0, 100000)):
            for event, stamp, data in [("0x6fc2dde90f57135849fda0fed517e20802fd1df1e51396afa28bac6d27b1da25", at, f"{target:064x}{at+86400:064x}"),
                                       ("0x5003b8954aad40d560353e735356ddbb0ecd238e67b5053275b16a37f6dc683f", at+86401, f"{target:064x}")]:
                rows.append(json.dumps({"ok": True, "timestamp": stamp, "label": "clock", "logs": [{"emitter": CORE2, "topics": [event], "data": "0x"+data}]}))
        return {"steps": rows}

    def test_both_real_days_required(self):
        self.assertEqual(len(timelocks(self.replay())["executions"]), 2)
        r = self.replay(); s = json.loads(r["steps"][1]); s["timestamp"] -= 2; r["steps"][1] = json.dumps(s)
        with self.assertRaises(AssertionError): timelocks(r)
        with self.assertRaises(AssertionError): timelocks({"steps": self.replay()["steps"][:2]})


if __name__ == "__main__": unittest.main()
