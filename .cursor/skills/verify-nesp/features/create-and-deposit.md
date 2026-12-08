# Create and deposit

Create and deposit lets a client open an ETH order and fund it in one transaction. The new order is Initialized and its escrow equals the value sent.

## Sub-features

- `cad-one-tx` creates and funds the order in `createAndDeposit`.
- `cad-persist` shows that escrow on `getOrder` and on the contract ETH balance.

## How to get to it (user POV)

- The client calls `createAndDeposit` with ETH, the contractor, the three time windows, no fee, the amount, and `msg.value` equal to that amount.

## Driving it with control-nesp

Preconditions:

- `control-nesp doctor` prints `doctor=ok` and `nextOrderId=1`.
- No order has been created on this `NESP_VERIFY_RUN_ID`.

- **Create and fund.** The client sends 1 ether with the create call. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --value 1ether --sig "createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint8,uint256)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0 --arg 0 --arg 1000000000000000000`. The command prints `status=1` and `orderId=1`.
- **Read the order.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1` and `.cursor/skills/verify-nesp/scripts/control-nesp balance core`. Output contains `stateName=Initialized`, `escrow=1000000000000000000`, and core `wei=1000000000000000000`.
- **Read the next id.** Run `.cursor/skills/verify-nesp/scripts/control-nesp call "nextOrderId()(uint256)"`. The printed value is `2`.
- **Proof.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature create-and-deposit --label after-create-and-deposit --order 1`. `after-create-and-deposit.receipt.json` has `"status": "0x1"`. `after-create-and-deposit.order.txt` has `stateName=Initialized`, `escrow=1000000000000000000`, and `coreBalanceWei=1000000000000000000`.

## Gotchas

- `msg.value` and the amount argument must both be `1000000000000000000`. A mismatch reverts with `ETH mismatch`.
- This entry is a different function from `createOrder` plus `depositEscrow`. Passing one of them does not verify this one.
- Non-zero fee fields revert `ErrUnauthorized` on this launch because no fee validator is set.
- Do not reuse a run that already consumed order id 1.
