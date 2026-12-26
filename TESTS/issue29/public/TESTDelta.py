"""TEST accounting for independently decoded post-checkpoint primary activity.

An integration library, not an acceptance switch. Inspect decoded calls only
after independent source/receipt and adapter verification. Unknown envelopes
are rejected, and no untrusted module name is loaded from an evidence file.
"""

import copy
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import TESTEarly as E
from TESTEarly import A, L, ROLES, CORE, CHAIN, require, number, cast

TRANSFER = "Transfer(address,address,uint256)"


def scan(fetch, address, after, through, stride=100):
    """Read all indexed main-core events after a frozen height, with gapless windows."""
    require(0 <= after <= through and 0 < stride <= 5000, "log interval")
    rows = []
    for start in range(after + 1, through + 1, stride):
        stop = min(start + stride - 1, through)
        window = fetch({"address": address, "fromBlock": hex(start), "toBlock": hex(stop)})
        require(isinstance(window, list), "missing log page")
        for item in window:
            require(
                not item.get("removed")
                and A.address(item["address"]) == address
                and start <= number(item["blockNumber"]) <= stop,
                "invalid log page",
            )
            rows.append(item)
    ids = [(number(x["blockNumber"]), number(x["transactionIndex"]), number(x["logIndex"])) for x in rows]
    require(ids == sorted(set(ids)), "out-of-order or duplicated logs")
    return rows


def no_batch(tx, receipt, block, context):
    raise ValueError("TEST composite input requires the reviewed t12 deployment-specific decoder")


def event_row(log):
    return (
        log["blockHash"],
        number(log["blockNumber"]),
        log["transactionHash"],
        number(log["transactionIndex"]),
        number(log["logIndex"]),
        A.logs([log])[0],
    )


class Extension:
    def __init__(self, run, initial, participants, token, decoder=no_batch):
        self.run = run
        self.frozen = copy.deepcopy(initial)
        self.book = copy.deepcopy(initial)
        self.core = run.addr("core")
        self.reserved = {run.addr(r) for r in (*ROLES, "core", "core2", "validator", "token")}
        self.people = set(participants)
        self.token = token["address"]
        self.code = token["runtimeSHA256"]
        self.supply = token["supply"]
        require(self.supply > 0 and re.fullmatch("[0-9a-f]{64}", self.code), "token pin")
        require(
            self.people
            and self.people.isdisjoint(self.reserved)
            and self.token not in self.people | self.reserved
            and all(
                re.fullmatch("0x[0-9a-f]{40}", addr) and int(addr, 16) for addr in self.people | {self.token}
            ),
            "non-isolated participants",
        )
        self.decoder = decoder
        self.events = L.topics(run.art[CORE]["abi"])
        self.methods = {v: k.split("(")[0] for k, v in run.art[CORE]["methodIdentifiers"].items()}
        self.transfer = L.keccak(TRANSFER)
        self.applied = []

    def observe(self, tx, receipt, block):
        """Require a canonical successful transaction and reconstruct its core postings."""
        source = A.address(tx["from"])
        height, pos = number(block["number"]), number(tx["transactionIndex"])
        h = tx["hash"]
        require(
            number(tx["chainId"]) == CHAIN
            and number(receipt["status"]) == 1
            and number(tx["blockNumber"]) == number(receipt["blockNumber"]) == height
            and number(receipt["transactionIndex"]) == pos
            and h == receipt["transactionHash"] == block["transactions"][pos]
            and tx["blockHash"] == receipt["blockHash"] == block["hash"]
            and source == A.address(receipt["from"])
            and source in self.people
            and A.address(tx["to"]) == A.address(receipt["to"]),
            "external tx provenance",
        )
        if self.applied:
            require(self.applied[-1]["position"] < (height, pos), "external order")
        if A.address(tx["to"]) == self.core:
            calls = [dict(actor=source, data=tx["input"], value=number(tx["value"]))]
        else:
            calls = self.decoder(tx, receipt, block, self)
        require(calls, "missing external core calls")
        projected = copy.deepcopy(self.book)
        expected = []
        for call in calls:
            actor, data, value = call["actor"], call["data"].lower(), number(call["value"])
            require(
                actor in self.people and value >= 0 and len(data) >= 10 and data[2:10] in self.methods,
                "core input",
            )
            method = self.methods[data[2:10]]
            args = L.words("0x" + data[10:])
            require(
                method
                not in (
                    "withdrawDonation",
                    "setGovernance",
                    "acceptGovernance",
                    "setFeeValidator",
                    "schedulePause",
                    "cancelPause",
                    "executePause",
                ),
                "governance change",
            )
            if method in ("createOrder", "createAndDeposit"):
                require(
                    args[0] in (0, number(self.token))
                    and args[7] in (0, number(self.token))
                    and (not args[1] or L.addr(args[1]) in self.people)
                    and args[5:7] == [number(self.run.addr("market")), 10],
                    "price, bond or fee route",
                )
            elif method == "withdraw":
                require(args[0] in (0, number(self.token)), "unknown withdrawal asset")
            else:
                require(args and args[0] >= 13, "reference to frozen order")
                if method == "setContractor":
                    require(not args[1] or L.addr(args[1]) in self.people, "new seller role")
            projected.call(
                method,
                args,
                number(actor),
                number(block["timestamp"]),
                dict(value=value, block=height, txHash=h),
            )
            entries = [("core", evt) for evt in projected.events]
            transfers = [("transfer", evt) for evt in projected.transfers]
            # In combined creation, receipt happens after the two initial events.
            cut = 2 if method == "createAndDeposit" else 0
            expected.extend(entries[:cut] + transfers + entries[cut:])
        actual = []
        for log in receipt["logs"]:
            emitter = A.address(log["address"])
            require(
                not log.get("removed")
                and log["transactionHash"] == h
                and log["blockHash"] == block["hash"]
                and number(log["blockNumber"]) == height
                and number(log["transactionIndex"]) == pos,
                "log identity",
            )
            if emitter == self.core:
                actual.append(("core", L.decode(self.events, log)))
            elif emitter in self.reserved:
                raise ValueError("TEST unrelated journey contract touched")
            elif log["topics"] and log["topics"][0].lower() == self.transfer:
                if len(log["topics"]) == 3:
                    x, y = map(number, log["topics"][1:])
                    if number(self.core) in (x, y):
                        require(emitter == self.token, "unknown token movement")
                        (amount,) = L.words(log["data"])
                        actual.append(("transfer", (number(emitter), x, y, amount)))
            elif emitter == self.token:
                # A token approval cannot by itself explain a custody change.
                require(
                    log["topics"][0].lower() == L.keccak("Approval(address,address,uint256)"),
                    "unknown token log",
                )
        require(actual == expected and actual, "missing or extra primary events")
        projected.check()
        self.book = projected
        self.applied.append(dict(hash=h, position=(height, pos), calls=calls, events=actual))

    def verify_interval(self, reader, fetch, after, through, approved):
        """Compare independently approved *core-bearing* tx hashes against every core event."""
        logs = scan(fetch, self.core, after, through)
        hashes = list(dict.fromkeys(log["transactionHash"] for log in logs))
        require(approved == hashes, "unaccounted or missing primary transaction")
        raw = reader.batch(
            [
                (method, [h])
                for h in hashes
                for method in ("eth_getTransactionByHash", "eth_getTransactionReceipt")
            ]
        )
        seen = []
        for i, h in enumerate(hashes):
            tx, rc = raw[2 * i : 2 * i + 2]
            require(tx["hash"] == h and after < number(tx["blockNumber"]) <= through, "outside interval")
            (block,) = reader.batch([("eth_getBlockByNumber", [tx["blockNumber"], False])])
            self.observe(tx, rc, block)
            seen.extend(event_row(x) for x in rc["logs"] if A.address(x["address"]) == self.core)
        require(seen == list(map(event_row, logs)), "incomplete event scan")
        require(
            self.book.state["nextOrderId"] == 1 + len(self.book.orders)
            and all(self.book.orders[i] == self.frozen.orders[i] for i in range(1, 13)),
            "old order changed",
        )
        return self.applied

    def final_checks(self, height, timestamp):
        """Exact aggregate and per-key reads after appending every verified new posting."""
        b = self.book
        checks = E.checks(self.run, b, height, timestamp)
        t = self.token
        asset = number(t)
        tag = hex(height)

        def read(label, target, sig, args, want):
            q = ("eth_call", [dict(to=target, data=cast("calldata", sig, *args)), tag])
            checks.append((label, q, E.syntax([want])))

        read("extra supply", t, "totalSupply()", [], self.supply)
        read("extra balance", t, "balanceOf(address)", [self.core], b.held[asset])
        read("extra donation", self.core, "donationBalance(address)", [t], b.donations[asset])
        read("extra lock", self.core, "lockedForfeitBalance(address)", [t], b.locked[asset])
        for person in self.people | {self.run.addr(k) for k in (*ROLES, "market")}:
            for currency in (A.ZERO, t, self.run.addr("token")):
                read(
                    f"credit {person} {currency}",
                    self.core,
                    "withdrawableOf(address,address)",
                    [currency, person],
                    b.credit[number(currency), number(person)],
                )
        return checks

    def final(self, reader, block):
        height = number(block["number"])
        tag = hex(height)
        checks = self.final_checks(height, number(block["timestamp"]))
        answers = reader.batch([q for _, q, _ in checks])
        for (label, q, want), got in zip(checks, answers, strict=True):
            require(want == got, "terminal read " + label)
        code, again = reader.batch([("eth_getCode", [self.token, tag]), ("eth_getBlockByNumber", [tag, False])])
        require(
            code != "0x" and A.sha(bytes.fromhex(code[2:])) == self.code and again["hash"] == block["hash"],
            "terminal token or block mismatch",
        )
        return dict(
            orderCount=len(self.book.orders),
            reads=len(checks),
            hash=block["hash"],
            timeline=E.digest(self.applied),
            nextId=self.book.state["nextOrderId"],
        )
