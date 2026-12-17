---
eip: TBA
title: No-Arbitration Escrow Settlement Protocol (NESP)
author: TBA
status: Draft
type: Standards Track
category: ERC
created: 2025-10-09
requires: 20
---

<!-- Derived from SPEC/zh/spec-full.md and SPEC/en/whitepaper.md @ issue #25. -->
# ERC: No-Arbitration Escrow Settlement Protocol (NESP)

## Abstract

NESP escrows a single asset per order. A seller can reduce the price and credit the buyer immediately. A buyer can authorise collection by increasing escrow or pay the current amount directly. A delivery declaration starts review. Only the buyer may dispute during review.

**Trustless** applies to order settlement. Settlement does not depend on third-party discretion. The caller, authority, amount, stage and chain time determine the outcome. Governance can schedule a pause or resumption with a one-day timelock. A pause blocks only creation and deposits, including increases. The governance-configured `feeValidator` checks fee terms only when a fee-bearing order is created. It cannot change existing orders. Governance can use `withdrawDonation` up to the asset’s donation pool balance, but cannot withdraw permanently locked funds or decide an order’s outcome.

## Motivation

An ordinary deposit can be made by a third party. Giving it the effect of a payment authorisation would let transaction order change who can collect. Two distinct selectors separate pre-acceptance funding from an explicit post-acceptance increase.

## Specification

See the [single permissions table](../SPEC/commons/permissions-25.md) and [transition diagram](../SPEC/commons/state-25.md). The [English whitepaper](../SPEC/en/whitepaper.md) mirrors the [Chinese specification](../SPEC/zh/spec-full.md). The direct calling wallet is the actor. The buyer creates an order and may fund it before selecting a seller. Only the buyer can set, replace or clear the seller or toggle the default Donate policy to Lock and back while Initialized. Acceptance by the current nonzero seller fixes both values.

|Signature|Effect|
|---|---|
|`depositEscrow(uint256,uint256)`|Anyone may fund an Initialized order with a positive amount. Refunds go to the buyer.|
|`depositEscrow(uint256,uint256,uint256)`|Only the buyer may add a positive increment after acceptance. The seller may immediately settle all updated escrow, even before delivery.|
|`decreaseAmount(uint256,uint256,uint256)`|Only the seller may choose a strictly smaller total. Credit the difference to the buyer and clear collection authority. A zero target follows full cancellation and requires positive escrow.|
|`cancelOrder(uint256,uint256)`|Check the expected escrow, including zero. Either party may cancel before acceptance or after execution expires. The seller may also cancel during any open execution, review or dispute window, without collection authority.|
|`settle(uint256,uint256)`|Pay the entire remaining escrow on buyer instruction or authorised seller collection.|
|`contractorCanSettle(uint256)`|Read current, time-limited seller collection authority.|

The first argument is the order ID. Except for the ordinary deposit and view, the second is the expected pre-action escrow. Reject a mismatch. Use exact native value or exact ERC-20 receipt with zero native value. An increase or reduction requires an open execution, review or dispute window. Neither adjustment resets a clock. Delivery, dispute and timely extensions preserve existing collection authority.

Equality means expiry. With no timely delivery, the buyer may still pay and either party may cancel. Only public timeout settlement remains after review expires. After dispute expires, only public forfeiture remains. Route remaining escrow to the donation pool or permanent lock under the frozen policy. Only governance may withdraw donations. Nobody may withdraw locked forfeits.

Both creation entries reject feeBps above 10000 with ErrUnauthorized regardless of asset or recipient, including the zero address. Nonzero recipient and rate still require validator approval. For positive gross A, credit `floor(A × feeBps / 10000)` per order to the enabled recipient and the remainder to the seller. Either fee parameter zero disables fees. A zero-net sale remains paid. A zero-gross settlement by the buyer or at review timeout counts as free completion. Zero cancellation or forfeiture creates no balance entry. Never charge for funding, adjustments, refunds, cancellations, forfeits or withdrawals. A restricted pause blocks creation and deposits only.

Emit `Cancelled(uint256 indexed orderId,address cancelledBy,OrderState previousState,uint256 refund,bool viaDecrease)` once on cancellation. Record the caller, previous stage, entire remaining escrow and whether a reduction to zero caused the cancellation. Only positive refunds emit one preceding BalanceCredited(Refund). Do not emit AmountAdjusted or Settled on either route. Every terminal transition clears escrow and collection authority.

## Rationale

An explicit increase authorises payment of the new total. A reduction transfers the difference irrevocably to the buyer and ends any existing seller collection right. This permits alternating adjustments without reclaiming refunds or storing two offers.

## Backwards Compatibility

Bind deployments to the correct ABI and event semantics. Issue #25 replaces the old one-argument cancellation selector and two-field cancellation event. Never count the event's refund field as a second credit. Decode historical #24 Settled.FullRefund only on that version. SettleActor in #25 contains Client, Timeout and Contractor. The earlier signed settlement design remains historical. See [migration notes §8.4](../SPEC/en/whitepaper.md).

## Reference Implementation

[NESPCore](../CONTRACTS/core/NESPCore.sol) · [Events](../CONTRACTS/interfaces/INESPEvents.sol) · [Worked examples](../EXAMPLES/en/minimal-flow.md)

## Security Considerations

The protocol does not judge completion. Review begins when the seller declares delivery, even if early. Clients must explain the full financial effect of an increase before submission. A stale amount can become current again. Transactions must satisfy the permissions and deadline in effect when executed.

## Copyright

Dedicated to the public domain under [CC0](../LICENSES/CC0.txt).
