"""TEST 33 permission models, frozen 29 comparison and Solidity digest generator.

The reference starts with actor rights and computes residuals independently of
the executable action guards. No Solidity source is parsed to derive expected
decisions. Run with -IB. Default checks the committed outputs without writing.
"""
from collections import Counter, defaultdict
from csv import writer
from hashlib import sha256
from itertools import product
from pathlib import Path
from typing import NamedTuple
import argparse
import io
import runpy
import sys

if not __debug__:
    raise SystemExit("Require assertions")
HERE = Path(__file__).resolve().parent
LEGACY = HERE.parents[1] / "issue29"
MAX = 2**256 - 1
ROLES = "BSO"
STATES = "IXVDLFCWM"
# Suffix '=' includes the instant of transition. All times in seconds.
TIMES = (
    ("I", 0, 99, 0),
    ("X", 1, 99, 1), ("X=", 1, 100, 9), ("X+", 1, 101, 9), ("Y", 1, 109, 9),
    ("H=", 1, 110, 10), ("H+", 1, 111, 10),
    ("V", 2, 99, 2), ("V=", 2, 100, 11), ("V+", 2, 101, 11),
    ("D", 3, 99, 3), ("D=", 3, 100, 12), ("D+", 3, 101, 12),
    ("C", 6, 101, 6), ("L", 4, 101, 4), ("F", 5, 101, 5), ("M", 8, 101, 8),
)
PHASE = {k: p for k, _, _, p in TIMES}
ACTIONS = (
    "gift_or_fund", "assign", "policy", "accept_order", "extend_delivery",
    "extend_review", "declare", "dispute", "increase_price", "return_price",
    "-", "cancel_pending", "buyer_receipt", "-", "default_receipt", "forfeit_both",
    "release_bond", "-", "delivery_missed", "-", "increase_bond", "propose",
    "accept_offer", "withdraw_offer", "buyer_late_refund",
)
ACTIVE = (1, 2, 3)


class Input(NamedTuple):
    phase: int
    actor: int
    action: int
    maker: int
    e: int
    q: int
    amount: int
    x: int
    y: int
    paused: int
    matches: int
    bps: int


class Output(NamedTuple):
    stage: int
    e: int
    q: int
    refund: int = 0
    payout: int = 0
    fee: int = 0
    releaseQ: int = 0
    compensation: int = 0
    forfeitE: int = 0
    forfeitQ: int = 0


def by_action(i):
    """Read each action down the permission table, then apply its direct effect."""
    p, actor, a, m, e, q, d, x, y, paused, match, bps = i
    B, S, live = actor == 0, actor == 1, p in ACTIVE
    if a == 0 and p == 0 and not paused and 0 < d <= MAX - e:
        return Output(0, e + d, 0)
    if a in (1, 2) and p == 0 and B:
        return Output(0, e, 0)
    if a == 3 and p == 0 and S and match and not (paused and q):
        return Output(1, e, q)
    if a == 4 and p == 1 and B or a == 5 and p in (1, 2) and S:
        return Output(p, e, q)
    if a == 6 and p == 1 and S or a == 7 and p == 2 and B:
        return Output(p + 1, e, q)
    if a == 8 and live and B and match and not paused and 0 < d <= MAX - e:
        return Output(p, e + d, q)
    if a == 9 and live and S and match and 0 < d <= e:
        return Output(p, e - d, q, refund=d)
    if a == 11 and p == 0 and (B or S) and match:
        return Output(6, 0, 0, refund=e)
    if a == 12 and (live or p == 9) and B and match or a == 14 and p == 11:
        fee = e * bps // 10000
        return Output(4, 0, 0, payout=e - fee, fee=fee, releaseQ=q)
    if a == 15 and p == 12:
        return Output(5, 0, 0, forfeitE=e, forfeitQ=q)
    if a == 16 and live and B and match and 0 < d <= q:
        return Output(p, e, q - d, releaseQ=d)
    if a == 18 and p == 10 or a == 24 and p == 9 and B and match:
        return Output(8, 0, 0, refund=e, forfeitQ=q)
    if a == 20 and live and S and match and not paused and 0 < d <= MAX - q:
        return Output(p, e, q + d)
    if a == 21 and live and (B or S) and match and x <= e and y <= q:
        return Output(p, e, q)
    if a == 22 and live and (B and m == 1 or S and m == 0) and match and x <= e and y <= q:
        fee = x * bps // 10000
        return Output(4, 0, 0, e - x, x - fee, fee, q - y, y)
    if a == 23 and live and (B or S) and actor == m and match:
        return Output(p, e, q)
    return None


def rights(i):
    """Derive eligibility from the effective window, role, then exposure guards."""
    p, actor, _, maker, e, q, d, x, y, paused, match, _ = i
    if p in (10, 11, 12):
        return {10: {18}, 11: {14}, 12: {15}}[p]
    choices = set()
    if p == 0:
        choices.add(0)
        if actor == 0:
            choices.update((1, 2, 11))
        elif actor == 1:
            choices.update((3, 11))
    if p == 9 and actor == 0:
        choices.update((12, 24))
    if p in (1, 2, 3) and actor != 2:
        choices.add(21)
        if maker != 2:
            choices.add(23 if maker == actor else 22)
        if actor == 0:
            choices.update((8, 12, 16))
            if p == 1:
                choices.add(4)
            if p == 2:
                choices.add(7)
        else:
            choices.update((9, 20))
            if p != 3:
                choices.add(5)
            if p == 1:
                choices.add(6)
    if not match:
        choices.intersection_update((0, 1, 2, 4, 5, 6, 7))
    if paused:
        choices.difference_update((0, 8, 20))
        if q:
            choices.discard(3)
    if d == 0:
        choices.difference_update((0, 8, 9, 16, 20))
    if e + d > MAX:
        choices.difference_update((0, 8))
    if q + d > MAX:
        choices.discard(20)
    if d > q:
        choices.discard(16)
    if d > e:
        choices.discard(9)
    if x > e or y > q:
        choices.difference_update((21, 22))
    return choices


def reverse(i):
    """Solve post-balances from sources and destinations after finding the rights."""
    if i.action not in rights(i):
        return None
    p, _, a, _, e, quote, d, x, y, _, _, bps = i
    q = 0 if p == 0 else quote
    ep = e + (d if a in (0, 8) else 0)
    qp = q + (d if a == 20 else quote if a == 3 else 0)
    stage = {3: 1, 6: 2, 7: 3, 11: 6, 12: 4, 14: 4, 15: 5, 18: 8, 22: 4, 24: 8}.get(a, p)
    gross = x if a == 22 else e if stage == 4 else 0
    fee = (gross // 10000) * bps + (gross % 10000) * bps // 10000
    comp = y if a == 22 else 0
    refund = e - gross if stage in (4, 6, 8) else d if a == 9 else 0
    released = q - comp if stage == 4 else d if a == 16 else 0
    lost_e, lost_q = e if stage == 5 else 0, q if stage in (5, 8) else 0
    ep -= gross + refund + lost_e
    qp -= comp + released + lost_q
    assert 0 <= ep <= MAX and 0 <= qp <= MAX
    if stage in (4, 5, 6, 8):
        assert ep == qp == 0
    return Output(stage, ep, qp, refund, gross - fee, fee, released, comp, lost_e, lost_q)


def decide(i):
    out = reverse(i)
    check = by_action(i)
    if out != check:
        raise ValueError((i, out, check))
    if out:
        held = 0 if i.phase == 0 else i.q
        top = i.amount if i.action in (0, 8) else 0
        stake = i.q if i.action == 3 else i.amount if i.action == 20 else 0
        assert i.e + top == out.e + out.refund + out.payout + out.fee + out.forfeitE
        assert held + stake == out.q + out.releaseQ + out.compensation + out.forfeitQ
        assert not out.compensation or i.action == 22
        assert out.fee == (out.payout + out.fee) * i.bps // 10000
    return out


# Extra delivery cases vary amount, x, y and bps away from the regular slice.
# One uint256 compact representation per input word. Malformed proposals below
# are pure-kernel tests, including combinations the storage layer would prevent.
EDGES = (
    (100, 20, 0, 0, 0, 10),
    (100, 20, 100, 100, 20, 0),
    (100, 20, 20, 101, 0, 10),
    (100, 20, 101, 0, 21, 10000),
    (100000, 20000, 21, 60000, 5000, 10),
    (MAX, MAX, 1, MAX, MAX, 10000),
    (MAX - 1, MAX, 1, MAX - 1, 0, 9999),
    (MAX, MAX - 1, 1, 0, MAX - 1, 250),
    (0, 0, MAX, 0, 0, 10),
    (MAX, MAX, MAX, 1, 1, 10),
)
EXTRAS = (("edgeX", 1, 99, 1), ("edgeI", 0, 99, 0), ("goneW", 7, 99, 7), ("goneW=", 7, 100, 7))


def group(sample, p):
    first = 1 if p in (0, 4, 5, 6, 8) else 3
    limit = 4 if p in (4, 5, 6, 8) else 64
    if sample.startswith("edge"):
        return first, 64, 64 + 4 * len(EDGES)
    return first, 0, limit


def row(p, actor, maker, code):
    if code < 64:
        e, q = (0, 1, 2, 100)[code >> 4], (0, 1, 2, 20)[(code >> 2) % 4]
        d, x, y, bps = 1, e * 3 // 5, q // 4, 250
    else:
        e, q, d, x, y, bps = EDGES[(code - 64) // 4]
    return Input(p, actor, 0, maker, e, q, d, x, y, (code >> 1) % 2, code % 2, bps)


def extend(h, *values):
    return sha256(h + b"".join(v.to_bytes(32, "big") for v in values)).digest()


def vectors(details=None):
    allowed, denied = Counter(), Counter()
    cases, tests = 0, []
    if details:
        details.writerow(("sample", *Input._fields, "allowed", *("out_" + k for k in Output._fields)))
    for sample, stage, instant, p in TIMES + EXTRAS:
        maker_count, start, stop = group(sample, p)
        h = bytes(32)
        for role, kind, code in product(range(3), range(maker_count), range(start, stop)):
            maker = 2 if maker_count == 1 else kind
            base = row(p, role, maker, code)
            mask = 0
            h = extend(h, *base)
            for action in range(len(ACTIONS)):
                i = base._replace(action=action)
                out = decide(i)
                cases += 1
                if out:
                    allowed[action] += 1
                    mask |= 1 << action
                    h = extend(h, action, *out)
                else:
                    denied[action] += 1
                if details:
                    details.writerow((sample, *i, int(out is not None), *(out or ("",) * len(Output._fields))))
            h = extend(h, mask)
        name = sample.replace("=", "At").replace("+", "After")
        tests.append(f"""    function testTESTMatrix33_{name}() public pure {{
        _check({stage}, {instant}, {p}, {maker_count}, {start}, {stop}, 0x{h.hex()});
    }}""")
    assert set(allowed) == {a for a, name in enumerate(ACTIONS) if name != "-"}
    assert set(denied) == set(range(len(ACTIONS)))
    assert cases == sum(allowed.values()) + sum(denied.values()) == 219600
    assert sum(allowed.values()) == 8137
    return "\n\n".join(tests), cases, allowed


def render_edges():
    lines = []
    for kind, values in enumerate(EDGES):
        args = ", ".join({MAX: "m", MAX - 1: "m - 1"}.get(v, f"{v:_}" if v >= 10000 else str(v)) for v in values)
        lines.append(f"        if (n == {kind}) return ({args});")
    return "\n".join(lines)


def solidity(tests):
    return f"""    function _edge(uint256 n) private pure returns (uint256, uint256, uint256, uint256, uint256, uint16) {{
        uint256 m = type(uint256).max;
{render_edges()}
        revert("TEST bad case");
    }}

{tests}
}}
"""


# Each legacy action has one mapping, except 11 whose three meanings are disjoint.
# Partial/full semantic partitions remain separate even for unified ABI entries.
# A dash denotes an absent action, never a zero-size transfer.
MAP = (
    # old, new, semantic request, old guard, new guard, old effect, new effect.
    (0, 0, "pending funding", "positive open", "positive open", "+E", "+E"),
    (1, 1, "designation", "valid seller", "valid seller", "set seller", "set seller"),
    (2, 2, "select pool", "valid policy", "valid policy", "set policy", "set policy"),
    (3, 3, "seller accepts", "terms and (open or quote=0)", "revised terms and (open or quote=0)",
     "collect quote then start X", "collect quote then start X"),
    (4, 4, "extend delivery", "bounded", "explicit consent and bounded", "extend X", "extend X and clear offer"),
    (5, 5, "extend review", "bounded", "explicit consent and bounded", "extend V", "extend V and clear offer"),
    (6, 6, "declare readiness", "-", "-", "start V", "start V and clear offer"),
    (7, 7, "open dispute", "-", "-", "start D", "start D and clear offer"),
    (8, 8, "increase price", "expected E positive open", "price exposure positive open",
     "+E and grant full collection", "+E and clear offer without grant"),
    (9, 9, "return part of price", "expected E and new E in (0,E)", "expected E and delta in (0,E)",
     "refund delta and revoke grant", "refund delta and clear offer"),
    (10, 9, "return full price", "expected E>0", "expected E>0 and delta=E",
     "refund E and wait W if Q>0 else cancel", "refund E and clear offer and stay active"),
    (11, 11, "cancel pending", "expected E", "revised terms", "refund E then cancel", "refund E then cancel"),
    (11, None, "seller exit after acceptance", "expected E including zero", "-",
     "refund E and wait W if Q>0 else cancel", "removed"),
    (11, 24, "late refund", "expected E", "expected E",
     "refund E and forfeit Q into M", "refund E and forfeit Q into M"),
    (12, 12, "buyer receipt", "expected E", "expected E and phase", "settle(E,0)", "settle(E,0)"),
    (13, None, "seller collection", "expected E and grant", "-", "settle(E,0)", "removed"),
    (14, 14, "review due", "-", "agreed default", "settle(E,0)", "settle(E,0)"),
    (15, 15, "dispute due", "-", "-", "forfeit E and Q into F", "forfeit E and Q into F"),
    (16, 16, "release part of bond", "expected Q and delta in (0,Q)", "expected Q and delta in (0,Q)",
     "return delta including W", "return delta and clear offer"),
    (17, 16, "release full bond", "expected Q>0", "expected Q>0 and delta=Q",
     "return Q then cancel only in W", "return Q and clear offer and stay active"),
    (18, 18, "delivery missed", "-", "-", "refund E and forfeit Q into M", "refund E and forfeit Q into M"),
    (19, None, "wait for bond due", "W due", "-", "return Q then cancel", "removed"),
    (None, 20, "increase bond", "-", "bond exposure positive open", "-", "+Q and clear offer"),
    (None, 21, "submit or replace offer", "-", "observed package and valid split", "-", "replace maker and split"),
    (None, 22, "accept offer", "-", "observed package of other party", "-", "settle(x,y)"),
    (None, 23, "withdraw offer", "-", "own observed package", "-", "clear offer"),
)


def compare(details=None):
    digest = "8b2b71e801dc0a8557739a8edfe339714eaa5c0fc239e6451c6cbdae7a70ffd6"
    oracle, = [p for p in LEGACY.glob("05-*.py") if sha256(p.read_bytes()).hexdigest() == digest]
    old = runpy.run_path(str(oracle))
    phases = old["PHASES"]
    masks = defaultdict(set)
    totals = Counter()
    breakdown = defaultdict(Counter)
    if details:
        details.writerow(("sample", "role", "E", "quote_or_Q", "grant29", "paused", "assigned",
                          "valid_input", "old", "mapped", "decision", "money_changed",
                          "stage_changed", "grant_removed", "old_stage", "old_E", "old_Q", "old_R",
                          "old_price_in", "old_bond_in", "old_refund", "old_payout", "old_fee",
                          "old_release", "old_forfeit_E", "old_forfeit_Q", "old_clock",
                          *("new_" + k for k in Output._fields)))
    for p, who, e, q, grant, paused, assigned, match in product(
        phases, ROLES, (0, 1, 2, 100), (0, 1, 2, 20), *([range(2)] * 4)
    ):
        if not old["_possible"](p, e, q, grant, assigned):
            continue
        actor = 2 if who == "S" and not assigned else ROLES.index(who)
        phase = PHASE.get(p)
        for a in range(20):
            # Action 11 splits into rows 11, 12 and 13.
            index = a if a <= 11 else a + 2
            if a == 11 and p != "I":
                index = 13 if p in ("X=", "Y") else 12
            action, target, *_ = MAP[index]
            assert action == a
            prior = old["infer"](p, who, e, q, grant, paused, assigned, match, a)
            # Legacy action 9/16 here means a *strictly partial* return of one.
            # The full-unit request belongs to legacy 10/17 if the balance is one.
            amount = {0: 20, 8: 20, 9: int(e > 1), 10: e, 16: int(q > 1), 17: q}.get(a, 0)
            newer = None
            if target is not None and phase is not None:
                newer = decide(Input(phase, actor, target, 2, e, q, amount, 0, 0, paused, match, 250))
            if prior:
                masks[index, p, 29].add(who)
            if newer:
                masks[index, p, 33].add(who)
            decision = ("both" if newer else "lost") if prior else ("gained" if newer else "neither")
            totals[decision] += 1
            breakdown[index][decision] += 1
            changed = stage = removed = False
            if prior and newer:
                # Compare all ledger deltas and residuals, separately from stage and grant.
                old_money = (*prior[1:3], *prior[4:10], 0, *prior[10:12])
                new_money = (newer.e, newer.q, amount if target in (0, 8) else 0,
                             q if target == 3 else 0, *newer[3:])
                changed = old_money != new_money
                stage = prior[0] != STATES[newer.stage]
                removed = bool(prior[3])
                for label, value in (("money", changed), ("stage", stage), ("grant", removed)):
                    if value:
                        breakdown[index][label] += 1
            if details:
                details.writerow((p, who, e, q, grant, paused, assigned, match, a, target, decision,
                                  int(changed), int(stage), int(removed), *(prior or ("",) * 13),
                                  *(newer or ("",) * len(Output._fields))))
    assert sum(totals.values()) == 62640 and totals["both"] + totals["lost"] == 3428
    assert totals == Counter(both=3106, lost=322, neither=59212)
    outcomes = sum(breakdown.values(), Counter())
    assert (outcomes["money"], outcomes["stage"], outcomes["grant"]) == (0, 144, 414)
    # New-only operations do not have prior grant or assignment axes.
    for index, (a, target, *_rest) in enumerate(MAP):
        if a is None:
            for p, actor, maker in product(phases, range(3), range(3)):
                if p in PHASE and decide(Input(PHASE[p], actor, target, maker, 100, 20, 1, 60, 5, 0, 1, 250)):
                    masks[index, p, 33].add(ROLES[actor])
        assert any(masks[index, p, 29] for p in phases) == (a is not None)
        assert any(masks[index, p, 33] for p in phases) == (target is not None)
    return render_csv(phases, masks, breakdown), totals, outcomes


def render_csv(phases, masks, breakdown):
    buf = io.StringIO()
    out = writer(buf, lineterminator="\n")
    counts = ("both", "lost", "gained", "neither", "money", "stage", "grant")
    out.writerow(("id29", "id33", "intent", "guard29", "guard33", "result29", "result33",
                  *(f"{p}_{version}" for p in phases for version in (29, 33)), *counts))
    for index, mapping in enumerate(MAP):
        values = []
        for p in phases:
            for version in (29, 33):
                roles = masks[index, p, version]
                values.append("".join(r for r in ROLES if r in roles) or "-")
        counters = [breakdown[index][key] if mapping[0] is not None else "" for key in counts]
        out.writerow((*mapping, *values, *counters))
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Explicitly refresh candidate CSV and digest tests")
    mode.add_argument("--legacy-cells", action="store_true", help="Write historical projections to stdout")
    mode.add_argument("--cells", action="store_true", help="Write all candidate vectors to stdout")
    args = parser.parse_args()
    if args.legacy_cells:
        compare(writer(sys.stdout))
        return
    if args.cells:
        vectors(writer(sys.stdout))
        return
    csv_text, counts, effects = compare()
    block, total, yes = vectors()
    trace = HERE / "TEST-permissions.csv"
    test = HERE / "TESTMatrix33.t.sol"
    marker = "    // Generated from the two permission models. Regenerate with TESTMatrix33.py --write.\n"
    original = test.read_text()
    assert original.count(marker) == 1
    new = original.split(marker)[0] + marker + solidity(block)
    if args.write:
        trace.write_text(csv_text)
        test.write_text(new)
    if trace.read_bytes() != csv_text.encode() or test.read_bytes() != new.encode():
        raise SystemExit("TEST frozen matrix mismatch")
    print("TEST 29 projections:", dict(counts), "outcome changes on common permissions:",
          {k: effects[k] for k in ("money", "stage", "grant")})
    print("TEST 33 vectors:", total, "allowed", sum(yes.values()), "denied", total - sum(yes.values()))
    print("TEST 33 allowed count by action:", dict(sorted(yes.items())))


if __name__ == "__main__":
    main()
