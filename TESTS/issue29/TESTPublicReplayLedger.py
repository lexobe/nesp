#!/usr/bin/env python3
"""TEST Base Sepolia offline ledger. Run after an optimized Forge build.

Recompute expected events from direct calldata, then compare each logged field,
query result, asset total and order allocation. Reverted steps are checked by
the separate EVM replay and cannot contribute entries here. The input is a
snapshot, not independent evidence of finality or the identity of a signer.
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

CORE = "CONTRACTS/issue29/TESTNESP29.sol:TESTNESP29"
TOKEN = "CONTRACTS/mocks/MockERC20.sol:MockERC20"
VALIDATOR = "CONTRACTS/issue29/TESTFixedFeeValidator.sol:TESTFixedFeeValidator"
CHAIN = 84532


def require(condition, message):
    if not condition:
        raise ValueError(message)


def addr(n):
    return f"0x{n:040x}"


def words(data):
    require(re.fullmatch(r"0x([0-9a-fA-F]{64})*", data), "invalid ABI words")
    return [int(data[i : i + 64], 16) for i in range(2, len(data), 64)]


def keccak(text):
    return subprocess.check_output(["cast", "keccak", text], text=True).strip().lower()


def topics(abi):
    result = {}
    for item in abi:
        if item["type"] == "event":
            fields = item["inputs"]
            sig = item["name"] + "(" + ",".join(i["type"] for i in fields) + ")"
            result[keccak(sig)] = item["name"], fields
    return result


def decode(event_map, log):
    name, fields = event_map[log["topics"][0].lower()]
    indexed = [words(t)[0] for t in log["topics"][1:]]
    data = words(log["data"])
    args = [(indexed if i["indexed"] else data).pop(0) for i in fields]
    require(not indexed and not data, "trailing event fields")
    return (name, *args)


@dataclass
class Order:
    buyer: int
    seller: int
    price: int
    due: int
    review: int
    dispute: int
    recipient: int
    bps: int
    asset: int
    quote: int
    max_due: int
    max_review: int
    choice: int = 0
    stage: int = 0
    e: int = 0
    q: int = 0
    start: int = 0
    ready: int = 0
    raised: int = 0
    release: int = 0
    policy: int = 1
    grant: bool = False
    entries: Counter = field(default_factory=Counter)
    terminal: tuple = ()

    def __post_init__(self):
        self.due = self.due or 86400
        self.review = self.review or 86400
        self.dispute = self.dispute or 604800
        self.choice = self.review
        self.max_due = self.max_due or self.due
        self.max_review = self.max_review or self.review
        require(
            self.max_due >= self.due
            and self.max_review >= self.review
            and self.bps <= 10000
            and self.buyer != self.seller,
            "bad terms",
        )

    def snapshot(self):
        return [
            self.buyer,
            self.seller,
            self.price,
            self.stage,
            self.due,
            self.review,
            self.e,
            self.start,
            self.ready,
            self.raised,
            self.dispute,
            self.recipient,
            self.bps,
            self.policy,
            self.asset,
            self.quote,
            self.q,
            self.max_due,
            self.max_review,
            self.choice,
            self.release,
        ]

    def deadline(self):
        return {
            1: self.start + self.due,
            2: self.ready + self.review,
            3: self.raised + self.dispute,
            7: self.release,
        }.get(self.stage, 0)

    def phase(self, now):
        if now < self.deadline():
            return self.stage
        return {
            1: 9 if now < self.deadline() + self.choice else 10,
            2: 11,
            3: 12,
            7: 13,
        }.get(self.stage, self.stage)

    def check(self):
        c = self.entries
        require(
            c["price_in"] == self.e + c["refund"] + c["net"] + c["fee"] + c["price_pool"],
            "price allocation",
        )
        require(c["bond_in"] == self.q + c["bond_back"] + c["bond_pool"], "bond allocation")
        if self.terminal:
            require(self.e == self.q == 0 and not self.grant, "terminal liability")


class Ledger:
    def __init__(self, address, governor):
        self.address = address
        self.orders = {}
        self.state = dict(
            governance=governor,
            pendingGovernance=0,
            paused=0,
            pendingPause=0,
            pauseEta=0,
            feeValidator=0,
            nextOrderId=1,
        )
        self.credit = Counter()
        self.donations = Counter()
        self.locked = Counter()
        self.surplus = Counter()
        self.held = Counter()
        self.flows = Counter()

    def digest(self, oid):
        data = [CHAIN, self.address, oid, *self.orders[oid].snapshot()]
        return int(keccak("0x" + "".join(f"{word:064x}" for word in data)), 16)

    def view(self, method, args, now):
        if method in self.state:
            return [self.state[method]]
        if method == "withdrawableOf":
            return [self.credit[tuple(args)]]
        if method == "donationBalance":
            return [self.donations[args[0]]]
        if method == "lockedForfeitBalance":
            return [self.locked[args[0]]]
        if method in ("DONATE", "LOCK", "PAUSE_DELAY"):
            return [{"DONATE": 1, "LOCK": 2, "PAUSE_DELAY": 86400}[method]]
        (oid,) = args
        if method == "getOrder":
            return self.orders[oid].snapshot() if oid in self.orders else [0] * 21
        if method == "termsHash":
            return [self.digest(oid)]
        if method == "phaseOf":
            return [self.orders[oid].phase(now)]
        require(method == "contractorCanSettle", "unexpected read " + method)
        return [int(oid in self.orders and self.orders[oid].grant and now < self.orders[oid].deadline())]

    def check(self):
        liabilities = self.donations + self.locked + self.surplus
        for order in self.orders.values():
            order.check()
            liabilities[order.price] += order.e
            liabilities[order.asset] += order.q
        for (asset, _), amount in self.credit.items():
            liabilities[asset] += amount
        require(liabilities == self.held, "core custody mismatch")

    def call(self, method, args, actor, now, step):
        s = self.state
        gov = s["governance"]
        self.events = []
        self.transfers = []
        self.value = 0
        self.actor = actor
        emit = self.events.append
        if method in (
            "withdrawDonation",
            "setGovernance",
            "setFeeValidator",
            "schedulePause",
            "cancelPause",
        ):
            require(actor == gov, "governance authority")
        if method == "withdraw":
            (asset,) = args
            amount = self.credit[asset, actor]
            require(amount > 0, "empty credit")
            self.credit[asset, actor] = 0
            self.pay(asset, actor, amount)
            emit(("BalanceWithdrawn", actor, asset, amount))
        elif method == "withdrawDonation":
            asset, to, amount = args
            require(0 < amount <= self.donations[asset], "donation amount")
            self.donations[asset] -= amount
            self.pay(asset, to, amount)
            emit(("DonationWithdrawn", asset, to, amount, actor))
        elif method == "setFeeValidator":
            emit(("FeeValidatorUpdated", s["feeValidator"], args[0]))
            s["feeValidator"] = args[0]
        elif method == "setGovernance":
            require(args[0], "empty nominee")
            s["pendingGovernance"] = args[0]
            emit(("GovernanceTransferStarted", gov, args[0]))
        elif method == "acceptGovernance":
            require(actor == s["pendingGovernance"], "governance nominee")
            s.update(governance=actor, pendingGovernance=0)
            emit(("GovernanceTransferred", gov, actor))
        elif method == "schedulePause":
            s.update(pendingPause=args[0], pauseEta=now + 86400)
            emit(("PauseScheduled", args[0], now + 86400, actor))
        elif method == "cancelPause":
            s.update(pendingPause=0, pauseEta=0)
            emit(("PauseCancelled", actor))
        elif method == "executePause":
            require(0 < s["pauseEta"] <= now, "pause ETA")
            s.update(paused=s["pendingPause"], pendingPause=0, pauseEta=0)
            emit(("PauseExecuted", s["paused"], actor))
        elif method == "receive":
            amount = int(step["value"])
            self.take(0, amount)
            self.surplus[0] += amount
        elif method in ("createOrder", "createAndDeposit"):
            require(not s["paused"], "paused")
            p, seller, d, r, w, recipient, bps, g, q, dmax, rmax = args[:11]
            oid = s["nextOrderId"]
            s["nextOrderId"] += 1
            self.orders[oid] = Order(actor, seller, p, d, r, w, recipient, bps, g, q, dmax, rmax)
            emit(("OrderCreated", oid, actor, self.digest(oid)))
            emit(("ForfeitPolicySet", oid, 1))
            if method == "createAndDeposit":
                self.change("depositEscrow", [oid, args[11]], now, step)
        else:
            self.change(method, args, now, step)
        require(self.value == int(step["value"]), "incorrect ETH value")
        self.check()

    def take(self, asset, amount):
        self.held[asset] += amount
        self.flows[asset, self.actor, "in"] += amount
        if not asset:
            self.value += amount
        elif amount:
            self.transfers.append((asset, self.actor, self.address, amount))

    def pay(self, asset, to, amount):
        self.held[asset] -= amount
        self.flows[asset, to, "out"] += amount
        if asset:
            self.transfers.append((asset, self.address, to, amount))

    def change(self, method, args, now, step):
        oid = args[0]
        o = self.orders[oid]
        a = self.actor
        phase = o.phase(now)
        live = phase in (1, 2, 3)
        e, q = o.e, o.q
        emit = self.events.append
        require(not o.terminal, "closed order")

        def credit(kind, amount):
            if amount:
                to = (o.seller, o.buyer, o.recipient, o.seller)[kind]
                asset = o.asset if kind == 3 else o.price
                self.credit[asset, to] += amount
                o.entries[("net", "refund", "fee", "bond_back")[kind]] += amount
                emit(("BalanceCredited", oid, to, asset, amount, kind))

        def pool(bond, amount):
            if amount:
                asset = o.asset if bond else o.price
                dest = self.locked if o.policy == 2 else self.donations
                dest[asset] += amount
                o.entries["bond_pool" if bond else "price_pool"] += amount
                emit(("PoolCredited", oid, asset, amount, o.policy, int(bond)))

        def close(stage, action):
            o.terminal = (
                action,
                a,
                int(step["block"]),
                now,
                step["txHash"],
            )
            o.stage, o.e, o.q, o.grant = stage, 0, 0, False
            emit(("Closed", oid, stage, action, a))

        if method == "setContractor":
            require(phase == 0 and a == o.buyer and args[1] != a, "assignment")
            emit(("ContractorSet", oid, o.seller, args[1]))
            o.seller = args[1]
        elif method == "setForfeitPolicy":
            require(phase == 0 and a == o.buyer and args[1] in (1, 2), "policy")
            o.policy = args[1]
            emit(("ForfeitPolicySet", oid, o.policy))
        elif method == "depositEscrow":
            delta = args[-1]
            require(delta and not self.state["paused"], "deposit")
            if len(args) == 3:
                require(live and a == o.buyer and args[1] == e, "top up")
                o.grant = True
            else:
                require(phase == 0, "initial deposit")
            self.take(o.price, delta)
            o.entries["price_in"] += delta
            o.e += delta
            emit(("EscrowDeposited", oid, a, delta, o.e))
            if live:
                emit(("AmountAdjusted", oid, a, e, o.e))
        elif method in ("acceptOrder", "markReady", "raiseDispute"):
            if method == "acceptOrder":
                require(
                    phase == 0 and a == o.seller and args[1] == self.digest(oid),
                    "acceptance snapshot",
                )
                require(not o.quote or not self.state["paused"], "paused bond")
                o.stage, o.start, o.q = 1, now, o.quote
                self.take(o.asset, o.q)
                if o.q:
                    o.entries["bond_in"] += o.q
                    emit(("BondDeposited", oid, a, o.asset, o.q))
            elif method == "markReady":
                require(phase == 1 and a == o.seller, "ready")
                o.stage, o.ready = 2, now
            else:
                require(phase == 2 and a == o.buyer, "dispute")
                o.stage, o.raised = 3, now
            emit(("PhaseStarted", oid, o.stage, o.deadline()))
            if o.stage == 1:
                emit(("Accepted", oid, a, args[1], e))
        elif method == "extendDue":
            require(
                phase == 1 and a == o.buyer and o.due < args[1] <= o.max_due,
                "due extension",
            )
            emit(("ClockExtended", oid, 4, o.due, args[1]))
            o.due = args[1]
        elif method == "extendReview":
            require(
                phase in (1, 2) and a == o.seller and o.review < args[1] <= o.max_review,
                "review extension",
            )
            emit(("ClockExtended", oid, 5, o.review, args[1]))
            o.review = args[1]
        elif method == "releaseBond":
            require(
                (live or phase == 7) and a == o.buyer and args[1] == q and 0 < args[2] <= q,
                "bond release",
            )
            o.q -= args[2]
            credit(3, args[2])
            if phase == 7 and o.q == 0:
                close(6, 17)
        elif method == "timeoutRelease":
            require(phase == 13, "release deadline")
            credit(3, q)
            close(6, 19)
        elif method in ("settle", "timeoutSettle"):
            action = 14 if method == "timeoutSettle" else (12 if a == o.buyer else 13)
            if action == 14:
                require(phase == 11, "review deadline")
            else:
                require(
                    args[1] == e and ((action == 12 and (live or phase == 9)) or (live and a == o.seller and o.grant)),
                    "settlement",
                )
            fee = e * o.bps // 10000 if o.recipient else 0
            credit(0, e - fee)
            credit(2, fee)
            credit(3, q)
            close(4, action)
        elif method == "timeoutForfeit":
            require(phase == 12, "dispute deadline")
            pool(False, e)
            pool(True, q)
            close(5, 15)
        elif method == "timeoutDelivery" or (method == "cancelOrder" and phase == 9):
            if method == "timeoutDelivery":
                require(phase == 10, "hard deadline")
            else:
                require(a == o.buyer and args[1] == e, "buyer choice")
            credit(1, e)
            pool(True, q)
            close(8, 18 if phase == 10 else 11)
        else:
            require(
                args[1] == e and ((live and a == o.seller) or (phase == 0 and a in (o.buyer, o.seller))),
                "exit",
            )
            cut = method == "decreaseAmount"
            if cut:
                require(live and args[2] < e, "price cut")
                emit(("AmountAdjusted", oid, a, e, args[2]))
            else:
                require(method == "cancelOrder", "unexpected method " + method)
            o.grant = False
            o.e = args[2] if cut else 0
            if not o.e and q:
                o.release = o.deadline()
                emit(("ExitStarted", oid, o.stage, 10 if cut else 11, o.release))
                o.stage = 7
            credit(1, e - o.e)
            if not o.e and not q:
                close(6, 10 if cut else 11)


def audit(run, artifact, probe_artifact):
    build = run["build"]
    require(int(run["chainId"]) == int(build["network"]) == CHAIN, "wrong network")
    require(
        re.fullmatch(r"[0-9a-fA-F]{40}", build["source"]),
        "source must be a complete SHA",
    )
    runtime = bytes.fromhex(artifact["deployedBytecode"]["object"].removeprefix("0x"))
    require(
        hashlib.sha256(runtime).hexdigest() == build["runtimeSHA256"].removeprefix("0x").lower(),
        "wrong runtime",
    )
    require(run["count"] == len(run["steps"]) > 0, "step count")
    ids = {v: k.split("(")[0] for k, v in artifact["methodIdentifiers"].items()}
    event_map = topics(artifact["abi"])
    transfer = keccak("Transfer(address,address,uint256)")
    token = validator = market = 0
    ledgers = {}
    hashes = set()
    steps = Counter()
    prev_height = prev_time = 0
    for number, raw in enumerate(run["steps"]):
        step = json.loads(raw)
        try:
            height, now = int(step["block"]), int(step["timestamp"])
            require(
                height >= prev_height and now >= prev_time and (height != prev_height or now == prev_time),
                "step order",
            )
            prev_height, prev_time = height, now
            actor, to = int(step["from"], 16), int(step["to"], 16)
            kind = step["kind"]
            logs = step["logs"]
            require(
                kind in ("call", "create", "view", "probe") and isinstance(step["ok"], bool),
                "kind/status",
            )
            if kind != "view":
                tx = step["txHash"].lower()
                require(re.fullmatch(r"0x[0-9a-f]{64}", tx) and tx not in hashes, "missing or repeated transaction")
                hashes.add(tx)
            steps[kind] += 1
            if kind == "probe":
                expected = probe_artifact["bytecode"]["object"].lower() + format(to, "064x")
                require(
                    not step["ok"] and step["data"].lower() == expected and 0 <= step["nonce"] < (1 << 64) - 1,
                    "probe initcode, nonce or status",
                )
            if not step["ok"]:
                require(not logs and kind in ("call", "probe"), "unexpected failed step or logs")
                if kind == "probe":
                    require(
                        step["label"] == "TEST-receipt-check"
                        and to == next(iter(ledgers))
                        and actor == int(run["names"]["gov"], 16)
                        and step["value"] == 0
                        and step["ret"] == keccak("TESTVerified(uint256)")[:10] + format(4, "064x"),
                        "TEST temporary probe anchor",
                    )
                steps["reverted"] += 1
                continue
            if kind == "create":
                require(
                    not logs and to and to not in (*ledgers, token, validator),
                    "deployment logs or address",
                )
                name = step["artifact"]
                if name == CORE:
                    (gov,) = words(step["data"])
                    ledgers[to] = Ledger(to, gov)
                elif name == TOKEN:
                    require(not token, "second token")
                    token = to
                elif name == VALIDATOR:
                    require(not validator, "second validator")
                    validator = to
                    (market,) = words(step["data"])
                else:
                    raise ValueError("unexpected deployment")
                continue
            entries = []
            transfers = []
            for log in logs:
                src = int(log["emitter"], 16)
                if src in ledgers:
                    require(src == to, "cross-core event")
                    entries.append(decode(event_map, log))
                elif src == token and token:
                    if log["topics"][0].lower() == transfer:
                        _, sender, receiver = log["topics"]
                        (amount,) = words(log["data"])
                        transfers.append((src, int(sender, 16), int(receiver, 16), amount))
                else:
                    raise ValueError("unexpected emitter")
            if to not in ledgers:
                require(to and to in (token, validator), "unexpected target")
                require(
                    not any(x in ledgers or y in ledgers for _, x, y, _ in transfers),
                    "unaccounted core transfer",
                )
                continue
            ledger = ledgers[to]
            data = step["data"].lower()
            method = ids[data[2:10]] if data != "0x" else "receive"
            args = words("0x" + data[10:])
            if kind == "view":
                require(
                    not logs and words(step["ret"]) == ledger.view(method, args, now),
                    "core read mismatch " + method,
                )
                steps["core_reads"] += 1
                continue
            require(actor, "missing caller")
            ledger.call(method, args, actor, now, step)
            require(entries == ledger.events, f"core logs {entries!r} != {ledger.events!r}")
            require(transfers == ledger.transfers, "token transfer mismatch")
            if method in ("createOrder", "createAndDeposit") and (args[5] or args[6]):
                require(
                    to == next(iter(ledgers))
                    and market
                    and args[5] == market
                    and args[6] == 10
                    and args[0] == 0
                    and ledger.state["feeValidator"] == validator,
                    "fee routing",
                )
        except Exception as error:
            raise ValueError(f"TEST step {number} {step['label']}: {error}") from error
    require(steps["probe"] == 1, "missing or repeated receipt check")
    require(len(ledgers) == 2 and token and validator and market, "deployment inventory")
    require(steps["core_reads"] and steps["call"], "empty replay")
    require(run.get("txs", len(hashes)) == len(hashes), "transaction count")
    require(run.get("reverts", steps["reverted"]) == steps["reverted"], "revert count")
    primary, secondary = ledgers.values()
    require((len(primary.orders), len(secondary.orders)) == (12, 3), "TEST journey order count")
    require(primary.surplus == Counter({0: 1}) and not secondary.surplus, "ETH surplus")
    require(
        primary.state["feeValidator"] == validator and secondary.state["feeValidator"] == validator,
        "validator",
    )
    require(
        primary.credit == Counter({(0, market): 2}) and not +secondary.credit,
        "outstanding credits",
    )
    require(
        primary.locked == Counter({0: 1, token: 1}) and not secondary.locked,
        "locked pools",
    )
    rows = []
    for address, ledger in ledgers.items():
        ledger.check()
        s = ledger.state
        require(
            ledger.orders
            and not +ledger.donations
            and not any(s[k] for k in ("paused", "pauseEta", "pendingPause", "pendingGovernance")),
            "incomplete journey",
        )
        for oid, o in ledger.orders.items():
            require(o.terminal, "unclosed order")
            action, actor, block, timestamp, tx = o.terminal
            row = dict(
                chain=CHAIN,
                source=build["source"],
                core=addr(address),
                order=oid,
                buyer=addr(o.buyer),
                seller=addr(o.seller),
                price_asset=addr(o.price),
                bond_asset=addr(o.asset),
                recipient=addr(o.recipient),
                bps=o.bps,
                policy=o.policy,
                stage=o.stage,
                action=action,
                actor=addr(actor),
                block=block,
                timestamp=timestamp,
                tx=tx,
            )
            row.update(
                {
                    k: o.entries[k]
                    for k in (
                        "price_in",
                        "bond_in",
                        "refund",
                        "net",
                        "fee",
                        "bond_back",
                        "price_pool",
                        "bond_pool",
                    )
                }
            )
            rows.append(row)
        print("TEST core", addr(address), "orders", len(ledger.orders))
        for (asset, who, direction), amount in sorted(ledger.flows.items()):
            if amount:
                print("TEST flow", addr(asset), addr(who), direction, amount)
        for asset in [0, token]:
            print(
                "TEST asset",
                addr(asset),
                "held",
                ledger.held[asset],
                "locked",
                ledger.locked[asset],
                "donated",
                ledger.donations[asset],
                "surplus",
                ledger.surplus[asset],
            )
        for (asset, who), amount in ledger.credit.items():
            if amount:
                print("TEST outstanding", addr(asset), addr(who), amount)
    # Frozen journey outcomes by core, including the distinct cancellation causes.
    causes = Counter((r["core"], r["stage"], r["action"]) for r in rows)
    expected = Counter()
    for core, pairs in [
        (
            primary,
            [
                (6, 11),
                (4, 13),
                (4, 12),
                (6, 17),
                (6, 17),
                (8, 18),
                (4, 14),
                (6, 19),
                (5, 15),
                (5, 15),
                (4, 12),
                (8, 11),
            ],
        ),
        (secondary, [(4, 12), (4, 12), (6, 17)]),
    ]:
        expected.update((addr(core.address), stage, action) for stage, action in pairs)
    require(causes == expected, "terminal causes")
    print("TEST totals", dict(steps), "closed", len(rows))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--source", help="independently fixed 40-digit source commit")
    parser.add_argument("--artifact", type=Path, default=Path("out/TESTNESP29.sol/TESTNESP29.json"))
    args = parser.parse_args()
    run = json.loads(args.replay.read_text())
    if args.source is not None:
        require(run["build"]["source"] == args.source, "source commit mismatch")
    probe = args.artifact.parents[1] / "TESTReadChecks.sol" / "TESTReadChecks.json"
    rows = audit(run, json.loads(args.artifact.read_text()), json.loads(probe.read_text()))
    with args.index.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
