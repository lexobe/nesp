#!/usr/bin/env python3
"""D8 by decomposition: approveReceipt and timeoutSettle credit only the order's client, contractor and feeRecipient.

D8 (TESTS/formal/README.md) is the assert modelCreditsOutsideParties == 0 in SpecApprovePayouts (line 231) and
SpecTimeoutPayouts (line 241) of DirectCreateSpec.sol. CHC proves it for approveReceipt at 600 s, but leaves it unknown
for timeoutSettle at every budget tried (up to 7200 s), and leaves unknown a lemma that calls _settle with no guard.
The fee arithmetic in _settle (a product and a division) is the likely cause. D8 does not depend on any amount, so
it is argued here in two parts that leave the arithmetic out:

  C  (CHC, TESTS/formal/SettlePartiesSpec.sol) From any state the env* setters reach, _credit(orderId, _orders[orderId].X, token,
     amount, kind) with X one of client, contractor, feeRecipient leaves modelCreditsOutsideParties at 0.
  S  (this script, on TESTS/formal/generated/NESPCoreModel.sol)
     S0 The code the argument was checked against is pinned. The functions and modifier reachable from the two
        entries must be exactly PINNED_MODEL, none of them virtual, the model file must have no file-level function,
        library or "using" directive, and the sha256 of their normalised text (comments dropped, whitespace
        collapsed), together with _resetGhosts and the two spec contracts, must equal PIN. Any edit, including ones
        the pattern checks below cannot parse (tuple assignments, parenthesised lvalues, calls into file-level
        functions), fails here until someone rereads the argument against the new code, reruns faults.py and lemma
        C, and updates PIN. S1 to S4 then say which part of the argument an edit touches.
     S1 modelCreditsOutsideParties is written only by "modelCreditsOutsideParties += 1;" in _modelRecordCredit,
        under exactly "to != _orders[orderId].client && to != _orders[orderId].contractor &&
        to != _orders[orderId].feeRecipient", and that condition reads only to and those three fields.
     S2 _modelRecordCredit is called only by _credit, as _modelRecordCredit(orderId, to, amount), with _credit's own
        parameters orderId and to, which _credit never assigns.
     S3 In every function and modifier reachable from the entry, every call of _credit passes orderId and
        _orders[orderId].client, .contractor or .feeRecipient as its first two arguments, every call of _settle
        passes orderId first, orderId is a parameter of each such function and is never assigned, and no reachable
        code writes a party field, assigns or deletes a whole _orders entry, or declares a storage pointer.
     S4 The spec functions reset the counter with _resetGhosts() (which sets it to 0), call the entry once, then
        assert it is 0, and write it nowhere else.

Why S and C give D8 (within the model). By S1 the counter changes only inside _modelRecordCredit, by S2 only through a _credit call, by
S3 every such call names a party field of the same order and nothing reachable changes a party field, so when
_modelRecordCredit compares to with the fields, it compares it with the values it was read from. C checks that step
under the SMTChecker's own storage semantics, from any party fields, token, amount and balances; the ghosts that
differ between two credits of one settlement (modelCreditCount, modelLastCreditTo, modelLastCreditAmount) are not
read by the condition (S1). So no call increments the counter, and the assert holds for every input and start
state of the model, whatever amounts _settle computes.

The last step, putting S and C together, is reasoning written here, not checked by a tool. D8 is defined by the
counter, so it only observes credits made through _credit: a payment that wrote _balances directly would not count
(the whole-function CHC assert would not see it either). The current reachable code pays only through _credit, and
S0 fails on any change to it.

Scope: the same model and abstractions as the CHC proofs (one external call model per MODEL comment, no reentrancy).
This is a check of code structure plus a CHC lemma, not a CHC proof of the whole function.

Usage: check_settle_parties.py [MODEL] [SPEC]        (print-pin: check_settle_parties.py --print-pin)
Exit 0 when every check passes, 1 otherwise.
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "TESTS" / "formal"))
from extract_model import block_end  # noqa: E402

MODEL = ROOT / "TESTS/formal/generated/NESPCoreModel.sol"
SPEC = ROOT / "TESTS/formal/DirectCreateSpec.sol"
ENTRIES = {"approveReceipt": "SpecApprovePayouts", "timeoutSettle": "SpecTimeoutPayouts"}
PINNED_MODEL = ("approveReceipt", "timeoutSettle", "nonReentrant", "_settle", "_credit", "_modelRecordCredit")
PIN = "0b0943da2c10a839ffb8e98de6952c56e7149693cc1c2c51f0a67564ede59c46"  # at fd772e2 (model) and the spec as of issue #13
COUNTER = "modelCreditsOutsideParties"
PARTIES = ("client", "contractor", "feeRecipient")
CONDITION = " && ".join("to != _orders[orderId].%s" % p for p in PARTIES)
ASSIGN = r"\s*(=(?!=)|\+=|-=|\*=|/=|%=|\|=|&=|\^=|<<=|>>=|\+\+|--)"
problems = []


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def units(src):
    """name -> (header, body) for every function and modifier at contract level."""
    out = {}
    for m in re.finditer(r"^    (function|modifier) (\w+)\s*\(", src, re.M):
        name = m.group(2)
        if name in out:
            problems.append("%s is declared twice (overloads are not handled)" % name)
        end = block_end(src, m.start())
        text = src[m.start():end]
        brace = text.index("{")
        out[name] = (text[:brace], text[brace:])
    return out


def calls(body, name):
    """Argument lists (top-level split) of every call name(...) in body."""
    out = []
    for m in re.finditer(r"\b%s\s*\(" % re.escape(name), body):
        i, depth, args, cur = m.end(), 1, [], ""
        while depth:
            c = body[i]
            if c in "([":
                depth += 1
            elif c in ")]":
                depth -= 1
            if depth == 1 and c == ",":
                args.append(norm(cur))
                cur = ""
            elif depth:
                cur += c
            i += 1
        args.append(norm(cur))
        out.append(args)
    return out


def params(header):
    inside = header[header.index("(") + 1:]
    depth, cur, out = 1, "", []
    for c in inside:
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                break
        if depth == 1 and c == ",":
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return [norm(p).split(" ")[-1] for p in out if norm(p)]


def assigned(body, var):
    return bool(re.search(r"\b%s\b%s" % (var, ASSIGN), body) or re.search(r"(\+\+|--)\s*%s\b" % var, body))


def pinned_text(fns, spec):
    """The normalised text that PIN covers, or None when a pinned unit is missing."""
    parts = []
    for name in PINNED_MODEL:
        if name not in fns:
            return None
        parts.append("model %s: %s" % (name, norm("".join(fns[name]))))
    reset = re.search(r"    function _resetGhosts\(\)", spec)
    if not reset:
        return None
    parts.append("spec _resetGhosts: " + norm(spec[reset.start():block_end(spec, reset.start())]))
    for contract in ENTRIES.values():
        m = re.search(r"^contract %s\b" % contract, spec, re.M)
        if not m:
            return None
        parts.append("spec %s: %s" % (contract, norm(spec[m.start():block_end(spec, m.start())])))
    return "\n".join(parts)


def reachable(fns, edges, entry):
    seen, todo = set(), [entry]
    while todo:
        f = todo.pop()
        if f not in seen:
            seen.add(f)
            todo.extend(edges[f])
    return seen


def main(argv):
    model = strip_comments((pathlib.Path(argv[0]) if argv else MODEL).read_text())
    spec = strip_comments((pathlib.Path(argv[1]) if len(argv) > 1 else SPEC).read_text())
    fns = units(model)
    names = set(fns)
    edges = {}
    for name, (header, body) in fns.items():
        called = {c for c in re.findall(r"\b(\w+)\s*\(", body) if c in names and c != name}
        called |= {c for c in re.findall(r"\b(\w+)\b", header.split(")", 1)[-1]) if c in names}
        edges[name] = called

    # S0
    s0 = []
    if re.search(r"^(function|library)\b", model, re.M) or re.search(r"\busing\b[^;]*\bfor\b", model):
        s0.append("S0: the model declares a file-level function, a library or a using-for directive")
    reach = set()
    for entry in ENTRIES:
        if entry in fns:
            reach |= reachable(fns, edges, entry)
    if reach != set(PINNED_MODEL):
        s0.append("S0: the entries reach %s, pinned %s" % (sorted(reach), sorted(PINNED_MODEL)))
    virtual = [n for n in PINNED_MODEL if n in fns and re.search(r"\bvirtual\b", fns[n][0])]
    if virtual:
        s0.append("S0: pinned units are virtual (could be overridden): %s" % virtual)
    text = pinned_text(fns, spec)
    digest = hashlib.sha256(text.encode()).hexdigest() if text is not None else "missing unit"
    if digest != PIN:
        s0.append("S0: pinned code changed (sha256 %s, pinned %s): reread the argument against the new code, rerun "
                  "faults.py and lemma C, then update PIN" % (digest, PIN))
    problems.extend(s0)
    if not s0:
        print("ok    S0 reachable code is exactly %s and matches PIN %s" % (", ".join(PINNED_MODEL), PIN[:12]))

    # S1
    writers = [n for n, (h, b) in fns.items() if assigned(b, COUNTER) or re.search(r"\bdelete\s+%s\b" % COUNTER, b)]
    if writers != ["_modelRecordCredit"]:
        problems.append("S1: %s is written by %s, expected only _modelRecordCredit" % (COUNTER, writers))
    rec = fns.get("_modelRecordCredit")
    if rec:
        body = norm(rec[1])
        want = norm("if (%s) { %s += 1; }" % (CONDITION, COUNTER))
        if body.count(COUNTER) != 1 or want not in body:
            problems.append("S1: _modelRecordCredit does not increment %s exactly once under the party condition" % COUNTER)
        if params(rec[0])[:2] != ["orderId", "to"] or assigned(rec[1], "to") or assigned(rec[1], "orderId"):
            problems.append("S1: _modelRecordCredit must take (orderId, to, ...) and never assign them")
    else:
        problems.append("S1: _modelRecordCredit not found")
    if not problems:
        print("ok    S1 %s is written only in _modelRecordCredit, under the party condition" % COUNTER)

    # S2
    callers = sorted(n for n, (h, b) in fns.items() if calls(b, "_modelRecordCredit"))
    cr = fns.get("_credit")
    s2 = []
    if callers != ["_credit"]:
        s2.append("S2: _modelRecordCredit is called by %s, expected only _credit" % callers)
    if not cr:
        s2.append("S2: _credit not found")
    else:
        if params(cr[0])[:2] != ["orderId", "to"]:
            s2.append("S2: _credit must take (orderId, to, ...)")
        if calls(cr[1], "_modelRecordCredit") != [["orderId", "to", "amount"]]:
            s2.append("S2: _credit must call _modelRecordCredit(orderId, to, amount) exactly once")
        if assigned(cr[1], "to") or assigned(cr[1], "orderId"):
            s2.append("S2: _credit assigns to or orderId")
    problems.extend(s2)
    if not s2:
        print("ok    S2 only _credit calls _modelRecordCredit, passing its own orderId and to")

    # S3
    party_field = re.compile(r"^_orders\[orderId\]\.(%s)$" % "|".join(PARTIES))
    for entry in ENTRIES:
        if entry not in fns:
            problems.append("S3: entry %s not found" % entry)
            continue
        seen = reachable(fns, edges, entry)
        bad = []
        for f in sorted(seen):
            header, body = fns[f]
            if re.search(r"\bstorage\b", body) or re.search(r"\bassembly\b", body):
                bad.append("%s declares a storage pointer or uses assembly" % f)
            if re.search(r"_orders\s*\[[^\]]*\]\s*\.\s*(%s)\b%s" % ("|".join(PARTIES), ASSIGN), body):
                bad.append("%s writes a party field" % f)
            if re.search(r"_orders\s*\[[^\]]*\]%s" % ASSIGN, body) or re.search(r"\bdelete\s+_orders\b", body):
                bad.append("%s assigns or deletes a whole order" % f)
            used = calls(body, "_credit") if f != "_credit" else []
            settles = calls(body, "_settle") if f != "_settle" else []
            if used or settles:
                if "orderId" not in params(header) or assigned(body, "orderId"):
                    bad.append("%s calls _credit or _settle without an unassigned parameter orderId" % f)
            for args in used:
                if len(args) < 2 or args[0] != "orderId" or not party_field.match(args[1]):
                    bad.append("%s calls _credit(%s)" % (f, ", ".join(args)))
            for args in settles:
                if not args or args[0] != "orderId":
                    bad.append("%s calls _settle(%s)" % (f, ", ".join(args)))
        if bad:
            problems.extend("S3: %s: %s" % (entry, b) for b in bad)
        else:
            print("ok    S3 %-15s reaches %s; every credit goes to a party field of the order, none is written"
                  % (entry, ", ".join(sorted(seen - {entry}))))

    # S4
    reset = re.search(r"function _resetGhosts\(\)[^{]*", spec)
    if not reset or not re.search(r"\b%s\s*=\s*0\s*;" % COUNTER, spec[reset.end():block_end(spec, reset.end())]):
        problems.append("S4: _resetGhosts() does not set %s = 0" % COUNTER)
    for entry, contract in ENTRIES.items():
        m = re.search(r"^contract %s\b" % contract, spec, re.M)
        if not m:
            problems.append("S4: contract %s not found" % contract)
            continue
        text = spec[m.start():block_end(spec, m.start())]
        fn = re.search(r"function (\w+)\(uint256 orderId\) external \{", text)
        body = norm(text[fn.end():]) if fn else ""
        want = norm("_resetGhosts(); %s(orderId); assert(%s == 0);" % (entry, COUNTER))
        if not body.startswith(want) or assigned(text, COUNTER):
            problems.append("S4: %s does not reset, call %s once and assert %s == 0 first" % (contract, entry, COUNTER))
        else:
            print("ok    S4 %s.%s resets the counter, calls %s, asserts it is 0" % (contract, fn.group(1), entry))

    for p in problems:
        print("FAIL  " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--print-pin"]:
        t = pinned_text(units(strip_comments(MODEL.read_text())), strip_comments(SPEC.read_text()))
        print(hashlib.sha256(t.encode()).hexdigest() if t is not None else "missing unit")
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
