# Delivery and settlement

After funding, the contractor accepts the order, does the work and marks it ready. The client approves and the escrow is credited to the contractor, minus any fee, which goes to the fee recipient. If the client stays silent through the review window, anyone can settle the order on timeout. The client can extend the due window and the contractor can extend the review window. Everyone withdraws credited funds with a pull withdrawal.

## Sub-features

- `accept` lets only the contractor start work on an initialized order.
- `approve-executing` lets the client approve and settle straight from Executing.
- `mark-ready` lets only the contractor move an order to Reviewing before the due window ends.
- `timeout-settle` settles a Reviewing order after the review window, callable by anyone, with the fee split.
- `extend-due` and `extend-review` lengthen the windows, client and contractor respectively.
- `withdraw` pays out credited ETH or tokens to the caller.

## How to get to it (user POV)

- The contractor's wallet calls `acceptOrder` and `markReady`.
- The client's wallet calls `settle(id, expectedE)` and `extendDue`.
- The contractor's wallet calls `extendReview`.
- Any wallet or keeper bot calls `timeoutSettle` once the review window has passed.
- Each payee calls `withdraw(tokenAddr)`.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes and `nextOrderId` is 1.

- **Fund three orders.** The client funds order 1 with 1 ETH, order 2 with 4 tokens and a 2.5% fee to `feeto`, and order 3 with 1 ETH.

  ```bash
  $NESPV send create-1 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  $NESPV send approve-2 client token "approve(address,uint256)" $CORE 4000000000000000000 --events Approval
  $NESPV send create-2 client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $FEETO 250 4000000000000000000 --events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet
  $NESPV send create-3 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  ```

- **Accept and approve from Executing.** Only the contractor can accept. Without an increase only the client can pay early. Approval credits the whole escrow to the contractor as `Payout`, settles with actor `Client`, and the contractor withdraws 1 ETH.

  ```bash
  $NESPV expect-revert outsider-accept ErrUnauthorized outsider core "acceptOrder(uint256)" 1
  $NESPV send accept-1 contractor core "acceptOrder(uint256)" 1 --events Accepted
  $NESPV check-order order-1-executing 1 state=Executing
  $NESPV expect-revert contractor-approve ErrUnauthorized contractor core "settle(uint256,uint256)" 1 1000000000000000000
  $NESPV send approve-1 client core "settle(uint256,uint256)" 1 1000000000000000000 --events BalanceCredited,Settled --expect BalanceCredited.to=contractor --expect BalanceCredited.kind=Payout --expect Settled.actor=Client
  $NESPV check-order order-1-settled 1 state=Settled escrow=0
  $NESPV send withdraw-contractor-eth contractor core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.amount=1000000000000000000
  ```

- **Mark ready, then settle on review timeout with a fee.** The contractor accepts and marks order 2 ready. Timeout settlement is refused until the review window ends. After one day the client can no longer approve, and the outsider settles on timeout. The contractor is credited 3.9 tokens and `feeto` 0.1 tokens, and `feeto` withdraws its fee.

  ```bash
  $NESPV send accept-2 contractor core "acceptOrder(uint256)" 2 --events Accepted
  $NESPV send ready-2 contractor core "markReady(uint256)" 2 --events ReadyMarked
  $NESPV expect-revert early-timeout ErrInvalidState outsider core "timeoutSettle(uint256)" 2
  $NESPV warp 86400
  $NESPV expect-revert late-approve ErrExpired client core "settle(uint256,uint256)" 2 4000000000000000000
  $NESPV send timeout-2 outsider core "timeoutSettle(uint256)" 2 --events BalanceCredited,BalanceCredited,Settled --expect Settled.actor=Timeout --expect BalanceCredited.kind=Fee
  $NESPV check contractor-token-due core "withdrawableOf(address,address)(uint256)" $TOKEN $CONTRACTOR --equals 3900000000000000000
  $NESPV check feeto-token-due core "withdrawableOf(address,address)(uint256)" $TOKEN $FEETO --equals 100000000000000000
  $NESPV send withdraw-fee feeto core "withdraw(address)" $TOKEN --events Transfer,BalanceWithdrawn --expect Transfer.to=feeto
  $NESPV check feeto-token token "balanceOf(address)(uint256)" $FEETO --equals 100000000000000000
  ```

- **Extend both windows.** On order 3 only the client may extend the due window and only the contractor may extend the review window. After the due window is extended to two days, marking ready 25 hours after acceptance still works. After the review window is extended to two days, approving 25 hours after ready still works.

  ```bash
  $NESPV send accept-3 contractor core "acceptOrder(uint256)" 3 --events Accepted
  $NESPV expect-revert contractor-extend-due ErrUnauthorized contractor core "extendDue(uint256,uint48)" 3 172800
  $NESPV send extend-due-3 client core "extendDue(uint256,uint48)" 3 172800 --events DueExtended --expect DueExtended.newDueSec=172800
  $NESPV warp 90000
  $NESPV send ready-3 contractor core "markReady(uint256)" 3 --events ReadyMarked
  $NESPV expect-revert client-extend-review ErrUnauthorized client core "extendReview(uint256,uint48)" 3 172800
  $NESPV send extend-review-3 contractor core "extendReview(uint256,uint48)" 3 172800 --events ReviewExtended --expect ReviewExtended.newRevSec=172800
  $NESPV warp 90000
  $NESPV send approve-3 client core "settle(uint256,uint256)" 3 1000000000000000000 --events BalanceCredited,Settled --expect Settled.actor=Client
  $NESPV check-order order-3 3 state=Settled escrow=0 dueSec=172800 revSec=172800
  ```

- **Proof.** The contractor still has 1 ETH (order 3) and 3.9 tokens (order 2) to withdraw. Withdrawing twice fails the second time.

  ```bash
  $NESPV check contractor-eth-due core "withdrawableOf(address,address)(uint256)" $ETH $CONTRACTOR --equals 1000000000000000000
  $NESPV send withdraw-contractor-token contractor core "withdraw(address)" $TOKEN --events Transfer,BalanceWithdrawn --expect BalanceWithdrawn.amount=3900000000000000000
  $NESPV expect-revert withdraw-token-twice ErrZeroAmount contractor core "withdraw(address)" $TOKEN
  $NESPV balances delivery-final
  ```

## Gotchas

- `settle(id, expectedE)` works from Executing too. The client does not have to wait for `markReady`.
- At the execution deadline delivery closes, but the client may still pay. At the review deadline only timeout settlement remains.
- `warp` moves the clock for every order on the node. Plan order ids and windows so one feature's warps do not expire another order early.
- Settlement sets `escrow` to 0 and reports the old amount in `Settled.escrow`. Funds proof still comes from `withdrawableOf` and `withdraw`, because a zero escrow does not show who was paid.
- The fee is `amountToSeller * feeBps / 10000`, rounded down, and goes to the fee recipient only when the order was created with a fee.
