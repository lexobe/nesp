#!/usr/bin/env python3
"""Generate a standalone inlining of the *existing* cancellation ledger proof.

This is a closed transformation of the pinned model, not a general Solidity
inliner. Only the listed calls with the listed, side-effect-free arguments
are supported. Everything else must match the separately checked AST trace.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FORMAL = ROOT / "TESTS/formal"
MODEL = FORMAL / "generated/NESPCoreEscrowModel.sol"
SPEC = FORMAL / "EscrowLedgerSpec.sol"
FRAME = FORMAL / "generated/CancelFrame.sol"
GROUP = "SpecLedgerCancelOrder"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compile_ast(path):
    command = [os.environ.get("SOLC", "solc"), "--base-path", ".", "--ast-compact-json"]
    if path.name == "NESPCore.sol":
        command.append("@openzeppelin/=lib/openzeppelin-contracts/")
    command.append(str(path.relative_to(ROOT)))
    result = subprocess.run(command, cwd=ROOT, check=True, capture_output=True)
    return {u["absolutePath"]: u for line in result.stdout.splitlines()
            if line.startswith(b"{") for u in [json.loads(line)]}


def walk(x):
    if isinstance(x, list):
        for v in x:
            yield from walk(v)
    if isinstance(x, dict):
        if "nodeType" in x:
            yield x
        for v in x.values():
            yield from walk(v)


def contract(units, path, name):
    unit = units[str(path.relative_to(ROOT))]
    (decl,) = [n for n in unit["nodes"] if n.get("name") == name and n["nodeType"] == "ContractDefinition"]
    return decl


def functions(decl):
    return {n["name"]: n for n in decl["nodes"] if n["nodeType"] in ("FunctionDefinition", "ModifierDefinition")}


def text(path, node):
    offset, length, _ = map(int, node["src"].split(":"))
    return path.read_bytes()[offset:offset + length].decode()


def contents(path, decl):
    return text(path, decl).split("{", 1)[1].rsplit("}", 1)[0]


def replace_once(s, old, new):
    require(s.count(old) == 1, "expected exactly one " + old)
    return s.replace(old, new)


def nested(s):
    return s.replace("\n", "\n    ")


def render():
    ast = compile_ast(SPEC)
    model = contract(ast, MODEL, "NESPCoreEscrowModel")
    harness = contract(ast, SPEC, "EscrowLedgerHarness")
    proof = contract(ast, SPEC, GROUP)
    fns = functions(model)

    def body(name):
        return text(MODEL, fns[name]["body"])[1:-1].strip()

    def expand(src, caller, callee, actuals, replacement):
        path = SPEC if caller == "proveCancelOrder" else MODEL
        owner = functions(proof)[caller] if path == SPEC else fns[caller]
        (call,) = [n for n in walk(owner["body"]) if n["nodeType"] == "FunctionCall"
                   and n["expression"].get("referencedDeclaration") == fns[callee]["id"]]
        require([text(path, a) for a in call["arguments"]] == actuals, "argument drift: " + callee)
        return replace_once(src, text(path, call) + ";", replacement)

    # The only non-void callee is a total, sequential first-match return.
    *guards, last = fns["_deadline"]["body"]["statements"]
    require(len(guards) == 3 and last["nodeType"] == "Return", "deadline return shape")
    cases = []
    for guard in guards:
        require(guard["nodeType"] == "IfStatement" and guard.get("falseBody") is None
                and guard["trueBody"]["nodeType"] == "Return", "deadline branch shape")
        cases.append("if (" + text(MODEL, guard["condition"]) + ") end = "
                     + text(MODEL, guard["trueBody"]["expression"]) + ";")
    cases.append("end = " + text(MODEL, last["expression"]) + ";")
    deadline = "uint256 end;\n        " + "\n        else ".join(cases)
    window = expand(body("_checkAmountWindow"), "_checkAmountWindow", "_deadline", ["orderId"], "END;")
    window = replace_once(window, "uint256 end = END;", deadline)

    # Identical parameter names pass through unchanged. Bind all other
    # arguments at their call sites, before any effects of the callee.
    credit = expand(body("_credit"), "_credit", "_modelRecordCredit",
                    ["orderId", "to", "amount"], body("_modelRecordCredit"))
    credit = ("address to = _order.client;\n        address tokenAddr = _order.tokenAddr;"
              "\n        BalanceKind kind = BalanceKind.Refund;\n        " + credit)
    cancel = expand(body("_cancel"), "_cancel", "_credit",
                    ["orderId", "_order.client", "_order.tokenAddr", "amount", "BalanceKind.Refund"],
                    nested(credit))
    cancel = "bool viaDecrease = false;\n        " + cancel
    entry = expand(body("cancelOrder"), "cancelOrder", "_checkAmountWindow", ["orderId"], nested(window))
    entry = expand(entry, "cancelOrder", "_cancel", ["orderId", "false"], cancel)
    (modifier,) = fns["cancelOrder"]["modifiers"]
    require(modifier["modifierName"]["referencedDeclaration"] == fns["nonReentrant"]["id"], "guard drift")
    (placeholder,) = [n for n in walk(fns["nonReentrant"]) if n["nodeType"] == "PlaceholderStatement"]
    guarded = replace_once(body("nonReentrant"), text(MODEL, placeholder) + ";", entry)
    block = "{\n            uint256 orderId = ID;\n            " + nested(guarded) + "\n        }"
    expanded = expand(contents(SPEC, proof), "proveCancelOrder", "cancelOrder", ["ID", "expectedE"], block)

    # Flatten the single inheritance chain so the modifier still uses its
    # original private lock. Keep all state, constructor, setters and helpers.
    header = MODEL.read_text().split("contract NESPCoreEscrowModel is")[0]
    header = header.replace("GENERATED by TESTS/formal/extract_model.py from CONTRACTS/core/NESPCore.sol.",
                            "GENERATED by TESTS/formal/cancel_frame.py from the pinned model and proof.")
    return (header + "contract " + GROUP + " is INESPEvents {" + contents(MODEL, model)
            + contents(SPEC, harness) + expanded + "}\n")


if __name__ == "__main__":
    require(sys.argv[1:] in ([], ["--check"]), "usage: cancel_frame.py [--check]")
    data = render().encode()
    if sys.argv[1:]:
        require(FRAME.read_bytes() == data, "stale cancellation unit")
    else:
        FRAME.write_bytes(data)
    print("Verified cancellation expansion" if sys.argv[1:] else "Wrote " + str(FRAME.relative_to(ROOT)))
