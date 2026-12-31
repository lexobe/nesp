"""TEST #36. Integer induction over a selected asset, order and source leg."""
from z3 import And, Array, Bools, If, Implies, Ints, IntSort, Not, Or, Store

from TESTLedgerProof import at, invariant, mutation, prove, witness
from TESTModel33 import MAX, uint


def account():
    # e, q are amounts actually held. In the awaiting state the quoted q is excluded.
    price, bond, probe = Ints("priceAsset bondAsset probeAsset")
    e, q, e1, q1, add_e, add_q = Ints("E Q nextE nextQ receivedPrice receivedBond")
    refund, net, fee, release, comp = Ints(
        "refund sellerPrice fee bondReturn compensation"
    )
    fe, fq = Ints("priceForfeit bondForfeit")
    cash, other, total, donate, pending, surplus, sent = Ints(
        "cash otherEscrow creditsTotal donate pending surplus historicalSent"
    )
    buyer, seller, payee, who = Ints("buyer seller feeRecipient recipient")
    burn, ok_p, ok_q = Bools("burn priceDelivered bondDelivered")

    def slice_of(p, g):
        return at(price, probe, p) + at(bond, probe, g)

    original = slice_of(e, q)
    held = slice_of(e1, q1)
    received = slice_of(add_e, add_q)
    # Historical sent is a cumulative counter outside custody. It is never added to cash.
    valid = And(
        *(uint(v, 2**160 - 1) for v in (price, bond, probe, buyer, seller, payee, who)),
        buyer > 0,
        buyer != seller,
        Implies(fee > 0, payee > 0),
        Implies(Or(net > 0, release > 0), seller > 0),
        *(
            uint(v)
            for v in (
                e,
                q,
                e1,
                q1,
                add_e,
                add_q,
                refund,
                net,
                fee,
                release,
                comp,
                fe,
                fq,
            )
        ),
        other >= 0,
        sent >= 0,
        invariant(cash, other + original, total, donate, pending, surplus),
        cash + received <= MAX,
        e + add_e == e1 + refund + net + fee + fe,
        q + add_q == q1 + release + comp + fq,
    )
    # Apply actual source legs in order. All addresses can alias except buyer and seller.
    row = Array("creditsForAsset", IntSort(), IntSort())
    postings = [
        (bond, buyer, comp),
        (price, buyer, refund),
        (price, seller, net),
        (price, payee, fee),
        (bond, seller, release),
    ]
    current, total1 = row, total
    valid = And(valid, row[who] >= 0, row[who] <= total)
    bounds = []
    for token, owner, value in postings:
        old = current[owner]
        current = Store(current, owner, old + at(token, probe, value))
        total1 = total1 - old + current[owner]
        bounds.extend([uint(total1), uint(current[who]), current[who] <= total1])
    expected = slice_of(
        If(buyer == who, refund, 0)
        + If(payee == who, fee, 0)
        + If(seller == who, net, 0),
        If(buyer == who, comp, 0) + If(seller == who, release, 0),
    )
    yield prove(
        "beneficiary",
        valid,
        And(
            current[who] == row[who] + expected,
            total1 == total + slice_of(net + refund + fee, release + comp),
            *bounds,
        ),
    )

    penalty = slice_of(fe, fq)
    sent_p, sent_q = If(And(burn, ok_p), fe, 0), If(And(burn, ok_q), fq, 0)
    due_p, due_q = If(burn, fe - sent_p, 0), If(burn, fq - sent_q, 0)
    delivered = slice_of(sent_p, sent_q)
    next_pending = pending + slice_of(due_p, due_q)
    next_sent = sent + delivered
    next_donate = donate + If(burn, 0, penalty)
    next_cash = cash + received - delivered
    liabilities = other + held + total1 + next_donate + next_pending + surplus
    yield prove(
        "asset-custody",
        valid,
        And(
            invariant(
                next_cash, other + held, total1, next_donate, next_pending, surplus
            ),
            next_cash + next_sent == cash + sent + received,
            cash + sent + received == liabilities + next_sent,
            next_sent >= sent,
            next_pending >= pending,
            next_sent - sent + next_donate - donate + next_pending - pending == penalty,
        ),
    )
    yield prove(
        "destination",
        valid,
        And(
            Implies(
                burn,
                And(next_donate == donate, sent_p + due_p == fe, sent_q + due_q == fq),
            ),
            Implies(
                Not(burn),
                And(
                    next_donate == donate + penalty,
                    next_pending == pending,
                    next_sent == sent,
                ),
            ),
            Implies(
                And(fe == 0, fq == 0),
                And(delivered == 0, next_pending == pending, next_donate == donate),
            ),
        ),
    )
    # A failed delivery leaves credits, including a completed price refund, untouched.
    missed = And(
        valid,
        burn,
        e == 100,
        q == 20,
        fe == 0,
        fq == 20,
        refund == 100,
        price == 0,
        bond != 0,
        Not(ok_q),
        add_e == 0,
        add_q == 0,
        who == buyer,
    )
    yield witness(
        "missed-price", And(missed, probe == price, current[buyer] == row[buyer] + 100)
    )
    yield witness(
        "missed-bond", And(missed, probe == bond, due_q == 20, delivered == 0)
    )
    yield prove(
        "missed",
        missed,
        And(
            current[buyer] == row[buyer] + at(price, probe, 100),
            next_cash == cash,
            due_q == 20,
            next_donate == donate,
        ),
    )
    split = And(valid, burn, fe > 0, fq > 0, ok_p, Not(ok_q), probe == bond)
    yield witness(
        "same-asset-failure",
        And(split, bond == price, delivered == fe, next_pending == pending + fq),
    )
    yield witness(
        "mixed-failure",
        And(split, bond != price, delivered == 0, next_pending == pending + fq),
    )
    yield witness(
        "reverse-failure",
        And(
            valid,
            burn,
            price == bond,
            price == probe,
            fe > 0,
            fq > 0,
            Not(ok_p),
            ok_q,
            delivered == fq,
            next_pending == pending + fe,
        ),
    )
    yield witness("donate", And(valid, Not(burn), penalty > 0, next_donate > donate))
    yield witness(
        "alias",
        And(
            valid,
            buyer == payee,
            price == bond,
            probe == price,
            fee > 0,
            comp > 0,
            refund > 0,
            who == buyer,
        ),
    )
    yield mutation(
        "pending-counted-sent",
        And(split, liabilities + next_sent + fq != cash + sent + received),
    )
    yield mutation("fallback-donation", And(split, next_donate + fq != donate))
    yield mutation(
        "credit-overwritten",
        And(missed, probe == price, row[buyer] > 0, current[buyer] != refund),
    )


def retry():
    # Encode a triple as one injective mathematical key, without claiming a storage layout.
    oi, asset, owner, other_asset = Ints("order asset otherOrder otherAsset")
    leg, other_leg = Bools("bondSide otherSide")

    def key(i, a, side):
        return (i * 2**160 + a) * 2 + If(side, 1, 0)

    k, j = key(oi, asset, leg), key(owner, other_asset, other_leg)
    keys = And(
        uint(oi), uint(owner), uint(asset, 2**160 - 1), uint(other_asset, 2**160 - 1)
    )
    different = Or(oi != owner, asset != other_asset, leg != other_leg)
    yield prove("leg-key", And(keys, different), k != j)
    due, done = [Array(n, IntSort(), IntSort()) for n in ("pendingOf", "sentOf")]
    n = due[k]
    cash, held, total, donations, outstanding, extra, sent = Ints(
        "cash held credits donate unpaid extra sent"
    )
    ok, paused, later_ok = Bools("delivered paused subsequentDelivery")
    valid = And(
        keys,
        invariant(cash, held, total, donations, outstanding, extra),
        sent >= 0,
        n >= 0,
        n <= outstanding,
        uint(done[k]),
        Implies(n > 0, done[k] == 0),
    )
    committed = And(n > 0, ok)
    paid = If(committed, n, 0)
    next_due = Store(due, k, n - paid)
    next_sent = Store(done, k, done[k] + paid)
    yield prove(
        "retry",
        valid,
        And(
            invariant(cash - paid, held, total, donations, outstanding - paid, extra),
            cash - paid + sent + paid == cash + sent,
            next_due[k] + next_sent[k] == n + done[k],
            uint(next_sent[k]),
            uint(next_due[k]),
            Implies(committed, And(next_due[k] == 0, next_sent[k] == n)),
            Implies(Not(committed), And(next_due == due, next_sent == done)),
            Implies(different, And(next_due[j] == due[j], next_sent[j] == done[j])),
        ),
    )
    later = If(And(next_due[k] > 0, later_ok), next_due[k], 0)
    yield prove(
        "at-most-once",
        valid,
        And(
            paid + later <= n,
            Implies(committed, later == 0),
            Implies(And(n > 0, Not(ok), later_ok), later == n),
        ),
    )
    yield witness(
        "retry-after-failure",
        And(
            valid,
            paused,
            n == 20,
            Not(ok),
            later_ok,
            later == 20,
            oi == owner,
            asset == other_asset,
            leg != other_leg,
            done[j] > 0,
            next_sent[j] == done[j],
        ),
    )
    yield witness("empty", And(valid, n == 0, done[k] > 0, paid == 0, later == 0))
    yield mutation("retry-twice", And(valid, committed, later_ok, paid + n > n))
    yield mutation(
        "leg-alias",
        And(
            valid,
            committed,
            oi == owner,
            asset == other_asset,
            leg != other_leg,
            due[j] > 0,
            Store(due, j, 0)[j] != due[j],
        ),
    )


def delivery():
    # The isolated attempt is modeled using the observed provisional balance changes.
    before, provisional, sink, after, amount = Ints(
        "before provisional oldSink newSink amount"
    )
    transfer_ok, observed, gas_ok, native, code = Bools(
        "callOK readsOK enoughGas native hasCode"
    )
    length, word = Ints("length word")
    valid_return = Or(native, And(code, Or(length == 0, And(length == 32, word == 1))))
    domain = And(
        *(uint(x) for x in (before, provisional, sink, after, amount)),
        amount > 0,
        before >= amount,
        uint(length),
        uint(word),
    )
    exact = And(provisional + amount == before, sink + amount == after)
    accepted = And(transfer_ok, valid_return, observed, gas_ok, exact)
    cash_after, sink_after = (
        If(accepted, provisional, before),
        If(accepted, after, sink),
    )
    sent = If(accepted, amount, 0)
    due = amount - sent
    yield prove(
        "isolated",
        domain,
        And(
            cash_after + sent == before,
            sink_after - sink == sent,
            If(accepted, And(due == 0, sent == amount), And(due == amount, sent == 0)),
        ),
    )
    yield witness("exact-native", And(domain, native, accepted))
    yield witness("exact-standard", And(domain, Not(native), length == 32, accepted))
    yield witness("exact-empty", And(domain, Not(native), length == 0, accepted))
    # The gas flag models the child's return only. Parent admission is checked below.
    normal = And(domain, exact, Not(native), transfer_ok, observed, gas_ok)
    yield witness("false", And(normal, code, length == 32, word == 0, due == amount))
    yield witness(
        "malformed", And(normal, code, length == 31, word == 1, due == amount)
    )
    yield witness("no-code", And(normal, Not(code), length == 0, due == amount))
    for label, fault in [
        ("revert", Not(transfer_ok)),
        ("bad-read", Not(observed)),
        ("gas", Not(gas_ok)),
    ]:
        yield witness(
            label, And(domain, exact, fault, due == amount, cash_after == before)
        )
    yield witness(
        "wrong-credit",
        And(
            domain,
            transfer_ok,
            valid_return,
            observed,
            gas_ok,
            before - provisional == amount,
            after == sink,
            due == amount,
        ),
    )
    yield witness(
        "wrong-debit",
        And(
            domain,
            transfer_ok,
            valid_return,
            observed,
            gas_ok,
            before == provisional,
            after == sink + amount,
            due == amount,
        ),
    )
    yield mutation("no-rollback", And(normal, Not(valid_return), provisional != before))

    # Caller eligibility is checked before the child. No gas schedule or opcode cost is assumed.
    legs, available, spent, overhead = Ints("legs available spent overhead")
    budget, reserve = 240000, 60000
    admitted = And(
        Or(legs == 1, legs == 2),
        available >= legs * budget + reserve,
        spent >= 0,
        spent <= budget,
        overhead >= 0,
        overhead <= reserve,
    )
    yield prove(
        "admission", admitted, available - spent - overhead >= (legs - 1) * budget
    )
    yield witness(
        "first-full-budget",
        And(
            admitted,
            legs == 2,
            available == 540000,
            spent == budget,
            overhead == reserve,
        ),
    )
    yield mutation(
        "no-gas-reserve",
        And(
            legs == 2,
            available == 2 * budget,
            spent == budget,
            overhead > 0,
            overhead <= reserve,
            available - spent - overhead < budget,
        ),
    )
