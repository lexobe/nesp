# Select a contractor after funding

The buyer can publish and fund an unassigned order, choose or replace a wallet while it waits for acceptance, and clear the choice. Acceptance fixes the current wallet. Assignment moves no funds and adds no signature round.

## Sub-features

- `pending-funding`: a zero contractor can coexist with real escrow.
- `client-choice`: only the existing order's client can select, replace or clear the wallet before acceptance.
- `current-wallet`: replacing A with B removes A's current acceptance and contractor cancellation rights; returning to A restores them.
- `fixed-after-acceptance`: no later state permits reassignment.

## How to get to it (user POV)

- Buyer: `createOrder` or `createAndDeposit`, then `depositEscrow` and `setContractor`.
- Current seller: `acceptOrder`; the buyer then uses the existing settlement or cancellation paths.
- Readers: `getOrder`, `OrderCreated` and ordered `ContractorSet`/`Accepted` logs.

## Driving it with nespv

Preconditions: a fresh local launch using the #20 build, doctor passed, and the exported run environment sourced. The test network, if used instead, must be a new independently accepted deployment with its own run; never run this recipe against the old #13 address.

- Buyer funds an unassigned order and nobody else acquires acceptance rights.

```bash
AMOUNT=1000000000000
$NESPV send choose-open client core "$CREATE_AND_DEPOSIT" $ETH $ZERO 0 0 0 $ZERO 0 $AMOUNT --value $AMOUNT --events OrderCreated,EscrowDeposited,ForfeitPolicySet
ORDER=$($NESPV last OrderCreated orderId)
$NESPV check-order choose-pending $ORDER client=$CLIENT contractor=$ZERO escrow=$AMOUNT state=Initialized
$NESPV expect-revert choose-no-seller ErrUnauthorized contractor core "acceptOrder(uint256)" $ORDER
$NESPV expect-revert choose-not-client ErrUnauthorized outsider core "$SET_CONTRACTOR" $ORDER $CONTRACTOR
```

- Buyer selects A, changes to B, clears the choice, and returns to A; only contractor changes.

```bash
$NESPV balances choose-before
$NESPV send choose-a client core "$SET_CONTRACTOR" $ORDER $CONTRACTOR --events ContractorSet --expect ContractorSet.previousContractor=$ZERO --expect ContractorSet.newContractor=contractor
$NESPV send choose-b client core "$SET_CONTRACTOR" $ORDER $OUTSIDER --events ContractorSet
$NESPV expect-revert choose-a-replaced ErrUnauthorized contractor core "acceptOrder(uint256)" $ORDER
$NESPV expect-revert choose-a-cannot-cancel ErrUnauthorized contractor core "cancelOrder(uint256)" $ORDER
$NESPV send choose-clear client core "$SET_CONTRACTOR" $ORDER $ZERO --events ContractorSet
$NESPV send choose-a-again client core "$SET_CONTRACTOR" $ORDER $CONTRACTOR --events ContractorSet
$NESPV check-order choose-unchanged-terms $ORDER client=$CLIENT contractor=$CONTRACTOR escrow=$AMOUNT forfeitPolicy=Donate state=Initialized
$NESPV balances choose-after
```

- A accepts and the wallet becomes fixed; ordinary payout/withdrawal still works.

```bash
$NESPV send choose-accept contractor core "acceptOrder(uint256)" $ORDER --events Accepted
$NESPV expect-revert choose-too-late ErrInvalidState client core "$SET_CONTRACTOR" $ORDER $OUTSIDER
$NESPV check-order choose-frozen $ORDER contractor=$CONTRACTOR escrow=$AMOUNT state=Executing
$NESPV send choose-approve client core "approveReceipt(uint256)" $ORDER --events BalanceCredited,Settled
$NESPV send choose-withdraw contractor core "withdraw(address)" $ETH --events BalanceWithdrawn
$NESPV check-order choose-complete $ORDER contractor=$CONTRACTOR escrow=0 state=Settled
```

## Gotchas

- Zero contractor means unassigned, not nonexistent; existence still uses client.
- Any third party may fund an order; refunds still belong to client. Current escrow does not prove the buyer personally contributed it or cannot cancel.
- Nonzero wallets may be EOAs or contracts; only the explicit self-dealing rule rejects selecting client.
- A→B→A introduces no assignment round and does not invalidate an unused signature; original signature/state/nonce/deadline checks still apply.
- Ordering is on chain: reassignment first rejects A's accept; A's accept first rejects reassignment. Off-chain reads and an upper-layer binding do not make two transactions atomic.
