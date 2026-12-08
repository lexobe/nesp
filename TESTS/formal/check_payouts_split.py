#!/usr/bin/env python3
"""Check that the payout proofs in TESTS/formal/DirectCreateSpec.sol are an exact split of the pre-#8
SpecForPayouts contract (TESTS/formal/CreateOrderForSpec.sol at BASE; issue #9 renamed the file and the contracts).

Before issue #8, SpecForPayouts held two proofs:
  proveCancelRefundsClient(uint256 orderId)
  proveSettleCreditsOnlyParties(uint256 orderId, bool viaTimeout)
      _resetGhosts(); if (viaTimeout) timeoutSettle(orderId); else approveReceipt(orderId); assert...; assert...;
The CHC engine left two of their assertions unknown. Issue #8 runs each entry point from its own contract:
  SpecCancelPayouts.proveCancelRefundsClient(orderId)                    == the original, verbatim
  SpecApprovePayouts.proveSettleCreditsOnlyPartiesViaApprove(orderId)    == the original with viaTimeout = false
  SpecTimeoutPayouts.proveSettleCreditsOnlyPartiesViaTimeout(orderId)    == the original with viaTimeout = true
This script derives the two settle bodies from the original text by evaluating the if statement for each value
of viaTimeout, and requires the new bodies to equal them token for token. It also requires that each new
contract inherits AnyStateHarness, that its function has the original parameters minus viaTimeout, the same
visibility and no modifiers, and that AnyStateHarness only gained env* setters (which widen the start states).
So every assertion, reset and call is kept, no precondition is added, and the two settle functions together
take exactly the original inputs {(orderId, false)} and {(orderId, true)}.

Usage: check_payouts_split.py [BASE]   (BASE: commit holding the pre-split file, default 307292f)
Exit 0 when the split matches, 1 otherwise.
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OLD_SPEC = "TESTS/formal/CreateOrderForSpec.sol"
SPEC = "TESTS/formal/DirectCreateSpec.sol"


def block(text, start):
    i = text.index("{", start)
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[start:j + 1]
    raise SystemExit("unbalanced braces")


def contract(text, name):
    m = re.search(r"^(abstract )?contract " + name + r"\b[^{]*", text, re.M)
    if not m:
        raise SystemExit("contract not found: " + name)
    return block(text, m.start())


def function(text, name):
    m = re.search(r"function " + name + r"\(", text)
    if not m:
        raise SystemExit("function not found: " + name)
    whole = block(text, m.start())
    head, body = whole[: whole.index("{")], whole[whole.index("{") + 1: -1]
    return head, body


def tokens(s):
    s = re.sub(r"//[^\n]*", "", s)
    return re.findall(r"[A-Za-z_]\w*|\d+|==|!=|<=|>=|&&|\|\||\S", s)


def params(head):
    inner = head[head.index("(") + 1: head.rindex(")")]
    return [p.split()[-1] for p in inner.split(",") if p.strip()], head[head.rindex(")") + 1:].split()


def specialise(body, via_timeout):
    m = re.search(r"if \(viaTimeout\) (timeoutSettle\(orderId\));\s*else (approveReceipt\(orderId\));", body)
    if not m:
        raise SystemExit("original proveSettleCreditsOnlyParties no longer has the expected if/else")
    chosen = m.group(1) if via_timeout else m.group(2)
    return body[: m.start()] + chosen + ";" + body[m.end():]


def setters(harness):
    return set(re.findall(r"function (\w+)\(", harness))


def main(argv):
    base = argv[0] if argv else "307292f"
    old = subprocess.run(["git", "show", "%s:%s" % (base, OLD_SPEC)], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    new = (ROOT / SPEC).read_text()
    old_payouts = contract(old, "SpecForPayouts")
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        print(("ok    " if cond else "FAIL  ") + label + (("  " + detail) if detail and not cond else ""))
        ok &= cond

    # AnyStateHarness: the new one may only add env* setters
    old_h, new_h = contract(old, "AnyStateHarness"), contract(new, "AnyStateHarness")
    added = setters(new_h) - setters(old_h)
    check("AnyStateHarness keeps every original function", setters(old_h) <= setters(new_h))
    check("AnyStateHarness only adds env* setters: %s" % sorted(added), all(a.startswith("envSet") for a in added))
    for name in setters(old_h):
        check("AnyStateHarness.%s unchanged" % name, tokens(function(old_h, name)[1]) == tokens(function(new_h, name)[1]))

    cases = [
        ("SpecCancelPayouts", "proveCancelRefundsClient", "proveCancelRefundsClient", None),
        ("SpecApprovePayouts", "proveSettleCreditsOnlyPartiesViaApprove", "proveSettleCreditsOnlyParties", False),
        ("SpecTimeoutPayouts", "proveSettleCreditsOnlyPartiesViaTimeout", "proveSettleCreditsOnlyParties", True),
    ]
    for cname, fname, oname, via in cases:
        c = contract(new, cname)
        check("%s inherits AnyStateHarness and nothing else" % cname, re.match(r"contract %s is AnyStateHarness\s*\{" % cname, c) is not None)
        check("%s declares exactly one function" % cname, len(re.findall(r"\bfunction\b", c)) == 1)
        ohead, obody = function(old_payouts, oname)
        nhead, nbody = function(c, fname)
        oparams, omods = params(ohead)
        nparams, nmods = params(nhead)
        want_params = [p for p in oparams if p != "viaTimeout"]
        check("%s.%s parameters %s" % (cname, fname, nparams), nparams == want_params)
        check("%s.%s visibility/modifiers %s" % (cname, fname, nmods), nmods == omods)
        want = obody if via is None else specialise(obody, via)
        same = tokens(want) == tokens(nbody)
        check("%s.%s body == original%s" % (cname, fname, "" if via is None else " with viaTimeout = %s" % str(via).lower()), same,
              "want %r got %r" % (" ".join(tokens(want)), " ".join(tokens(nbody))))
        check("%s.%s adds no require" % (cname, fname), tokens(nbody).count("require") == tokens(want).count("require"))
        print("      asserts kept: %d" % tokens(nbody).count("assert"))

    check("SpecForPayouts is gone (no duplicate proofs)", re.search(r"^contract SpecForPayouts\b", new, re.M) is None)
    print("input union: viaTimeout in {false, true} -> ViaApprove (false) + ViaTimeout (true); orderId, sender, value, time and start state free in both")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
