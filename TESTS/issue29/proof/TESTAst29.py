"""TEST #29. Translate the scalar, checked subset used by TESTRules29."""
import operator
import z3 as z

INPUT = dict(phase="uint8", actor="uint8", action="uint8", e="uint256",
             q="uint256", amount="uint256", grant="bool", paused="bool",
             matches="bool", bps="uint16")
OUTPUT = dict(stage="uint8", grant="bool", **dict.fromkeys(
    "e q refund payout fee releaseQ forfeitE forfeitQ".split(), "uint256"))
STRUCTS = {"Input": INPUT, "Output": OUTPUT}
OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge, "+": operator.add, "-": operator.sub,
       "*": operator.mul, "/": operator.truediv, "%": operator.mod,
       "&&": z.And, "||": z.Or}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def kind(n):
    return n["typeDescriptions"]["typeString"]


def bound(t):
    check(t in ("uint8", "uint16", "uint256"), t)
    return 2**int(t[4:]) - 1


def parse(ast):
    check(all(n["nodeType"] in ("PragmaDirective", "ContractDefinition")
              for n in ast["nodes"]), "Unexpected source-level declaration")
    lib, = [n for n in ast["nodes"] if n["nodeType"] == "ContractDefinition"]
    check(lib["name"] == "TESTRules29" and lib["contractKind"] == "library", lib["name"])
    structs, functions = {}, {}
    for n in lib["nodes"]:
        if n["nodeType"] == "StructDefinition":
            structs[n["name"]] = {field["name"]: kind(field) for field in n["members"]}
        else:
            check(n["nodeType"] == "FunctionDefinition" and n["name"] not in functions
                  and n["visibility"] == "internal" and n["stateMutability"] == "pure"
                  and not n["modifiers"], n["src"])
            functions[n["name"]] = n
    check(structs == STRUCTS, structs)
    check(set(functions) == {"phaseAt", "permitted", "applyRule"}, list(functions))
    return functions


class Call:
    """Acyclic path merging. All scalar writes are guarded by the current live path."""
    def __init__(self, fn, args):
        self.env, self.safety = {}, []
        self.live = z.BoolVal(True)
        params = fn["parameters"]["parameters"]
        self.result, = fn["returnParameters"]["parameters"]
        self.out = self.result["id"]
        if fn["name"] == "phaseAt":
            check([kind(p) for p in params] == ["uint8"] + ["uint256"]*3
                  and kind(self.result) == "uint8", "phaseAt signature")
            for p, arg in zip(params, args, strict=True):
                self.env[p["id"]] = arg
        else:
            p, = params
            check(kind(p) == "struct TESTRules29.Input" and p["storageLocation"] == "memory"
                  and set(args) == set(INPUT), "expected Input memory")
            self.env[p["id"]] = args
            expected = "bool" if fn["name"] == "permitted" else "struct TESTRules29.Output"
            check(kind(self.result) == expected, kind(self.result))
        if fn["name"] == "applyRule":
            check(self.result["storageLocation"] == "memory", "expected Output memory")
            self.env[self.out] = {k: self.zero(t) for k, t in OUTPUT.items()}
        else:
            self.env[self.out] = self.zero(kind(self.result))
        self.step(fn["body"])
        if not self.result["name"]:
            self.safety.append(z.Not(self.live))
        self.safe = z.simplify(z.And(*self.safety))
        self.value = self.env[self.out]

    @staticmethod
    def zero(t):
        if t == "bool":
            return z.BoolVal(False)
        bound(t)
        return z.IntVal(0)

    def expr(self, n, pc):
        t = n["nodeType"]
        if t == "Literal":
            if n["kind"] == "bool":
                return z.BoolVal(n["value"] == "true")
            check(n["kind"] == "number" and not n.get("subdenomination"), n["src"])
            return z.IntVal(int(n["value"]))
        if t == "Identifier":
            return self.env[n["referencedDeclaration"]]
        if t == "MemberAccess":
            if n["memberName"] == "max" and kind(n["expression"]) == "type(uint256)":
                return z.IntVal(bound("uint256"))
            return self.expr(n["expression"], pc)[n["memberName"]]
        if t == "TupleExpression":
            item, = n["components"]
            check(not n["isInlineArray"], n["src"])
            return self.expr(item, pc)
        if t == "Conditional":
            cond = self.expr(n["condition"], pc)
            return z.If(cond, self.expr(n["trueExpression"], z.And(pc, cond)),
                        self.expr(n["falseExpression"], z.And(pc, z.Not(cond))))
        if t == "UnaryOperation" and n["operator"] == "!":
            return z.Not(self.expr(n["subExpression"], pc))
        if t == "BinaryOperation":
            op = n["operator"]
            a = self.expr(n["leftExpression"], pc)
            right = z.And(pc, a) if op == "&&" else z.And(pc, z.Not(a)) if op == "||" else pc
            b = self.expr(n["rightExpression"], right)
            v = OPS[op](a, b)
            if op in ("+", "-", "*", "/", "%"):
                if op in ("/", "%"):
                    self.safety.append(z.Implies(pc, b > 0))
                self.safety.append(z.Implies(pc, z.And(0 <= v, v <= bound(kind(n)))))
            return v
        raise ValueError((t, n["src"]))

    def write(self, store, key, value):
        check(not isinstance(store[key], dict), "Struct aliasing is unsupported")
        store[key] = z.simplify(z.If(self.live, value, store[key]))

    def step(self, n):
        t = n["nodeType"]
        if t == "Block":
            for statement in n["statements"]:
                self.step(statement)
        elif t == "VariableDeclarationStatement":
            decl, = n["declarations"]
            self.env[decl["id"]] = self.zero(kind(decl))
            if n.get("initialValue"):
                self.write(self.env, decl["id"], self.expr(n["initialValue"], self.live))
        elif t == "IfStatement":
            pc = self.live
            cond = self.expr(n["condition"], pc)
            self.live = z.And(pc, cond)
            self.step(n["trueBody"])
            yes = self.live
            self.live = z.And(pc, z.Not(cond))
            if n.get("falseBody"):
                self.step(n["falseBody"])
            self.live = z.simplify(z.Or(yes, self.live))
        elif t == "ExpressionStatement":
            a = n["expression"]
            check(a["nodeType"] == "Assignment" and a["operator"] == "=", n["src"])
            lhs = a["leftHandSide"]
            check(lhs["nodeType"] == "MemberAccess" and
                  lhs["expression"]["nodeType"] == "Identifier" and
                  lhs["expression"]["referencedDeclaration"] == self.out, lhs["src"])
            self.write(self.env[self.out], lhs["memberName"], self.expr(a["rightHandSide"], self.live))
        elif t == "Return":
            value = self.expr(n["expression"], self.live)
            if isinstance(value, dict):
                check(value is self.env[self.out], "Return must reference the named output")
            else:
                self.write(self.env, self.out, value)
            self.live = z.BoolVal(False)
        else:
            raise ValueError((t, n["src"]))
