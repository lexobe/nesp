# Dispute and repricing

Only the buyer can open a dispute after delivery. A seller's reduction credits an immediate refund. A buyer's increase authorizes the seller to collect all remaining escrow during the live window.

## Sub-features

- `cut` refunds 40 from 100 and lets the client withdraw before settlement.
- `increase` adds 20 and grants collection of 80 through review and dispute.
- `collect` ends the dispute and closes the grant.

## How to get to it (user POV)

The seller calls `acceptOrder`, `decreaseAmount`, `markReady` and `settle`. The client calls `createAndDeposit`, `withdraw`, three-argument `depositEscrow` and `raiseDispute`.

## Driving it with nespv

Preconditions: a fresh #25 local launch on 31337, doctor passed, environment sourced.

- Fund 100 wei, then withdraw the seller's 40 wei concession.

```bash
$NESPV send create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 100 --value 100 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
$NESPV check-order funded 1 state=Initialized escrow=100
$NESPV send accept contractor core "acceptOrder(uint256)" 1 --events Accepted
$NESPV check initial-grant core "contractorCanSettle(uint256)(bool)" 1 --equals false
$NESPV send cut contractor core "decreaseAmount(uint256,uint256,uint256)" 1 100 60 --events AmountAdjusted,BalanceCredited --expect BalanceCredited.amount=40
$NESPV check refund core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 40
$NESPV send pull client core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.amount=40
$NESPV check pulled core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 0
```

- An ordinary payment after acceptance fails. The explicit payment enables immediate collection, even before delivery.

```bash
$NESPV expect-revert ordinary ErrFrozen client core "depositEscrow(uint256,uint256)" 1 20 --value 20
$NESPV check-order unchanged 1 state=Executing escrow=60
$NESPV send raise client core "depositEscrow(uint256,uint256,uint256)" 1 60 20 --value 20 --events EscrowDeposited,AmountAdjusted --expect AmountAdjusted.newAmount=80
$NESPV check increased core "contractorCanSettle(uint256)(bool)" 1 --equals true
$NESPV send deliver contractor core "markReady(uint256)" 1 --events ReadyMarked
$NESPV check-order review 1 state=Reviewing escrow=80
$NESPV send dispute client core "raiseDispute(uint256)" 1 --events DisputeRaised
$NESPV check retained core "contractorCanSettle(uint256)(bool)" 1 --equals true
$NESPV send collect contractor core "settle(uint256,uint256)" 1 80 --events BalanceCredited,Settled --expect Settled.actor=Contractor
$NESPV check-order closed 1 state=Settled escrow=0
$NESPV check paid core "withdrawableOf(address,address)(uint256)" $ETH $CONTRACTOR --equals 80
$NESPV check final-grant core "contractorCanSettle(uint256)(bool)" 1 --equals false
```

## Gotchas

- Count only `EscrowDeposited` for inflows. The increase also emits `AmountAdjusted`.
- A dispute preserves an existing grant. Without a grant the client can still settle at the current E.
- The old signature recipe belongs to the historical source at `7b1eb5b`. Use `TESTS/onchain/check_legacy.py` for its isolated compatibility check.
