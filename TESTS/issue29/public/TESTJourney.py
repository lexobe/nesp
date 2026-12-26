"""TEST NESP 29 on Base Sepolia (84532). No signing, transport or storage here.

The executor persists reads and receipts by label, including reads of deadlines.
Legacy order layouts, legacy acceptance and historical coverage never apply.
Amounts are raw units. The designated external fee beneficiary claims separately.
"""

ZERO = "0x" + "00" * 20
TERMS = "(address,address,uint48,uint48,uint48,address,uint16,address,uint256,uint48,uint48)"
CREATE = f"createOrder({TERMS})"
FUND = f"createAndDeposit({TERMS},uint256)"
ACCEPT = "acceptOrder(uint256,bytes32)"
INCREASE = "depositEscrow(uint256,uint256,uint256)"
DEPOSIT = "depositEscrow(uint256,uint256)"
SETTLE = "settle(uint256,uint256)"
EXIT = "cancelOrder(uint256,uint256)"
RELEASE = "releaseBond(uint256,uint256,uint256)"
CUT = "decreaseAmount(uint256,uint256,uint256)"
POLICY = "setForfeitPolicy(uint256,uint8)"
READY = "markReady(uint256)"
DISPUTE = "raiseDispute(uint256)"
WITHDRAW = "withdraw(address)"
DONATION = "withdrawDonation(address,address,uint256)"
PAUSE = "schedulePause(bool)"
EXECUTE = "executePause()"
BUYER, SELLER, PUBLIC = "client", "contractor", "outsider"
CREDIT, POOL, CLOSED = "BalanceCredited", "PoolCredited", "Closed"
IN, ADJUST, PHASE = "EscrowDeposited", "AmountAdjusted", "PhaseStarted"


def same(name, got, want):
    if got != want:
        raise ValueError(f"TEST {name}: got {got!r}, expected {want!r}")


class Journey:
    def __init__(self, io, target):
        self.io, self.target = io, target
        self.buyer, self.seller, self.token = map(io.addr, (BUYER, SELLER, "token"))

    def send(self, name, role, sig, args, events, value=0):
        return self.io.send("TEST-" + name, role, self.target, sig, args, value=value, events=events)

    def reject(self, name, role, sig, args, value=0):
        self.io.reject("TEST-" + name, role, self.target, sig, args, value=value, error="Invalid()")

    def read(self, name, sig, args=()):
        return self.io.view("TEST-" + name, self.target, sig, list(args))

    def check(self, name, sig, args, want):
        same(name, int(self.read(name, sig, args), 16), want)

    def order(self, name, oid, **expected):
        order = self.io.order("TEST-" + name, self.target, oid)
        for field, want in expected.items():
            got = order[field]
            if isinstance(want, str):
                got, want = got.lower(), want.lower()
            same(name + "." + field, got, want)
        return order

    def state(self, name, oid, stage, e=0, q=0, grant=False):
        o = self.order(name, oid, state=stage, escrow=e, bond=q)
        self.check(name + "-grant", "contractorCanSettle(uint256)", [oid], int(grant))
        return o

    def terms(self, price, bond, q, *, due=86400, rev=86400, dis=604800,
              fee=False, assigned=True, extend=False):
        if fee and (self.target != "core" or price != ZERO):
            raise ValueError("TEST fees require the primary ETH price route")
        return dict(tokenAddr=price, contractor=self.seller if assigned else ZERO,
                    dueSec=due, revSec=rev, disSec=dis,
                    feeRecipient=self.io.addr("market") if fee else ZERO, feeBps=10 if fee else 0,
                    bondToken=bond, bondRequired=q, maxDueSec=due + 100 if extend else 0,
                    maxRevSec=rev + 100 if extend else 0)

    @staticmethod
    def encode(t):
        return "(" + ",".join(map(str, t.values())) + ")"

    def ref(self, name):
        # Bind the ID to this creation receipt even on resume or concurrent use.
        receipt = self.io.ref("TEST-" + name + "-create")
        log = next(x for x in receipt["logs"] if x["address"].lower() == self.io.addr(self.target).lower())
        return int(log["topics"][1], 16)

    def create(self, name, e, terms):
        args = [self.encode(terms)]
        events = ["OrderCreated", "ForfeitPolicySet"]
        if e:
            args.append(e)
            events.append(IN)
        self.send(name + "-create", BUYER, FUND if e else CREATE, args, events,
                  e if terms["tokenAddr"] == ZERO else 0)
        return self.ref(name)

    def snapshot(self, name, oid, e, terms, policy=1):
        # Check every field, including pre-funding vs current E and quoted vs held Q.
        fields = dict(terms, client=self.buyer, state=0, escrow=e, startTime=0,
                      readyAt=0, disputeStart=0, forfeitPolicy=policy, bond=0,
                      choiceSec=terms["revSec"], releaseAt=0)
        fields["maxDueSec"] = fields["maxDueSec"] or fields["dueSec"]
        fields["maxRevSec"] = fields["maxRevSec"] or fields["revSec"]
        self.order(name + "-terms", oid, **fields)
        return self.read(name + "-hash", "termsHash(uint256)", [oid])

    def accept(self, name, oid, e, terms, policy=1):
        h = self.snapshot(name, oid, e, terms, policy)
        q = terms["bondRequired"]
        events = (["BondDeposited"] if q else []) + [PHASE, "Accepted"]
        self.send(name + "-accept", SELLER, ACCEPT, [oid, h], events, q if terms["bondToken"] == ZERO else 0)
        return self.state(name + "-active", oid, 1, e, q)

    def start(self, name, e, terms, policy=1):
        oid = self.create(name, e, terms)
        if policy == 2:
            self.send(name + "-lock", BUYER, POLICY, [oid, policy], ["ForfeitPolicySet"])
        return oid, self.accept(name, oid, e, terms, policy)

    def pull(self, name, role, asset, amount):
        args = [asset, self.io.addr(role)]
        self.check(name + "-credit", "withdrawableOf(address,address)", args, amount)
        self.send(name + "-pull", role, WITHDRAW, [asset], ["BalanceWithdrawn"])
        self.check(name + "-empty", "withdrawableOf(address,address)", args, 0)

    def guard(self, name, paused=False):
        self.check(name + "-paused", "paused()", [], int(paused))
        self.check(name + "-pending", "pendingPause()", [], 0)
        self.check(name + "-eta", "pauseEta()", [], 0)


def primary(j):
    token, io = j.token, j.io
    j.guard("main-start")
    # The TEST surplus is neither locked collateral nor withdrawable credit.
    j.send("surplus", PUBLIC, "", [], [], 1)
    for role, amount in [(BUYER, 234), (SELLER, 64)]:
        io.send("TEST-approve-" + role, role, "token", "approve(address,uint256)",
                [io.addr("core"), amount], events=["Approval"])

    # In I a third party can fund E. Neither seller nor funder acquires that refund.
    # Exercise default clocks on a real order. Refused proposals cannot consume an ID.
    j.reject("missing-order", BUYER, EXIT, [0, 0])
    wrong_fee = dict(j.terms(ZERO, ZERO, 0, fee=True), feeBps=9)
    j.reject("fee-not-approved", BUYER, CREATE, [j.encode(wrong_fee)])
    short_cap = dict(j.terms(ZERO, ZERO, 0), maxDueSec=86399)
    j.reject("cap-below-due", BUYER, CREATE, [j.encode(short_cap)])
    i = j.create("gift", 0, j.terms(ZERO, token, 7, assigned=False, due=0, rev=0, dis=0))
    j.order("gift-defaults", i, dueSec=86400, revSec=86400, disSec=604800,
            maxDueSec=86400, maxRevSec=86400, choiceSec=86400)
    j.reject("gift-self-assignment", BUYER, "setContractor(uint256,address)", [i, j.buyer])
    j.reject("gift-unspecified-policy", BUYER, POLICY, [i, 0])
    j.reject("gift-before-acceptance", BUYER, SETTLE, [i, 0])
    j.reject("gift-missing-eth", PUBLIC, DEPOSIT, [i, 17])
    j.send("assign", BUYER, "setContractor(uint256,address)", [i, j.seller], ["ContractorSet"])
    old = j.read("gift-pre-funding", "termsHash(uint256)", [i])
    j.send("gift-fund", PUBLIC, DEPOSIT, [i, 17], [IN], 17)
    j.reject("stale-snapshot", SELLER, ACCEPT, [i, old])
    j.reject("gift-no-refund-right", PUBLIC, EXIT, [i, 17])
    j.send("gift-cancel", SELLER, EXIT, [i, 17], [CREDIT, CLOSED])
    j.state("gift-closed", i, 6)

    # ETH price with token collateral. Only positive ETH consideration pays the external fee.
    i, _ = j.start("sale", 2001, j.terms(ZERO, token, 40, fee=True, extend=True))
    j.reject("sale-due-above-cap", BUYER, "extendDue(uint256,uint48)", [i, 86501])
    j.reject("sale-review-unchanged", SELLER, "extendReview(uint256,uint48)", [i, 86400])
    j.reject("sale-before-timeout", PUBLIC, "timeoutDelivery(uint256)", [i])
    j.send("sale-extend-due", BUYER, "extendDue(uint256,uint48)", [i, 86500], ["ClockExtended"])
    j.send("sale-pre-extend", SELLER, "extendReview(uint256,uint48)", [i, 86450], ["ClockExtended"])
    j.send("sale-increase", BUYER, INCREASE, [i, 2001, 101], [IN, ADJUST], 101)
    j.reject("zero-release", BUYER, RELEASE, [i, 40, 0])
    j.send("release-x", BUYER, RELEASE, [i, 40, 7], [CREDIT])
    j.reject("stale-q", BUYER, RELEASE, [i, 40, 7])
    j.send("sale-ready", SELLER, READY, [i], [PHASE])
    j.send("sale-extend", SELLER, "extendReview(uint256,uint48)", [i, 86500], ["ClockExtended"])
    j.order("sale-clocks", i, dueSec=86500, revSec=86500, choiceSec=86400)
    j.send("release-v", BUYER, RELEASE, [i, 33, 3], [CREDIT])
    j.send("sale-dispute", BUYER, DISPUTE, [i], [PHASE])
    j.send("release-d", BUYER, RELEASE, [i, 30, 2], [CREDIT])
    j.state("sale-still-granted", i, 3, 2102, 28, True)
    j.reject("stale-price", SELLER, SETTLE, [i, 2001])
    j.send("sale-collect", SELLER, SETTLE, [i, 2102], [CREDIT, CREDIT, CREDIT, CLOSED])
    j.state("sale-closed", i, 4)

    # Free, unsecured work can become paid. Partial reduction revokes collection.
    i, _ = j.start("free", 0, j.terms(token, token, 0))
    j.reject("free-token-with-eth", BUYER, INCREASE, [i, 0, 90], 1)
    j.send("free-paid", BUYER, INCREASE, [i, 0, 90], [IN, ADJUST])
    j.state("free-granted", i, 1, 90, 0, True)
    j.send("free-cut", SELLER, CUT, [i, 90, 40], [ADJUST, CREDIT])
    j.state("free-revoked", i, 1, 40)
    j.reject("no-old-grant", SELLER, SETTLE, [i, 40])
    j.send("free-ready", SELLER, READY, [i], [PHASE])
    j.send("free-raise", BUYER, INCREASE, [i, 40, 15], [IN, ADJUST])
    j.send("free-pay", BUYER, SETTLE, [i, 55], [CREDIT, CLOSED])
    j.state("free-closed", i, 4)

    # An explicit exit at E=0 starts W. A partial release never restarts its clock.
    i, active = j.start("wait-x", 0, j.terms(ZERO, ZERO, 9))
    j.send("wait-x-exit", SELLER, EXIT, [i, 0], ["ExitStarted"])
    j.reject("wait-no-reprice", BUYER, INCREASE, [i, 0, 1], 1)
    j.send("release-w", BUYER, RELEASE, [i, 9, 4], [CREDIT])
    w = j.state("wait-x-partial", i, 7, 0, 5)
    same("wait-x deadline", w["releaseAt"], active["startTime"] + active["dueSec"])
    j.send("clear-w", BUYER, RELEASE, [i, 5, 5], [CREDIT, CLOSED])
    j.state("wait-x-closed", i, 6)

    i, _ = j.start("wait-d", 10, j.terms(ZERO, token, 5))
    j.send("wait-d-ready", SELLER, READY, [i], [PHASE])
    j.send("wait-d-dispute", BUYER, DISPUTE, [i], [PHASE])
    j.send("wait-d-exit", SELLER, EXIT, [i, 10], ["ExitStarted", CREDIT])
    w = j.state("wait-d-pending", i, 7, 0, 5)
    same("wait-d deadline", w["releaseAt"], w["disputeStart"] + w["disSec"])
    j.send("wait-d-clear", BUYER, RELEASE, [i, 5, 5], [CREDIT, CLOSED])
    j.state("wait-d-closed", i, 6)

    deadlines(j)
    # Each beneficiary claims once per asset. Locked funds and surplus stay separate.
    for role, eth, units in [(BUYER, 51, 157), (SELLER, 2129, 130)]:
        j.pull(role + "-eth", role, ZERO, eth)
        j.pull(role + "-token", role, token, units)
        same("unused approval " + role, int(io.view("TEST-allowance-" + role, "token",
             "allowance(address,address)", [io.addr(role), io.addr("core")]), 16), 0)
    j.reject("empty-withdraw", BUYER, WITHDRAW, [ZERO])
    j.check("market-fee", "withdrawableOf(address,address)", [ZERO, io.addr("market")], 2)
    # The deployed token has no payable receiver. A failed payment preserves the entire pool.
    j.check("donation-before", "donationBalance(address)", [ZERO], 39)
    j.reject("donation-nonpayable", "gov", DONATION, [ZERO, token, 1])
    for asset, suffix, amount in [(ZERO, "eth", 39), (token, "token", 10)]:
        j.check("donated-" + suffix, "donationBalance(address)", [asset], amount)
        j.send("donation-" + suffix, "gov", DONATION,
               [asset, io.addr("gov"), amount], ["DonationWithdrawn"])
        j.check("donation-empty-" + suffix, "donationBalance(address)", [asset], 0)
        j.check("locked-" + suffix, "lockedForfeitBalance(address)", [asset], 1)
    j.reject("lock-not-donation", "gov", DONATION, [ZERO, io.addr("gov"), 1])
    j.guard("main-end")


def deadlines(j):
    # All short clocks run concurrently. After each short clock starts there is at
    # most one further required transaction before expiry. Y has its own long grace.
    token = j.token
    waits = []
    h, active = j.start("miss", 27, j.terms(token, ZERO, 1, due=60, rev=60), 2)
    waits.append(active["startTime"] + active["dueSec"] + active["choiceSec"])

    v, _ = j.start("review", 9, j.terms(ZERO, ZERO, 4, rev=60))
    j.send("review-ready", SELLER, READY, [v], [PHASE])
    review = j.order("review-clock", v, state=2)
    waits.append(review["readyAt"] + review["revSec"])

    w, _ = j.start("wait-v", 80, j.terms(token, ZERO, 7, rev=120))
    j.send("wait-v-ready", SELLER, READY, [w], [PHASE])
    j.send("wait-v-cut", SELLER, CUT, [w, 80, 0], [ADJUST, "ExitStarted", CREDIT])
    pending = j.state("wait-v-pending", w, 7, 0, 7)
    same("wait-v deadline", pending["releaseAt"], pending["readyAt"] + pending["revSec"])
    waits.append(pending["releaseAt"])

    donate, _ = j.start("donate", 31, j.terms(ZERO, token, 13, dis=60))
    j.send("donate-ready", SELLER, READY, [donate], [PHASE])
    j.send("donate-partial", BUYER, RELEASE, [donate, 13, 3], [CREDIT])
    j.send("donate-dispute", BUYER, DISPUTE, [donate], [PHASE])
    d = j.order("donate-clock", donate, state=3, escrow=31, bond=10)
    waits.append(d["disputeStart"] + d["disSec"])

    lock, _ = j.start("lock", 1, j.terms(token, ZERO, 0, dis=60), 2)
    j.send("lock-ready", SELLER, READY, [lock], [PHASE])
    j.send("lock-dispute", BUYER, DISPUTE, [lock], [PHASE])
    d = j.order("lock-clock", lock, state=3)
    waits.append(d["disputeStart"] + d["disSec"])

    y1, x = j.start("choice-pay", 21, j.terms(token, token, 6, due=60, rev=1800))
    waits.append(x["startTime"] + x["dueSec"])
    y2, x = j.start("choice-refund", 23, j.terms(ZERO, ZERO, 8, due=120, rev=1800))
    j.send("choice-grant", BUYER, INCREASE, [y2, 23, 1], [IN, ADJUST], 1)
    waits.append(x["startTime"] + x["dueSec"])
    j.io.wait(max(waits))

    j.check("choice-pay-phase", "phaseOf(uint256)", [y1], 9)
    j.send("choice-pay-close", BUYER, SETTLE, [y1, 21], [CREDIT, CREDIT, CLOSED])
    j.state("choice-pay-closed", y1, 4)
    j.check("choice-refund-phase", "phaseOf(uint256)", [y2], 9)
    j.state("choice-expired", y2, 1, 24, 8)
    j.reject("choice-no-public", PUBLIC, "timeoutDelivery(uint256)", [y2])
    j.send("choice-cancel", BUYER, EXIT, [y2, 24], [CREDIT, POOL, CLOSED])
    j.state("choice-refund-closed", y2, 8)
    for name, oid, phase, method, events, stage in [
        ("miss", h, 10, "timeoutDelivery", [CREDIT, POOL, CLOSED], 8),
        ("review", v, 11, "timeoutSettle", [CREDIT, CREDIT, CLOSED], 4),
        ("donate", donate, 12, "timeoutForfeit", [POOL, POOL, CLOSED], 5),
        ("lock", lock, 12, "timeoutForfeit", [POOL, CLOSED], 5),
        ("wait-v", w, 13, "timeoutRelease", [CREDIT, CLOSED], 6),
    ]:
        j.check(name + "-phase", "phaseOf(uint256)", [oid], phase)
        j.send(name + "-public", PUBLIC, method + "(uint256)", [oid], events)
        j.state(name + "-closed", oid, stage)


def schedule(j, name, value):
    j.send(name + "-schedule", "newgov", PAUSE, [value], ["PauseScheduled"])
    j.check(name + "-pending", "pendingPause()", [], int(value))
    j.reject(name + "-early", PUBLIC, EXECUTE, [])


def execute(j, name, paused):
    # The second ETA is read after the first execution and a new schedule.
    eta = int(j.read(name + "-eta", "pauseEta()"), 16)
    if eta <= 0:
        raise ValueError("TEST missing " + name + " schedule")
    j.io.wait(eta)
    j.send(name + "-execute", PUBLIC, EXECUTE, [], ["PauseExecuted"])
    j.guard(name + "-after", paused)


def run(io, part):
    """Run one resumable stage. Only core2 can receive governance or pause actions."""
    j = Journey(io, "core2")
    secured = j.terms(ZERO, ZERO, 1)
    free = j.terms(ZERO, ZERO, 0)
    if part == "a":
        primary(Journey(io, "core"))
        j.guard("secondary-start")
        j.check("delay", "PAUSE_DELAY()", [], 86400)
        j.reject("zero-nominee", "gov", "setGovernance(address)", [ZERO])
        j.send("nominate", "gov", "setGovernance(address)", [io.addr("newgov")],
               ["GovernanceTransferStarted"])
        j.check("nominee", "pendingGovernance()", [], int(io.addr("newgov"), 16))
        j.reject("nominator-cannot-accept", "gov", "acceptGovernance()", [])
        j.send("handover", "newgov", "acceptGovernance()", [], ["GovernanceTransferred"])
        j.check("new-gov", "governance()", [], int(io.addr("newgov"), 16))
        j.check("cleared-nominee", "pendingGovernance()", [], 0)
        j.reject("previous-gov", "gov", PAUSE, [True])
        j.send("trial-schedule", "newgov", PAUSE, [True], ["PauseScheduled"])
        j.reject("previous-cannot-cancel", "gov", "cancelPause()", [])
        j.send("trial-cancel", "newgov", "cancelPause()", [], ["PauseCancelled"])
        j.guard("trial-end")
        j.create("secured", 0, secured)
        j.create("no-bond", 0, free)
        j.start("carry", 77, j.terms(ZERO, ZERO, 12, due=604800))
        schedule(j, "pause", True)
    elif part == "b":
        execute(j, "pause", True)
        Journey(io, "core").guard("main-during-pause")
        i = j.ref("secured")
        j.reject("paused-create", BUYER, CREATE, [j.encode(free)])
        j.reject("paused-funding", BUYER, DEPOSIT, [i, 8], 8)
        h = j.snapshot("paused-secured", i, 0, secured)
        j.reject("paused-positive-bond", SELLER, ACCEPT, [i, h], 1)
        i = j.ref("no-bond")
        j.accept("paused-free", i, 0, free)
        j.send("paused-free-pay", BUYER, SETTLE, [i, 0], [CLOSED])
        j.state("paused-free-closed", i, 4)
        i = j.ref("carry")
        j.reject("paused-increase", BUYER, INCREASE, [i, 77, 1], 1)
        j.send("paused-release", BUYER, RELEASE, [i, 12, 4], [CREDIT])
        j.send("paused-exit", SELLER, EXIT, [i, 77], ["ExitStarted", CREDIT])
        j.state("paused-w", i, 7, 0, 8)
        j.send("paused-clear", BUYER, RELEASE, [i, 8, 8], [CREDIT, CLOSED])
        j.state("paused-closed", i, 6)
        j.pull("paused-buyer", BUYER, ZERO, 77)
        j.pull("paused-seller", SELLER, ZERO, 12)
        schedule(j, "resume", False)
    elif part == "c":
        execute(j, "resume", False)
        i = j.ref("secured")
        j.send("restored-funding", BUYER, DEPOSIT, [i, 8], [IN], 8)
        j.accept("restored", i, 8, secured)
        j.send("restored-pay", BUYER, SETTLE, [i, 8], [CREDIT, CREDIT, CLOSED])
        j.state("restored-closed", i, 4)
        j.pull("restored-seller", SELLER, ZERO, 9)
        j.check("final-gov", "governance()", [], int(io.addr("newgov"), 16))
        Journey(io, "core").guard("main-final")
    else:
        raise ValueError("TEST expected part a, b or c")
