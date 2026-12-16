# Governance

Governance is a single address set at deployment. It withdraws the forfeited escrow of Donate orders from the donation pool (it cannot touch the locked total of Lock orders), sets the fee validator, pauses order creation and deposits through a one-day timelock, and hands its role to a new address in two steps. Nobody else can do any of these, although anyone can execute a pause once its timelock has passed.

## Sub-features

- `withdraw-donation` lets only governance withdraw from the donation pool, up to its balance, and never from the locked total.
- `pause-timelock` schedules, executes and cancels a pause or unpause, with a one-day delay.
- `paused-guards` refuses order creation and deposits while paused.
- `fee-validator` sets or clears the validator that fee-bearing orders need.
- `governance-transfer` proposes a new governance address that must accept.

## How to get to it (user POV)

- The governance wallet, or a timelock or multisig set as governance, calls `withdrawDonation`, `schedulePause`, `cancelPause`, `setFeeValidator` and `setGovernance`.
- Any wallet calls `executePause` after the timelock.
- The proposed address calls `acceptGovernance`.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes, `governance` is `gov` and the core is not paused.

- **Create two forfeits.** The client funds order 1 and order 2 with 1 ETH each; both start as Donate and the client switches order 2 to Lock. The contractor accepts, the client disputes, seven days pass, and the outsider forfeits both. Order 1 goes to the donation pool and order 2 to the locked total.

  ```bash
  $NESPV send create-1 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  $NESPV send create-2 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  $NESPV send set-lock-2 client core "$SET_FORFEIT_POLICY" 2 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  for i in 1 2; do $NESPV send accept-$i contractor core "acceptOrder(uint256)" $i --events Accepted; done
  for i in 1 2; do $NESPV send ready-$i contractor core "markReady(uint256)" $i --events ReadyMarked; done
  for i in 1 2; do $NESPV send dispute-$i client core "raiseDispute(uint256)" $i --events DisputeRaised; done
  $NESPV warp 604800
  for i in 1 2; do $NESPV send forfeit-$i outsider core "timeoutForfeit(uint256)" $i --events Forfeited; done
  $NESPV check donation-full core "donationBalance(address)(uint256)" $ETH --equals 1000000000000000000
  $NESPV check locked-full core "lockedForfeitBalance(address)(uint256)" $ETH --equals 1000000000000000000
  ```

- **Only governance withdraws the donation pool, and the locked total stays.** The outsider and the client are refused. Governance cannot take more than the donation pool, even though the core holds 2 ETH. Governance sends the 1 ETH to `feeto`, the donation pool is empty, and a further 1 wei is refused while the locked 1 ETH stays.

  ```bash
  $NESPV expect-revert outsider-withdraw-donation ErrUnauthorized outsider core "$WITHDRAW_DONATION" $ETH $OUTSIDER 1000000000000000000
  $NESPV expect-revert client-withdraw-donation ErrUnauthorized client core "$WITHDRAW_DONATION" $ETH $CLIENT 1000000000000000000
  $NESPV expect-revert over-withdraw ErrInsufficientDonation gov core "$WITHDRAW_DONATION" $ETH $FEETO 2000000000000000000
  $NESPV send gov-withdraw-donation gov core "$WITHDRAW_DONATION" $ETH $FEETO 1000000000000000000 --events DonationWithdrawn --expect DonationWithdrawn.to=feeto --expect DonationWithdrawn.actor=gov
  $NESPV check donation-empty core "donationBalance(address)(uint256)" $ETH --equals 0
  $NESPV expect-revert locked-not-withdrawable ErrInsufficientDonation gov core "$WITHDRAW_DONATION" $ETH $FEETO 1
  $NESPV check locked-stays core "lockedForfeitBalance(address)(uint256)" $ETH --equals 1000000000000000000
  $NESPV balances after-donation-withdraw
  ```

- **Pause through the timelock.** The outsider cannot schedule. Governance schedules a pause, and executing it early is refused. Before the pause the client opens unfunded order 3. After one day the outsider executes the pause, and creating an order or depositing is refused, while the client can still switch order 3's forfeit policy, which moves no funds. Governance then schedules and executes an unpause the same way. A scheduled pause that governance cancels can no longer be executed.

  ```bash
  $NESPV send create-3 client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0 --events OrderCreated,ForfeitPolicySet
  $NESPV expect-revert outsider-schedule ErrUnauthorized outsider core "schedulePause(bool)" true
  $NESPV send schedule-pause gov core "schedulePause(bool)" true --events PauseScheduled
  $NESPV expect-revert pause-too-early ErrTimelockNotReady outsider core "executePause()"
  $NESPV warp 86400
  $NESPV send execute-pause outsider core "executePause()" --events PauseExecuted --expect PauseExecuted.paused=true
  $NESPV check paused core "paused()(bool)" --equals true
  $NESPV expect-revert create-while-paused ErrPaused client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0
  $NESPV expect-revert deposit-while-paused ErrPaused client core "depositEscrow(uint256,uint256)" 3 1000 --value 1000
  $NESPV send set-policy-while-paused client core "$SET_FORFEIT_POLICY" 3 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  $NESPV check-order order-3-lock 3 state=Initialized escrow=0 forfeitPolicy=Lock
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
  $NESPV send create-with-fee client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100 --events OrderCreated,ForfeitPolicySet --expect OrderCreated.feeBps=100
  $NESPV expect-revert outsider-set-validator ErrUnauthorized outsider core "setFeeValidator(address)" $ZERO
  $NESPV send clear-validator gov core "setFeeValidator(address)" $ZERO --events FeeValidatorUpdated --expect FeeValidatorUpdated.next=$ZERO
  $NESPV expect-revert fee-without-validator ErrUnauthorized client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100
  $NESPV send create-without-fee client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0 --events OrderCreated,ForfeitPolicySet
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
- Pausing blocks creation and deposits only. `setForfeitPolicy` stays open (WP §13.1, issue #11) and the recipe proves it. This recipe does not check settlement, timeouts or withdrawals under pause, so do not report them as verified.
- `withdrawDonation` emits `DonationWithdrawn`. No entry withdraws `lockedForfeitBalance`; the locked ETH stays in the core and is not burned.
- Clearing the fee validator does not touch orders that already exist.
