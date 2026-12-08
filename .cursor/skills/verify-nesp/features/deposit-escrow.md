# Deposit escrow

Deposit escrow lets a client open an ETH order for a contractor and fund it in a second transaction. The order stays Initialized, and the contract holds the escrow until a later settlement or cancel.

## Sub-features

- `deposit-create` opens an unfunded ETH order from the client.
- `deposit-fund` moves 1 ether of escrow into that order with `depositEscrow`.
- `deposit-persist` shows the same escrow from `getOrder` and from the contract's ETH balance.

## How to get to it (user POV)

- The client calls `createOrder` with ETH (`address(0)`), the contractor, a due window, a review window, a dispute window, no fee recipient, and a zero fee.
- The client calls `depositEscrow` on that order id with `msg.value` equal to the amount.

## Driving it with control-nesp

Preconditions:

- `control-nesp doctor` prints `doctor=ok` and `nextOrderId=1`.
- No order has been created on this `NESP_VERIFY_RUN_ID`.

- **Read the next id.** Confirm the fresh core. Run `.cursor/skills/verify-nesp/scripts/control-nesp call "nextOrderId()(uint256)"`. The printed value is `1`.
- **Create the order.** The client opens an ETH order for the contractor with 86400-second windows and no fee. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --sig "createOrder(address,address,uint48,uint48,uint48,address,uint16,uint8)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0 --arg 0`. The command prints `status=1` and `orderId=1`.
- **Confirm the empty order.** Read it back. Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1`. Output contains `state=0`, `stateName=Initialized`, `escrow=0`, `feeBps=0`, and `token=0x0000000000000000000000000000000000000000`.
- **Record that action.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature deposit-escrow --label after-create --order 1`. `after-create.order.txt` contains `escrow=0` and `coreBalanceWei=0`. `after-create.receipt.json` has `"status": "0x1"`.
- **Fund the escrow.** The client deposits 1 ether. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --value 1ether --sig "depositEscrow(uint256,uint256)" --arg 1 --arg 1000000000000000000`. The command prints `status=1`.
- **Confirm the funded order.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1` and `.cursor/skills/verify-nesp/scripts/control-nesp balance core`. The order still has `stateName=Initialized` and `escrow=1000000000000000000`. The core balance is `wei=1000000000000000000`.
- **Proof.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature deposit-escrow --label after-deposit --order 1`. `after-deposit.receipt.json` has `"status": "0x1"`. `after-deposit.order.txt` has `stateName=Initialized`, `escrow=1000000000000000000`, and `coreBalanceWei=1000000000000000000`. `after-deposit.withdrawable.txt` shows wei `0` for both parties.

## Gotchas

- `depositEscrow` reverts with `ETH mismatch` when `--value` is not the same integer as the amount argument. Keep both at 1 ether (`1000000000000000000` wei).
- A non-zero `feeRecipient` together with a non-zero `feeBps` calls the fee validator. Launch does not set one, so that call reverts `ErrUnauthorized`. These commands keep both fee fields empty.
- The client and the contractor must be different accounts. `createOrder` from the client with `--arg party:client` reverts `ErrSelfDealing`.
- If `nextOrderId` is not `1`, order id `1` is the wrong order. Stop and report the precondition. Do not substitute another id and call this recipe passed.
- The client's ETH balance falls by the escrow plus gas. Use `escrow` and `coreBalanceWei` as the proof.
