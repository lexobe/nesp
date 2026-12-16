# Cancel and refund

Either party can cancel an order that nobody has started. Once work starts, the contractor can still cancel, but the client can only cancel after the due window has passed without delivery. After the contractor marks the order ready, only the contractor can cancel, in the open review or dispute window. Check the current escrow, including zero. The review or dispute deadline closes cancellation at equality. Only a positive refund credits the client. A reduction to zero uses the same cancellation path and sets viaDecrease. A free completion is Settled.

## Sub-features

- `cancel-initialized` lets the client or the contractor cancel before acceptance. Others are refused.
- `cancel-executing-contractor` lets the contractor cancel at any point while executing.
- `cancel-executing-client` lets the client cancel only after the due window has ended.
- `cancel-reviewing` lets only the contractor cancel during the review window. After it ends, only timeout settlement applies.
- `cancel-terminal` refuses cancelling an order that is already closed.
- `refund-withdraw` lets the client withdraw the refunds once.

## How to get to it (user POV)

- The client's or contractor's wallet calls `cancelOrder(orderId, expectedE)`.
- The client's wallet calls `withdraw(tokenAddr)` to collect refunds.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes and `nextOrderId` is 1.

- **Fund four orders.** The client funds orders 1 to 4 with 1 ETH each.

  ```bash
  for i in 1 2 3 4; do
    $NESPV send create-$i client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  done
  ```

- **Cancel before acceptance.** An outsider is refused. The contractor cancels order 1, the escrow is credited to the client as `Refund`, and a second cancel is refused because the order is closed.

  ```bash
  $NESPV expect-revert outsider-cancel ErrUnauthorized outsider core "cancelOrder(uint256,uint256)" 1 1000000000000000000
  $NESPV send contractor-cancel-1 contractor core "cancelOrder(uint256,uint256)" 1 1000000000000000000 --events BalanceCredited,Cancelled --expect BalanceCredited.to=client --expect BalanceCredited.kind=Refund --expect Cancelled.cancelledBy=contractor
  $NESPV check-order order-1 1 state=Cancelled
  $NESPV expect-revert cancel-again ErrInvalidState client core "cancelOrder(uint256,uint256)" 1 0
  ```

- **Cancel while executing and while reviewing.** The contractor accepts orders 2, 3 and 4 and marks 4 ready. The client cannot cancel order 2 before its due window ends. The contractor cancels order 3 at once. The client cannot cancel order 4 in review. After one day the client cancels order 2, the contractor can no longer cancel order 4, and order 4 settles on timeout instead.

  ```bash
  $NESPV send accept-2 contractor core "acceptOrder(uint256)" 2 --events Accepted
  $NESPV send accept-3 contractor core "acceptOrder(uint256)" 3 --events Accepted
  $NESPV send accept-4 contractor core "acceptOrder(uint256)" 4 --events Accepted
  $NESPV send ready-4 contractor core "markReady(uint256)" 4 --events ReadyMarked
  $NESPV expect-revert client-cancel-early ErrInvalidState client core "cancelOrder(uint256,uint256)" 2 1000000000000000000
  $NESPV send contractor-cancel-3 contractor core "cancelOrder(uint256,uint256)" 3 1000000000000000000 --events BalanceCredited,Cancelled --expect BalanceCredited.to=client
  $NESPV expect-revert client-cancel-reviewing ErrUnauthorized client core "cancelOrder(uint256,uint256)" 4 1000000000000000000
  $NESPV warp 86400
  $NESPV send client-cancel-2 client core "cancelOrder(uint256,uint256)" 2 1000000000000000000 --events BalanceCredited,Cancelled --expect Cancelled.cancelledBy=client
  $NESPV expect-revert contractor-cancel-review-expired ErrExpired contractor core "cancelOrder(uint256,uint256)" 4 1000000000000000000
  $NESPV send timeout-4 outsider core "timeoutSettle(uint256)" 4 --events BalanceCredited,Settled --expect BalanceCredited.to=contractor
  ```

- **Refunds reach the client once.** The client has 3 ETH of refunds (orders 1, 2 and 3), withdraws them, and a second withdrawal fails. The contractor holds the 1 ETH payout from order 4.

  ```bash
  $NESPV check client-refunds core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 3000000000000000000
  $NESPV send client-withdraw client core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.amount=3000000000000000000
  $NESPV expect-revert withdraw-twice ErrZeroAmount client core "withdraw(address)" $ETH
  $NESPV check contractor-payout core "withdrawableOf(address,address)(uint256)" $ETH $CONTRACTOR --equals 1000000000000000000
  $NESPV balances cancel-final
  ```

## Gotchas

- The client's cancel while executing reverts `ErrInvalidState`, not `ErrUnauthorized`, until the due window has passed.
- In Reviewing, an expired review window wins over the role check. Even the contractor gets `ErrExpired`, and `timeoutSettle` is the only way out.
- A cancel refunds the whole escrow to the client, including gifts and on-behalf payments. The payer is never refunded directly.
