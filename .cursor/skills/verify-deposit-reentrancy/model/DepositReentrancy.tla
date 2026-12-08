------------------------------ MODULE DepositReentrancy ------------------------------
\* One ERC-20 deposit into an Initialized NESP order, and one cancelOrder
\* callback from the contractor token during safeTransferFrom.
\*
\* Code this model describes, in CONTRACTS/core/NESPCore.sol:
\*   modifier nonReentrant          the global _locked flag
\*   depositEscrow                  external entry, may take that lock
\*   createAndDeposit               external entry, may take that lock
\*   _depositEscrow                 checks, then safeTransferFrom, then
\*                                  order.escrow += amount on the current source
\*   cancelOrder                    Initialized path sets Cancelled, credits the
\*                                  current escrow, and sets order.escrow = 0
\*                                  with no external call
\*
\* A step here is one stretch of that code with no external call inside it.
\* StartDeposit* runs from the external entry through the call that begins
\* safeTransferFrom. CallbackCancel is the whole cancelOrder body. TransferReturn
\* is the code after safeTransferFrom returns, including the escrow write when
\* that write sits after the call, and the lock release in nonReentrant.
\*
\* The amount is one deposit. Wei magnitude is not what this check explores.
\* Constants are written by scripts/check_deposit_reentrancy.py from the source.
EXTENDS Integers

CONSTANTS
  DepositEscrowGuarded,
  CreateAndDepositGuarded,
  CancelGuarded,
  EscrowWriteAfterTransfer

ASSUME DepositEscrowGuarded \in BOOLEAN
ASSUME CreateAndDepositGuarded \in BOOLEAN
ASSUME CancelGuarded \in BOOLEAN
ASSUME EscrowWriteAfterTransfer \in BOOLEAN

VARIABLES
  lockHeld,
  orderState,
  escrow,
  phase,
  entry,
  callbackDone

vars == <<lockHeld, orderState, escrow, phase, entry, callbackDone>>

Guarded(e) ==
  IF e = "depositEscrow" THEN DepositEscrowGuarded
  ELSE CreateAndDepositGuarded

Init ==
  /\ lockHeld = FALSE
  /\ orderState = "Initialized"
  /\ escrow = 0
  /\ phase = "idle"
  /\ entry = "none"
  /\ callbackDone = FALSE

\* Order already exists and is Initialized with zero escrow. Zero-fee
\* _createOrder makes no external call, so createAndDeposit reaches this same
\* yield point inside the lock it already took. The two actions are written out
\* in full so a TLC trace names the Solidity entry instead of a shared helper.
StartDepositEscrow ==
  /\ phase = "idle"
  /\ \/ ~DepositEscrowGuarded
     \/ ~lockHeld
  /\ phase' = "inTransfer"
  /\ entry' = "depositEscrow"
  /\ lockHeld' = IF DepositEscrowGuarded THEN TRUE ELSE lockHeld
  /\ escrow' = IF EscrowWriteAfterTransfer THEN escrow ELSE escrow + 1
  /\ UNCHANGED <<orderState, callbackDone>>

StartDepositCreateAndDeposit ==
  /\ phase = "idle"
  /\ \/ ~CreateAndDepositGuarded
     \/ ~lockHeld
  /\ phase' = "inTransfer"
  /\ entry' = "createAndDeposit"
  /\ lockHeld' = IF CreateAndDepositGuarded THEN TRUE ELSE lockHeld
  /\ escrow' = IF EscrowWriteAfterTransfer THEN escrow ELSE escrow + 1
  /\ UNCHANGED <<orderState, callbackDone>>

\* Contractor token calls cancelOrder while transferFrom is on the stack.
\* A held nonReentrant lock makes that call revert, leaving storage unchanged.
CallbackCancel ==
  /\ phase = "inTransfer"
  /\ ~callbackDone
  /\ callbackDone' = TRUE
  /\ orderState' = IF CancelGuarded /\ lockHeld THEN orderState ELSE "Cancelled"
  /\ escrow' = IF CancelGuarded /\ lockHeld THEN escrow ELSE 0
  /\ UNCHANGED <<lockHeld, phase, entry>>

\* safeTransferFrom returns. The escrow increment runs here only when the
\* source writes order.escrow after the external call. The modifier then
\* releases _locked if this entry took it.
TransferReturn ==
  /\ phase = "inTransfer"
  /\ phase' = "done"
  /\ escrow' = IF EscrowWriteAfterTransfer THEN escrow + 1 ELSE escrow
  /\ lockHeld' = IF Guarded(entry) THEN FALSE ELSE lockHeld
  /\ UNCHANGED <<orderState, entry, callbackDone>>

Done ==
  /\ phase = "done"
  /\ UNCHANGED vars

Next ==
  \/ StartDepositEscrow
  \/ StartDepositCreateAndDeposit
  \/ CallbackCancel
  \/ TransferReturn
  \/ Done

Spec == Init /\ [][Next]_vars

\* The deposit call returned, the order is still Initialized, and escrow is the
\* one deposited unit. A cancel that committed during the callback breaks this.
DepositAtomic ==
  phase /= "done" \/ (orderState = "Initialized" /\ escrow = 1)

\* INV.4 for this order: a Cancelled order does not keep a positive escrow.
\* The broken interleaving sets Cancelled while escrow is still 0, then adds
\* the deposit onto that terminal order.
TerminalEscrow ==
  orderState /= "Cancelled" \/ escrow = 0

================================================================================
