------------------------------ MODULE StateMachine ------------------------------
\* #25. One order in one asset. Expire is the clock projection of Timing.tla.
EXTENDS Integers

CONSTANTS AcceptChecksInitialized, CancelClearsEscrow, DepositBlocksTerminal,
          SettleClearsEscrow, ForfeitClearsEscrow, AnchorsSingleAssignment,
          BuyerOnlyReviewDispute, ExplicitGrant, DropGrant, ExpectedAmount,
          UnifiedCancellation, FeeLimit

VARIABLES state, startWrites, readyWrites, disputeWrites, expired,
          paused, grant, approved, policy, seller, rate,
          received, escrow, refunded, net, fee, donated, locked,
          frozen, cause, previous, finalE, finalRefunds

anchors == <<startWrites, readyWrites, disputeWrites>>
terms == <<policy, seller, rate>>
ledger == <<received, escrow, refunded, net, fee, donated, locked>>
receipt == <<frozen, cause, previous, finalE, finalRefunds>>
vars == <<state, anchors, expired, paused, grant, approved, terms, ledger, receipt>>

Terminal(s) == s \in {"Settled", "Forfeited", "Cancelled"}
Active == state \in {"Executing", "Reviewing", "Disputing"}
Live == Active /\ ~expired
Right == Live /\ grant
Bound == 5
Sellers == {"S1", "S2"}
Actors == Sellers \cup {"B", "outside"}
IsSeller(who) == seller # "none" /\ who = seller
Charge(amount) == (amount * rate) \div 10000

Init ==
  /\ state = "Initialized" /\ frozen = "none" /\ cause = "none"
  /\ previous = "none" /\ finalE = 0 /\ finalRefunds = 0
  /\ startWrites = 0 /\ readyWrites = 0 /\ disputeWrites = 0
  /\ expired = FALSE /\ paused = FALSE /\ grant = FALSE /\ approved = 0
  /\ policy = "Donate" /\ seller \in Sellers \cup {"none"}
  /\ rate \in {0, 500, 2500, 10000}
  /\ received = 0 /\ escrow = 0 /\ refunded = 0 /\ net = 0 /\ fee = 0
  /\ donated = 0 /\ locked = 0

ChangePolicy ==
  /\ state = "Initialized"
  /\ policy' = IF policy = "Donate" THEN "Lock" ELSE "Donate"
  /\ UNCHANGED <<state, receipt, anchors, expired, paused, grant, approved, seller, rate, ledger>>

Assign ==
  /\ state = "Initialized" /\ seller' \in Sellers \cup {"none"}
  /\ UNCHANGED <<state, receipt, anchors, expired, paused, grant, approved, policy, rate, ledger>>

PauseOrResume ==
  /\ ~Terminal(state)
  /\ paused' = ~paused
  /\ UNCHANGED <<state, receipt, anchors, expired, grant, approved, terms, ledger>>

\* The two funding selectors have disjoint domains. Only the latter grants all new E.
Fund(increase, who, expected) ==
  /\ IF increase THEN Live /\ who = "B" /\ expected = escrow
     ELSE state = "Initialized"
  /\ ~paused
  /\ \E amount \in 1..(Bound - received):
        /\ received' = received + amount
        /\ escrow' = escrow + amount
  /\ grant' = increase
  /\ approved' = IF increase THEN escrow' ELSE 0
  /\ UNCHANGED <<state, receipt, anchors, expired, paused, terms, refunded, net, fee, donated, locked>>

Accept(who) ==
  /\ state = "Initialized" /\ IsSeller(who) /\ state' = "Executing"
  /\ startWrites' = startWrites + 1
  /\ UNCHANGED <<receipt, readyWrites, disputeWrites, expired, paused, grant, approved, terms, ledger>>

MarkReady(who) ==
  /\ state = "Executing" /\ Live /\ IsSeller(who) /\ state' = "Reviewing"
  /\ readyWrites' = readyWrites + 1
  /\ UNCHANGED <<receipt, startWrites, disputeWrites, expired, paused, grant, approved, terms, ledger>>

Raise(who) ==
  /\ state = "Reviewing" /\ Live /\ who = "B" /\ state' = "Disputing"
  /\ disputeWrites' = disputeWrites + 1
  /\ UNCHANGED <<receipt, startWrites, readyWrites, expired, paused, grant, approved, terms, ledger>>

Expire ==
  /\ Live /\ expired' = TRUE
  /\ UNCHANGED <<state, receipt, anchors, paused, grant, approved, terms, ledger>>

Close(outcome, why) ==
  /\ state' = outcome /\ frozen' = outcome /\ cause' = why
  /\ previous' = state /\ finalE' = escrow
  /\ escrow' = 0 /\ grant' = FALSE /\ approved' = 0
  /\ UNCHANGED <<anchors, expired, paused, terms, received>>

\* Both paths call the same close action. A zero balance produces no credit.
CancelOnce(why) ==
  /\ Close("Cancelled", why)
  /\ finalRefunds' = IF escrow > 0 THEN 1 ELSE 0
  /\ refunded' = refunded + escrow
  /\ UNCHANGED <<net, fee, donated, locked>>

Cancel(who, expected) ==
  /\ expected = escrow
  /\ IF who = "B" THEN state = "Initialized" \/ (state = "Executing" /\ expired)
     ELSE IsSeller(who) /\ (state = "Initialized" \/ state = "Executing" \/ Live)
  /\ CancelOnce("cancel")

Decrease(who, expected, target) ==
  /\ Live /\ IsSeller(who) /\ expected = escrow /\ target \in 0..(escrow - 1)
  /\ IF target = 0 THEN CancelOnce("decrease")
     ELSE /\ refunded' = refunded + (escrow - target)
          /\ escrow' = target /\ grant' = FALSE /\ approved' = 0
          /\ UNCHANGED <<state, receipt, anchors, expired, paused, terms, received, net, fee, donated, locked>>

Pay(why) ==
  /\ Close("Settled", why)
  /\ fee' = Charge(escrow) /\ net' = escrow - fee' /\ finalRefunds' = 0
  /\ UNCHANGED <<refunded, donated, locked>>

Settle(who, expected) ==
  /\ expected = escrow
  /\ IF who = "B" THEN (Live \/ state = "Executing") /\ Pay("buyer")
     ELSE IsSeller(who) /\ Right /\ Pay("seller")
TimeoutSettle == state = "Reviewing" /\ expired /\ Pay("timeout")
TimeoutForfeit ==
  /\ state = "Disputing" /\ expired
  /\ Close("Forfeited", "forfeit") /\ finalRefunds' = 0
  /\ donated' = IF policy = "Donate" THEN escrow ELSE 0
  /\ locked' = IF policy = "Lock" THEN escrow ELSE 0
  /\ UNCHANGED <<refunded, net, fee>>

Done == Terminal(state) /\ UNCHANGED vars
Next ==
  \/ ChangePolicy \/ Assign \/ PauseOrResume \/ Expire
  \/ \E who \in Actors:
       \/ Accept(who) \/ MarkReady(who) \/ Raise(who)
       \/ Fund(FALSE, who, 0) \/ Fund(TRUE, who, escrow)
       \/ Cancel(who, escrow) \/ Settle(who, escrow)
       \/ \E target \in 0..(escrow - 1): Decrease(who, escrow, target)
  \/ TimeoutSettle \/ TimeoutForfeit \/ Done

Spec == Init /\ [][Next]_vars

SourceMatches ==
  /\ AcceptChecksInitialized /\ CancelClearsEscrow /\ DepositBlocksTerminal
  /\ SettleClearsEscrow /\ ForfeitClearsEscrow /\ AnchorsSingleAssignment
  /\ BuyerOnlyReviewDispute /\ ExplicitGrant /\ DropGrant /\ ExpectedAmount
  /\ UnifiedCancellation /\ FeeLimit
TerminalFrozen == frozen # "none" => state = frozen
TerminalEscrow == Terminal(state) => escrow = 0 /\ ~grant
AnchorsOnce == 0 <= disputeWrites /\ disputeWrites <= readyWrites
               /\ readyWrites <= startWrites /\ startWrites <= 1
KnownState == state = "Initialized" \/ Active \/ Terminal(state)
Conserved ==
  /\ received = escrow + refunded + net + fee + donated + locked
  /\ \A amount \in {escrow, refunded, net, fee, donated, locked, received}: amount \in 0..Bound
  /\ (policy = "Donate" => locked = 0) /\ (policy = "Lock" => donated = 0)
  /\ (state # "Forfeited" => donated = 0 /\ locked = 0)
  /\ (state # "Settled" => net = 0 /\ fee = 0)
GrantedOnlyAfterIncrease ==
  /\ grant = (approved > 0)
  /\ grant => (Active /\ escrow = approved)
  /\ Right = (Live /\ approved = escrow /\ approved > 0)

\* This independent, phase-first table checks enabledness, including rejection.
CancellationTable ==
  CASE state = "Initialized" -> {"B"} \cup ({seller} \cap Sellers)
    [] state = "Executing" -> IF expired THEN {"B", seller} ELSE {seller}
    [] state \in {"Reviewing", "Disputing"} /\ ~expired -> {seller}
    [] OTHER -> {}

CancellationRights ==
  \A who \in Actors:
    /\ (ENABLED Cancel(who, escrow)) = (who \in CancellationTable)
    /\ (ENABLED Decrease(who, escrow, 0)) = (who = seller /\ Live /\ escrow > 0)
    /\ \A stale \in (0..(Bound + 1)) \ {escrow}:
          /\ ~ENABLED Cancel(who, stale)
          /\ \A target \in 0..escrow: ~ENABLED Decrease(who, stale, target)
          /\ ~ENABLED Settle(who, stale) /\ ~ENABLED Fund(TRUE, who, stale)

OrderRights ==
  /\ \A who \in Actors:
       /\ (ENABLED Accept(who)) = (state = "Initialized" /\ who = seller)
       /\ (ENABLED MarkReady(who)) = (state = "Executing" /\ ~expired /\ who = seller)
       /\ (ENABLED Raise(who)) = (state = "Reviewing" /\ ~expired /\ who = "B")
       /\ (ENABLED Fund(FALSE, who, 0)) = (state = "Initialized" /\ ~paused /\ received < Bound)
       /\ (ENABLED Fund(TRUE, who, escrow)) = (Live /\ ~paused /\ who = "B" /\ received < Bound)
       /\ (ENABLED Settle(who, escrow)) =
            ((who = seller /\ Live /\ approved = escrow /\ approved > 0)
              \/ (who = "B" /\ (state = "Executing" \/ Live)))
       /\ \A target \in 1..(Bound + 1):
            (ENABLED Decrease(who, escrow, target)) = (Live /\ who = seller /\ target < escrow)
  /\ (ENABLED TimeoutSettle) = (state = "Reviewing" /\ expired)
  /\ (ENABLED TimeoutForfeit) = (state = "Disputing" /\ expired)

ExactTerminal ==
  /\ Terminal(state) = (cause # "none")
  /\ (state = "Cancelled" =>
        /\ cause \in {"cancel", "decrease"} /\ refunded = received
        /\ finalRefunds = (IF finalE = 0 THEN 0 ELSE 1)
        /\ (cause = "decrease" => finalE > 0 /\ ~expired /\ previous \in {"Executing", "Reviewing", "Disputing"}))
  /\ (state = "Settled" =>
        /\ cause \in {"buyer", "seller", "timeout"} /\ net + fee = finalE /\ fee = Charge(finalE)
        /\ (finalE = 0 => received = 0 /\ cause # "seller")
        /\ (cause = "timeout" => previous = "Reviewing" /\ expired))
  /\ (state = "Forfeited" =>
        /\ cause = "forfeit" /\ previous = "Disputing" /\ expired
        /\ donated + locked = finalE)
  /\ (state # "Cancelled" => finalRefunds = 0)
=============================================================================
