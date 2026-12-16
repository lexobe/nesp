#!/usr/bin/env python3
"""#25. Check the pinned core's straight-line AST using mathematical integers.

Scope: one existing order, ordinary top-level calls, representable sums, exact
asset transfers and a valid unlocked entry. No model for arbitrary external code.
"""
from pathlib import Path
import os
import json
import subprocess
import hashlib
import z3 as z

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
os.chdir(ROOT)
K = "CONTRACTS/core/NESPCore.sol"
SRC = Path(K).read_bytes()
if not __debug__:
    raise RuntimeError("checks require assertions")
pins = json.loads((HERE.parent / "native-lock.json").read_bytes())["sources"]
for path in (K, "CONTRACTS/core/Types.sol", "CONTRACTS/interfaces/INESPEvents.sol"):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == pins[path]
solc = os.environ["FOUNDRY_SOLC"]
assert "0.8.24+" in subprocess.check_output([solc, "--version"], text=True)
out = subprocess.check_output(
    [
        solc,
        "--base-path",
        ".",
        "@openzeppelin/=lib/openzeppelin-contracts/",
        "--ast-compact-json",
        K,
    ],
    text=True,
)
units = {
    j["absolutePath"]: j
    for j in (json.loads(line) for line in out.splitlines() if line.startswith("{"))
}
core = next(n for n in units[K]["nodes"] if n.get("name") == "NESPCore")
funcs = {
    (f["name"], len(f["parameters"]["parameters"])): f
    for f in core["nodes"]
    if f["nodeType"] == "FunctionDefinition"
}
enums = {
    f["name"] + "." + m["name"]: z.IntVal(i)
    for f in units["CONTRACTS/core/Types.sol"]["nodes"]
    if f["nodeType"] == "EnumDefinition"
    for i, m in enumerate(f["members"])
}


def text(n):
    start, size, _ = map(int, n["src"].split(":"))
    return SRC[start : start + size].decode()


And, Or, Not, If = z.And, z.Or, z.Not, z.If
MAX = 2**256 - 1
U = 2**48 - 1
Q = 2**160 - 1
fields = (
    "client contractor tokenAddr state dueSec revSec escrow startTime readyAt "
    "disputeStart disSec feeRecipient feeBps forfeitPolicy"
).split()
pre = dict(zip(fields, z.Ints(" ".join(fields))))
B, S, T, P, du, rev, E, start, ready, raised, dis, recipient, bps, policy = pre.values()
(
    who,
    now,
    value,
    delta,
    old,
    N,
    newDue,
    newReview,
    choice,
    selected,
    probe,
    token,
) = z.Ints(
    "who now value delta expected N newDue newReview choice selected probe token"
)
paused, granted = z.Bools("paused granted")
validator, rawRate, rawDis = z.Ints("validator rawRate rawDis")
verdict = z.Bool("verdict")
constants = {
    f["name"]: z.IntVal(f["value"]["value"].replace("_", ""))
    for f in core["nodes"]
    if f.get("constant")
    and f.get("name") in ("DEFAULT_DUE_SEC", "DEFAULT_REV_SEC", "DEFAULT_DIS_SEC")
}
domain = And(
    B != S,
    B > 0,
    who > 0,
    P >= 0,
    P <= 6,
    Or(P == 0, P == 6, S != 0),
    policy >= 1,
    policy <= 2,
    z.Implies(P >= 4, E == 0),
    z.Implies(granted, And(P >= 1, P <= 3, E > 0)),
    bps >= 0,
    bps <= 10000,
    choice >= 0,
    choice <= 2,
    *[And(x >= 0, x <= Q) for x in (B, S, T, who, recipient, selected, probe, token)],
    *[And(x >= 0, x <= MAX) for x in (value, delta, old, N, E)],
    *[And(x >= 0, x <= U) for x in (start, ready, raised, now, newDue, newReview)],
    du > 0,
    du <= U,
    rev > 0,
    rev <= U,
    dis > 0,
    dis <= U,
)
counter = 0


def prove(label, cond, goal):
    global counter
    s = z.Solver()
    s.set(timeout=15000)
    s.add(domain, cond)
    assert s.check() == z.sat, ("empty/unknown premise", label)
    s.add(Not(goal))
    ans = s.check()
    if ans != z.unsat:
        raise ValueError(
            (label, ans, s.model() if ans == z.sat else s.reason_unknown())
        )
    print(label, "sat premise / unsat negation", flush=True)
    counter += 1


actions = {}


class Machine:
    def __init__(self):
        self.state = dict(pre)
        self.bit = granted
        self.ok = z.BoolVal(True)
        self.tokens = {
            k: z.IntVal(0) for k in ("donationBalance", "lockedForfeitBalance")
        }
        self.credit = z.IntVal(0)
        self.events = []

    def eval(self, n, env):
        t = n["nodeType"]

        def ev(x):
            return self.eval(x, env)

        if t == "Identifier":
            return env[n["name"]]
        if t == "Literal":
            return (
                z.BoolVal(n["value"] == "true")
                if n["kind"] == "bool"
                else z.IntVal(n["value"].replace("_", ""))
            )
        if t == "TupleExpression":
            (c,) = n["components"]
            return ev(c)
        if t == "MemberAccess":
            key = text(n)
            if key in enums:
                return enums[key]
            if key == "_orders[orderId].state":
                return self.state["state"]
            if key.startswith("order."):
                return self.state[n["memberName"]]
            return {"msg.sender": who, "msg.value": value, "block.timestamp": now}[key]
        if t == "IndexAccess":
            key = text(n)
            if key == "_granted[orderId]":
                return self.bit
            if key == "_orders[orderId].state":
                return self.state["state"]
        if t == "FunctionCall":
            name = text(n["expression"])
            if name in ("uint48", "uint256", "address"):
                return ev(n["arguments"][0])
            if name == "IFeeValidator(v).validate":
                assert text(n) == "IFeeValidator(v).validate(feeRecipient, feeBps)"
                return verdict
            if name == "_createOrder":
                self.call(name, [ev(arg) for arg in n["arguments"]])
                return z.IntVal(1)
            if name == "_deadline":
                body = funcs[(name, 1)]["body"]["statements"]
                assert text(body[0]["initialValue"]) == "_orders[orderId]"
                result = ev(body[-1]["expression"])
                for branch in reversed(body[1:-1]):
                    assert (
                        branch["trueBody"]["nodeType"] == "Return"
                        and not branch.get("falseBody")
                    )
                    result = If(
                        ev(branch["condition"]),
                        ev(branch["trueBody"]["expression"]),
                        result,
                    )
                return result
        if t == "UnaryOperation" and n["operator"] == "!":
            return Not(ev(n["subExpression"]))
        if t == "BinaryOperation":
            a, b = ev(n["leftExpression"]), ev(n["rightExpression"])
            return {
                "&&": And,
                "||": Or,
                "==": lambda a, b: a == b,
                "!=": lambda a, b: a != b,
                ">": lambda a, b: a > b,
                "<": lambda a, b: a < b,
                ">=": lambda a, b: a >= b,
                "<=": lambda a, b: a <= b,
                "+": lambda a, b: a + b,
                "-": lambda a, b: a - b,
                "*": lambda a, b: a * b,
                "%": lambda a, b: a % b,
                "/": lambda a, b: a / b,
            }[n["operator"]](a, b)
        if t == "Conditional":
            return If(
                ev(n["condition"]), ev(n["trueExpression"]), ev(n["falseExpression"])
            )
        if text(n) == "_orders[orderId].state":
            return self.state["state"]
        raise ValueError(("expression", text(n)))

    def call(self, name, args, path=True):
        f = funcs[(name, len(args))]
        env = {v["name"]: x for v, x in zip(f["parameters"]["parameters"], args)}
        if name in ("_createOrder", "createOrder", "createAndDeposit"):
            env["orderId"] = z.IntVal(0)
            env.update(constants, feeValidator=validator)
        else:
            assert z.is_true(z.simplify(env["orderId"] == 1))
        env.update(paused=paused, ETH_ADDRESS=z.IntVal(0))
        self.execute(f["body"], env, path)

    def execute(self, n, env, path):
        def ev(x):
            return self.eval(x, env)

        t = n["nodeType"]
        if t == "Block":
            for node in n["statements"]:
                self.execute(node, env, path)
        elif t == "IfStatement":
            c = ev(n["condition"])
            self.execute(n["trueBody"], env, And(path, c))
            if n.get("falseBody"):
                self.execute(n["falseBody"], env, And(path, Not(c)))
        elif t == "RevertStatement":
            self.ok = And(self.ok, Not(path))
        elif t == "VariableDeclarationStatement":
            (decl,) = n["declarations"]
            key = decl["name"]
            rhs = n["initialValue"]
            if key == "order":
                assert text(rhs) == "_orders[orderId]"
            elif key in ("beforeBal", "afterBal"):
                assert text(rhs) == "IERC20(order.tokenAddr).balanceOf(address(this))"
                # For supported assets only the exact difference is observed.
                env[key] = z.IntVal(0) if key == "beforeBal" else env["amount"]
            else:
                env[key] = ev(rhs)
        elif t == "EmitStatement":
            c = n["eventCall"]
            self.events.append(
                (text(c["expression"]), path, [ev(x) for x in c["arguments"]])
            )
        elif t == "ExpressionStatement":
            x = n["expression"]
            if x["nodeType"] == "FunctionCall":
                name = text(x["expression"])
                if name == "require":
                    self.ok = And(self.ok, z.Implies(path, ev(x["arguments"][0])))
                elif name.endswith(".safeTransferFrom"):
                    assert (
                        text(x)
                        == "IERC20(order.tokenAddr).safeTransferFrom("
                        "from, address(this), amount)"
                    )
                    assert z.eq(env["from"], who)
                else:
                    self.call(name, [ev(arg) for arg in x["arguments"]], path)
            elif x["nodeType"] == "UnaryOperation":
                assert text(x) == "delete _granted[orderId]"
                self.bit = If(path, False, self.bit)
            elif x["nodeType"] == "Assignment":
                key = text(x["leftHandSide"])
                if text(x["rightHandSide"]) == "nextOrderId++":
                    assert key == "orderId" and path is True
                    env["orderId"] = z.IntVal(1)
                    return
                v = ev(x["rightHandSide"])
                op = x["operator"]
                assert op in ("=", "+=")
                if key == "_balances[tokenAddr][to]":
                    assert op == "+="
                    self.credit += If(
                        And(path, env["tokenAddr"] == token, env["to"] == probe), v, 0
                    )
                elif key == "_granted[orderId]":
                    assert op == "="
                    self.bit = If(path, v, self.bit)
                elif key.endswith("[order.tokenAddr]"):
                    name = key.split("[")[0]
                    assert op == "+="
                    self.tokens[name] += If(
                        And(path, token == self.state["tokenAddr"]), v, 0
                    )
                else:
                    target = self.state if key.startswith("order.") else env
                    field = key.split(".")[-1]
                    if op == "+=":
                        v = target[field] + v
                    target[field] = If(path, v, target[field])
            else:
                raise ValueError(text(n))
        else:
            raise ValueError(("statement", t))

    def check(
        self, name, guard, updates, bit, events, payments=(), funds=(0, 0), assume=True
    ):
        # ABI dispatch rejects value on every nonpayable external entry.
        if name not in {"gift", "increase", "createAndDeposit"}:
            self.ok = And(value == 0, self.ok)
            guard = And(value == 0, guard)
        actions[name] = self
        prove(name + " permission", assume, self.ok == guard)
        claims = [v == updates.get(k, pre[k]) for k, v in self.state.items()]
        claims.append(self.bit == bit)
        # Close the order-field domain under each concrete successful transition.
        post = z.substitute(
            domain,
            *((pre[k], v) for k, v in self.state.items()),
            (granted, self.bit),
        )
        prove(name + " preserves domain", And(assume, self.ok), post)
        due = (
            z.Sum(
                [
                    If(And(token == T, probe == user), amount, 0)
                    for user, amount in payments
                ]
            )
            if payments
            else 0
        )
        claims.append(self.credit == due)
        for actual, amount in zip(self.tokens.values(), funds):
            claims.append(actual == If(token == T, amount, 0))
        # Expected events are a fixed ordered list of optionally enabled emissions.
        assert len(events) == len(self.events), (name, len(events), len(self.events))
        for (event, path, args), (kind, enabled, values) in zip(self.events, events):
            assert event == kind and len(args) == len(values), (event, kind)
            claims.append(path == enabled)
            for x, y in zip(args, values):
                claims.append(z.Implies(path, x == y))
        prove(
            name + " state, arbitrary account and ordered events",
            And(assume, guard),
            And(*claims),
        )


def verify():
    b, s = who == B, And(who == S, S != 0)
    i, x, v, h = P == 0, P == 1, P == 2, P == 3
    xo, vo, do = (
        And(x, now < start + du),
        And(v, now < ready + rev),
        And(h, now < raised + dis),
    )
    live = Or(xo, vo, do)
    one = z.IntVal(1)

    def invoke(name, *args):
        m = Machine()
        m.call(name, [one, *args])
        return m

    def credit(user, amount, kind, guard=True):
        return ("BalanceCredited", And(guard, amount > 0), [one, user, T, amount, kind])

    def event(name, *args):
        return [(name, True, [one, *args])]

    received = And(Not(paused), delta > 0, value == If(T == 0, delta, 0))
    # Creation uses a fresh slot, represented by 1, and a full uint16 ABI input.
    limit = And(
        validator >= 0,
        validator <= Q,
        rawRate >= 0,
        rawRate <= 65535,
        rawDis >= 0,
        rawDis <= U,
    )
    for funded in (False, True):
        name = "createAndDeposit" if funded else "createOrder"
        m = Machine()
        m.state = {k: z.IntVal(0) for k in fields}
        m.bit = z.BoolVal(False)
        args = [T, selected, newDue, newReview, rawDis, recipient, rawRate]
        m.call(name, args + ([delta] if funded else []))
        must = And(
            Not(paused),
            who != selected,
            rawRate <= 10000,
            Or(recipient == 0, rawRate == 0, And(validator != 0, verdict)),
            received if funded else True,
        )
        D1, D2, D3 = (
            If(newDue > 0, newDue, 86400),
            If(newReview > 0, newReview, 86400),
            If(rawDis > 0, rawDis, 604800),
        )
        updates = dict(
            client=who,
            contractor=selected,
            tokenAddr=T,
            state=0,
            escrow=delta if funded else 0,
            feeRecipient=recipient,
            feeBps=rawRate,
            dueSec=D1,
            revSec=D2,
            disSec=D3,
            forfeitPolicy=1,
            startTime=0,
            readyAt=0,
            disputeStart=0,
        )
        history = event(
            "OrderCreated", who, selected, T, D1, D2, D3, recipient, rawRate
        )
        if funded:
            history += event("EscrowDeposited", who, delta, delta, 0)
        history += event("ForfeitPolicySet", 1)
        m.check(name, must, updates, False, history, assume=limit)
        prove(
            name + " cap with arbitrary fee recipient",
            And(limit, rawRate > 10000),
            Not(m.ok),
        )
    checkable = old == E
    ordinary = invoke("depositEscrow", delta)
    funding = event("EscrowDeposited", who, delta, E + delta, 0)
    ordinary.check(
        "gift",
        And(i, received),
        dict(escrow=E + delta),
        False,
        funding,
        assume=E + delta <= MAX,
    )
    invoke("depositEscrow", old, delta).check(
        "increase",
        And(live, b, received, checkable),
        dict(escrow=E + delta),
        True,
        funding + event("AmountAdjusted", who, E, E + delta),
        assume=E + delta <= MAX,
    )
    invoke("setContractor", selected).check(
        "assignment",
        And(i, b, selected != B),
        dict(contractor=selected),
        False,
        event("ContractorSet", S, selected),
    )
    invoke("setForfeitPolicy", choice).check(
        "policy",
        And(i, b, choice != 0),
        dict(forfeitPolicy=choice),
        False,
        event("ForfeitPolicySet", choice),
    )
    invoke("acceptOrder").check(
        "accept", And(i, s), dict(state=1, startTime=now), False, event("Accepted", E)
    )
    invoke("markReady").check(
        "ready",
        And(xo, s),
        dict(state=2, readyAt=now),
        granted,
        event("ReadyMarked", now),
    )
    invoke("raiseDispute").check(
        "dispute",
        And(vo, b),
        dict(state=3, disputeStart=now),
        granted,
        event("DisputeRaised", who),
    )
    invoke("extendDue", newDue).check(
        "due",
        And(xo, b, newDue > du),
        dict(dueSec=newDue),
        granted,
        event("DueExtended", du, newDue, who),
    )
    invoke("extendReview", newReview).check(
        "review",
        And(Or(xo, vo), s, newReview > rev),
        dict(revSec=newReview),
        granted,
        event("ReviewExtended", rev, newReview, who),
    )

    canCancel = And(
        checkable, Or(And(b, Or(i, And(x, Not(xo)))), And(s, Or(i, x, vo, do)))
    )
    invoke("cancelOrder", old).check(
        "cancel",
        canCancel,
        dict(escrow=0, state=6),
        False,
        [credit(B, E, 1)] + event("Cancelled", who, P, E, False),
        [(B, E)],
    )
    zero = N == 0
    invoke("decreaseAmount", old, N).check(
        "decrease",
        And(checkable, s, live, N < E),
        dict(escrow=N, state=If(zero, 6, P)),
        False,
        [
            credit(B, E, 1, zero),
            ("Cancelled", zero, [one, who, P, E, True]),
            ("AmountAdjusted", Not(zero), [one, who, E, N]),
            credit(B, E - N, 1, Not(zero)),
        ],
        [(B, E - N)],
    )
    F = If(
        And(recipient != 0, bps > 0, E > 0),
        (E / 10000) * bps + (E % 10000) * bps / 10000,
        0,
    )
    net = E - F
    for call, guard, actor, args in [
        (
            "settle",
            And(checkable, Or(And(b, Or(x, vo, do)), And(s, live, granted))),
            If(b, 0, 2),
            [old],
        ),
        ("timeoutSettle", And(v, Not(vo)), 1, []),
    ]:
        invoke(call, *args).check(
            call,
            guard,
            dict(escrow=0, state=4),
            False,
            [credit(S, net, 0), credit(recipient, F, 2)]
            + event("Settled", E, E, actor),
            [(S, net), (recipient, F)],
            assume=And(F >= 0, F <= E),
        )
    invoke("timeoutForfeit").check(
        "forfeit",
        And(h, Not(do)),
        dict(escrow=0, state=5),
        False,
        event("Forfeited", T, E),
        funds=(If(policy == 1, E, 0), If(policy == 2, E, 0)),
    )

    prove(
        "cancel unassigned and close",
        And(i, S == 0, b, old == E, value == 0),
        And(
            actions["cancel"].ok,
            actions["cancel"].state["state"] == 6,
            actions["cancel"].state["contractor"] == 0,
        ),
    )
    prove(
        "unassigned cancelled order rejects subsequent order writes",
        And(P == 6, S == 0),
        And(
            *[
                Not(m.ok)
                for label, m in actions.items()
                if label not in ("createOrder", "createAndDeposit")
            ]
        ),
    )
    # Induction steps on clocks that may already have been extended.
    prove(
        "due monotonic",
        And(xo, newDue > du),
        And(start + newDue > start + du, now < start + newDue),
    )
    prove(
        "review monotonic",
        And(vo, newReview > rev),
        And(ready + newReview > ready + rev, now < ready + newReview),
    )
    delivery, openDispute = z.Ints("delivery openDispute")
    prove(
        "pre-extension survives delivery",
        And(xo, newReview > rev, delivery >= now, delivery < start + du),
        And(delivery + newReview > delivery + rev, delivery < delivery + newReview),
    )
    prove(
        "dispute starts a fresh fixed clock",
        And(delivery <= openDispute, openDispute < delivery + rev),
        openDispute + dis > openDispute,
    )
    prove(
        "deadline arithmetic",
        True,
        And(start + du <= MAX, ready + rev <= MAX, raised + dis <= MAX),
    )
    # An account with a positive balance may receive both proceeds and fees.
    opening = z.Int("opening")
    addition = If(And(probe == S, token == T), net, 0) + If(
        And(probe == recipient, token == T), F, 0
    )
    prove(
        "coincident recipient",
        And(recipient == S, token == T, probe == S, opening >= 0, opening + E <= MAX),
        opening + addition == opening + E,
    )
    prove("different asset", token != T, addition == 0)
    print(
        "proved", counter, "obligations on the pinned AST under the stated abstractions"
    )


if __name__ == "__main__":
    verify()
