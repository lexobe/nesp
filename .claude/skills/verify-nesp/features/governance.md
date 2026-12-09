# Governance

Governance is a single address set at deployment. It withdraws forfeited escrow from the forfeit pool, sets the fee validator, pauses order creation and deposits through a one-day timelock, and hands its role to a new address in two steps. Nobody else can do any of these, although anyone can execute a pause once its timelock has passed.

## Sub-features

- `withdraw-forfeit` lets only governance withdraw forfeited escrow, up to the pool balance.
- `pause-timelock` schedules, executes and cancels a pause or unpause, with a one-day delay.
- `paused-guards` refuses order creation and deposits while paused.
- `fee-validator` sets or clears the validator that fee-bearing orders need.
- `governance-transfer` proposes a new governance address that must accept.

## How to get to it (user POV)

- The governance wallet, or a timelock or multisig set as governance, calls `withdrawForfeit`, `schedulePause`, `cancelPause`, `setFeeValidator` and `setGovernance`.
- Any wallet calls `executePause` after the timelock.
- The proposed address calls `acceptGovernance`.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes, `governance` is `gov` and the core is not paused.

- **Create a forfeit.** The client funds order 1 with 1 ETH, the contractor accepts, the client disputes, seven days pass, and the outsider forfeits it into the pool.

  ```bash
  $NESPV send create-1 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited
  $NESPV send accept-1 contractor core "acceptOrder(uint256)" 1 --events Accepted
  $NESPV send dispute-1 client core "raiseDispute(uint256)" 1 --events DisputeRaised
  $NESPV warp 604800
  $NESPV send forfeit-1 outsider core "timeoutForfeit(uint256)" 1 --events Forfeited
  $NESPV check pool-full core "forfeitBalance(address)(uint256)" $ETH --equals 1000000000000000000
  ```

- **Only governance withdraws the forfeit pool.** The outsider and the client are refused. Governance cannot take more than the pool. Governance sends the 1 ETH to `feeto`, and the pool is empty.

  ```bash
  $NESPV expect-revert outsider-withdraw-forfeit ErrUnauthorized outsider core "withdrawForfeit(address,address,uint256)" $ETH $OUTSIDER 1000000000000000000
  $NESPV expect-revert client-withdraw-forfeit ErrUnauthorized client core "withdrawForfeit(address,address,uint256)" $ETH $CLIENT 1000000000000000000
  $NESPV expect-revert over-withdraw ErrInsufficientForfeit gov core "withdrawForfeit(address,address,uint256)" $ETH $FEETO 2000000000000000000
  $NESPV send gov-withdraw-forfeit gov core "withdrawForfeit(address,address,uint256)" $ETH $FEETO 1000000000000000000 --events ProtocolFeeWithdrawn --expect ProtocolFeeWithdrawn.to=feeto --expect ProtocolFeeWithdrawn.actor=gov
  $NESPV check pool-empty core "forfeitBalance(address)(uint256)" $ETH --equals 0
  $NESPV balances after-forfeit-withdraw
  ```

- **Pause through the timelock.** The outsider cannot schedule. Governance schedules a pause, and executing it early is refused. After one day the outsider executes it, and creating an order or depositing is refused. Governance then schedules and executes an unpause the same way. A scheduled pause that governance cancels can no longer be executed.

  ```bash
  $NESPV expect-revert outsider-schedule ErrUnauthorized outsider core "schedulePause(bool)" true
  $NESPV send schedule-pause gov core "schedulePause(bool)" true --events PauseScheduled
  $NESPV expect-revert pause-too-early ErrTimelockNotReady outsider core "executePause()"
  $NESPV warp 86400
  $NESPV send execute-pause outsider core "executePause()" --events PauseExecuted --expect PauseExecuted.paused=true
  $NESPV check paused core "paused()(bool)" --equals true
  $NESPV expect-revert create-while-paused ErrPaused client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0
  $NESPV expect-revert deposit-while-paused ErrPaused client core "depositEscrow(uint256,uint256)" 1 1000 --value 1000
  $NESPV send schedule-unpause gov core "schedulePause(bool)" false --events PauseScheduled
  $NESPV warp 86400
  $NESPV send execute-unpause outsider core "executePause()" --events PauseExecuted --expect PauseExecuted.paused=false
  $NESPV send schedule-then-cancel gov core "schedulePause(bool)" true --events PauseScheduled
  $NESPV send cancel-pause gov core "cancelPause()" --events PauseCancelled
  $NESPV expect-revert execute-cancelled ErrInvalidState outsider core "executePause()"
  $NESPV check unpaused core "paused()(bool)" --equals false
  ```

- **Fee validator.** With the launch validator a fee-bearing order is accepted. After governance clears the validator, fee-bearing orders are refused and fee-free orders still work.

  ```bash
  $NESPV send create-with-fee client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100 --events OrderCreated --expect OrderCreated.feeBps=100
  $NESPV expect-revert outsider-set-validator ErrUnauthorized outsider core "setFeeValidator(address)" $ZERO
  $NESPV send clear-validator gov core "setFeeValidator(address)" $ZERO --events FeeValidatorUpdated --expect FeeValidatorUpdated.next=$ZERO
  $NESPV expect-revert fee-without-validator ErrUnauthorized client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100
  $NESPV send create-without-fee client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0 --events OrderCreated
  ```

- **Two-step governance transfer.** The outsider cannot propose itself. Governance proposes the outsider, and governance does not change until the proposed address accepts. A third party cannot accept. After the outsider accepts, the old governance address is locked out.

  ```bash
  $NESPV expect-revert outsider-propose ErrUnauthorized outsider core "setGovernance(address)" $OUTSIDER
  $NESPV send propose-gov gov core "setGovernance(address)" $OUTSIDER --events GovernanceTransferStarted --expect GovernanceTransferStarted.newGovernance=outsider
  $NESPV check still-old-gov core "governance()(address)" --equals gov
  $NESPV expect-revert stranger-accept ErrUnauthorized client core "acceptGovernance()"
  $NESPV send accept-gov outsider core "acceptGovernance()" --events GovernanceTransferred --expect GovernanceTransferred.newGovernance=outsider
  $NESPV check new-gov core "governance()(address)" --equals outsider
  $NESPV expect-revert old-gov-locked-out ErrUnauthorized gov core "schedulePause(bool)" true
  ```

## Gotchas

- Run the governance transfer last. After it, `nespv doctor` reports `governance is gov` as FAIL, which is expected for this run only.
- `executePause` is open to anyone once `pauseEta` has passed. Only scheduling and cancelling are restricted.
- Pausing blocks creation and deposits. This recipe does not check settlement, timeouts or withdrawals under pause, so do not report them as verified.
- `withdrawForfeit` emits `ProtocolFeeWithdrawn`, not a forfeit-specific event.
- Clearing the fee validator does not touch orders that already exist.
