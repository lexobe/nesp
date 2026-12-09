#!/usr/bin/env python3
"""Fault injection for check_settle_parties.py: each fault is applied to a scratch copy of the model or the spec,
and the check must exit 1; the control (comments and whitespace only) must exit 0. F1 to F9 are the author's, B1 to
B8 are the bypasses the non-author review of PR #17 found against the pattern checks alone (each compiles with solc).
Usage: faults.py SCRATCH_DIR (run from the repository root)."""
import pathlib
import subprocess
import sys

MODEL = pathlib.Path("TESTS/formal/generated/NESPCoreModel.sol")
SPEC = pathlib.Path("TESTS/formal/DirectCreateSpec.sol")
ESCROW = "        uint256 escrowAtSettle = _orders[orderId].escrow;\n"
ST = "_orders[orderId].state = OrderState.Settled;\n"
PAY = "if (payout > 0) _credit(orderId, _orders[orderId].contractor,"
BAL = "        _balances[tokenAddr][to] += amount;\n"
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
    ("B1 tuple assignment rewrites contractor", "m", ST, ST + "        uint256 t1; (_orders[orderId].contractor, t1) = (msg.sender, 0);\n"),
    ("B2 parenthesised lvalue rewrites contractor", "m", ST, ST + "        (_orders[orderId].contractor) = msg.sender;\n"),
    ("B3 nested-bracket index rewrites contractor", "m", ST, ST + "        _orders[[orderId][0]].contractor = msg.sender;\n"),
    ("B4 file-level function with a storage parameter", "m", ST, ST + "        evilSet(_orders[orderId]);\n",
     "\nfunction evilSet(Order storage o) { o.contractor = address(1); }\n"),
    ("B5 tuple assignment of to inside _credit", "m", BAL, "        uint256 t2; (to, t2) = (msg.sender, 0);\n" + BAL),
    ("B6 tuple assignment clears the counter after the credits", "m", ESCROW,
     "        uint256 t3; (modelCreditsOutsideParties, t3) = (0, 0);\n" + ESCROW),
    ("B7 payout bypasses _credit and the recorder", "m", PAY,
     "if (payout > 0) _balances[_orders[orderId].tokenAddr][msg.sender] += payout; if (false) _credit(orderId, _orders[orderId].contractor,"),
    ("B8 parenthesised delete of the order", "m", ST, ST + "        delete (_orders[orderId]);\n"),
]
CONTROL = ("C0 comments and whitespace only (must pass)", "m", ST, ST + "        // a comment\n\n")


def main(scratch):
    scratch = pathlib.Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    model, spec, bad = MODEL.read_text(), SPEC.read_text(), 0
    for fault in FAULTS + [CONTROL]:
        name, where, old, new = fault[:4]
        tail = fault[4] if len(fault) > 4 else ""
        want = 0 if fault is CONTROL else 1
        base = model if where == "m" else spec
        if base.count(old) != 1:
            print("%s: anchor not found once" % name)
            bad += 1
            continue
        (scratch / "model.sol").write_text(base.replace(old, new) + tail if where == "m" else model)
        (scratch / "spec.sol").write_text(base.replace(old, new) if where == "s" else spec)
        p = subprocess.run([sys.executable, "-I", "TESTS/formal/check_settle_parties.py", str(scratch / "model.sol"), str(scratch / "spec.sol")],
                           capture_output=True, text=True)
        fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL")]
        print("%s: exit %d" % (name, p.returncode))
        for l in fails:
            print("    " + l)
        if p.returncode != want:
            bad += 1
            print("    UNEXPECTED: wanted exit %d" % want)
    print("%d of %d faults caught and the control passes" % (len(FAULTS) - bad, len(FAULTS)) if not bad else "%d unexpected results" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
