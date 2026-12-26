"""TEST NESP 29. Chain-specific journey with injectable transport and durable checkpoints.

No endpoint or credentials. A backend owns transaction idempotency, finality,
and its persistence. It must recover a pending transaction by label on restart.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import TESTJourney

ROLES = ("gov", "client", "contractor", "newgov", "outsider", "feeto")
MAX_FEE_WEI, PRIORITY_FEE_WEI = 50_000_000, 1_000_000
REVERT_GAS, GAS_MARGIN, L1_MARGIN = 1_500_000, 1.3, 1.5
PROBE = "TESTReadChecks"
PROBE_GAS = 4_500_000
CHAIN = 84532
CORE, TOKEN, VALIDATOR = "TESTNESP29", "MockERC20", "TESTFixedFeeValidator"
FIELDS = ("client contractor tokenAddr state dueSec revSec escrow startTime readyAt disputeStart "
          "disSec feeRecipient feeBps forfeitPolicy bondToken bondRequired bond maxDueSec maxRevSec "
          "choiceSec releaseAt").split()


def number(n):
    return int(n, 0) if isinstance(n, str) else int(n)


def require(condition, msg):
    if not condition:
        raise ValueError("TEST " + msg)


def cast(op, *args):
    require(op in ("abi-encode", "calldata", "keccak", "sig"), "not an offline codec")
    args = [str(x).lower() if isinstance(x, bool) else str(x) for x in args]
    return subprocess.check_output(["cast", op, *args], text=True, timeout=30,
                                   env={"PATH": os.environ["PATH"]}).strip().lower()


class RPCError(RuntimeError):
    def __init__(self, error):
        self.data = error.get("data")
        super().__init__(error.get("message", "TEST RPC failure"))


def measure(state):
    """Measure the deployment and all journey operations, excluding funding and sweeps."""
    journal = state["journey"]
    rows = journal["rows"]
    roles = {r: dict(gas=0, txs=0, max_gas_limit=0, value=0) for r in ROLES}
    deploy = dict(gas=0, txs=0, max_gas_limit=0)
    for label in journal["sequence"]:
        record = rows[label]
        if record["step"]["kind"] == "view":
            continue
        creation = record["step"]["kind"] == "create"
        group = deploy if creation else roles[record["role"]]
        group["gas"] += record["gasUsed"]
        group["max_gas_limit"] = max(group["max_gas_limit"], record["gasLimit"])
        group["txs"] += 1
        if not creation:
            group["value"] += record["step"]["value"]
    return dict(measured_from=journal["run"], l1_bytes_per_tx=800, l1_fee_floor_wei=10**12,
                deploy=deploy, roles=roles)


def budget_plan(b, l1_fee_wei):
    """Same fee caps, gas margin, worst gas-limit reserve and five top-ups as nespv."""
    l1 = max(int(l1_fee_wei), b["l1_fee_floor_wei"])

    def need(u):
        return int(u["gas"] * MAX_FEE_WEI * GAS_MARGIN + u["max_gas_limit"] * MAX_FEE_WEI
                   + u["txs"] * l1 * L1_MARGIN + u.get("value", 0))

    roles = {r: need(b["roles"][r]) for r in ROLES[1:]}
    g, d = b["roles"]["gov"], b["deploy"]
    own = need(dict(gas=g["gas"] + d["gas"] + 21000 * len(roles),
                    txs=g["txs"] + d["txs"] + len(roles),
                    max_gas_limit=max(g["max_gas_limit"], d["max_gas_limit"]), value=g["value"]))
    return dict(measured_from=b["measured_from"], max_fee_wei=MAX_FEE_WEI,
                priority_fee_wei=PRIORITY_FEE_WEI, gas_margin=GAS_MARGIN, l1_margin=L1_MARGIN,
                l1_fee_per_tx_wei=l1, role_funding_wei=roles, gov_own_wei=own,
                gov_min_wei=own + sum(roles.values()))


class Transport:
    def __init__(self, addresses, artifacts, state, run_id, rehearsal=False, source="0" * 40):
        self.state = state
        names = {k: addresses[k].lower() for k in (*ROLES, "market")}
        require(len(set(names.values())) == len(names) and all(
            re.fullmatch("0x[0-9a-f]{40}", a) and int(a, 16) for a in names.values()), "role bindings")
        require(re.fullmatch("[0-9a-fA-F]{40}", source) and (rehearsal or int(source, 16)), "source identity")
        self.art = {k: json.loads((Path(artifacts) / f"{k}.sol" / f"{k}.json").read_bytes())
                    for k in (CORE, TOKEN, VALIDATOR, PROBE)}
        self.events = {}
        for art in self.art.values():
            for e in art["abi"]:
                if e["type"] == "event":
                    sig = e["name"] + "(" + ",".join(p["type"] for p in e["inputs"]) + ")"
                    self.events[cast("keccak", sig)] = e["name"]
        runtime = bytes.fromhex(self.art[CORE]["deployedBytecode"]["object"].removeprefix("0x"))
        build = dict(source=source, network=CHAIN, runtimeSHA256=hashlib.sha256(runtime).hexdigest())
        binding = dict(run=run_id, build=build, rehearsal=rehearsal, roles=names)
        self.j = state.setdefault("journey", dict(**binding, contracts={}, rows={}, sequence=[]))
        require(all(self.j[k] == v for k, v in binding.items()), "run identity changed")
        self.snapshots = {}

    def rpc(self, method, params):
        raise NotImplementedError

    def transaction(self, role, label, to, data, value, expected_ok):
        """Return a mined receipt. to=None denotes CREATE. Reconcile by label before retrying."""
        raise NotImplementedError

    def wait(self, timestamp):
        raise NotImplementedError

    def save(self):
        """Persist self.state atomically, including any backend recovery metadata."""
        raise NotImplementedError

    def addr(self, name):
        return self.j["roles"][name] if name in self.j["roles"] else self.j["contracts"][name]

    def ref(self, label):
        return self.j["rows"][label]["receipt"]

    def guard(self):
        require(number(self.rpc("eth_chainId", [])) == CHAIN, "unexpected chain")

    def _reject_data(self, call, block, error):
        try:
            self.rpc("eth_call", [call, block])
        except Exception as exc:
            data = getattr(exc, "data", None)
            if not isinstance(data, str) or data.lower() != (cast("calldata", error, 4) if error == "TESTVerified(uint256)" else cast("sig", error)):
                raise
            return data.lower()
        raise ValueError("TEST missing expected revert")

    def _record(self, kind, label, role, target, data, value=0, events=None,
                error=None, artifact="", ctor="0x"):
        require(label.startswith("TEST-"), "label")
        to = None if kind in ("create", "probe") else self.addr(target)
        sender = self.addr(role)
        call = {"from": sender, "data": data, "value": hex(value)}
        if to:
            call["to"] = to
        request = dict(kind=kind, role=role, target=target, call=call, events=events, error=error)
        rows = self.j["rows"]
        if label in rows:
            require(rows[label]["request"] == request, label + " checkpoint changed")
            return rows[label]
        self.guard()
        step = {"kind": kind, "label": label, "from": sender, "to": self.addr(target) if kind == "probe" else to, "value": value,
                "data": ctor if artifact else data, "logs": [], "ok": error is None, "ret": "0x"}
        record = dict(step=step, request=request, role=role)
        if kind == "view":
            block = self.rpc("eth_getBlockByNumber", ["latest", False])
            step["ret"] = self.rpc("eth_call", [call, block["number"]]).lower()
        else:
            # Persist mined evidence before secondary lookups. Never resubmit on a read failure.
            pending = self.j.get("pending")
            if pending is None:
                if error:
                    self._reject_data(call, "latest", error)
                receipt = self.transaction(role, label, to, data, value, not error)
                self.j["pending"] = dict(label=label, request=request, receipt=receipt)
                self.save()
            else:
                require((pending["label"], pending["request"]) == (label, request), "pending mismatch")
                receipt = pending["receipt"]
            txh = receipt["transactionHash"]
            tx = self.rpc("eth_getTransactionByHash", [txh])
            block = self.rpc("eth_getBlockByNumber", [receipt["blockNumber"], False])
            require(block["hash"] == receipt["blockHash"] == tx["blockHash"]
                    and tx["hash"] == txh and txh in block["transactions"], label + " block mismatch")
            require(tx["from"].lower() == sender and (tx["to"] or "").lower() == (to or "")
                    and tx["input"].lower() == data and number(tx["value"]) == value, label + " tx mismatch")
            require(number(receipt["status"]) == int(not error), label + " unexpected status")
            record.update(receipt=receipt, gasUsed=number(receipt["gasUsed"]), gasLimit=number(tx["gas"]))
            if error:
                require(not receipt["logs"] and record["gasUsed"] < record["gasLimit"], label + " revert")
                step["ret"] = self._reject_data(call, receipt["blockNumber"], error)
            if artifact:
                step.update(artifact=artifact, to=receipt["contractAddress"].lower())
            step.update(txHash=txh, nonce=number(tx["nonce"]),
                        logs=[dict(emitter=x["address"], topics=x["topics"], data=x["data"])
                              for x in receipt["logs"]])
            if events is not None:
                names = [self.events[x["topics"][0].lower()] for x in step["logs"]
                         if x["emitter"].lower() == step["to"]]
                require(names == events, f"{label} events {names} vs {events}")
        step.update(block=number(block["number"]), timestamp=number(block["timestamp"]))
        record["blockHash"] = block["hash"]
        if self.j["sequence"]:
            prev = rows[self.j["sequence"][-1]]
            require(step["block"] >= prev["step"]["block"] and step["timestamp"] >= prev["step"]["timestamp"]
                    and (step["block"] != prev["step"]["block"] or record["blockHash"] == prev["blockHash"]),
                    label + " chronology")
        if kind != "view":
            self.j.pop("pending")
        self.j["sequence"].append(label)
        rows[label] = record
        self.save()
        return record

    def send(self, label, role, target, sig, args=(), value=0, events=None):
        data = cast("calldata", sig, *args) if sig else "0x"
        if sig == "acceptOrder(uint256,bytes32)":
            oid, snapshot = args
            pre = self.snapshots[target, oid]
            encoded = f"0x{CHAIN:064x}{int(self.addr(target), 16):064x}{oid:064x}" + pre[2:]
            require(cast("keccak", encoded) == snapshot.lower(), label + " acceptance mismatch")
        return self._record("call", label, role, target, data, value, events)["receipt"]

    def reject(self, label, role, target, sig, args=(), value=0, error="Invalid()"):
        return self._record("call", label, role, target, cast("calldata", sig, *args),
                            value, [], error)["receipt"]

    def view(self, label, target, sig, args=()):
        return self._record("view", label, "outsider", target, cast("calldata", sig, *args))["step"]["ret"]

    def order(self, label, target, oid):
        data = self.view(label, target, "getOrder(uint256)", [oid])
        self.snapshots[target, oid] = data
        raw = data[2:]
        require(len(raw) == len(FIELDS) * 64, label + " order size")
        return {k: ("0x" + raw[i*64+24:(i+1)*64] if i in (0, 1, 2, 11, 14)
                    else int(raw[i*64:(i+1)*64], 16)) for i, k in enumerate(FIELDS)}

    def _create(self, target, contract, *args):
        directory = "mocks" if contract == TOKEN else "issue29"
        artifact = f"CONTRACTS/{directory}/{contract}.sol:{contract}"
        art = self.art[contract]
        types = next(e["inputs"] for e in art["abi"] if e["type"] == "constructor")
        ctor = cast("abi-encode", "constructor(" + ",".join(x["type"] for x in types) + ")", *args)
        data = art["bytecode"]["object"].lower() + ctor[2:]
        row = self._record("create", "TEST-create-" + target, "gov", target, data,
                           events=[], artifact=artifact, ctor=ctor)
        address = row["step"]["to"]
        code = self.rpc("eth_getCode", [address, "latest"])
        runtime = art["deployedBytecode"]
        expected = bytearray.fromhex(runtime["object"].removeprefix("0x"))
        for refs in runtime.get("immutableReferences", {}).values():
            for ref in refs:
                require(contract == VALIDATOR and ref["length"] == 32, "unexpected immutable")
                pos = ref["start"]
                expected[pos:pos+32] = bytes.fromhex(ctor[2:])
        require("0x" + expected.hex() == code.lower(), target + " runtime mismatch")
        self.j["contracts"][target] = address
        self.save()

    def setup(self):
        self.guard()
        for name in ("core", "core2"):
            self._create(name, CORE, self.addr("gov"))
        self._create("token", TOKEN, "TEST NESP 29", "TEST")
        self._create("validator", VALIDATOR, self.addr("market"))
        for role in ("client", "contractor", "outsider"):
            self.send("TEST-mint-" + role, "gov", "token", "mint(address,uint256)",
                      [self.addr(role), 10**24], events=["Transfer"])
        for name in ("core", "core2"):
            self.send("TEST-validator-" + name, "gov", name, "setFeeValidator(address)",
                      [self.addr("validator")], events=["FeeValidatorUpdated"])
        # One explicitly reverted creation. No contract, tax token, credit or order survives.
        probe = self.art[PROBE]["bytecode"]["object"].lower() + self.addr("core")[2:].zfill(64)
        self._record("probe", "TEST-receipt-check", "gov", "core", probe, error="TESTVerified(uint256)")
        self.j.setdefault("done", [])
        self.save()

    def run(self, part):
        self.guard()
        done = self.j["done"]
        if part in done:
            return
        require(part in ("a", "b", "c") and done == list("abc"[:ord(part)-97]), "stage order")
        TESTJourney.run(self, part)
        done.append(part)
        self.save()

    def replay(self):
        steps = [self.j["rows"][k]["step"] for k in self.j["sequence"]]
        local = self.j["rehearsal"]
        return dict(network="TEST local Anvil 84532" if local else "TEST Base Sepolia", chainId=CHAIN,
                    run=self.j["run"], rehearsal=local, build=self.j["build"],
                    names={**self.j["roles"], **self.j["contracts"]},
                    senders=sorted({s["from"] for s in steps}), count=len(steps),
                    steps=[json.dumps(s, separators=(",", ":")) for s in steps],
                    txs=sum(s["kind"] != "view" for s in steps), reverts=sum(not s["ok"] for s in steps))
