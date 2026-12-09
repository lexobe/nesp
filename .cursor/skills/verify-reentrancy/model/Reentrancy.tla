------------------------------ MODULE Reentrancy ------------------------------
\* Shared nonReentrant lock. withdraw's ETH call must not be able to run
\* depositEscrow to completion. Constants are extracted from NESPCore.sol.
\* withdrawDonation's payout call must not be able to run withdrawDonation again.
\* verify-deposit-reentrancy covers the cancel-then-escrow-write ordering.

EXTENDS Integers

CONSTANTS
  WithdrawHoldsLock,
  DepositRequiresLock,
  DonationWithdrawHoldsLock

ASSUME WithdrawHoldsLock \in BOOLEAN
ASSUME DepositRequiresLock \in BOOLEAN
ASSUME DonationWithdrawHoldsLock \in BOOLEAN

VARIABLES phase, nestedDeposit, nestedDonationWithdraw

vars == <<phase, nestedDeposit, nestedDonationWithdraw>>

Init ==
  /\ phase = "idle"
  /\ nestedDeposit = FALSE
  /\ nestedDonationWithdraw = FALSE

StartWithdraw ==
  /\ phase = "idle"
  /\ phase' = "inWithdraw"
  /\ UNCHANGED <<nestedDeposit, nestedDonationWithdraw>>

NestedDepositFromWithdraw ==
  /\ phase = "inWithdraw"
  /\ ~nestedDeposit
  /\ \/ ~WithdrawHoldsLock
     \/ ~DepositRequiresLock
  /\ nestedDeposit' = TRUE
  /\ UNCHANGED <<phase, nestedDonationWithdraw>>

FinishWithdraw ==
  /\ phase = "inWithdraw"
  /\ phase' = "idle"
  /\ UNCHANGED <<nestedDeposit, nestedDonationWithdraw>>

StartDonationWithdraw ==
  /\ phase = "idle"
  /\ phase' = "inDonationWithdraw"
  /\ UNCHANGED <<nestedDeposit, nestedDonationWithdraw>>

NestedDonationWithdraw ==
  /\ phase = "inDonationWithdraw"
  /\ ~nestedDonationWithdraw
  /\ ~DonationWithdrawHoldsLock
  /\ nestedDonationWithdraw' = TRUE
  /\ UNCHANGED <<phase, nestedDeposit>>

FinishDonationWithdraw ==
  /\ phase = "inDonationWithdraw"
  /\ phase' = "done"
  /\ UNCHANGED <<nestedDeposit, nestedDonationWithdraw>>

Done ==
  /\ phase \in {"idle", "done"}
  /\ UNCHANGED vars

Next ==
  \/ StartWithdraw
  \/ NestedDepositFromWithdraw
  \/ FinishWithdraw
  \/ StartDonationWithdraw
  \/ NestedDonationWithdraw
  \/ FinishDonationWithdraw
  \/ Done

Spec == Init /\ [][Next]_vars

NoNestedDeposit == ~nestedDeposit
NoNestedDonationWithdraw == ~nestedDonationWithdraw

=============================================================================
