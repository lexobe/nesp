#!/usr/bin/env python3
"""TEST NESP #29 由候选原则反推。仅本地、标准库，内审不作为正式协议。
来源 d70448d7 和本次 1A、2B、3A、4、5A、6C、7。
独立检查者 reverse29 单独构造权限集合，再按金额残差核算后态。
I 的 q 是报价，I 的 Q 后只记实押。无角色钱包、外部调用、文件写入。
"""

from itertools import product
from collections import Counter

LIVE = frozenset("XVD")
FIN = frozenset("CLFM")
PHASES = "I X X= Y H= H+ V V= V+ D D= D+ W W= W+ C L F M".split()
PUBLIC_CLOSE = {"H=":18, "H+":18, "V=":14, "V+":14,
                "D=":15, "D+":15, "W=":19, "W+":19}
GUARDED = frozenset((3,8,9,10,11,12,13,16,17))
MAX = (1 << 256) - 1

def _possible(p, e, q, r, s):
    if p not in PHASES or not 0 <= e <= MAX or not 0 <= q <= MAX:
        return False
    if r and (p not in LIVE or e == 0):
        return False
    if p in FIN:
        return not (e or q)
    if p != "I" and not s:
        return False
    if p.startswith("W") and (e or not q):
        return False
    return True

def _choices(p,u,e,q,r,z,s,m):
    """时点先确定准许的转移集合，未列即拒。"""
    if u not in ("B","S","O") or not _possible(p,e,q,r,s) or p in FIN:
        return set()
    if p in PUBLIC_CLOSE:
        return {PUBLIC_CLOSE[p]}
    if p in ("X=", "Y"):
        return {11,12} if u=="B" and m else set()

    candidates=set()
    if p=="I":
        if u=="B":
            candidates.update([1,2,11])
        if u=="S" and s:
            candidates.update([3,11])
        # 明确实收的锁定发生在接包，不发生在报价时。
        if not z and e <= MAX-20:
            candidates.add(0)
        if z and q:
            candidates.discard(3)

    # 退押与 R 相互独立。待清押已失去价格处置权。
    if p in LIVE or p=="W":
        if u=="B" and q:
            candidates.add(17)
            if q > 1:
                candidates.add(16)

    if p in LIVE:
        if u=="B":
            candidates.add(12)
            if p=="X":
                candidates.add(4)
            if p=="V":
                candidates.add(7)
            if not z and e <= MAX-20:
                candidates.add(8)
        if u=="S":
            candidates.add(11)
            if p=="X":
                candidates.add(6)
            if p in ("X","V"):
                candidates.add(5)
            if e>0:
                candidates.add(10)
            if e>1:
                candidates.add(9)
            if r:
                candidates.add(13)
    if not m:
        candidates.difference_update(GUARDED)
    return candidates

def _settle_amount(e, bps, payable_recipient):
    fee=(e*bps)//10000 if payable_recipient else 0
    return e-fee,fee

def infer(p,u,e,q,r,z,s,m,a):
    """左闭到期时钟；每项金额为原币最小单位。其余参数默认合法。
    输出 (状态,E,Q,R,价实收,押实收,退价,卖方净额,费,退押,罚价,罚押,时钟)。
    输入 r 为执行时的有效收款权。拒绝返回 None。
    """
    if a not in _choices(p,u,e,q,r,z,s,m):
        return None
    before_q = 0 if p=="I" else q
    price_in = 20 if a in (0,8) else 0
    bond_in = q if a==3 else 0

    # 分配所有权；零额动作只改变状态，不虚造正额入账。
    pay = a in (12,13,14)
    missed = a==18 or (a==11 and p in ("X=","Y"))
    stop_sell = a in (10,11) and p in LIVE
    late_dispute = a==15

    buyer = e if a in (10,11,18) else int(a==9)
    seller,fee = _settle_amount(e,250,True) if pay else (0,0)
    returned_q = before_q if pay or a in (17,19) else int(a==16)
    lost_e = e if late_dispute else 0
    lost_q = before_q if late_dispute or missed else 0

    # 后余额是输入与已分配之差。两资产不作价值折算。
    ep=e+price_in-buyer-seller-fee-lost_e
    qp=before_q+bond_in-returned_q-lost_q
    grant=int(a==8 or (r and a in (4,5,6,7,16,17)))

    # 事件优先，不借双零余额反推成交。
    if pay:
        state="L"
    elif missed:
        state="M"
    elif late_dispute:
        state="F"
    elif stop_sell:
        state="W" if qp else "C"
    elif p=="I" and a==11 or p.startswith("W") and a in (17,19):
        state="C"
    else:
        state={3:"X",6:"V",7:"D"}.get(a,p)
    if state in FIN:
        clock="clear"
    elif stop_sell:
        clock="freeze"
    else:
        clock={3:"startX",4:"extendX",5:"extendV",6:"startV",7:"startD"}.get(a,"keep")
    return (state,ep,qp,grant,price_in,bond_in,buyer,seller,fee,returned_q,lost_e,lost_q,clock)

def TEST_reverse():
    if not __debug__:
        raise SystemExit("请不用 -O")
    hits=Counter()
    total=0
    passed=0
    for p,u,e,q,r,z,s,m in product(PHASES,("B","S","O"),(0,1,2,100),(0,1,2,20),range(2),range(2),range(2),range(2)):
        if not _possible(p,e,q,r,s):continue
        for a in range(20):
            total+=1
            out=infer(p,u,e,q,r,z,s,m,a)
            if out is None:continue
            passed+=1
            hits[a]+=1
            end,ep,qp,rp,ip,iq,b,w,f,h,le,lq,clock=out
            assert min(out[1:12])>=0
            assert ep<=MAX and qp<=MAX
            assert e+ip==ep+b+w+f+le
            assert (0 if p=="I" else q)+iq==qp+h+lq
            assert end not in FIN or (ep,qp,rp,clock)==(0,0,0,"clear")
            assert end!="W" or (not ep and qp and not rp)
            assert end in FIN or _possible(end,ep,qp,rp,s)
            if not m:assert a not in GUARDED
            if z:assert not ip and not iq
            if end=="L":assert f==e//40 and w+f==e
            if end!="L":assert f==w==0
            if end=="F":assert (le,lq)==(e,q)
            if end=="M":assert (b,lq)==(e,q)
            if end=="C":assert not le and not lq
            if a==10:assert out==infer(p,u,e,q,r,z,s,m,11)
            if a in (16,17):assert ep==e and rp==r
            if a in (8,9):assert qp==q
            # 同币同址时分录相加，异币分开核算。费收方可与收款人或退款人重合。
            for same,party,policy in product((False,True),("B","S","fee"),("donate","lock")):
                P,G="P","P" if same else "G"
                credits=Counter()
                for who,token,num in (("B",P,b),("S",P,w),(party,P,f),("S",G,h),(policy,P,le),(policy,G,lq)):
                    credits[who,token]+=num
                for token in {P,G}:
                    delta=(e+ip-ep if token==P else 0)+((0 if p=="I" else q)+iq-qp if token==G else 0)
                    assert delta==sum(n for (_,asset),n in credits.items() if asset==token)
    assert set(hits)==set(range(20))
    # 两个方向退还同窗可交换，包含原生免费单上的显式退出。
    for p,e,q in product(LIVE,(0,1,100),(1,20)):
        def run(k):
            state,ep,qp=p,e,q
            b=h=0
            for u,a in k:
                out=infer(state,u,ep,qp,0,False,True,True,a)
                assert out
                state,ep,qp=out[:3]
                b+=out[6]
                h+=out[9]
            return state,ep,qp,b,h
        paths=[('B',17),('S',11)]
        assert run(paths)==run(paths[::-1])==("C",0,0,e,q)
    for p in LIVE:
        assert infer(p,"B",0,0,0,0,1,1,8)[:4]==(p,20,0,1)
        assert infer(p,"B",MAX-19,0,0,0,1,1,8) is None
        assert infer(p,"B",MAX-20,0,0,0,1,1,8)[1]==MAX
    for x in (0,1,19,20,100,MAX):
        for rate in (0,1,250,500,9999,10000):
            for nonzero in (False,True):
                net,fee=_settle_amount(x,rate,nonzero)
                assert net+fee==x
                assert fee==((x//10000)*rate+(x%10000)*rate//10000 if nonzero else 0)
    print("TEST_reverse",total,passed,total-passed,"all_20_actions_nonempty",len(hits))
    print("successful cases by action",sorted(hits.items()))

if __name__=="__main__":
    TEST_reverse()
