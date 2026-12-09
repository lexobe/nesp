#!/usr/bin/env python3
"""Fault injection for check_settle_parties.py: each fault is applied to a scratch copy of the model or the spec,
and the check must exit 1. Usage: faults.py SCRATCH_DIR (run from the repository root)."""
import pathlib
import subprocess
import sys

MODEL = pathlib.Path("TESTS/formal/generated/NESPCoreModel.sol")
SPEC = pathlib.Path("TESTS/formal/DirectCreateSpec.sol")
ESCROW = "        uint256 escrowAtSettle = _orders[orderId].escrow;\n"
FAULTS = [
    ("F1 payout to msg.sender", "m", "if (payout > 0) _credit(orderId, _orders[orderId].contractor,", "if (payout > 0) _credit(orderId, msg.sender,"),
    ("F2 _settle rewrites contractor", "m", "_orders[orderId].state = OrderState.Settled;\n",
     "_orders[orderId].state = OrderState.Settled;\n        _orders[orderId].contractor = msg.sender;\n"),
    ("F3 recorder skips feeRecipient", "m", " && to != _orders[orderId].feeRecipient) {", ") {"),
    ("F4 _credit reassigns to", "m", "        _balances[tokenAddr][to] += amount;\n", "        to = msg.sender;\n        _balances[tokenAddr][to] += amount;\n"),
    ("F5 second writer of the counter", "m", ESCROW, "        modelCreditsOutsideParties = 0;\n" + ESCROW),
    ("F6 storage pointer in timeoutSettle", "m", "        _settle(orderId, _orders[orderId].escrow, SettleActor.Timeout);",
     "        Order storage o = _orders[orderId];\n        o.client = address(0);\n        _settle(orderId, _orders[orderId].escrow, SettleActor.Timeout);"),
    ("F7 credit to another order", "m", "if (fee > 0) _credit(orderId, _orders[orderId].feeRecipient,", "if (fee > 0) _credit(orderId, _orders[orderId + 1].feeRecipient,"),
    ("F8 spec clears the counter after the call", "s", "        timeoutSettle(orderId);\n        assert(modelCreditsOutsideParties == 0);",
     "        timeoutSettle(orderId);\n        modelCreditsOutsideParties = 0;\n        assert(modelCreditsOutsideParties == 0);"),
    ("F9 whole-order assignment in _settle", "m", ESCROW, "        _orders[orderId] = _orders[orderId + 1];\n" + ESCROW),
]


def main(scratch):
    scratch = pathlib.Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    model, spec, bad = MODEL.read_text(), SPEC.read_text(), 0
    for name, where, old, new in FAULTS:
        base = model if where == "m" else spec
        if base.count(old) != 1:
            print("%s: anchor not found once" % name)
            bad += 1
            continue
        (scratch / "model.sol").write_text(base.replace(old, new) if where == "m" else model)
        (scratch / "spec.sol").write_text(base.replace(old, new) if where == "s" else spec)
        p = subprocess.run([sys.executable, "-I", "TESTS/formal/check_settle_parties.py", str(scratch / "model.sol"), str(scratch / "spec.sol")],
                           capture_output=True, text=True)
        fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL")]
        print("%s: exit %d" % (name, p.returncode))
        for l in fails:
            print("    " + l)
        if p.returncode != 1:
            bad += 1
    print("caught %d of %d" % (len(FAULTS) - bad, len(FAULTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
