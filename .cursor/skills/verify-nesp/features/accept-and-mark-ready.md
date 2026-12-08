# Accept and mark ready

Accept and mark ready lets the contractor take an initialized funded order into execution and then mark the work ready for the client to review. Escrow does not move.

## Sub-features

- `accept-enter` moves the order from Initialized to Executing and sets `startTime`.
- `ready-enter` moves the order from Executing to Reviewing and sets `readyAt`.
- `ready-escrow` leaves the escrow amount unchanged across both calls.

## How to get to it (user POV)

- The client creates and funds an ETH order that names the contractor. That is the order the contractor acts on.
- The contractor calls `acceptOrder` on that order.
- The contractor calls `markReady` on that order before the due window ends.

## Driving it with control-nesp

Preconditions:

- `control-nesp doctor` prints `doctor=ok` and `nextOrderId=1`.
- No order has been created on this `NESP_VERIFY_RUN_ID`.
- The drive happens immediately after launch, while the 86400-second due window is still open.

- **Fund an order the contractor can accept.** Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --value 1ether --sig "createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint8,uint256)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0 --arg 0 --arg 1000000000000000000`. The command prints `status=1` and `orderId=1`.
- **Accept.** The contractor accepts. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "acceptOrder(uint256)" --arg 1`. The command prints `status=1`.
- **Confirm execution.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1`. Output contains `state=1`, `stateName=Executing`, `escrow=1000000000000000000`, and a `startTime` other than `0`.
- **Mark ready.** The contractor marks the order ready. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "markReady(uint256)" --arg 1`. The command prints `status=1`.
- **Proof.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1` and `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature accept-and-mark-ready --label after-ready --order 1`. The order output and `after-ready.order.txt` contain `state=2`, `stateName=Reviewing`, `escrow=1000000000000000000`, `readyAt` other than `0`, and `coreBalanceWei=1000000000000000000`. `after-ready.receipt.json` has `"status": "0x1"`.

## Gotchas

- `acceptOrder` from the client reverts `ErrUnauthorized`. The sender has to be the contractor named on the order.
- `markReady` before `acceptOrder` reverts `ErrInvalidState` because the order is still Initialized.
- `markReady` at or after `startTime + dueSec` reverts `ErrExpired`. A fresh 86400-second window is open immediately after launch. Do not warp the chain.
- Accept does not transfer ETH. A drop in the contractor's account balance is gas, not escrow leaving the contract.
