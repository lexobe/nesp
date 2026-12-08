------------------------------ MODULE Reentrancy ------------------------------
\* Shared nonReentrant lock. withdraw's ETH call must not be able to run
\* depositEscrow to completion. Constants are extracted from NESPCore.sol.
\* verify-deposit-reentrancy covers the cancel-then-escrow-write ordering.

EXTENDS Integers

CONSTANTS
  WithdrawHoldsLock,
  DepositRequiresLock,
  ForfeitHoldsLock

ASSUME WithdrawHoldsLock \in BOOLEAN
ASSUME DepositRequiresLock \in BOOLEAN
ASSUME ForfeitHoldsLock \in BOOLEAN

VARIABLES phase, nestedDeposit, nestedForfeit

vars == <<phase, nestedDeposit, nestedForfeit>>

Init ==
  /\ phase = "idle"
  /\ nestedDeposit = FALSE
  /\ nestedForfeit = FALSE

StartWithdraw ==
  /\ phase = "idle"
  /\ phase' = "inWithdraw"
  /\ UNCHANGED <<nestedDeposit, nestedForfeit>>

NestedDepositFromWithdraw ==
  /\ phase = "inWithdraw"
  /\ ~nestedDeposit
  /\ \/ ~WithdrawHoldsLock
     \/ ~DepositRequiresLock
  /\ nestedDeposit' = TRUE
  /\ UNCHANGED <<phase, nestedForfeit>>

FinishWithdraw ==
  /\ phase = "inWithdraw"
  /\ phase' = "idle"
  /\ UNCHANGED <<nestedDeposit, nestedForfeit>>

StartForfeit ==
  /\ phase = "idle"
  /\ phase' = "inForfeit"
  /\ UNCHANGED <<nestedDeposit, nestedForfeit>>

NestedForfeitFromForfeit ==
  /\ phase = "inForfeit"
  /\ ~nestedForfeit
  /\ ~ForfeitHoldsLock
  /\ nestedForfeit' = TRUE
  /\ UNCHANGED <<phase, nestedDeposit>>

FinishForfeit ==
  /\ phase = "inForfeit"
  /\ phase' = "done"
  /\ UNCHANGED <<nestedDeposit, nestedForfeit>>

Done ==
  /\ phase \in {"idle", "done"}
  /\ UNCHANGED vars

Next ==
  \/ StartWithdraw
  \/ NestedDepositFromWithdraw
  \/ FinishWithdraw
  \/ StartForfeit
  \/ NestedForfeitFromForfeit
  \/ FinishForfeit
  \/ Done

Spec == Init /\ [][Next]_vars

NoNestedDeposit == ~nestedDeposit
NoNestedForfeit == ~nestedForfeit

=============================================================================
