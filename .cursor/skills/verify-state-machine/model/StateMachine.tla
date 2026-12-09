------------------------------ MODULE StateMachine ------------------------------
\* Allowed NESP order transitions, terminal freeze, and one-shot anchors.
\* Constants are extracted from CONTRACTS/core/NESPCore.sol by scripts/check.py.
\* A step is one external entry. Bad* actions are enabled only when the source
\* lost the guard that action is named after.

EXTENDS Integers

CONSTANTS
  AcceptChecksInitialized,
  CancelClearsEscrow,
  DepositBlocksTerminal,
  SettleClearsEscrow,
  ForfeitClearsEscrow,
  AnchorsSingleAssignment

ASSUME AcceptChecksInitialized \in BOOLEAN
ASSUME CancelClearsEscrow \in BOOLEAN
ASSUME DepositBlocksTerminal \in BOOLEAN
ASSUME SettleClearsEscrow \in BOOLEAN
ASSUME ForfeitClearsEscrow \in BOOLEAN
ASSUME AnchorsSingleAssignment \in BOOLEAN

VARIABLES state, escrow, enteredTerminal, startWrites, readyWrites, disputeWrites

vars == <<state, escrow, enteredTerminal, startWrites, readyWrites, disputeWrites>>

Terminal(s) == s \in {"Settled", "Forfeited", "Cancelled"}

Init ==
  /\ state = "Initialized"
  /\ escrow = 1
  /\ enteredTerminal = FALSE
  /\ startWrites = 0
  /\ readyWrites = 0
  /\ disputeWrites = 0

Accept ==
  /\ state = "Initialized"
  /\ AcceptChecksInitialized
  /\ state' = "Executing"
  /\ startWrites' = startWrites + 1
  /\ UNCHANGED <<escrow, enteredTerminal, readyWrites, disputeWrites>>

Cancel ==
  /\ state \in {"Initialized", "Executing", "Reviewing"}
  /\ CancelClearsEscrow
  /\ state' = "Cancelled"
  /\ escrow' = 0
  /\ enteredTerminal' = TRUE
  /\ UNCHANGED <<startWrites, readyWrites, disputeWrites>>

MarkReady ==
  /\ state = "Executing"
  /\ state' = "Reviewing"
  /\ readyWrites' = readyWrites + 1
  /\ UNCHANGED <<escrow, enteredTerminal, startWrites, disputeWrites>>

Approve ==
  /\ state \in {"Executing", "Reviewing"}
  /\ SettleClearsEscrow
  /\ state' = "Settled"
  /\ escrow' = 0
  /\ enteredTerminal' = TRUE
  /\ UNCHANGED <<startWrites, readyWrites, disputeWrites>>

Raise ==
  /\ state \in {"Executing", "Reviewing"}
  /\ state' = "Disputing"
  /\ disputeWrites' = disputeWrites + 1
  /\ UNCHANGED <<escrow, enteredTerminal, startWrites, readyWrites>>

TimeoutSettle ==
  /\ state = "Reviewing"
  /\ SettleClearsEscrow
  /\ state' = "Settled"
  /\ escrow' = 0
  /\ enteredTerminal' = TRUE
  /\ UNCHANGED <<startWrites, readyWrites, disputeWrites>>

TimeoutForfeit ==
  /\ state = "Disputing"
  /\ ForfeitClearsEscrow
  /\ state' = "Forfeited"
  /\ escrow' = 0
  /\ enteredTerminal' = TRUE
  /\ UNCHANGED <<startWrites, readyWrites, disputeWrites>>

BadAcceptFromTerminal ==
  /\ ~AcceptChecksInitialized
  /\ Terminal(state)
  /\ state' = "Executing"
  /\ startWrites' = startWrites + 1
  /\ UNCHANGED <<escrow, enteredTerminal, readyWrites, disputeWrites>>

BadCancelKeepsEscrow ==
  /\ ~CancelClearsEscrow
  /\ state = "Initialized"
  /\ state' = "Cancelled"
  /\ enteredTerminal' = TRUE
  /\ UNCHANGED <<escrow, startWrites, readyWrites, disputeWrites>>

BadDepositOnTerminal ==
  /\ ~DepositBlocksTerminal
  /\ Terminal(state)
  /\ escrow' = escrow + 1
  /\ UNCHANGED <<state, enteredTerminal, startWrites, readyWrites, disputeWrites>>

RewindAnchor ==
  /\ ~AnchorsSingleAssignment
  /\ state = "Executing"
  /\ startWrites' = startWrites + 1
  /\ UNCHANGED <<state, escrow, enteredTerminal, readyWrites, disputeWrites>>

Done ==
  /\ Terminal(state)
  /\ UNCHANGED vars

Next ==
  \/ Accept
  \/ Cancel
  \/ MarkReady
  \/ Approve
  \/ Raise
  \/ TimeoutSettle
  \/ TimeoutForfeit
  \/ BadAcceptFromTerminal
  \/ BadCancelKeepsEscrow
  \/ BadDepositOnTerminal
  \/ RewindAnchor
  \/ Done

Spec == Init /\ [][Next]_vars

TerminalFrozen == enteredTerminal => Terminal(state)
TerminalEscrow == Terminal(state) => escrow = 0
AnchorsOnce == startWrites <= 1 /\ readyWrites <= 1 /\ disputeWrites <= 1
KnownState == state \in {
  "Initialized", "Executing", "Reviewing", "Disputing", "Settled", "Forfeited", "Cancelled"}

=============================================================================
