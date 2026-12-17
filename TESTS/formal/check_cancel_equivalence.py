#!/usr/bin/env python3
"""Independent, fail-closed check of the cancellation call and its inlined model.

Interpret only the straight-line subset used here. Compare the business entry,
the original single-order abstraction and the expansion to the same transition.
No pool identity is assumed: reject any reference to either pool in the call.
The two CHCs still read both real mappings on each side of the expanded call.
"""
import operator
import z3 as z

from cancel_frame import (FRAME, GROUP, MODEL, ROOT, SPEC, compile_ast, contract,
                          functions, render, require, text)

CORE = ROOT / "CONTRACTS/core/NESPCore.sol"
MAX = 2**256 - 1
A = 2**160 - 1
U = 2**48 - 1
CLIENT, SELLER, TOKEN, WHO, VALUE, EXPECTED, NOW, PHASE, LOCK, BALANCE = z.Ints(
    "client contractor token sender escrow expected time phase lock balance")
START, DUE, READY, REVIEW, RAISED, DISPUTE = z.Ints("start due ready review raised dispute")
GRANT = z.Bool("grant")
FIELDS = dict(client=CLIENT, contractor=SELLER, tokenAddr=TOKEN, escrow=VALUE, state=PHASE,
              startTime=START, dueSec=DUE, readyAt=READY, revSec=REVIEW, disputeStart=RAISED, disSec=DISPUTE)
DOMAIN = z.And(*[z.And(0 <= x, x <= limit) for limit, values in [
    (6, [PHASE]), (MAX, [VALUE, EXPECTED, NOW, LOCK, BALANCE]),
    (U, [START, DUE, READY, REVIEW, RAISED, DISPUTE]), (A, [WHO, CLIENT, SELLER, TOKEN])
] for x in values])
ERRORS = {name: n for n, name in enumerate((
    "Success", "ErrReentrant", "ErrUnauthorized", "ErrInvalidState", "ErrExpired", "ErrInvalidAmount", "Overflow"
))}
OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
       ">=": operator.ge, "+": operator.add, "&&": z.And, "||": z.Or}


def prove(what, claim):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(DOMAIN, z.Not(claim))
    require(solver.check() == z.unsat, what + " not established")


class Call:
    """Symbolically execute the compiler AST. Record ordered effects and first failure."""
    def __init__(self, units, path, name):
        self.path = path
        self.real = path == CORE
        self.fns = functions(contract(units, path, name))
        self.enums = {node["name"] + "." + member["name"]: z.IntVal(i)
                      for node in units["CONTRACTS/core/Types.sol"]["nodes"] if node["nodeType"] == "EnumDefinition"
                      for i, member in enumerate(node["members"])}
        self.fields = FIELDS.copy()
        self.lock, self.grant = LOCK, GRANT
        self.status = z.IntVal(0)
        self.trace = []
        self.seen = set()

    def reject(self, path, name):
        self.status = z.If(z.And(self.status == 0, path), ERRORS[name], self.status)

    def val(self, n, env):
        expr = text(self.path, n)
        kind = n["nodeType"]
        if kind == "Literal":
            return z.BoolVal(n["value"] == "true") if n["kind"] == "bool" else z.IntVal(n["value"])
        if kind == "Identifier":
            return self.lock if expr == "_locked" else env[expr]
        if kind == "MemberAccess":
            if expr in self.enums:
                return self.enums[expr]
            if expr.startswith("order." if self.real else "_order."):
                return self.fields[n["memberName"]]
            return {"msg.sender": WHO, "block.timestamp": NOW}[expr]
        if kind == "FunctionCall":
            require(text(self.path, n["expression"]) == "uint256", "unexpected conversion or call")
            return self.val(n["arguments"][0], env)
        if kind == "BinaryOperation":
            return OPS[n["operator"]](self.val(n["leftExpression"], env), self.val(n["rightExpression"], env))
        raise ValueError("unsupported expression " + expr)

    def invoke(self, name, values, path):
        require(name not in self.seen, "recursion or repeated call: " + name)
        self.seen.add(name)
        fn = self.fns[name]
        params = fn["parameters"]["parameters"]
        require(len(values) == len(params) and not fn.get("virtual"), "call shape")
        scope = {p["name"]: v for p, v in zip(params, values)}
        if name == "cancelOrder":
            (modifier,) = fn["modifiers"]
            guard = self.fns["nonReentrant"]
            require(modifier["modifierName"]["referencedDeclaration"] == guard["id"], "wrong lock")
            self.seen.add("nonReentrant")
            self.execute(guard["body"], scope, path, fn["body"])
        else:
            require(not fn.get("modifiers"), "unexpected modifier")
            self.execute(fn["body"], scope, path)

    def deadline(self, call, env):
        fn = self.fns["_deadline"]
        require(call["expression"]["referencedDeclaration"] == fn["id"] and not fn["modifiers"], "wrong deadline")
        require(text(self.path, call) == "_deadline(orderId)", "deadline key")
        self.seen.add("_deadline")
        body = fn["body"]["statements"]
        if self.real:
            self.alias(body[0], env)
            body = body[1:]
        require(body[-1]["nodeType"] == "Return", "missing default deadline")
        result = self.val(body[-1]["expression"], env)
        for b in reversed(body[:-1]):
            require(b["nodeType"] == "IfStatement" and not b.get("falseBody")
                    and b["trueBody"]["nodeType"] == "Return", "deadline shape")
            result = z.If(self.val(b["condition"], env), self.val(b["trueBody"]["expression"], env), result)
        return result

    def alias(self, stmt, env):
        require(self.real and text(self.path, stmt) == "Order storage order = _orders[orderId]", "unexpected alias")
        require(z.is_true(z.simplify(env["orderId"] == 1)), "alias changed order")

    def execute(self, stmt, env, path, wrapped=None):
        kind = stmt["nodeType"]
        if kind == "Block":
            for node in stmt["statements"]:
                self.execute(node, env, path, wrapped)
        elif kind == "PlaceholderStatement":
            require(wrapped is not None, "misplaced placeholder")
            self.execute(wrapped, env, path)
        elif kind == "IfStatement":
            cond = self.val(stmt["condition"], env)
            self.execute(stmt["trueBody"], env, z.And(path, cond))
            if stmt.get("falseBody"):
                self.execute(stmt["falseBody"], env, z.And(path, z.Not(cond)))
        elif kind == "VariableDeclarationStatement":
            (var,) = stmt["declarations"]
            key = var["name"]
            if var["storageLocation"] == "storage":
                self.alias(stmt, env)
            elif key == "end" and self.path != FRAME:
                env[key] = self.deadline(stmt["initialValue"], env)
            elif key == "end":
                require(text(self.path, stmt) == "uint256 end", "unexpected deadline initializer")
                env[key] = z.IntVal(0)
            else:
                require(key not in env, "unexpected shadowing")
                env[key] = self.val(stmt["initialValue"], env)
        elif kind == "RevertStatement":
            self.reject(path, text(self.path, stmt["errorCall"]["expression"]))
        elif kind == "EmitStatement":
            event = stmt["eventCall"]
            self.trace.append((text(self.path, event["expression"]), path,
                               [self.val(n, env) for n in event["arguments"]]))
        elif kind == "ExpressionStatement":
            self.effect(stmt["expression"], env, path)
        else:
            raise ValueError("unsupported statement " + kind)

    def effect(self, n, env, path):
        kind = n["nodeType"]
        if kind == "FunctionCall":
            target = text(self.path, n["expression"])
            if target == "revert":
                self.reject(path, n["arguments"][0]["value"])
            else:
                require(self.fns[target]["id"] == n["expression"]["referencedDeclaration"], "call target")
                self.invoke(target, [self.val(a, env) for a in n["arguments"]], path)
            return
        if kind == "UnaryOperation":
            require(text(self.path, n) == "delete _granted[orderId]", "unexpected delete")
            self.trace.append(("deleteGrant", path, [env["orderId"]]))
            self.grant = z.If(path, False, self.grant)
            return
        require(kind == "Assignment", "unsupported effect")
        dest = text(self.path, n["leftHandSide"])
        val = self.val(n["rightHandSide"], env)
        if dest == ("_balances[tokenAddr][to]" if self.real else "modelCredited"):
            require(n["operator"] == "+=", "wrong credit operation")
            if self.real:
                self.reject(z.And(path, BALANCE + val > MAX), "Overflow")
                self.trace.append(("beneficiary", path, [env["tokenAddr"], env["to"]]))
            self.trace.append(("credit", path, [val]))
            return
        require(n["operator"] == "=", "unexpected assignment")
        if dest == "end":
            env[dest] = z.If(path, val, env[dest])
        elif dest == "_locked":
            self.lock = z.If(path, val, self.lock)
            self.trace.append(("lock", path, [val]))
        else:
            key = {("order." if self.real else "_order.") + k: k for k in ("state", "escrow")}[dest]
            self.fields[key] = z.If(path, val, self.fields[key])
            self.trace.append((key, path, [val]))


def decision():
    client, seller = WHO == CLIENT, WHO == SELLER
    unauth, invalid = ERRORS["ErrUnauthorized"], ERRORS["ErrInvalidState"]
    end = z.If(PHASE == 2, READY + REVIEW, RAISED + DISPUTE)
    window = z.If(end == 0, invalid, z.If(NOW >= end, ERRORS["ErrExpired"], z.If(seller, 0, unauth)))
    executing = z.If(client, z.If(NOW < START + DUE, invalid, 0), z.If(seller, 0, unauth))
    role = z.If(PHASE == 0, z.If(z.Or(client, seller), 0, unauth),
                z.If(PHASE == 1, executing, z.If(z.Or(PHASE == 2, PHASE == 3), window, invalid)))
    return z.If(LOCK != 1, ERRORS["ErrReentrant"],
                z.If(role != 0, role, z.If(VALUE != EXPECTED, ERRORS["ErrInvalidAmount"], 0)))


def verify_transition(machine):
    # Typed storage locations. No alias, call, assembly or store outside the
    # explicit grammar above is accepted, including writes through mapping refs.
    ok = decision() == 0
    desired = z.If(z.And(ok, BALANCE + VALUE > MAX), ERRORS["Overflow"], decision()) if machine.real else decision()
    prove("authorization, expiry and first failure", machine.status == desired)
    success = machine.status == 0
    positive = VALUE > 0
    expected = [("lock", True, [2]), ("deleteGrant", True, [1]),
                ("state", True, [6]), ("escrow", True, [0])]
    if machine.real:
        expected.append(("beneficiary", positive, [TOKEN, CLIENT]))
    expected.extend([("credit", positive, [VALUE]),
                     ("BalanceCredited", positive, [1, CLIENT, TOKEN, VALUE, 1]),
                     ("Cancelled", True, [1, WHO, PHASE, VALUE, False]), ("lock", True, [1])])
    require(len(machine.trace) == len(expected), "unexpected number of effects")
    goals = [machine.fields["state"] == 6, machine.fields["escrow"] == 0, machine.lock == 1, z.Not(machine.grant)]
    for (actual, enabled, values), (wanted, when, args) in zip(machine.trace, expected):
        require(actual == wanted and len(values) == len(args), "effect order or event arity")
        goals.append(enabled == when)
        goals.extend(z.Implies(enabled, x == y) for x, y in zip(values, args))
    prove("ordered writes, revocation, refunds, lock and events", z.Implies(success, z.And(*goals)))


def check():
    require(FRAME.read_bytes() == render().encode(), "stale or modified cancellation expansion")
    original, core, frame = compile_ast(SPEC), compile_ast(CORE), compile_ast(FRAME)
    before = functions(contract(original, SPEC, GROUP))["proveCancelOrder"]
    after = functions(contract(frame, FRAME, GROUP))["proveCancelOrder"]
    old, new = (f["body"]["statements"] for f in (before, after))
    require(len(old) == len(new) == 16 and new[4]["nodeType"] == "Block", "wrong proof body")
    require(text(SPEC, old[4]) == "cancelOrder(ID, expectedE)", "wrong original call")
    for i in range(16):
        if i != 4:
            require(text(SPEC, old[i]) == text(FRAME, new[i]), "snapshot or assertion changed")
    require(not before["modifiers"] and not after["modifiers"], "unexpected proof modifier")
    for units, path, name in [(core, CORE, "NESPCore"), (original, MODEL, "NESPCoreEscrowModel"),
                              (frame, FRAME, GROUP)]:
        m = Call(units, path, name)
        if path == FRAME:
            m.execute(new[4], {"ID": z.IntVal(1), "expectedE": EXPECTED}, z.BoolVal(True))
        else:
            m.invoke("cancelOrder", [z.IntVal(1), EXPECTED], z.BoolVal(True))
        verify_transition(m)
        print(path.name, "verified cancellation outcome and ordered effects")
    # Construct issued-order witnesses to the original _begin guards. The
    # independent universal comparison above does not assume these witnesses.
    next_id, policy, probe = z.Ints("next_id policy probe")
    p0 = z.Or(next_id > 1, z.And(CLIENT == 0, VALUE == 0))
    p2 = z.Or(PHASE < 4, VALUE == 0)
    p7 = z.Or(next_id <= 1, policy != 0)
    for state in range(4):
        for funded in (False, True):
            witness = z.Solver()
            witness.add(DOMAIN, PHASE == state, VALUE == int(funded), WHO == SELLER, SELLER != CLIENT,
                        next_id == 2, policy == 1, p0, p2, p7, TOKEN != probe, probe >= 0, probe <= A,
                        CLIENT > 0, SELLER > 0, BALANCE == 0, decision() == 0)
            require(witness.check() == z.sat, "empty success branch")
    print("11 original assertions, all guards and 8 nonempty phase/amount cases")


if __name__ == "__main__":
    check()
