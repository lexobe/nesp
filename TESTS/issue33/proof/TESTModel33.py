"""TEST #33 obligations over the compiler AST and a parameterized bookkeeping model."""
import z3 as z
from z3 import And, Or, Not, If, Implies
from TESTAst29 import Call as Scalar, check, kind, bound
from TESTLedgerProof import (at, global_steps, intake, invariant, mutation, prove, witness)

MAX = 2**256 - 1
I, X, V, D, L, F, C, M, Y, H, VD, DD = 0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12
ACTIONS = (*range(10), 11, 12, 14, 15, 16, 18, *range(20, 25))
INPUT = dict(phase="uint8", actor="uint8", action="uint8", maker="uint8",
             **dict.fromkeys("e q amount x y".split(), "uint256"), paused="bool", matches="bool", bps="uint16")
OUTPUT = dict(stage="uint8", **dict.fromkeys(
    "e q refund payout fee releaseQ compensation forfeitE forfeitQ".split(), "uint256"))


def parse(ast):
    check(all(n["nodeType"] in ("PragmaDirective","ContractDefinition") for n in ast["nodes"]), "module")
    lib, = [n for n in ast["nodes"] if n["nodeType"] == "ContractDefinition"]
    check(lib["name"] == "TESTRules33" and lib["contractKind"] == "library", "library")
    structs, functions = {}, {}
    for n in lib["nodes"]:
        name = n["name"]
        if n["nodeType"] == "StructDefinition":
            structs[name] = [(field["name"], kind(field)) for field in n["members"]]
        else:
            check(n["nodeType"] == "FunctionDefinition" and n["visibility"] == "internal"
                  and n["stateMutability"] == "pure" and not n["modifiers"] and name not in functions, name)
            functions[name] = n
    check(structs == {"Input": list(INPUT.items()), "Output": list(OUTPUT.items())}, structs)
    check(set(functions) == {"phaseAt", "permitted", "applyRule"}, "function inventory")
    return functions


class Call(Scalar):
    """Reuse the project's AST interpreter, with new types and checked compound assignments."""
    def __init__(self, fn, args):
        if fn["name"] == "phaseAt":
            super().__init__(fn, args)
            return
        p, = fn["parameters"]["parameters"]
        self.result, = fn["returnParameters"]["parameters"]
        self.out = self.result["id"]
        check(kind(p) == "struct TESTRules33.Input" and p["storageLocation"] == "memory"
              and set(args) == set(INPUT), "input")
        if fn["name"] == "applyRule":
            check(kind(self.result) == "struct TESTRules33.Output"
                  and self.result["storageLocation"] == "memory", "output")
            initial = {k: self.zero(t) for k, t in OUTPUT.items()}
        else:
            check(kind(self.result) == "bool", "guard output")
            initial = self.zero("bool")
        self.env = {p["id"]: args, self.out: initial}
        self.safety, self.live = [], z.BoolVal(True)
        self.step(fn["body"])
        if not self.result["name"]:
            self.safety.append(Not(self.live))
        self.safe = z.simplify(And(*self.safety))
        self.value = self.env[self.out]

    def step(self, node):
        if node["nodeType"] == "ExpressionStatement" and node["expression"].get("operator") in ("+=", "-="):
            a = node["expression"]
            lhs = a["leftHandSide"]
            check(a["nodeType"] == "Assignment" and lhs["nodeType"] == "MemberAccess"
                  and lhs["expression"]["referencedDeclaration"] == self.out and kind(lhs) == "uint256", "update")
            old = self.expr(lhs, self.live)
            delta = self.expr(a["rightHandSide"], self.live)
            value = old + delta if a["operator"] == "+=" else old - delta
            self.safety.append(Implies(self.live, uint(value)))
            self.write(self.env[self.out], lhs["memberName"], value)
        else:
            super().step(node)


def uint(x, top=MAX):
    return And(x >= 0, x <= top)


def one(x, *values):
    return Or(*(x == v for v in values))


def permission(phase, actor, maker, action, e, q, amount, x, y, paused, matches, bps):
    """Independent per-action relation, over the whole uint8 action domain."""
    active = one(phase, X, V, D)
    buyer, seller = actor == 0, actor == 1
    parties = Or(buyer, seller)
    def can_receive(old):
        return And(Not(paused), amount > 0, old + amount <= MAX)
    can_split = And(active, matches, x <= e, y <= q)
    counterpart = Or(And(buyer, maker == 1), And(seller, maker == 0))
    rows = {
        0: And(phase == I, can_receive(e)),
        1: And(phase == I, buyer), 2: And(phase == I, buyer),
        3: And(phase == I, seller, matches, Or(q == 0, Not(paused))),
        4: And(phase == X, buyer), 5: And(one(phase, X, V), seller),
        6: And(phase == X, seller), 7: And(phase == V, buyer),
        8: And(active, buyer, matches, can_receive(e)),
        9: And(active, seller, matches, amount > 0, amount <= e),
        11: And(phase == I, parties, matches),
        12: And(Or(active, phase == Y), buyer, matches),
        14: phase == VD, 15: phase == DD,
        16: And(active, buyer, matches, amount > 0, amount <= q),
        18: phase == H,
        20: And(active, seller, matches, can_receive(q)),
        21: And(can_split, parties),
        22: And(can_split, counterpart),
        23: And(active, parties, matches, actor == maker),
        24: And(phase == Y, buyer, matches),
    }
    check(set(rows) == set(ACTIONS), "missing action")
    return Or(*(And(action == n, pred) for n, pred in rows.items()))


def transition(i, o, a):
    p,e,q,n = (i[k] for k in ("phase", "e", "q", "amount"))
    paid = a in (12,14,22)
    x = (i["x"] if a == 22 else e) if paid else 0
    y = i["y"] if a == 22 else 0
    held = If(p == I, 0, q)
    fee = x * i["bps"] / 10000
    price_in = n if a in (0,8) else 0
    bond_in = q if a == 3 else (n if a == 20 else 0)
    stage = {3:X, 6:V, 7:D, 11:C, 12:L, 14:L, 15:F, 18:M, 22:L, 24:M}.get(a, p)
    price = o["e"] + o["payout"] + o["refund"] + o["fee"] + o["forfeitE"]
    bond = o["q"] + o["releaseQ"] + o["compensation"] + o["forfeitQ"]
    expected = dict(stage=stage, payout=x-fee, compensation=y, fee=fee,
                    releaseQ=held-y if paid else n if a==16 else 0,
                    refund=e-x if paid else e if a in (11,18,24) else n if a==9 else 0,
                    forfeitE=e if a==15 else 0, forfeitQ=held if a in (15,18,24) else 0)
    P,G,probe = z.Ints("P G probe")
    return And(*(o[k] == v for k,v in expected.items()),
               *(uint(o[k], bound(t)) for k,t in OUTPUT.items()),
               price == e+price_in, bond == held+bond_in,
               at(P,probe,price)+at(G,probe,bond) == at(P,probe,e+price_in)+at(G,probe,held+bond_in),
               Implies(one(o["stage"], C,L,M,F), And(o["e"]==0, o["q"]==0)),
               Implies(o["stage"]==I, o["q"]==0))


def cases_kernel(fn):
    stage,now,deadline,g = z.Ints("stage now deadline g")
    time = Call(fn["phaseAt"], [stage,now,deadline,g])
    times = And(uint(stage,255), uint(now), uint(deadline), uint(g))
    due = If(stage==X,If(now>=deadline+g,H,Y),If(stage==V,VD,If(stage==D,DD,stage)))
    yield prove("clock",times,And(time.safe,time.value==If(now<deadline,stage,due)))
    yield mutation("late-equality",And(times,stage==V,now==deadline,time.value!=stage))
    i = {k: z.Bool(k) if t=="bool" else z.Int(k) for k,t in INPUT.items()}
    domain = And(*(uint(i[k],bound(t)) for k,t in INPUT.items() if t!="bool"))
    guard = Call(fn["permitted"], i)
    apply = Call(fn["applyRule"], i)
    yield prove("authority",domain,And(guard.safe,guard.value==permission(**i)))
    allowed = And(domain,guard.value,i["bps"]<=10000)
    yield prove("arithmetic",allowed,apply.safe)
    yield prove("terminal",And(domain,one(i["phase"],L,F,C,M)),Not(guard.value))
    yield prove("listed-only",domain,Implies(guard.value,one(i["action"],*ACTIONS)))
    e,q,m,a = (i[k] for k in ("e","q","maker","action"))
    live = And(allowed,i["actor"]<=2,m<=2,Implies(i["phase"]==I,m==2))
    witnesses = {0:e==MAX-1,3:And(q==0,i["paused"]),8:And(e==0,i["amount"]==MAX),
                 9:i["amount"]==e,12:And(e==MAX,q==MAX,i["bps"]==10000),
                 14:And(e==0,q==MAX),15:And(q==0,e==MAX),16:q==i["amount"],
                 20:And(q==0,i["amount"]==MAX),21:And(e==0,q==0,m==2),
                 22:And(e==MAX,q==MAX,i["x"]==MAX,i["y"]==MAX,i["bps"]==9999)}
    for k in ACTIONS:
        fix = lambda expr: z.simplify(z.substitute(expr,(a,z.IntVal(k))))
        yield witness("action-%02d"%k,fix(And(live,witnesses.get(k,True))))
        yield prove("step-%02d"%k,fix(allowed),fix(And(apply.safe,transition(i,apply.value,k))))
    for actor in (0,1):
        yield witness("confirm-%d"%actor,And(live,a==22,i["actor"]==actor,e==100,q==20,i["x"]==60,i["y"]==5))
    yield mutation("self-accept",And(domain,i["actor"]==m,m==0,a==22,i["phase"]==D,
                                    i["matches"],i["x"]<=e,i["y"]<=q,Not(guard.value)))
    yield mutation("fee-on-principal",And(live,a==22,apply.value["fee"]!=e*i["bps"]/10000))


def postings():
    """One arbitrary asset slice of two order balances and the aggregate pull ledger."""
    asset,p,g,b,s,f,who = z.Ints("asset P G buyer seller recipient probe")
    order,other = z.Ints("id other")
    e,q,ep,qp,dp,dq = z.Ints("E Q newE newQ dE dQ")
    refund,pay,fee,release,comp,fe,fq = z.Ints("refund payout fee returned compensation lostE lostQ")
    elsewhere,total,d,k,extra,bal = z.Ints("otherHeld credits donated locked surplus cash")
    row = z.Array("credit",z.IntSort(),z.IntSort())
    locked = z.Bool("lock")
    def sum_for(a,b):
        return at(p,asset,a)+at(g,asset,b)
    old,new,inflows = sum_for(e,q),sum_for(ep,qp),sum_for(dp,dq)
    valid = And(invariant(bal,elsewhere+old,total,d,k,extra), elsewhere>=0,
                bal+inflows<=MAX, row[who]>=0, row[who]<=total,
                *(uint(v) for v in (e,q,ep,qp,dp,dq,refund,pay,fee,release,comp,fe,fq)),
                *(uint(v,2**160-1) for v in (asset,p,g,b,s,f,who)), b!=s,b!=0,
                Implies(fee>0,f!=0), Implies(Or(pay>0,release>0),s!=0),
                e+dp==ep+refund+pay+fee+fe, q+dq==qp+release+comp+fq)
    # In exactly the order bound by TESTShell33, including aliases of the recipient.
    writes = [(g,b,comp),(p,b,refund),(p,s,pay),(p,f,fee),(g,s,release)]
    current,aggregate,prefix = row,total,[]
    for token,owner,amount in writes:
        before = current[owner]
        current = z.Store(current,owner,before+at(token,asset,amount))
        aggregate = aggregate-before+current[owner]
        prefix.append(uint(current[who]))
    pool = sum_for(fe,fq)
    d1,k1 = d+If(locked,0,pool),k+If(locked,pool,0)
    yield prove("custody",valid,invariant(bal+inflows,elsewhere+new,aggregate,d1,k1,extra))
    expected = sum_for(If(who==b,refund,0)+If(who==s,pay,0)+If(who==f,fee,0),
                       If(who==s,release,0)+If(who==b,comp,0))
    yield prove("alias",valid,And(current[who]==row[who]+expected,
                aggregate==total+sum_for(refund+pay+fee,release+comp)))
    yield prove("capacity",valid,And(*prefix,uint(aggregate),current[who]<=aggregate,uint(k1),
                uint(d1),uint(elsewhere+new),k1>=k,d1>=d))
    yield prove("policy",valid,And(d1+k1==d+k+pool,If(locked,d1==d,k1==k)))
    # A second order on the same asset closes into a prior or new credit slot.
    credit2,owner2 = z.Ints("credit2 owner2")
    held = z.Array("held",z.IntSort(),z.IntSort())
    pair = And(valid,order!=other,credit2>0,credit2<=elsewhere,
               held[order]==old,held[other]==credit2)
    changed = z.Store(held,order,new)
    combined = z.Store(current,owner2,current[owner2]+credit2)
    yield prove("isolation",pair,And(changed[order]==new,changed[other]==credit2,
                combined[who]==row[who]+expected+If(who==owner2,credit2,0),uint(combined[who]),
                invariant(bal+inflows,elsewhere+new-credit2,aggregate+credit2,d1,k1,extra)))
    example = And(pair,p==g,g==asset,who==b,b==f,owner2==b,fee>0,comp>0,refund>0,pay>0,release>0)
    yield witness("overlap",example)
    yield witness("mixed",And(pair,p!=g,g==asset,comp>0,release>0,who==s,extra>0,fee>0))
    yield witness("pool",And(valid,p==g,g==asset,locked,fe>0,fq>0))
    yield mutation("omit-compensation",And(example,
                   Not(invariant(bal+inflows,elsewhere+new,aggregate-comp,d1,k1,extra))))
    yield mutation("credit-overwrite",And(example,row[who]+fee!=current[who]))
    yield mutation("cross-order",And(pair,new!=credit2,z.Store(held,other,new)[other]!=held[other]))


def proposals(fn):
    """Inductive adapter projection. A match stands for exact equality of the observed package."""
    p,t,m,a,e,q,x,y,rev,oid = z.Ints("phase actor maker action E Q x y revision oid")
    seen_rev,seen_oid,seen_m,seen_x,seen_y = z.Ints("seenRevision seenId seenMaker seenX seenY")
    # Other material fields (assets, effective terms, full order) must match as well.
    domain_ok,external_ok = z.Bools("otherFieldsMatch externalChecksPass")
    seen = And(rev==seen_rev,oid==seen_oid,m==seen_m,x==seen_x,y==seen_y,domain_ok)
    active = one(p,X,V,D)
    valid = And(uint(p,255),uint(t,2),uint(m,2),uint(a,255),uint(oid),oid>0,
                uint(rev),rev>=1,uint(e),uint(q),uint(x),uint(y))
    def gate(a, **changes):
        i = dict(phase=p,actor=t,action=a,maker=m,e=e,q=q,amount=z.IntVal(0),
                 x=x,y=y,paused=z.BoolVal(False),matches=seen,bps=z.IntVal(0))
        return Call(fn["permitted"],dict(i,**changes)).value
    # For submission x/y are proposed terms. The old contents stay in the observed package.
    offer_x,offer_y = z.Ints("offeredX offeredY")
    new = gate(21,x=offer_x,y=offer_y)
    accept,withdraw = gate(22),gate(23)
    yield prove("offer-binding",valid,Implies(Or(new,accept,withdraw),And(active,seen)))
    yield prove("offer-revoke",valid,withdraw==And(active,seen,t==m,t<2))
    yield prove("offer-parties",valid,Implies(accept,And(t!=m,t<2,m<2,x<=e,y<=q)))
    yield witness("replace",And(valid,new,t!=m,t<2,m<2,offer_x>0,offer_y>0))
    yield witness("revoke",And(valid,withdraw,e==0,q==0,x==0,y==0))
    # All successful writes increment once. A checked overflow or other failure commits nothing.
    amount,other_bond = z.Ints("amount otherBond")
    enabled=gate(a,amount=amount,matches=If(one(a,21,22,23),seen,z.Bool("applicableMatch")))
    succeeds=And(enabled,external_ok,rev<MAX)
    rev1=If(succeeds,rev+1,rev)
    maker1=If(succeeds,If(a==21,t,2),m)
    yield prove("no-revival",And(valid,succeeds,seen_rev<=rev),
                And(rev1>seen_rev,rev1<=MAX,If(a==21,maker1==t,maker1==2)))
    yield prove("rollback",And(valid,Not(succeeds)),And(rev1==rev,maker1==m))
    other = z.Int("other")
    revisions,makers = [z.Array(k,z.IntSort(),z.IntSort()) for k in ("revisions","makers")]
    yield prove("proposal-frame",And(valid,other!=oid),
                And(z.Store(revisions,oid,rev1)[other]==revisions[other],
                    z.Store(makers,oid,maker1)[other]==makers[other]))
    # Regaining the original terms cannot restore the old revision.
    same_fields = And(oid==seen_oid,m==seen_m,x==seen_x,y==seen_y,domain_ok)
    yield mutation("revision-ignored",And(valid,same_fields,seen_rev>=1,seen_rev+2==rev,
                   gate(22,matches=same_fields),Not(accept)))
    yield mutation("content-ignored",And(valid,oid==seen_oid,rev==seen_rev,m==seen_m,
                   seen_x>=0,seen_x<=e,seen_x!=x,gate(22,matches=rev==seen_rev),Not(accept)))
    yield mutation("id-ignored",And(valid,oid!=seen_oid,seen_oid>0,rev==seen_rev,
                   gate(22,matches=rev==seen_rev),Not(accept)))
    # A live offer does not affect a separately authorized receipt, dispute or delivery.
    independent = one(a,4,5,6,7,12,14,15,18,24)
    auth = z.Bool("relevantTermsMatch")
    original=gate(a,amount=amount,matches=auth)
    altered=gate(a,maker=z.IntVal(2),x=amount,y=amount,q=other_bond,amount=amount,matches=auth)
    yield prove("independent-exits",And(valid,independent,uint(amount),uint(other_bond)),original==altered)
    # Four funds actions depend on their own side and exposure predicate, not the live offer.
    offer_blind=gate(a,maker=z.IntVal(2),x=amount,y=amount,amount=amount,matches=auth)
    yield prove("independent-funding",And(valid,one(a,8,9,16,20),uint(amount)),original==offer_blind)
    # Two independent duration fields. A pre-extension affects review only.
    due,review,dispute,choice,when,begin,max_x,max_v,n = z.Ints(
        "delivery review dispute lateChoice when begin maxX maxV proposedDuration")
    deadline = begin+If(p==X,due,If(p==V,review,dispute))
    cap = 2**48-1
    duration_domain = And(*(And(v>0,v<=cap) for v in (due,review,dispute,choice,max_x,max_v)),
                          uint(n,cap),due<=max_x,review<=max_v,choice<=review,uint(begin,cap))
    change_x,change_v = a==4,a==5
    permitted_change = And(Implies(change_x,And(due<n,n<=max_x)),
                           Implies(change_v,And(review<n,n<=max_v)))
    cond = And(valid,duration_domain,active,when>=begin,when<deadline,enabled,permitted_change)
    next_due,next_review = If(change_x,n,due),If(change_v,n,review)
    after = begin+If(p==X,next_due,If(p==V,next_review,dispute))
    yield prove("clocks",cond,And(uint(after),after>=deadline,next_due<=max_x,next_review<=max_v,
                choice<=next_review,Implies(And(p==X,change_v),after==deadline),
                Implies(Not(one(a,4,5)),And(next_due==due,next_review==review,after==deadline)),
                Implies(p==D,And(Not(change_x),Not(change_v)))))
    yield witness("extension",And(cond,a==4))
    yield witness("pre-extension",And(cond,a==5,p==X))
    yield mutation("reset-clock",And(cond,a==21,when>begin,after+when-begin!=after))
    actual=Call(fn["phaseAt"],[p,when,deadline,choice])
    expired=And(valid,duration_domain,active,when>=deadline,uint(when))
    # Even a stored live proposal with a matching stale package is not authorized.
    yield prove("expiry",expired,And(actual.safe,
                Implies(gate(a,phase=actual.value,amount=amount),one(a,12,14,15,18,24)),
                Implies(And(gate(a,phase=actual.value),one(a,12,24)),And(p==X,when<deadline+choice,t==0))))
    yield witness("before-deadline",And(cond,a==22,when==deadline-1))
    yield witness("equality",And(expired,when==deadline,gate(14,phase=actual.value)))
    # Any later call on a terminal order has no accepted transition, even across time.
    terminal=z.Int("terminalStage")
    final_phase=Call(fn["phaseAt"],[terminal,when,z.IntVal(0),choice])
    yield prove("one-closure",And(valid,uint(when),uint(choice),one(terminal,C,L,F,M)),
                And(final_phase.safe,final_phase.value==terminal,
                    Not(gate(a,phase=final_phase.value,amount=amount,matches=auth))))
    # Accept, replace and revoke bind the same order-local version. A failed shell
    # action is modeled by retaining the previous storage projection.
    old = z.Array("liveOffer",z.IntSort(),z.IntSort())
    after_makers = If(succeeds,z.Store(old,oid,maker1),old)
    yield prove("offer-consumption",And(valid,old[oid]==m),And(
                Implies(And(succeeds,a!=21),after_makers[oid]==2),
                Implies(And(succeeds,a==21),after_makers[oid]==t),
                Implies(Not(succeeds),after_makers==old)))
    yield witness("rev-limit",And(valid,enabled,external_ok,rev==MAX,Not(succeeds),a==22))
    # Two serial orders with the same observed round. Either first call changes the version.
    both_live=And(valid,active,rev<MAX,accept)
    for competing in (21,23):
        maker_call = gate(competing,actor=m)
        race=And(both_live,maker_call)
        # Revision mismatch after the competing write. After acceptance, phase L is terminal.
        after = And(seen,rev+1==seen_rev)
        yield prove(f"race-{competing}",race,
                    And(Not(gate(22,matches=after)),Not(gate(competing,phase=L,actor=m))))
        yield witness(f"race-{competing}",race)


def cases(fn):
    yield from cases_kernel(fn)
    yield from proposals(fn)
    yield from postings()
    yield from intake()
    yield from global_steps()

EXPECTED = set('''
clock control-late-equality authority arithmetic terminal listed-only live-confirm-0 live-confirm-1
control-self-accept control-fee-on-principal offer-binding offer-revoke offer-parties live-replace
live-revoke no-revival rollback proposal-frame control-revision-ignored control-content-ignored
control-id-ignored independent-exits independent-funding clocks live-extension control-reset-clock live-pre-extension expiry
live-before-deadline live-equality one-closure offer-consumption live-rev-limit
race-21 live-race-21 race-23 live-race-23 custody alias capacity policy isolation live-overlap
live-mixed live-pool control-omit-compensation control-credit-overwrite control-cross-order
exact-intake intake-reject live-token-intake live-eth-intake live-short-intake live-zero-token
intake-rollback initial fresh-order unissued-frame surplus live-surplus control-surplus-as-credit
withdraw withdraw-rollback live-withdraw live-withdraw-failed control-withdraw-keep-debit
no-second-payment donation donation-rollback live-donation live-donation-failed
control-donation-keep-debit donation-guard live-unauthorized live-eth-self live-token-self-reject
'''.split()) | {f"{name}-{a:02}" for a in ACTIONS for name in ("live-action","step")}
