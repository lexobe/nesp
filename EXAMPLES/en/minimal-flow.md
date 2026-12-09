# Minimal End‑to‑End Flow (English · placeholder)

- Create order → Deposit escrow → Accept → Mark ready → Approve receipt → Withdraw
- Dispute: Raise dispute → settleWithSigs (EIP‑712; contract wallets verified via ERC‑1271; submit before the dispute window ends) → Withdraw
- Timeout: Raise dispute → timeoutForfeit
- On behalf: the caller pays escrow via `createAndDepositFor(client, …)` → same flow; order permissions and refunds belong to `client`

TypedData sample: `EXAMPLES/settlement_typed_data.json`

