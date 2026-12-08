# Minimal End‑to‑End Flow (English · placeholder)

- Create order → Deposit escrow → Accept → Mark ready → Approve receipt → Withdraw
- Dispute: Raise dispute → settleWithSigs (EIP‑712; contract wallets verified via ERC‑1271; submit before the dispute window ends) → Withdraw
- Timeout: Raise dispute → timeoutForfeit
- Create: the buyer's wallet calls `createOrder/createAndDeposit` directly and becomes `client`; pass `forfeitPolicy` as `0` (default, stored as Donate), `1` (Donate) or `2` (Lock); the contractor can check it with `getOrder` before `acceptOrder`
- Two-step flow with an upper-layer registry (informative): the buyer creates the order in NESP directly, then registers it upstream; the seller binds its identity upstream, then calls `acceptOrder` from its own wallet; the two transactions are not atomic on chain (whitepaper §6.4)

TypedData sample: `EXAMPLES/settlement_typed_data.json`

