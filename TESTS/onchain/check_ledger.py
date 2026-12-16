#!/usr/bin/env python3
"""Rebuild the #25 allocation ledger from ordered core events. Run after forge build."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
helper = runpy.run_path(str(ROOT / ".claude/skills/verify-nesp/scripts/nespv"))


@dataclass
class Order:
    buyer: int
    seller: int
    token: int
    recipient: int
    bps: int
    policy: int = 1
    accepted: bool = False
    phase: int = 0
    anchor: int = 0
    due: int = 0
    review: int = 0
    dispute: int = 0

    def expiry(self):
        assert self.phase in (1, 2, 3)
        return self.anchor + (self.due, self.review, self.dispute)[self.phase - 1]

    granted: bool = False
    closed: bool = False
    escrow: int = 0
    received: int = 0
    credits: Counter = field(default_factory=Counter)
    forfeits: Counter = field(default_factory=Counter)


def decode(meta, log):
    topics = iter(log["topics"][1:])
    data = log["data"][2:]
    words = iter(data[i : i + 64] for i in range(0, len(data), 64))
    args = {
        arg["name"]: int(next(topics if arg["indexed"] else words), 16)
        for arg in meta["inputs"]
    }
    assert not list(topics) and not list(words)
    return meta["name"], args


def check(path, events):
    run = json.loads(path.read_text())
    assert (
        run["build"]["fingerprint"] == helper["source_fingerprint"]()
    ), "wrong ABI version"
    assert run["count"] == len(run["steps"])
    cores, orders = set(), {}
    outcomes = Counter()
    balances, donations, actors = Counter(), Counter(), Counter()
    adjustments = 0
    for raw in run["steps"]:
        step = json.loads(raw)
        if (
            step["kind"] == "create"
            and step["ok"]
            and step["artifact"] == helper["ARTIFACTS"]["NESPCore"]
        ):
            cores.add(step["to"].lower())
        assert step["ok"] or not step["logs"]
        # A deposit may also emit AmountAdjusted. Pair it in the same transaction.
        increases, pending, touched = {}, defaultdict(Counter), set()
        entries = defaultdict(list)
        expected = defaultdict(list)
        now = int(step["timestamp"])
        for log in step["logs"]:
            core = log["emitter"].lower()
            if core not in cores:
                continue
            name, a = decode(events[log["topics"][0].lower()], log)
            if name == "BalanceWithdrawn":
                wallet = core, a["tokenAddr"], a["to"]
                assert balances[wallet] == a["amount"] > 0
                balances[wallet] = 0
            if name == "DonationWithdrawn":
                pool = core, a["tokenAddr"]
                assert 0 < a["amount"] <= donations[pool]
                donations[pool] -= a["amount"]
            if "orderId" not in a:
                continue
            key = core, a["orderId"]
            touched.add(key)
            if name == "OrderCreated":
                assert key not in orders
                orders[key] = Order(
                    a["client"],
                    a["contractor"],
                    a["tokenAddr"],
                    a["feeRecipient"],
                    a["feeBps"],
                )
                assert 0 <= a["feeBps"] <= 10_000
                orders[key].due = a["dueSec"]
                orders[key].review = a["revSec"]
                orders[key].dispute = a["disSec"]
            o = orders[key]
            assert not o.closed, (step["label"], key)
            if name == "ContractorSet":
                assert not o.accepted and o.seller == a["previousContractor"]
                o.seller = a["newContractor"]
            elif name == "ForfeitPolicySet":
                assert not o.accepted and a["policy"] in (1, 2)
                o.policy = a["policy"]
            elif name == "Accepted":
                assert not o.accepted and o.seller and o.escrow == a["escrow"]
                o.accepted = True
                o.phase, o.anchor = 1, now
            elif name == "DueExtended":
                assert o.phase == 1 and now < o.expiry() and a["actor"] == o.buyer
                assert a["oldDueSec"] == o.due < a["newDueSec"]
                o.due = a["newDueSec"]
            elif name == "ReviewExtended":
                assert o.phase in (1, 2) and now < o.expiry() and a["actor"] == o.seller
                assert a["oldRevSec"] == o.review < a["newRevSec"]
                o.review = a["newRevSec"]
            elif name == "ReadyMarked":
                assert o.phase == 1 and now < o.expiry() and a["readyAt"] == now
                o.phase, o.anchor = 2, now
            elif name == "DisputeRaised":
                assert o.phase == 2 and now < o.expiry() and a["by"] == o.buyer
                o.phase, o.anchor = 3, now
            elif name == "EscrowDeposited":
                assert a["amount"] > 0 and a["via"] == 0
                if o.accepted:
                    assert key not in increases and a["from"] == o.buyer
                    increases[key] = o.escrow
                o.received += a["amount"]
                o.escrow += a["amount"]
                assert o.escrow == a["newEscrow"]
            elif name == "AmountAdjusted":
                adjustments += 1
                before, after = a["previousAmount"], a["newAmount"]
                assert o.accepted and now < o.expiry() and before != after
                o.granted = after > before
                if o.granted:
                    assert (
                        increases.pop(key) == before
                        and after == o.escrow
                        and a["actor"] == o.buyer
                    )
                else:
                    assert a["actor"] == o.seller and before == o.escrow
                    pending[key][1] += before - after
                    assert after > 0
                    expected[key].append((1, before - after))
                    o.escrow = after
            elif name == "BalanceCredited":
                kind, amount = a["kind"], a["amount"]
                assert amount > 0 and a["tokenAddr"] == o.token
                assert a["to"] == (o.seller, o.buyer, o.recipient)[kind]
                entries[key].append((kind, amount))
                balances[core, o.token, a["to"]] += amount
                o.credits[kind] += amount
                pending[key][kind] -= amount
            elif name in ("Settled", "Cancelled", "Forfeited"):
                if name == "Settled":
                    actor, gross = a["actor"], a["amountToSeller"]
                    assert (
                        o.accepted
                        and a["escrow"] == gross == o.escrow
                        and actor in range(3)
                    )
                    if actor == 1:
                        assert o.phase == 2 and now >= o.expiry()
                    elif actor == 2:
                        assert o.granted and now < o.expiry()
                    else:
                        assert o.phase == 1 or now < o.expiry()
                    outcomes["paid" if gross else "free"] += 1
                    fee = gross * o.bps // 10_000 if o.recipient else 0
                    expected[key].extend(
                        (kind, amount)
                        for kind, amount in ((0, gross - fee), (2, fee))
                        if amount
                    )
                    pending[key][0] += gross - fee
                    pending[key][2] += fee
                    actors[actor] += 1
                elif name == "Cancelled":
                    assert a["previousState"] == o.phase and a["refund"] == o.escrow
                    who = a["cancelledBy"]
                    assert who != 0 and who in (o.buyer, o.seller)
                    if who == o.buyer:
                        assert not o.phase or (o.phase == 1 and now >= o.expiry())
                    else:
                        assert o.phase in (0, 1) or now < o.expiry()
                    if a["viaDecrease"]:
                        assert (
                            who == o.seller
                            and o.escrow > 0
                            and o.accepted
                            and now < o.expiry()
                        )
                    outcomes[
                        "zero-cut"
                        if a["viaDecrease"]
                        else ("cancel" if o.escrow else "cancel-empty")
                    ] += 1
                    if o.escrow:
                        expected[key].append((1, o.escrow))
                    pending[key][1] += o.escrow
                else:
                    assert o.phase == 3 and now >= o.expiry()
                    outcomes["forfeit" if o.escrow else "forfeit-empty"] += 1
                    assert a["tokenAddr"] == o.token and a["amount"] == o.escrow
                    o.forfeits[o.policy] += o.escrow
                    if o.policy == 1:
                        donations[core, o.token] += o.escrow
                o.escrow, o.closed, o.granted = 0, True, False
        assert not increases, step["label"]
        for key in touched:
            o = orders[key]
            assert entries[key] == expected[key], (
                step["label"],
                entries[key],
                expected[key],
            )
            assert not any(pending[key].values()), (step["label"], pending[key])
            assert (
                o.received
                == o.escrow + sum(o.credits.values()) + sum(o.forfeits.values())
            ), key
    assert orders and adjustments
    print(
        path.name,
        "orders",
        len(orders),
        "adjustments",
        adjustments,
        "settlement actors",
        dict(actors),
        "outcomes",
        dict(outcomes),
    )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Python assertions must be enabled")
    tables = helper["build_abi_tables"]()["events"]
    paths = list(map(Path, sys.argv[1:])) or sorted(
        (ROOT / "TESTS/onchain/runs").glob("issue25/*.json")
    )
    if not paths:
        sys.exit("missing #25 replays")
    for path in paths:
        check(path, tables)
