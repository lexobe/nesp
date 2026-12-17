#!/usr/bin/env python3
"""#25，Python 3.10+ 和本机 z3py 4.13.3。
只读 #25 固定表与 2880 样例。用固定摘要核对逐格结果。
"""
import csv
import hashlib
import io
import itertools as it
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = HERE.parents[3] / "SPEC/commons/permissions-25.md"
TABLE_DIGEST = "cba915c2cdc0a7374d19fcfcf55ac6f3d198351172684c336e53ddae5f07fceb"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    check(sha(TABLE.read_bytes()) == TABLE_DIGEST, "issue 25 table")
    # Reconstruct the original spreadsheet export before verifying its digest.
    rows = (HERE / "baseline.csv").read_bytes().replace(b"\r\n", b"\n")
    check(
        sha(rows.replace(b"\n", b"\r\n"))
        == "953feb2edee61cc8c6557c30e110c59eb19cd97cbe6a120cc8128bddef19d619",
        "original 2880 cases",
    )


PH = (
    "待接包 履约期内 履约到期未交付 验收期内 验收到期 "
    "争议期内 争议到期 已结清 已取消 已罚没"
).split()
WHO = "买方 当前卖方 其他人".split()
ACT = (
    "普通入金 改选卖方 改罚没去向 接包 延履约期 延验收期 声明交付 发起争议 "
    "明确加价 部分降价 降至零 取消 主动付款 凭授权结清 超时结清 超时罚没"
).split()
INIT, X, XD, V, VD, D, DD, PAID, CANCEL, LOST = range(10)
B, S, OTHER = range(3)
(
    FUND,
    ASSIGN,
    POLICY,
    ACCEPT,
    DUE,
    REVIEW,
    READY,
    DISPUTE,
    UP,
    CUT,
    ZERO,
    STOP,
    PAY,
    TAKE,
    TIME,
    FORFEIT,
) = range(16)
LIVE = {X, V, D}
FINAL = {PAID, CANCEL, LOST}


# 阶段、身份、E、有效 R、暂停。未指定时原卖方归为其他人。
def permit(
    p,
    u,
    e,
    r,
    z,
    a,
    *,
    version=2,
    match=True,
    assigned=True,
    delta=1,
    target=1,
    longer=True,
    valid=True,
    received=True,
):
    if p in FINAL or not valid:
        return False
    b, s = u == B, u == S and assigned
    if a in (FUND, UP) and (z or delta <= 0 or not received or e + delta >= 2**256):
        return False
    if a == FUND:
        return p == INIT or version == 0 and p in {X, XD, V, VD}
    if a in (ASSIGN, POLICY):
        return p == INIT and b
    if a == ACCEPT:
        return p == INIT and s
    if a == READY:
        return p == X and s
    if a == DISPUTE:
        return (p in {X, V} and (b or s)) if version == 0 else b and p == V
    if a == DUE:
        return b and longer and (p == X or version == 0 and p == XD)
    if a == REVIEW:
        return s and longer and (p in {X, V} or version == 0 and p in {XD, VD})
    if a == TIME:
        return p == VD
    if a == FORFEIT:
        return p == DD
    if a == STOP:
        who = (b and p in {INIT, XD}) or (
            s and (p in {INIT, X, XD, V} or version == 2 and p == D)
        )
        return who and (version != 2 or match)
    if version == 0:
        return a == PAY and b and p in {X, XD, V}
    if not match:
        return False
    if a == PAY:
        return b and p in LIVE | {XD}
    if p not in LIVE:
        return False
    if a == TAKE:
        return s and r
    if a == UP:
        return b
    if a == CUT:
        return s and 0 < target < e
    if a == ZERO:
        return s and e > 0
    raise ValueError(a)


# 独立按阶段列出可用动作。与上方按动作编写的谓词逐一比对。
def by_phase(p, u, e, r, z, match, assigned):
    s = u if assigned or u != S else OTHER
    if p == INIT:
        allowed = ({ASSIGN, POLICY, STOP}, {ACCEPT, STOP}, set())[s]
        if not z:
            allowed.add(FUND)
    elif p == XD:
        allowed = ({STOP, PAY}, {STOP}, set())[s]
    elif p in {VD, DD}:
        allowed = {TIME if p == VD else FORFEIT}
    elif p in FINAL:
        allowed = set()
    elif s == B:
        allowed = {PAY}
        if not z:
            allowed.add(UP)
        if p == X:
            allowed.add(DUE)
        if p == V:
            allowed.add(DISPUTE)
    elif s == S:
        allowed = {STOP}
        if p == X:
            allowed.add(READY)
        if p in {X, V}:
            allowed.add(REVIEW)
        if e:
            allowed.add(ZERO)
        if e > 1:
            allowed.add(CUT)
        if r:
            allowed.add(TAKE)
    else:
        allowed = set()
    if not match:
        allowed -= {PAY, TAKE, UP, CUT, ZERO}
        allowed.discard(STOP)
    return allowed


def starts():
    for p, u, e, r, z in it.product(
        range(10), range(3), (0, 1, 100), (False, True), (False, True)
    ):
        if (r and (not e or p not in LIVE)) or (p in FINAL and e):
            continue
        yield p, u, e, r, z


def fee(a, bps, enabled=True):
    return (a // 10000 * bps + (a % 10000) * bps // 10000) if enabled and a else 0


# 单笔增量，不读取其他订单，不模拟外部转账。取消与降零共用一条逻辑。
def step(p, e, r, a, *, n=1, delta=1, bps=500, enabled=True, lock=False, version=2):
    events = []
    dep = refund = seller = f = donated = locked = 0
    before = e
    if a in (FUND, UP):
        dep = delta
        e += delta
        r = a == UP
        events.append("EscrowDeposited")
        if r:
            events.append("AmountAdjusted")
    elif a in (STOP, ZERO):
        refund = e
        e = 0
        r = False
        if version == 1 and a == ZERO:
            events.append("AmountAdjusted")
        if refund:
            events.append("Refund")
        p = PAID if version == 1 and a == ZERO else CANCEL
        events.append("Settled.FullRefund" if p == PAID else "Cancelled")
    elif a == CUT:
        refund = e - n
        e = n
        r = False
        events += ["AmountAdjusted", "Refund"]
    elif a in {PAY, TAKE, TIME}:
        f = fee(e, bps, enabled)
        seller = e - f
        p = PAID
        e = 0
        r = False
        if seller:
            events.append("Payout")
        if f:
            events.append("Fee")
        events.append(
            "Settled." + {PAY: "Client", TAKE: "Contractor", TIME: "Timeout"}[a]
        )
    elif a == FORFEIT:
        if lock:
            locked = e
        else:
            donated = e
        p = LOST
        e = 0
        r = False
        events.append("Forfeited")
    else:
        events.append(
            {
                ASSIGN: "ContractorSet",
                POLICY: "ForfeitPolicySet",
                ACCEPT: "Accepted",
                READY: "ReadyMarked",
                DISPUTE: "DisputeRaised",
                DUE: "DueExtended",
                REVIEW: "ReviewExtended",
            }[a]
        )
        if a == ACCEPT:
            p = X
            r = False
        if a == READY:
            p = V
        if a == DISPUTE:
            p = D
    check(before + dep == e + refund + seller + f + donated + locked, "单步守恒")
    check(min(e, dep, refund, seller, f, donated, locked) >= 0, "负额")
    check(not r or (p in LIVE and e > 0), "授权")
    check(p not in FINAL or (e == 0 and not r), "终态")
    check(
        events.count("Refund") == int(refund > 0)
        and events.count("Fee") == int(f > 0)
        and events.count("Payout") == int(seller > 0),
        "入账次数",
    )
    check(events.count("EscrowDeposited") == int(dep > 0), "入金次数")
    check(
        sum(t.startswith(("Settled.", "Cancelled", "Forfeited")) for t in events)
        == int(p in FINAL),
        "终局次数",
    )
    return p, e, r, (dep, refund, seller, f, donated, locked), tuple(events)


LABELS = [
    "增加托管，不授予收款权",
    "替换或清空指定卖方",
    "改变接包前罚没去向",
    "进入履约，初始无收款权",
    "履约时长严格增加",
    "验收时长严格增加",
    "进入验收，保留授权",
    "进入争议，保留授权",
    "增加托管，授权立即结清全部新额",
    "立即退差，清权，阶段不变",
    "取消，剩余款全退，清权，零费",
    "取消，剩余款全退，清权，零费",
    "按当前额结清，清权",
    "按当前额结清，清权",
    "按当前额结清，清权",
    "仅罚没剩余款，清权",
]


def effect(ok, k, a, v):
    if not ok:
        return "拒绝"
    p, e, r, m, ev = step(k[0], k[2], k[3], a, version=v)
    return PH[p] + " · " + " → ".join(ev)


def matrix():
    src = list(
        csv.reader((HERE / "baseline.csv").open(encoding="utf-8-sig"))
    )
    rows = [
        src[0][:6]
        + [
            "草案判定",
            "#24",
            "#25",
            "变化",
            "#25结果",
            "事件示例（只记正额入账）",
            "备注",
        ]
    ]
    pool = {}
    for k in starts():
        p, u, e, r, z = k
        for a in range(16):
            pool[
                (
                    PH[p],
                    WHO[u],
                    str(e),
                    "有" if r else "无",
                    "是" if z else "否",
                    ACT[a],
                )
            ] = (k, a)
    check(len(pool) == len(src) - 1 == 2880, "笛卡尔积")
    stats = Counter()
    for row in src[1:]:
        k, a = pool.pop(tuple(row[:6]))
        p, u, e, r, z = k
        old = permit(*k, a, version=1)
        new = permit(*k, a)
        check(new == (a in by_phase(*k, True, True)), row)
        check(
            row[6:] == (["允许", LABELS[a]] if new else ["拒绝", "不改变状态与资金"]),
            row,
        )
        result = effect(new, k, a, 2)
        kind = (
            ("新增入口" if e else "新增零额终结")
            if new and not old
            else ("改终态与事件" if old and new and a == ZERO else "不变")
        )
        check(not old or new, "不得意外删权")
        stats[kind] += 1
        stats["旧允许"] += old
        stats["新允许"] += new
        notes = []
        if new and not e and a in (PAY, TIME):
            notes.append("免费完成")
        if new and not e and a in (STOP, FORFEIT):
            notes.append("零额无资金分录")
        if new and a == STOP:
            notes.append("统一核额")
        if new and a == ZERO:
            notes.append("只在三个活动窗口受理")
        rows.append(
            row[:7]
            + [
                effect(old, k, a, 1),
                "允许" if new else "拒绝",
                kind,
                row[7],
                result,
                "；".join(notes),
            ]
        )
    check(
        not pool
        and stats["新允许"] == 266
        and stats["旧允许"] == 256
        and (stats["新增入口"], stats["新增零额终结"], stats["改终态与事件"])
        == (8, 2, 24),
        stats,
    )
    check(sum(x[5] == "主动付款" and x[2] == "0" and x[8] == "允许"
              for x in rows[1:]) == 8, "零额付款")
    check(sum(x[5] == "超时结清" and x[2] == "0" and x[8] == "允许"
              for x in rows[1:]) == 6, "零额超时")
    check(sum(k[0] in {INIT, XD} and k[1] == S and k[2] > 0
              and permit(*k, STOP) and not permit(*k, ZERO)
              for k in starts()) == 8, "降零别名")
    return rows, dict(stats)


def extended():
    checks = Counter()
    # 生成实际时点，允许以前取得的授权位在到期后仍存储。
    for k in starts():
        p, u, e, r, z = k
        for match, assigned in it.product((False, True), repeat=2):
            if not assigned and p != INIT:
                continue
            oracle = by_phase(*k, match, assigned)
            for a in range(16):
                ok = permit(*k, a, match=match, assigned=assigned)
                check(ok == (a in oracle), (k, a, match, assigned))
                checks["角色暂停旧额及未指定"] += 1
                if not match and a == STOP and permit(*k, a, assigned=assigned):
                    check(not ok, "取消核额")
                    checks["旧草案错额取消已拒绝"] += 1
                if not ok:
                    continue
                if a == STOP and u == S and p in LIVE and e and match:
                    check(step(p, e, r, a) == step(p, e, r, ZERO), "降零与取消")
                if a in (FUND, UP):
                    for amt, paid in [(0, True), (1, False), (2**256 - e, True)]:
                        check(not permit(*k, a, delta=amt, received=paid), "入金条件")
                if a in (DUE, REVIEW):
                    check(not permit(*k, a, longer=False), "严格延长")
                if a in (ASSIGN, POLICY):
                    check(not permit(*k, a, valid=False), "目标")
                if a == CUT:
                    check(not permit(*k, a, target=e), "等额")
        for a in range(16):
            if not permit(*k, a):
                continue
            for rate, receiver, lock in it.product(
                (0, 1, 500, 9999, 10000), ("无", "买方", "卖方", "独立"), (False, True)
            ):
                q, y, g, m, ev = step(
                    p, e, r, a, n=1, bps=rate, enabled=receiver != "无", lock=lock
                )
                paid = a in (PAY, TAKE, TIME)
                gross = e if paid else 0
                want = gross * rate // 10000 if receiver != "无" else 0
                refund = e if a in (ZERO, STOP) else e - 1 if a == CUT else 0
                loss = e if a == FORFEIT else 0
                check(
                    m
                    == (
                        int(a in (UP, FUND)),
                        refund,
                        gross - want,
                        want,
                        0 if lock else loss,
                        loss if lock else 0,
                    ),
                    "精确分配",
                )
                accounts = Counter()
                for who, amount in zip(("买方", "卖方", receiver), m[1:4]):
                    accounts[who] += amount
                check(
                    sum(accounts.values()) == refund + gross and not accounts["无"],
                    "同址按类型",
                )
                if a in (STOP, ZERO):
                    check(q == CANCEL and ev[-1] == "Cancelled", "取消")
                if paid:
                    check(q == PAID and ev[-1].startswith("Settled."), "成交")
                if loss or a == FORFEIT:
                    check(q == LOST and ev == ("Forfeited",), "罚没")
                if q in FINAL:
                    check(
                        not any(
                            permit(q, w, y, g, z, x)
                            for w in range(3)
                            for x in range(16)
                        ),
                        "重复处分",
                    )
                if a in (READY, DISPUTE, DUE, REVIEW):
                    check(r == g and y == e, "保权")
                checks["逐项分账及事件"] += 1
    for start, phase, e, raw, z, u in it.product(
        (0, 31, 2**48 - 1),
        (X, V, D),
        (0, 1, 100),
        (False, True),
        (False, True),
        range(3),
    ):
        if not e and raw:
            continue
        for duration in (1, 23, 2**48 - 1):
            for offset in (-1, 0, 1):
                now = start + duration + offset
                live = now < start + duration
                pp = phase if live else phase + 1
                k = pp, u, e, raw and live, z
                acts = {a for a in range(16) if permit(*k, a)}
                check(acts == by_phase(*k, True, True), "时点")
                if offset >= 0:
                    expect = {
                        VD: {TIME},
                        DD: {FORFEIT},
                        XD: ({STOP, PAY}, {STOP}, set())[u],
                    }
                    check(acts == expect[pp], "到期优先")
                checks["三时点动作集合"] += 1
    # 同一单先预延，再交付，再多次延长验收，旧截止不能提前终结。
    start = 30
    due = 10
    rev = 11
    for a, u, value in ((REVIEW, S, 17), (DUE, B, 15), (REVIEW, S, 19)):
        check(
            permit(
                X, u, 100, True, False, a, longer=value > (due if a == DUE else rev)
            ),
            "预延",
        )
        if a == DUE:
            due = value
        else:
            rev = value
    ready = start + due - 1
    check(
        ready >= start + 10
        and ready < start + due
        and permit(X, S, 100, True, False, READY),
        "新履约窗",
    )
    for value in (21, 25):
        now = ready + rev - 1
        check(
            now < ready + rev
            and permit(V, S, 100, True, False, REVIEW, longer=value > rev),
            "延验",
        )
        rev = value
    check(
        permit(V, B, 100, True, True, DISPUTE)
        and not permit(VD, B, 100, False, True, DISPUTE),
        "争议截止",
    )
    check(
        not permit(D, S, 100, True, False, REVIEW)
        and not permit(DD, S, 100, False, False, STOP),
        "争议不可延",
    )
    # 同额返回，授权取决于最后一次调价。
    q, e, r = X, 100, False
    for a, n, d in [(UP, 0, 20), (CUT, 100, 0), (CUT, 60, 0), (UP, 0, 40)]:
        check(
            permit(q, B if a == UP else S, e, r, False, a, delta=d, target=n),
            "连续调价",
        )
        q, e, r, _, _ = step(q, e, r, a, n=n, delta=d)
        if e == 100:
            check(permit(q, S, e, r, False, TAKE) == (a == UP), "同额回归")
    # 选人前后，用直接调用者分类，不给赠款人或治理任何额外权限。
    for prior, new in (("S", "T"), ("S", None), (None, "S"), ("S", "S")):
        for who in ("B", "S", "T"):
            role = B if who == "B" else S if who == new else OTHER
            check(
                permit(INIT, role, 100, False, True, ACCEPT, assigned=new is not None)
                == (who == new),
                "指定与改选",
            )
            check(
                permit(INIT, role, 100, False, True, STOP, assigned=new is not None)
                == (who in ("B", new)),
                "待接包取消",
            )
            checks["改选与清空后身份"] += 1
    # 前史角色三类，历史窗口正锚点，排除新版本独有的授权位。
    for k in starts():
        p, u, e, r, z = k
        if r:
            continue
        for a in range(16):
            old = permit(*k, a, version=0)
            current = permit(*k, a, version=1)
            if old != current:
                checks["前史→直接旧版 " + ACT[a] + (" 收窄" if old else " 扩展")] += 1
    check(checks["旧草案错额取消已拒绝"] == 60, "错额样例数")
    return dict(checks)


def create(
    bps,
    recipient,
    validator,
    paused,
    selfdeal,
    combined,
    amount,
    asset,
    value,
    actual,
    old=False,
):
    if (
        paused
        or selfdeal
        or not 0 <= bps <= 65535
        or (bps > 10000 and (not old or recipient))
    ):
        return None
    if recipient and bps and validator != "同意":
        return None
    if combined:
        if amount <= 0 or (
            value != amount if asset == "ETH" else value != 0 or actual != amount
        ):
            return None
    elif value:
        return None
    return (
        INIT,
        amount if combined else 0,
        False,
        ("OrderCreated",)
        + (("EscrowDeposited",) if combined else ())
        + ("ForfeitPolicySet",),
    )


def creation():
    cases = diff = 0
    for b, h, v, p, selfdeal, c, t in it.product(
        (0, 9999, 10000, 10001, 65535),
        (False, True),
        ("未设", "拒绝", "同意"),
        (False, True),
        (False, True),
        (False, True),
        ("ETH", "ERC20"),
    ):
        val = int(c and t == "ETH")
        opts = b, h, v, p, selfdeal, c, 1, t, val, 1
        res = create(*opts)
        prev = create(*opts, old=True)
        valid = not (p or selfdeal) and (not b or not h or v == "同意")
        check(bool(res) == (valid and b <= 10000), "新费率")
        check(bool(prev) == (valid and (not h or b <= 10000)), "旧费率")
        if res:
            check(res[3][-1] == "ForfeitPolicySet" and len(res[3]) == 2 + c, "创建事件")
        cases += 1
        diff += prev != res
    for asset, value, actual in [
        ("ETH", 0, 0),
        ("ETH", 2, 2),
        ("ERC20", 1, 1),
        ("ERC20", 0, 0),
        ("ERC20", 0, 2),
    ]:
        check(
            create(0, False, "未设", False, False, True, 1, asset, value, actual)
            is None,
            "不符",
        )
    return cases, diff


def traces():
    # 两币种各自独立，共用钱包、同币多单、费收方可与双方重合。
    cases = 0
    for terminal, bps, fr, lock in it.product(
        (STOP, ZERO, PAY, TAKE, TIME, FORFEIT), (0, 500, 10000), ("B", "S", "F"), (0, 1)
    ):
        cash = Counter()
        esc = Counter()
        balances = Counter()
        don = Counter()
        locked = Counter()
        extra = Counter()

        def reconcile(token):
            check(
                cash[token]
                == sum(v for (t, _), v in esc.items() if t == token)
                + sum(v for (t, _), v in balances.items() if t == token)
                + don[token]
                + locked[token]
                + extra[token],
                "逐币总账",
            )

        for t in ("ETH", "ERC20"):
            cash[t] += 7
            extra[t] += 7
            for oid in (1, 2):
                k = (t, oid)
                p, e, r = INIT, 0, False
                tot = [0] * 6
                seq = [(FUND, OTHER), (ACCEPT, S), (CUT, S), (UP, B), (READY, S)]
                if terminal != TIME:
                    seq.append((DISPUTE, B))
                seq.append(
                    (
                        terminal,
                        {
                            PAY: B, TAKE: S, STOP: S, ZERO: S,
                            TIME: OTHER, FORFEIT: OTHER,
                        }[terminal],
                    )
                )
                for a, u in seq:
                    if a in (TIME, FORFEIT):
                        p += 1
                        r = False
                    d = 100 if a == FUND else 20
                    check(permit(p, u, e, r, False, a, delta=d, target=60), "旅程权限")
                    p, e, r, m, events = step(
                        p, e, r, a, n=60, delta=d, bps=bps, lock=lock
                    )
                    tot = [x + y for x, y in zip(tot, m)]
                    esc[k] = e
                    cash[t] += m[0]
                    don[t] += m[4]
                    locked[t] += m[5]
                    for who, amt in zip(("B", "S", fr), m[1:4]):
                        balances[t, who] += amt
                    check(tot[0] == e + sum(tot[1:]), "累计实收")
                    reconcile(t)
                    if a == CUT:
                        amount = balances[t, "B"]
                        check(amount >= 40, "已退未提")
                        cash[t] -= amount
                        balances[t, "B"] = 0
                        reconcile(t)
                check(tot[0] == 120 and not e and not r, "终局")
                if terminal in (STOP, ZERO):
                    check(tot == [120, 120, 0, 0, 0, 0], "全退不重复")
                elif terminal == FORFEIT:
                    check(tot[1:4] == [40, 0, 0] and sum(tot[4:]) == 80, "仅罚剩余")
                else:
                    check(
                        tot[1:4] == [40, 80 - 80 * bps // 10000, 80 * bps // 10000],
                        "正额成交",
                    )
                cases += 1
            if don[t]:
                amount = don[t]
                don[t] -= amount
                cash[t] -= amount
                reconcile(t)
            for who in ("B", "S", "F"):
                amount = balances[t, who]
                if amount:
                    cash[t] -= amount
                    balances[t, who] = 0
                    reconcile(t)
            check(cash[t] == extra[t] + locked[t], "锁定及额外")
    check(fee(19, 500) + fee(19, 500) == 0 and fee(38, 500) == 1, "逐单取整")
    return cases


def read_grid():
    rows = [line.split("|")[1:-1] for line in TABLE.read_text().splitlines()
            if line.startswith("|")][2:]
    check(len(rows) == 16, "actions")
    masks = []
    for index, row in enumerate(rows):
        check(len(row) == 10 and row[0] == ACT[index], row)
        masks.append("".join(row[1:9]).translate(str.maketrans("BS—", "买卖·")))
    return masks


def symbolic():
    import z3 as z

    A, L, Not, If = z.And, z.Or, z.Not, z.If
    p, u, e, n, d, a, g, t, old, bps = z.Ints(
        "phase role E N delta action anchor now expected bps"
    )
    raw, paused, assigned, enabled, received, valid, longer = z.Bools(
        "grant paused assigned charged received valid longer"
    )
    span = z.Int("duration")
    maximum = 2**256 - 1
    limit = 2**48 - 1
    end = g + span
    live = t < end
    # 七个持久状态，表的到期列由真实时间关系导出。
    i, x, v, h = (p == j for j in range(4))
    active = L(x, v, h)
    locked = A(L(v, h), Not(live))
    buyer = u == B
    seller = A(u == S, assigned)
    R = A(active, live, raw)
    eq = old == e
    base = A(
        p >= 0,
        p < 7,
        u >= B,
        u <= OTHER,
        a >= 0,
        a < 16,
        e >= 0,
        e <= maximum,
        old >= 0,
        old <= maximum,
        n >= 0,
        n <= maximum,
        d >= 0,
        d <= maximum,
        g >= 0,
        g <= limit,
        span > 0,
        span <= limit,
        t >= g,
        t <= maximum,
        bps >= 0,
        bps <= 65535,
        z.Implies(raw, A(active, e > 0)),
        z.Implies(active, assigned),
        z.Implies(p >= 4, e == 0),
    )
    validIn = A(Not(paused), received, d > 0, d <= maximum - e)
    # 规则推导，按阶段推进、单方让利、履约例外、已锁定方向依次列出可行主体。
    stage = L(
        A(i, buyer, L(a == ASSIGN, a == POLICY, a == STOP)),
        A(i, seller, L(a == STOP, a == ACCEPT)),
        A(i, a == FUND, validIn),
        A(x, live, seller, a == READY),
        A(v, live, buyer, a == DISPUTE),
        A(longer, live, L(A(x, buyer, a == DUE), A(L(x, v), seller, a == REVIEW))),
    )
    concede = A(
        active,
        live,
        L(
            A(buyer, eq, L(a == PAY, A(a == UP, validIn))),
            A(
                seller,
                L(
                    a == STOP,
                    A(a == ZERO, e > 0, n == 0, eq),
                    A(a == CUT, n > 0, n < e, eq),
                    A(a == TAKE, raw, eq),
                ),
            ),
        ),
    )
    overdue = A(x, Not(live), L(A(a == STOP, L(buyer, seller)), A(a == PAY, buyer, eq)))
    grant = A(
        valid,
        L(a != STOP, eq),
        If(locked, If(v, a == TIME, a == FORFEIT), L(stage, concede, overdue)),
    )
    # 直接从规范读取 128 个格。表的附加条件独立写成按动作的守卫。
    col = If(
        i, 0, If(x, If(live, 1, 2), If(v, If(live, 3, 4), If(h, If(live, 5, 6), 7)))
    )
    role = {
        "·": False,
        "买": u == 0,
        "卖": A(assigned, u == 1),
        "双": L(u == 0, A(assigned, u == 1)),
        "全": True,
    }
    guards = [
        A(received, d >= 1, e + d <= maximum, Not(paused)),
        True,
        True,
        assigned,
        longer,
        longer,
        True,
        True,
        A(old == e, Not(paused), received, d >= 1, e + d <= maximum),
        A(eq, n >= 1, e > n),
        A(eq, e >= 1, n == 0),
        old == e,
        eq,
        A(eq, R),
        True,
        True,
    ]
    table = A(
        valid,
        L(
            *[
                A(
                    a == j,
                    guards[j],
                    L(*[A(col == k, role[c]) for k, c in enumerate(mask)]),
                )
                for j, mask in enumerate(read_grid())
            ]
        ),
    )
    results = []

    def claim(name, assumption, bad):
        s = z.Solver()
        s.set(timeout=10000)
        s.add(assumption)
        check(s.check() == z.sat, name + " 空前提")
        s.add(bad)
        answer = s.check()
        check(
            answer == z.unsat,
            (
                name,
                str(answer),
                str(s.model()) if answer == z.sat else s.reason_unknown(),
            ),
        )
        results.append(name + "：前提可满足，否定式 unsat")

    claim("原则与主表双向一致", base, grant != table)
    claim(
        "验收或争议到期只许且必许相应公共动作",
        A(base, valid, locked),
        grant != L(A(v, a == TIME), A(h, a == FORFEIT)),
    )
    claim(
        "履约到期保留三项选择",
        A(base, x, Not(live), eq, valid),
        grant != L(A(a == STOP, u != OTHER), A(a == PAY, buyer)),
    )
    claim("终态封闭", A(base, p >= 4), grant)
    claim("暂停阻止资金流入", A(base, paused, L(a == FUND, a == UP)), grant)
    claim(
        "调价结清及核额取消拒绝错额",
        A(
            base,
            Not(eq),
            L(a == UP, a == CUT, a == ZERO, a == PAY, a == TAKE, a == STOP),
        ),
        grant,
    )
    claim(
        "未指定卖方不得行使卖方专权",
        A(base, i, Not(assigned), u == S),
        A(grant, a != FUND),
    )
    claim("无授权不可直接收款", A(base, a == TAKE, Not(R)), grant)
    claim(
        "可降零必可同条件取消",
        A(base, grant, a == ZERO),
        Not(z.substitute(grant, (a, z.IntVal(STOP)))),
    )
    # 用直接旧版权限作对照。取消始终核额。
    before = A(
        valid, L(A(buyer, L(i, A(x, t >= end))), A(seller, L(i, x, A(v, t < end))))
    )
    claim(
        "旧额匹配时取消新增恰为争议期内卖方",
        A(base, a == STOP, valid, eq),
        (grant != before) != A(seller, h, live),
    )
    # 在作用域内任意 E 和合法费率检查入账。Z3 整数模型不模拟 Solidity 外部代码。
    cancel = L(a == ZERO, a == STOP)
    pay = L(a == PAY, a == TAKE, a == TIME)
    burn = a == FORFEIT
    gross = If(pay, e, 0)
    F = If(A(enabled, bps > 0, gross > 0), gross * bps / 10000, 0)
    net = gross - F
    refund = If(cancel, e, If(a == CUT, e - n, 0))
    incoming = If(L(a == UP, a == FUND), d, 0)
    closed = L(cancel, pay, burn)
    result = If(closed, 0, If(a == CUT, n, e + incoming))
    policy = z.Bool("donate")
    donation = If(A(policy, burn), e, 0)
    reserve = If(A(Not(policy), burn), e, 0)
    steps = A(base, grant, bps <= 10000)
    claim(
        "单步分配守恒",
        steps,
        e + incoming != result + refund + net + F + donation + reserve,
    )
    claim(
        "终局唯一且终态零托管",
        A(steps, closed),
        L(result != 0, z.Sum(*[If(w, 1, 0) for w in (cancel, pay, burn)]) != 1),
    )
    claim(
        "全退只退剩余且无费",
        A(steps, cancel),
        L(refund != e, F != 0, net != 0, reserve + donation != 0),
    )
    claim("非成交与零额不收费", A(steps, L(Not(pay), e == 0)), F != 0)
    claim("收费不超过毛额", A(base, bps <= 10000), L(F > gross, F < 0))
    ok = z.Bool("validatorOK")
    createOK = A(Not(paused), valid, bps <= 10000, L(Not(enabled), bps == 0, ok))
    claim("两入口共用建单上限", A(base, bps > 10000), createOK)
    claim(
        "百分之百费率仍为正额成交",
        A(steps, pay, e > 0, enabled, bps == 10000),
        L(F != e, net != 0, cancel),
    )
    # 对表中每个填有角色的动作与阶段格检查存在性，只证明抽象前提有解。
    checked = 0
    for j, mask in enumerate(read_grid()):
        for k, code in enumerate(mask):
            if code == "·":
                continue
            for actor in {"买": [0], "卖": [1], "双": [0, 1], "全": [0, 1, 2]}[code]:
                s = z.Solver()
                s.set(timeout=5000)
                s.add(base, grant, a == j, col == k, u == actor)
                check(s.check() == z.sat, ("无可行样例", j, k, actor))
                checked += 1
    results.append(
        "所有非空格按身份存在性 sat，共 " + str(checked) + " 个动作阶段身份组"
    )
    # 先满足再终结，第二次尝试必须重判。此处终局映射由三个动作类给出。
    nextstage = If(cancel, 6, If(pay, 4, If(burn, 5, p)))
    second = z.Int("second")
    again = z.substitute(
        grant, (p, nextstage), (a, second), (e, result), (raw, z.BoolVal(False))
    )
    claim("终局后不得再次处分", A(steps, closed, second >= 0, second < 16), again)
    claim("付款与全退互不重叠", steps, A(cancel, pay))
    claim(
        "罚没恰入一池",
        A(steps, burn),
        L(
            donation + reserve != e,
            A(donation > 0, reserve > 0),
            refund > 0,
            F > 0,
            net > 0,
        ),
    )
    # 商余恒等式用乘积变量代入，避免非线性整数除法的不确定性。
    hi, lo = z.Ints("hi lo")
    claim(
        "费率公式的商余分解",
        A(hi >= 0, lo >= 0),
        (10000 * hi + lo) / 10000 != hi + lo / 10000,
    )
    return results


def administration():
    # 非订单动作按角色并集。独立检查额外治理身份不会改变订单动作集合。
    rules = 0
    for gov, pending, eta, bal, amount, pool, paused in it.product(
        [0, 1], [0, 1], [0, 99, 100, 101], [0, 3], [0, 1, 3, 4], [0, 3], [0, 1]
    ):
        now = 100
        can = {
            "提名": bool(gov),
            "接任": bool(pending),
            "验证器": bool(gov),
            "排期": bool(gov),
            "撤排期": bool(gov),
            "执行": 0 < eta <= now,
            "提捐赠": bool(gov and 0 < amount <= pool),
            "个人提款": bal > 0,
            "读取": True,
        }
        permitted = {"读取"}
        if gov:
            permitted.update(["提名", "验证器", "排期", "撤排期"])
            if amount and amount <= pool:
                permitted.add("提捐赠")
        if pending:
            permitted.add("接任")
        if eta in (99, 100):
            permitted.add("执行")
        if bal:
            permitted.add("个人提款")
        check({k for k, v in can.items() if v} == permitted, "治理与读取")
        rules += 1
    return rules


def main():
    check(not sys.argv[1:], "unexpected options")
    inputs()
    rows, counts = matrix()
    ext = extended()
    cc, diff = creation()
    report = {
        "输入": "#25 规范与旧矩阵摘要通过",
        "抽象范围": "设计模型，未执行合约或沿用旧证明",
        "矩阵": {
            "起点": len(list(starts())),
            "行": len(rows) - 1,
            "缺重": 0,
            "草案判定及文字差异": 0,
            **counts,
        },
        "扩展枚举": ext,
        "建单组合": cc,
        "建单组合判定变化": diff,
        "不符入金补例": 5,
        "多单逐币轨迹中的订单数": traces(),
        "非订单角色组合": administration(),
        "符号检查": symbolic(),
    }
    import z3

    report["Z3"] = z3.get_version_string()
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    summary = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    check(sha(out.getvalue().encode("utf-8-sig")) == "70186c928035a11dce6830e183d2cf18b247d281d30faf03addcf34a07b9ebe1", "matrix mismatch")
    check(sha(summary.encode()) == "fed7da972bb9b8be875945203e5b1a8d63d5b6637b0a4e4580fc1d5d1d535250", "proof mismatch")
    print(summary)


if __name__ == "__main__":
    main()
