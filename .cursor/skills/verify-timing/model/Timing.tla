------------------------------ MODULE Timing ------------------------------
\* #25. Follow one accepted order through delivery and dispute. A positive
\* adjustment may have preceded this trace. Timing never resets that choice.
EXTENDS Integers

CONSTANTS MarkReadyBeforeDue, RaiseOnlyInReview, ClientCancelFromDue,
          ClientPaysAfterDue, ReviewCancelBeforeDeadline, DisputeCancelBeforeDeadline,
          TimeoutFromReview, ForfeitFromDispute, AmountWindows, ExtendDueGuard,
          ExtendReviewGuard, GrantPreserved

VARIABLES phase, now, readyAt, disputeStart, deadline, due, review,
          dueCount, preCount, reviewCount, amount, grant, initialGrant
funds == <<amount, grant, initialGrant>>
counts == <<dueCount, preCount, reviewCount>>
vars == <<phase, now, readyAt, disputeStart, deadline, due, review, counts, funds>>

\* Execution starts at 0. All durations start at 1. Allow two strictly
\* increasing steps of arbitrary size 1 or 2 in each extension context.
Init ==
  /\ phase = "due" /\ now = 0 /\ readyAt = -1 /\ disputeStart = -1
  /\ due = 1 /\ review = 1 /\ deadline = due
  /\ dueCount = 0 /\ preCount = 0 /\ reviewCount = 0
  /\ amount \in 0..2 /\ grant \in BOOLEAN /\ initialGrant = grant
  /\ grant => amount > 0

Before == now < deadline
Tick ==
  /\ now <= deadline /\ now' = now + 1
  /\ UNCHANGED <<phase, readyAt, disputeStart, deadline, due, review, counts, funds>>

ExtendDue ==
  /\ phase = "due" /\ Before /\ dueCount < 2
  /\ due' \in (due + 1)..(due + 2) /\ dueCount' = dueCount + 1
  /\ deadline' = due'
  /\ UNCHANGED <<now, phase, readyAt, disputeStart, review, preCount, reviewCount, funds>>

ExtendReview ==
  /\ phase \in {"due", "review"} /\ Before
  /\ review' \in (review + 1)..(review + 2)
  /\ IF phase = "due"
     THEN /\ preCount < 2 /\ preCount' = preCount + 1
          /\ UNCHANGED <<deadline, reviewCount>>
     ELSE /\ reviewCount < 2 /\ reviewCount' = reviewCount + 1
          /\ deadline' = readyAt + review' /\ UNCHANGED preCount
  /\ UNCHANGED <<now, phase, readyAt, disputeStart, due, dueCount, funds>>

Deliver ==
  /\ phase = "due" /\ Before
  /\ phase' = "review" /\ readyAt' = now /\ deadline' = now + review
  /\ UNCHANGED <<now, disputeStart, due, review, counts, funds>>

Dispute ==
  /\ phase = "review" /\ Before
  /\ phase' = "dispute" /\ disputeStart' = now /\ deadline' = now + 1
  /\ UNCHANGED <<now, readyAt, due, review, counts, funds>>

Done == now > deadline /\ UNCHANGED vars
Next == Tick \/ ExtendDue \/ ExtendReview \/ Deliver \/ Dispute \/ Done
Spec == Init /\ [][Next]_vars

ActionIf(guard, name) == IF guard THEN {name} ELSE {}
\* Amount inputs match the current E, funding is unpaused. The action sets
\* express unbounded legal eligibility; counters only bound trace exploration.
AmountPaths ==
  IF Before \/ ~AmountWindows
  THEN {"buyer pays", "buyer increases"}
       \cup ActionIf(amount > 1, "seller reduces")
       \cup ActionIf(amount > 0, "seller refunds all")
       \cup ActionIf(grant, "seller collects")
  ELSE ActionIf(phase = "due" /\ ClientPaysAfterDue, "buyer pays")

DuePaths ==
  AmountPaths \cup {"seller cancels"}
  \cup ActionIf(~Before /\ ClientCancelFromDue, "buyer cancels")
  \cup ActionIf(Before \/ ~MarkReadyBeforeDue, "ready")
  \cup ActionIf(~RaiseOnlyInReview, "dispute")
  \cup ActionIf(Before \/ ~ExtendDueGuard, "extend due")
  \cup ActionIf(Before \/ ~ExtendReviewGuard, "extend review")

ReviewPaths ==
  AmountPaths
  \cup ActionIf(~Before /\ TimeoutFromReview, "timeout settle")
  \cup ActionIf(Before \/ ~ReviewCancelBeforeDeadline, "seller cancels")
  \cup ActionIf(Before \/ ~AmountWindows, "dispute")
  \cup ActionIf(Before \/ ~ExtendReviewGuard, "extend review")

DisputePaths ==
  AmountPaths \cup ActionIf(~Before /\ ForfeitFromDispute, "forfeit")
  \cup ActionIf(Before \/ ~DisputeCancelBeforeDeadline, "seller cancels")

\* Independent reference uses actual anchors rather than the maintained deadline.
LivePaths ==
  {"buyer pays", "buyer increases", "seller cancels"}
  \cup (CASE amount = 0 -> {}
          [] amount = 1 -> {"seller refunds all"}
          [] OTHER -> {"seller reduces", "seller refunds all"})
  \cup (IF initialGrant THEN {"seller collects"} ELSE {})
DueComplementary ==
  phase = "due" =>
    DuePaths = IF now < due THEN LivePaths \cup {"ready", "extend due", "extend review"}
               ELSE {"buyer pays", "buyer cancels", "seller cancels"}
ReviewComplementary ==
  phase = "review" =>
    ReviewPaths = IF now < readyAt + review THEN LivePaths \cup {"dispute", "extend review"}
                  ELSE {"timeout settle"}
DisputeComplementary ==
  phase = "dispute" =>
    DisputePaths = IF now < disputeStart + 1 THEN LivePaths ELSE {"forfeit"}

ExtensionContinuity ==
  /\ GrantPreserved /\ grant = initialGrant
  /\ 1 + dueCount <= due /\ due <= 1 + 2 * dueCount
  /\ 1 + preCount + reviewCount <= review /\ review <= 1 + 2 * (preCount + reviewCount)
  /\ (phase = "due" => readyAt = -1 /\ deadline = due)
  /\ (phase # "due" => readyAt >= 0 /\ readyAt < due)
  /\ (phase = "review" => deadline = readyAt + review)
  /\ (phase # "dispute" => disputeStart = -1)
  /\ (phase = "dispute" => readyAt <= disputeStart /\ disputeStart < readyAt + review
                           /\ deadline = disputeStart + 1)
  /\ (ENABLED ExtendDue) = (phase = "due" /\ now < due /\ dueCount < 2)
  /\ (ENABLED ExtendReview) = ((phase = "due" /\ now < due /\ preCount < 2)
      \/ (phase = "review" /\ now < readyAt + review /\ reviewCount < 2))
  /\ (ENABLED Deliver) = (phase = "due" /\ now < due)
  /\ (ENABLED Dispute) = (phase = "review" /\ now < readyAt + review)
=============================================================================
