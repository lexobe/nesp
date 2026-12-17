<!-- Derived from SPEC/zh/spec-full.md and SPEC/en/whitepaper.md @ issue #25. -->
# Refund 40 before allocating the remaining 60

[Permissions](../../SPEC/commons/permissions-25.md) · [State diagram](../../SPEC/commons/state-25.md) · [English whitepaper](../../SPEC/en/whitepaper.md)

B is the buyer, S a different seller wallet, Z the zero address and P a nonzero fee recipient approved by the validator. Use the smallest asset unit. Run each terminal branch separately.

1. B calls `createOrder(Z,S,0,0,0,P,500)` to obtain id. The policy defaults to Donate. For permanent lock, B calls `setForfeitPolicy(id,2)` before acceptance.
2. A third party calls `depositEscrow(id,100)` with 100 wei. S calls `acceptOrder(id)`. E=100 and `contractorCanSettle(id)` is false. Reversing the order makes the ordinary deposit revert.
3. S calls `markReady(id)` during execution. B calls `raiseDispute(id)` during review. S calls `decreaseAmount(id,100,60)` during dispute. B collects 40 with `withdraw(Z)`.
4. A stale `cancelOrder(id,100)` from S reverts because E=60. State, balances and logs remain unchanged. Choose one branch below.

|Action|Outcome|
|---|---|
|During dispute S calls `cancelOrder(id,60)`|Refund another 60, then Cancelled with viaDecrease=false|
|During dispute S calls `decreaseAmount(id,60,0)`|Refund only another 60, then Cancelled with viaDecrease=true|
|During dispute B calls `settle(id,60)`|Paid completion, S receives 57 and P receives 3 in credits|
|During dispute B calls `depositEscrow(id,60,20)` with 20 wei, then S calls `settle(id,80)`|120 received, 40 refunded, 76 credited to S and 4 to P|
|At or after dispute expiry anyone calls `timeoutForfeit(id)`|Only 60 follows the frozen policy|

Both full refunds emit one BalanceCredited(Refund) then one Cancelled, with no AmountAdjusted or Settled. Count funding only via EscrowDeposited. An increase grants S immediate authority to collect all updated E while the window remains open, even before delivery.

## Zero amounts and fee boundaries

Create another order with no funding. After acceptance B can call `settle(id,0)` or anyone can call `timeoutSettle(id)` after delivery and review expiry. Both are free completions. If disputed, S can call `cancelOrder(id,0)` before expiry with no refund credit. Once the dispute expires only zero forfeiture remains. Zero cannot be reduced.

Two separate orders of 19 at 500 bps each incur 0 fees. Never pool them before rounding. A sale of 1 at 10000 bps with a fee of 1 remains paid. Both creation entries reject 10001 or 65535 bps even if Z replaces P. For ERC-20 substitute the token address, approve the core from each paying wallet, send no ETH and use `withdraw(tokenAddr)`. Outside registration, identity binding and core transactions remain separate.
