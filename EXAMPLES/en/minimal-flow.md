# Minimal End‑to‑End Flow (English · placeholder)

- Create order → Deposit escrow → Accept → Mark ready → Approve receipt → Withdraw
- Dispute: Raise dispute → settleWithSigs (EIP‑712; contract wallets verified via ERC‑1271; submit before the dispute window ends) → Withdraw
- Timeout: Raise dispute → timeoutForfeit
- Create: the buyer's wallet calls `createOrder/createAndDeposit` directly and becomes `client`; the order starts with the forfeit policy `Donate` (no policy argument)
- Forfeit policy (WP §2.6): while the order is `Initialized`, the client may call `setForfeitPolicy(orderId, 1|2)` (`1` Donate, `2` Lock) any number of times; `acceptOrder` freezes the value current when it executes and checks no expected value, so a read before accepting is not a guarantee; after accepting, confirm it with `getOrder`
- Two-step flow with an upper-layer registry (informative): the buyer creates the order in NESP directly, then registers it upstream; the seller binds its identity upstream, then calls `acceptOrder` from its own wallet; the two transactions are not atomic on chain (whitepaper §6.4)

TypedData sample: `EXAMPLES/settlement_typed_data.json`

