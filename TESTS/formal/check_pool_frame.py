#!/usr/bin/env python3
"""Pool frame of the escrow-ledger model: no entry other than timeoutForfeit and withdrawDonation can change a pool.

For the entries in ENTRIES, two asserts of their SpecLedger contracts in TESTS/formal/EscrowLedgerSpec.sol say:
  P4  _order.forfeitPolicy == Lock ? modelDonated == 0 : modelLocked == 0
  P5  donationBalance[probe] and lockedForfeitBalance[probe] are unchanged, for every token probe.
The CHC engine leaves some of these unknown even at 600 s per query (the frame of a mapping through a large
function summary). This script proves them another way, on the same model.

In TESTS/formal/generated/NESPCoreEscrowModel.sol every external call of NESPCore (ERC-20 transfers, the fee
validator and ETH sends) is replaced by an internal MODEL function, so a call to an entry runs
exactly the functions and modifiers reachable from it through internal calls. The script builds that call graph
and requires that no function or modifier reachable from an entry
  - assigns, increments, decrements or deletes donationBalance[...], lockedForfeitBalance[...], modelDonated or
    modelLocked,
  - names donationBalance or lockedForfeitBalance other than as name[...] (a storage alias could write through it),
  - contains inline assembly.
It also requires that _begin() in the spec sets modelDonated and modelLocked to 0, and that no prove* function of
the covered contracts writes those four names. Then, for every input and start state, the pools are unchanged and
both ghost totals stay 0 after the entry, which is P5 and P4.

Scope: the same model and the same abstractions as the CHC proofs (one order slot, no reentrancy, external calls
replaced as listed in the model header). It says nothing about timeoutForfeit and withdrawDonation, which do write
the pools; their asserts are left to CHC.

Usage: check_pool_frame.py [MODEL] [SPEC]
Exit 0 when every entry passes, 1 otherwise.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "TESTS" / "formal"))
from extract_model import block_end  # noqa: E402

MODEL = ROOT / "TESTS/formal/generated/NESPCoreEscrowModel.sol"
SPEC = ROOT / "TESTS/formal/EscrowLedgerSpec.sol"
ENTRIES = {
    "createOrder": "SpecLedgerCreateOrder",
    "createAndDeposit": "SpecLedgerCreateAndDeposit",
    "depositEscrow": "SpecLedgerDepositEscrow",
    "acceptOrder": "SpecLedgerAcceptOrder",
    "markReady": "SpecLedgerMarkReady",
    "raiseDispute": "SpecLedgerRaiseDispute",
    "extendDue": "SpecLedgerExtendDue",
    "extendReview": "SpecLedgerExtendReview",
    "settle": "SpecLedgerApproveReceipt",
    "timeoutSettle": "SpecLedgerTimeoutSettle",
    "topUp": "SpecLedgerTopUp",
    "decreaseAmount": "SpecLedgerDecrease",
    "cancelOrder": "SpecLedgerCancelOrder",
    "setForfeitPolicy": "SpecLedgerSetForfeitPolicy",
    "setContractor": "SpecLedgerSetContractor",
}
POOLS = ("donationBalance", "lockedForfeitBalance")
GHOSTS = ("modelDonated", "modelLocked")
ASSIGN = re.compile(r"\s*(=(?!=)|\+=|-=|\*=|/=|%=|\|=|&=|\^=|<<=|>>=|\+\+|--)")
problems = []


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def bracket_end(text, i):
    """Index just past the ']' that closes the '[' at text[i]."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "[":
            depth += 1
        elif text[j] == "]":
            depth -= 1
            if depth == 0:
                return j + 1
    raise ValueError("unbalanced brackets")


def writes(body):
    """The tracked names this body writes, and any reason it cannot be read as a plain body."""
    found, bad = set(), []
    if re.search(r"\bassembly\b", body):
        bad.append("inline assembly")
    for name in POOLS + GHOSTS:
        for m in re.finditer(r"\b%s\b" % name, body):
            before = body[:m.start()].rstrip()
            if before.endswith("++") or before.endswith("--") or re.search(r"\bdelete\s*$", before):
                found.add(name)
            end = m.end()
            if name in POOLS:
                k = end
                while k < len(body) and body[k].isspace():
                    k += 1
                if k >= len(body) or body[k] != "[":
                    bad.append("%s used without an index (possible storage alias)" % name)
                    continue
                end = bracket_end(body, k)
            if ASSIGN.match(body, end):
                found.add(name)
    return found, bad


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


def main(argv):
    model_path = pathlib.Path(argv[0]) if argv else MODEL
    spec_path = pathlib.Path(argv[1]) if len(argv) > 1 else SPEC
    model = strip_comments(model_path.read_text())
    spec = strip_comments(spec_path.read_text())
    fns = units(model)
    names = set(fns)

    edges = {}
    for name, (header, body) in fns.items():
        called = {c for c in re.findall(r"\b(\w+)\s*\(", body) if c in names and c != name}
        called |= {c for c in re.findall(r"\b(\w+)\b", header.split(")", 1)[-1]) if c in names}
        edges[name] = called

    writers = {}
    for name, (header, body) in fns.items():
        found, bad = writes(body)
        if found:
            writers[name] = found
        for b in bad:
            problems.append("%s: %s" % (name, b))
    print("writers in the model: " + ", ".join("%s (%s)" % (n, ", ".join(sorted(v))) for n, v in sorted(writers.items())))

    for entry, contract in ENTRIES.items():
        if entry not in fns:
            problems.append("entry %s not found in the model" % entry)
            continue
        seen, todo = set(), [entry]
        while todo:
            f = todo.pop()
            if f not in seen:
                seen.add(f)
                todo.extend(edges[f])
        hit = sorted((f, sorted(writers[f])) for f in seen if f in writers)
        if hit:
            problems.append("%s reaches writers %s" % (entry, hit))
        else:
            print("ok    %-17s reaches %2d functions, none writes a pool or a ghost total  (P4, P5 of %s)" % (entry, len(seen), contract))

    begin = re.search(r"function _begin\(\)[^{]*", spec)
    if not begin:
        problems.append("spec: _begin() not found")
    else:
        body = spec[begin.end():block_end(spec, begin.end())]
        for g in GHOSTS:
            if not re.search(r"\b%s\s*=\s*0\s*;" % g, body):
                problems.append("spec: _begin() does not set %s = 0" % g)
        if not problems:
            print("ok    _begin() sets modelDonated and modelLocked to 0")
    for contract in ENTRIES.values():
        m = re.search(r"^contract %s\b" % contract, spec, re.M)
        if not m:
            problems.append("spec: contract %s not found" % contract)
            continue
        found, bad = writes(spec[m.start():block_end(spec, m.start())])
        if found or bad:
            problems.append("spec: %s writes %s %s" % (contract, sorted(found), bad))
    if not any(p.startswith("spec: ") for p in problems):
        print("ok    no covered prove* function writes a pool or a ghost total")

    for p in problems:
        print("FAIL  " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
