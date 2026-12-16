# Cancel and refund

Cancel and refund lets the client cancel a funded order that is still Initialized. The escrow is credited back to the client, and the client pulls it with `withdraw`.

## Sub-features

- `cancel-initialized` moves the order to Cancelled, zeros escrow, and credits the client.
- `refund-pull` transfers that credit to the client and clears `withdrawableOf`.

## How to get to it (user POV)

- The client creates and funds an ETH order, then calls `cancelOrder(id,expectedE)` before the contractor accepts.
- The client calls `withdraw` with the ETH token address.

## Driving it with control-nesp

Preconditions:

- `control-nesp doctor` prints `doctor=ok` and `nextOrderId=1`.
- No order has been created on this `NESP_VERIFY_RUN_ID`.

- **Fund an order.** Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --value 1ether --sig "createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint256)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0 --arg 1000000000000000000`. The command prints `status=1` and `orderId=1`.
- **Cancel.** The client cancels. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --sig "cancelOrder(uint256,uint256)" --arg 1 --arg 1000000000000000000`. The command prints `status=1`.
- **Confirm the credit.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1` and `.cursor/skills/verify-nesp/scripts/control-nesp withdrawable token:eth party:client`. The order has `stateName=Cancelled` and `escrow=0`. The client withdrawable `wei` is `1000000000000000000`. Core balance `wei` is still `1000000000000000000`.
- **Record the credit.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature cancel-and-refund --label after-cancel --order 1`. `after-cancel.order.txt` has `stateName=Cancelled`, `escrow=0`, and `coreBalanceWei=1000000000000000000`.
- **Withdraw the refund.** Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --sig "withdraw(address)" --arg token:eth`. The command prints `status=1`.
- **Proof.** Run `.cursor/skills/verify-nesp/scripts/control-nesp withdrawable token:eth party:client`, `.cursor/skills/verify-nesp/scripts/control-nesp balance core`, and `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature cancel-and-refund --label after-refund --order 1`. Client withdrawable `wei` is `0`. Core `wei` is `0`. `after-refund.order.txt` has `stateName=Cancelled`, `escrow=0`, and `coreBalanceWei=0`. `after-refund.receipt.json` has `"status": "0x1"`.

## Gotchas

- On an Initialized order the contractor may also cancel. This recipe's entry is the client. A contractor cancel is a different sender and is not this proof.
- Cancelling after `acceptOrder` is a different guard. This recipe stops while the order is Initialized.
- A third-party sender reverts `ErrUnauthorized` on an Initialized order.
- Prove the refund with `withdrawableOf` and the core balance. The client's account balance still reflects gas.
