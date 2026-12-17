#!/usr/bin/env python3
"""Synchronize local-state proof bodies and report their compiler-AST storage footprint.

This guards the premises of the state-projection argument documented in README.md;
it is not itself an equivalence prover. Uses solc >=0.8.30 via SOLC, without a solver.
"""
import json
import hashlib
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "TESTS/formal"))
from extract_model import block_end

# Conservative integrity guard. Any semantic edit needs the projection argument
# and negative controls reviewed again before these fingerprints are updated.
PINS = {
    "TESTS/formal/generated/NESPCoreModel.sol": "1f2f4244ce64694ad54be1039f550855f802e3ea09483988e7c0b6f8e0822972",
    "TESTS/formal/generated/NESPCoreEscrowModel.sol": "b332e7628d0acddf0248b320b7f808a0a9cd3a5cb799343ad71376ade0e8cea4",
    "CONTRACTS/core/Types.sol": "900934f01dd45891d17f837a80804f789624eef15bb8b8e0cce44f3ef4e5665c",
    "CONTRACTS/interfaces/INESPEvents.sol": "853c31565cff1a76a02b6bd0e58b7ca40abbce41d70b3d4ef0ca9598130964c5",
    "TESTS/formal/LocalTimeoutSpec.sol": "55d2d596a6984f70a8655f0045a0861f90d458eed2cfbabc52df3a8601d9ebd6",
    "TESTS/formal/LocalForfeitSpec.sol": "632b3603e863c0c7577e88e1fd7328e0c1a2b62bd72ed47266851723eb6ec150",
}


def norm(text):
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    return " ".join(re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_$][A-Za-z0-9_$]*|\d+|>>=|<<=|==|!=|<=|>=|\+=|-=|\*=|/=|&&|\|\||=>|\+\+|--|[^\s]', text))


def unit(source, name):
    match = re.search(r"\bfunction " + name + r"\(", source)
    assert match, name + " not found"
    return source[match.start():block_end(source, match.start())]


def body(source, name):
    text = unit(source, name)
    return text[text.index("{") + 1:-1]


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def ast_nodes(path):
    process = subprocess.run([os.environ.get("SOLC", "solc"), "--base-path", str(ROOT), "--ast-compact-json", str(path)],
                             capture_output=True, text=True, check=True)
    nodes = {}
    for line in process.stdout.splitlines():
        if line.startswith("{"):
            tree = json.loads(line)
            nodes.update({node["id"]: node for node in walk(tree) if "id" in node})
    return nodes


def check_ast(path, entry, expected):
    nodes = ast_nodes(path)
    start = [n["id"] for n in nodes.values() if n.get("nodeType") == "FunctionDefinition" and n.get("name") == entry]
    assert len(start) == 1, "entry not unique"
    seen, todo, storage = set(), start, set()
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        for node in walk(nodes[key]):
            ref = node.get("referencedDeclaration")
            target = nodes.get(ref, {})
            if target.get("stateVariable"):
                storage.add(target["name"])
            if target.get("nodeType") in ("FunctionDefinition", "ModifierDefinition"):
                todo.append(ref)
            assert node.get("nodeType") != "InlineAssembly", "assembly requires a new projection review"
            if node.get("nodeType") == "FunctionCall":
                typ = node.get("expression", {}).get("typeDescriptions", {}).get("typeIdentifier", "")
                assert "t_function_external" not in typ, "external call requires a new projection review"
    assert storage == expected, "storage footprint changed: " + str(sorted(storage ^ expected))
    locked = [n for n in nodes.values() if n.get("stateVariable") and n.get("name") == "_locked"]
    assert len(locked) == 1 and locked[0].get("value", {}).get("value") == "1", "reentrancy lock initial value changed"
    if "ID" in expected:
        ids = [n for n in nodes.values() if n.get("stateVariable") and n.get("name") == "ID"]
        assert len(ids) == 1 and ids[0].get("value", {}).get("value") == "1", "order ID constant changed"
    print(entry + " AST storage footprint: " + ", ".join(sorted(storage)))


def check_repricing_frame(path):
    """Structural supplement to the unchanged-window CHC assertions on the pinned lifecycle model."""
    nodes = ast_nodes(path)
    source = path.read_bytes()
    tracked = {"_orders", "_granted"}
    for entry, expected in {
        "topUp": {"_orders[orderId].escrow", "_granted[orderId]"},
        "decreaseAmount": {"_orders[orderId].escrow", "_orders[orderId].state", "_granted[orderId]"},
    }.items():
        todo = [n["id"] for n in nodes.values() if n.get("nodeType") == "FunctionDefinition"
                and n.get("name") == entry]
        assert len(todo) == 1
        seen, writes = set(), set()
        while todo:
            ref = todo.pop()
            if ref in seen:
                continue
            seen.add(ref)
            for node in walk(nodes[ref]):
                kind = node.get("nodeType")
                assert kind != "InlineAssembly" and node.get("storageLocation") != "storage"
                if kind == "FunctionCall":
                    typ = node["expression"]["typeDescriptions"]["typeIdentifier"]
                    assert "t_function_external" not in typ
                target = nodes.get(node.get("referencedDeclaration"), {})
                if target.get("nodeType") in ("FunctionDefinition", "ModifierDefinition"):
                    todo.append(target["id"])
                if node.get("lValueRequested") and any(
                    child.get("nodeType") == "Identifier" and child.get("name") in tracked
                    for child in walk(node)
                ):
                    start, size, _ = map(int, node["src"].split(":"))
                    writes.add(source[start:start + size].decode())
        assert writes == expected, f"{entry}: review order writes {sorted(writes)}"
        print(entry + " AST order/grant write sites: " + ", ".join(sorted(writes)))


def main():
    if not __debug__: raise SystemExit("assertions disabled")
    for path, fingerprint in PINS.items():
        assert hashlib.sha256(norm((ROOT / path).read_text()).encode()).hexdigest() == fingerprint, "pinned source changed: " + path
    formal = ROOT / "TESTS/formal"
    check_repricing_frame(formal / "generated/NESPCoreModel.sol")
    original = (formal / "DirectCreateSpec.sol").read_text()
    local = (formal / "LocalTimeoutSpec.sol").read_text()
    assert norm(unit(local, "proveLocalTimeout").split("{", 1)[0]) == norm("""
        function proveLocalTimeout(uint256 orderId, Order calldata initial, uint256 clientBalance,
        uint256 contractorBalance, uint256 feeBalance, bool pausedBefore) external
    """), "D8 signature or modifiers changed"
    start = body(local, "proveLocalTimeout").index("_resetGhosts();")
    # Local projection still checks D8 and D8-prime. The full model additionally
    # checks exact state and revocation. Match the full body, including the addition.
    extended = body(local, "proveLocalTimeout")[start:] + """
        assert(!_granted[orderId] && _orders[orderId].state == OrderState.Settled);
    """
    assert norm(extended) == norm(body(original, "proveSettleCreditsOnlyPartiesViaTimeout")), "D8 proof body changed"
    assert norm(unit(local, "_resetGhosts")) == norm(unit(original, "_resetGhosts")), "ghost reset changed"
    expected_init = """
        _orders[orderId] = initial;
        _balances[initial.tokenAddr][initial.client] = clientBalance;
        _balances[initial.tokenAddr][initial.contractor] = contractorBalance;
        _balances[initial.tokenAddr][initial.feeRecipient] = feeBalance;
        paused = pausedBefore;
    """
    assert norm(body(local, "proveLocalTimeout")[:start]) == norm(expected_init), "D8 initializer changed"
    check_ast(formal / "LocalTimeoutSpec.sol", "proveLocalTimeout", {
        "_orders", "_granted", "_balances", "_locked", "paused", "modelDebitCount", "modelLastDebitFrom", "modelLastDebitAmount",
        "modelCreditCount", "modelLastCreditTo", "modelLastCreditAmount", "modelCreditsOutsideParties"})

    original = (formal / "EscrowLedgerSpec.sol").read_text()
    local = (formal / "LocalForfeitSpec.sol").read_text()
    assert norm(unit(local, "proveLocalForfeit").split("{", 1)[0]) == norm("""
        function proveLocalForfeit(Order calldata initial, address probe, uint256 nextId,
        uint256 tokenDonated, uint256 tokenLocked, uint256 probeDonated, uint256 probeLocked) external
    """), "P5 signature or modifiers changed"
    local_body = body(local, "proveLocalForfeit")
    start = local_body.index("(uint256 escrowBefore, bool expired) = _begin();")
    extended = local_body[start:].replace("timeoutForfeit(ID);", """timeoutForfeit(ID);
        assert(_order.state == OrderState.Forfeited && _order.escrow == 0 && !_granted[ID]);
        assert(expired && modelCredited == 0 && modelDonated + modelLocked == escrowBefore);""")
    assert norm(extended) == norm(body(original, "proveTimeoutForfeit")), "P5 proof body changed"
    expected_init = """
        _order = initial;
        nextOrderId = nextId;
        donationBalance[initial.tokenAddr] = tokenDonated;
        lockedForfeitBalance[initial.tokenAddr] = tokenLocked;
        donationBalance[probe] = probeDonated;
        lockedForfeitBalance[probe] = probeLocked;
    """
    assert norm(local_body[:start]) == norm(expected_init), "P5 initializer changed"
    for name in ("_closed", "_expiredDispute", "_unissuedIsEmpty", "_before", "_issuedHasPolicy", "_begin"):
        assert norm(unit(local, name)) == norm(unit(original, name)), name + " helper changed"
    check_ast(formal / "LocalForfeitSpec.sol", "proveLocalForfeit", {
        "_order", "_granted", "_locked", "nextOrderId", "ID", "donationBalance", "lockedForfeitBalance",
        "modelDeposited", "modelCredited", "modelDonated", "modelLocked", "modelPaidOut"})
    print("Both local bodies plus the exact #25 extensions and initializers match; projection justification remains a human argument.")


if __name__ == "__main__":
    main()
