#!/usr/bin/env python3
"""Check #25 documentation against the compiled ABI offline."""
from pathlib import Path
import json
import re
import subprocess

if not __debug__:
    raise SystemExit("Python assertions must be enabled")


def read(p):
    return Path(p).read_text()


abi = json.loads(read("out/NESPCore.sol/NESPCore.json"))["abi"]


def sig(a):
    return a["name"] + "(" + ",".join(x["type"] for x in a["inputs"]) + ")"


funcs = {sig(a): a for a in abi if a["type"] == "function"}
events = {a["name"]: a for a in abi if a["type"] == "event"}
zh, en = map(read, ["SPEC/zh/whitepaper.md", "SPEC/en/whitepaper.md"])
spec = read("SPEC/zh/spec-full.md")
eip = read("EIP-DRAFT/eip-nesp.md")
examples = [read("EXAMPLES/" + lang + "/minimal-flow.md") for lang in ["zh", "en"]]
links = 0
for f in (
    "SPEC/zh/spec-full.md",
    "SPEC/zh/whitepaper.md",
    "SPEC/en/whitepaper.md",
    "SPEC/zh/game-theory.md",
    "EIP-DRAFT/eip-nesp.md",
    "EXAMPLES/README.md",
    "EXAMPLES/zh/minimal-flow.md",
    "EXAMPLES/en/minimal-flow.md",
    "BUILD.md",
    "README.md",
    "L10N/status.md",
    "nespay_spec.md",
):
    for m in re.findall(r"\]\(([^)]+)\)", read(f)):
        if m.startswith(("https://", "http://", "#")):
            continue
        assert (Path(f).parent / m.split("#")[0]).exists(), (f, m)
        links += 1
print("local links", links)
sigs = re.findall(r"\|`(\w+\(uint256.*?\))`\|", eip)
assert len(sigs) == 6 and set(sigs) <= funcs.keys(), sigs
assert not (
    {
        "settleWithSigs",
        "approveReceipt",
        "DOMAIN_SEPARATOR",
        "SETTLEMENT_TYPEHASH",
        "nonces",
        "topUp",
    }
    & {a["name"] for a in funcs.values()}
)
assert "AmountSettled" not in events
assert {k for k in funcs if k.startswith("cancelOrder(")} == {
    "cancelOrder(uint256,uint256)"
}
assert sig(events["Cancelled"]) == "Cancelled(uint256,address,uint8,uint256,bool)"
assert [x["indexed"] for x in events["Cancelled"]["inputs"]] == [
    True,
    False,
    False,
    False,
    False,
]
assert "FullRefund" not in read("CONTRACTS/core/Types.sol")
table = read("SPEC/commons/permissions-25.md")
assert len([r for r in table.splitlines() if r.startswith("|")]) == 18
diagram = read("SPEC/commons/state-25.md")
edges = {
    int(n)
    for n in re.findall(r"\bE(\d+)\b", diagram.split("```mermaid")[1].split("```")[0])
}
assert edges == set(range(1, 16)) - {5}
cancel_text = (
    "Cancelled(uint256 indexed orderId,address cancelledBy,"
    "OrderState previousState,uint256 refund,bool viaDecrease)"
)
print("EIP signatures", sigs)
exs = [re.findall(r"`(\w+)\((.*?)\)`", e) for e in examples]
assert exs[0] == exs[1] and exs[0]
for name, args in exs[0]:
    assert any(
        a["name"] == name and len(a["inputs"]) == len(args.split(","))
        for a in funcs.values()
    ), (
        name,
        args,
    )
print("examples, paired calls with ABI arity", len(exs[0]))
order = funcs["getOrder(uint256)"]["outputs"][0]["components"]
assert len(order) == 14
tuple_s = "(" + ", ".join(c["name"] for c in order) + ")"
rows = []
for paper in [spec, zh, en]:
    assert tuple_s in paper
    assert "../commons/permissions-25.md" in paper
    assert "../commons/state-25.md" in paper
    assert cancel_text in paper
    assert "cancelOrder(orderId,expectedE)" in paper
    rows.append({int(n) for n in re.findall(r"\bE(\d+)\b", paper) if n != "5"})
    assert edges <= rows[-1]
    for topic in (
        "BalanceCredited",
        "AmountAdjusted",
        "EscrowDeposited",
        "Settled",
        "Cancelled",
        "Forfeited",
    ):
        expected = (
            topic + "(" + ",".join(a["name"] for a in events[topic]["inputs"]) + ")"
        )
        assert (cancel_text if topic == "Cancelled" else expected) in paper, expected
    for item in (
        "Client=0",
        "Timeout=1",
        "Contractor=2",
        "Payout=0",
        "Refund=1",
        "Fee=2",
    ):
        assert item in paper
assert all(edges <= row for row in rows)
print(
    "spec/zh/en: one shared 16 x 8 table and 14 edges, "
    "two enums, six events, 14 order fields"
)
for lang, paper in [("zh", zh), ("en", en)]:
    old = subprocess.check_output(
        ["git", "show", f"7b1eb5b:SPEC/{lang}/whitepaper.md"], text=True
    )
    assert old.split("### 8.2")[1].split("\n", 1)[1].split("### 8.3")[0] in paper
print("CHG legacy records preserved")
assert Path(
    "EXAMPLES/settlement_typed_data.json"
).read_bytes() == subprocess.check_output(
    ["git", "show", "7b1eb5b:EXAMPLES/settlement_typed_data.json"]
)
print("legacy TypedData unchanged")
source = read("CONTRACTS/core/Types.sol")
for enum in ["BalanceKind", "SettleActor", "OrderState"]:
    vals = re.search("enum " + enum + r"\s*\{([^}]+)\}", source).group(1).split(",")
    for i, val in enumerate(vals):
        for paper in [zh, en]:
            assert val.strip() + "=" + str(i) in paper, (enum, val, paper[:10])
print("enum encodings checked against Types.sol")
for paper in [zh, en]:
    all_events = 0
    for name, ev in events.items():
        assert name in paper, name
        event_sig = name + "(" + ",".join(a["name"] for a in ev["inputs"]) + ")"
        assert (cancel_text if name == "Cancelled" else event_sig).replace(
            " ", ""
        ) in paper.replace(" ", ""), event_sig
        all_events += 1
    print("events with argument-name order checked", all_events)
for lang, paper in [("zh", zh), ("en", en)]:
    old = subprocess.check_output(
        ["git", "show", f"7b1eb5b:SPEC/{lang}/whitepaper.md"], text=True
    )
    src = old.split("### 6.4 ")[1].split("\n\n")[0]
    assert src in paper
    assert "GOV.2" in paper and "SLO_T(W)" in paper and "Δ_BASELINE(W)" in paper
print("§6.4 original registrar checks retained, SLO and GOV.2 references present")
