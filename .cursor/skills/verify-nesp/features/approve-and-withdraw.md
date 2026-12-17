# Settle and withdraw

The client settles the checked amount. In this zero-fee example the contractor can withdraw the entire credited payment. The order ends Settled with zero escrow, and a second withdraw moves nothing.

## Sub-features

- `approve-settle` settles the order to the contractor for the full escrow when the fee is zero.
- `withdraw-pull` transfers that payout to the contractor and clears `withdrawableOf`.
- `withdraw-again` reverts once the payout is gone.

## How to get to it (user POV)

- The client funds an ETH order, the contractor accepts it and marks it ready, and the client calls `settle(id,expectedE)`.
- The contractor calls `withdraw` with the ETH token address.
- The contractor calls `withdraw` again.

## Driving it with control-nesp

Preconditions:

- `control-nesp doctor` prints `doctor=ok` and `nextOrderId=1`.
- No order has been created on this `NESP_VERIFY_RUN_ID`.
- The drive happens immediately after launch, inside the 86400-second due and review windows.

- **Reach review.** Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --value 1ether --sig "createAndDeposit(address,address,uint48,uint48,uint48,address,uint16,uint256)" --arg token:eth --arg party:contractor --arg 86400 --arg 86400 --arg 604800 --arg token:eth --arg 0 --arg 1000000000000000000`, then `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "acceptOrder(uint256)" --arg 1`, then `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "markReady(uint256)" --arg 1`. Each command prints `status=1`.
- **Settle.** The client confirms the current escrow. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as client --sig "settle(uint256,uint256)" --arg 1 --arg 1000000000000000000`. The command prints `status=1`.
- **Confirm the credit.** Run `.cursor/skills/verify-nesp/scripts/control-nesp order 1` and `.cursor/skills/verify-nesp/scripts/control-nesp withdrawable token:eth party:contractor`. The order has `stateName=Settled` and `escrow=0`. The contractor withdrawable `wei` is `1000000000000000000`. Core `balance` is still `wei=1000000000000000000`.
- **Record the credit.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature approve-and-withdraw --label after-approve --order 1`. `after-approve.order.txt` has `stateName=Settled`, `escrow=0`, and `coreBalanceWei=1000000000000000000`.
- **Withdraw.** The contractor pulls ETH. Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "withdraw(address)" --arg token:eth`. The command prints `status=1`.
- **Confirm the pull.** Run `.cursor/skills/verify-nesp/scripts/control-nesp withdrawable token:eth party:contractor` and `.cursor/skills/verify-nesp/scripts/control-nesp balance core`. Contractor withdrawable `wei` is `0`. Core `wei` is `0`.
- **Proof.** Run `.cursor/skills/verify-nesp/scripts/control-nesp evidence --feature approve-and-withdraw --label after-withdraw --order 1`. `after-withdraw.receipt.json` has `"status": "0x1"`. `after-withdraw.order.txt` has `stateName=Settled`, `escrow=0`, and `coreBalanceWei=0`. `after-withdraw.withdrawable.txt` shows contractor wei `0`.
- **Withdraw again.** Run `.cursor/skills/verify-nesp/scripts/control-nesp send --as contractor --sig "withdraw(address)" --arg token:eth`. The command exits non-zero and the error text contains `ErrZeroAmount`. A revert does not replace the successful receipt already stored for `after-withdraw`.

## Gotchas

- Record `after-withdraw` before the second `withdraw`. The second call is expected to revert, and a revert does not write a new receipt.
- Without an active grant, `settle` from the contractor reverts `ErrUnauthorized`. The client is the sender.
- Zero fee means the contractor is credited the full 1 ether. This recipe does not verify a non-zero `feeBps`.
- The contractor's account balance is not the proof of the payout. Gas was spent on accept, mark ready, and withdraw. Use `withdrawableOf` and the core balance.
