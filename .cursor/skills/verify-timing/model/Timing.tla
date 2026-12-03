------------------------------ MODULE Timing ------------------------------
\* Complementary deadline rule from SPEC/zh §3.3.
\* At a deadline the non-timeout path must be disabled and the timeout path
\* must be enabled. Constants come from CONTRACTS/core/NESPCore.sol.
\* "open" means the deadline instant has not been acted on yet.
\* "timeoutPath" is the path the spec allows at that instant.
\* "nontimeoutPath" is a path the spec forbids at that instant.

EXTENDS Integers

CONSTANTS
  MarkReadyRejectsAtDue,
  RaiseExecutingRejectsAtDue,
  ClientCancelAllowsAtDue,
  ApproveRejectsAtReview,
  RaiseReviewRejectsAtReview,
  CancelReviewRejectsAtReview,
  TimeoutSettleAllowsAtReview,
  SettleRejectsAtDispute,
  ForfeitAllowsAtDispute

ASSUME MarkReadyRejectsAtDue \in BOOLEAN
ASSUME RaiseExecutingRejectsAtDue \in BOOLEAN
ASSUME ClientCancelAllowsAtDue \in BOOLEAN
ASSUME ApproveRejectsAtReview \in BOOLEAN
ASSUME RaiseReviewRejectsAtReview \in BOOLEAN
ASSUME CancelReviewRejectsAtReview \in BOOLEAN
ASSUME TimeoutSettleAllowsAtReview \in BOOLEAN
ASSUME SettleRejectsAtDispute \in BOOLEAN
ASSUME ForfeitAllowsAtDispute \in BOOLEAN

VARIABLES dueOutcome, reviewOutcome, disputeOutcome

vars == <<dueOutcome, reviewOutcome, disputeOutcome>>

Init ==
  /\ dueOutcome = "open"
  /\ reviewOutcome = "open"
  /\ disputeOutcome = "open"

DueMarkReady ==
  /\ dueOutcome = "open"
  /\ ~MarkReadyRejectsAtDue
  /\ dueOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<reviewOutcome, disputeOutcome>>

DueRaise ==
  /\ dueOutcome = "open"
  /\ ~RaiseExecutingRejectsAtDue
  /\ dueOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<reviewOutcome, disputeOutcome>>

DueClientCancel ==
  /\ dueOutcome = "open"
  /\ ClientCancelAllowsAtDue
  /\ dueOutcome' = "timeoutPath"
  /\ UNCHANGED <<reviewOutcome, disputeOutcome>>

ReviewApprove ==
  /\ reviewOutcome = "open"
  /\ ~ApproveRejectsAtReview
  /\ reviewOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<dueOutcome, disputeOutcome>>

ReviewRaise ==
  /\ reviewOutcome = "open"
  /\ ~RaiseReviewRejectsAtReview
  /\ reviewOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<dueOutcome, disputeOutcome>>

ReviewCancel ==
  /\ reviewOutcome = "open"
  /\ ~CancelReviewRejectsAtReview
  /\ reviewOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<dueOutcome, disputeOutcome>>

ReviewTimeout ==
  /\ reviewOutcome = "open"
  /\ TimeoutSettleAllowsAtReview
  /\ reviewOutcome' = "timeoutPath"
  /\ UNCHANGED <<dueOutcome, disputeOutcome>>

DisputeSettle ==
  /\ disputeOutcome = "open"
  /\ ~SettleRejectsAtDispute
  /\ disputeOutcome' = "nontimeoutPath"
  /\ UNCHANGED <<dueOutcome, reviewOutcome>>

DisputeForfeit ==
  /\ disputeOutcome = "open"
  /\ ForfeitAllowsAtDispute
  /\ disputeOutcome' = "timeoutPath"
  /\ UNCHANGED <<dueOutcome, reviewOutcome>>

Wait ==
  UNCHANGED vars

Next ==
  \/ DueMarkReady
  \/ DueRaise
  \/ DueClientCancel
  \/ ReviewApprove
  \/ ReviewRaise
  \/ ReviewCancel
  \/ ReviewTimeout
  \/ DisputeSettle
  \/ DisputeForfeit
  \/ Wait

Spec == Init /\ [][Next]_vars

DueComplementary == dueOutcome /= "nontimeoutPath"
ReviewComplementary == reviewOutcome /= "nontimeoutPath"
DisputeComplementary == disputeOutcome /= "nontimeoutPath"

=============================================================================
