<!-- Derived from SPEC/zh/issue29.md and SPEC/commons/state-29.md on d70448d7. -->
# TEST NESP 29 · Local candidate

[Chinese specification](../zh/issue29.md) · [State machine](../commons/state-29.md) · [Checks](../../TESTS/issue29/README.md)

This is a separate local contract. It does not replace an existing deployment. Two timing assumptions remain provisional. The buyer's choice interval is the review duration at acceptance. The maximum delivery and review durations are agreed before acceptance. Zero caps select the original effective durations. The default durations remain one, one and seven days for delivery, review and dispute.

## Rights and money

The buyer selects independent price and bond assets and a fixed bond amount. The zero address denotes ETH on either leg. A zero bond is valid even for paid work. A third party can fund only the price before acceptance. Refunds go to the buyer. The assigned seller accepts the complete current order snapshot and deposits the exact quoted bond atomically. A pause blocks new orders, funding, price increases and positive-bond acceptance. A zero-bond acceptance requires no transfer.

Each side can release the other side's funds. A buyer bond release preserves the price and seller collection right. A seller price reduction refunds the difference and clears that right. The buyer can increase the price during the active window without increasing seller collateral. This grants immediate collection of the entire new amount, even for an initially free order. No credit can be clawed back.

Before expiry a seller can explicitly abandon consideration. This returns the price. With collateral remaining, the original deadline freezes. Only a buyer release or the public release at that deadline can finish the cancellation. Both balances being zero alone cannot identify a cancellation. A free order still permits performance until a valid exit or other terminal action.

At a missed delivery the buyer alone can pay or select refund plus collateral forfeiture until the choice interval expires. At that exact boundary anyone can only trigger refund and forfeiture. At review expiry anyone can settle. At dispute expiry anyone can forfeit both remaining balances. Settlement charges a per-order fee only on positive consideration and returns remaining collateral. Forfeitures follow the order's frozen Donate or Lock selection separately per asset. Lock never reduces total supply. Withdrawals aggregate credits per account and asset.

## Integration

Use TESTNESP29.Terms, read termsHash after any price funding or reassignment and pass it to the payable two-argument acceptance call. The snapshot includes chain ID, contract, order ID and the whole order. Use phaseOf for effective time. New states 7 and 8 identify pending release and missed delivery termination. A version-specific client must distinguish order proceeds from collateral principal and the two pool flows. Legacy replay, deployment and Ravenport routes cannot be assumed compatible.
