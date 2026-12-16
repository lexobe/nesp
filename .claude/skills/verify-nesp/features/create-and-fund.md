# Create and fund an order

A buyer's wallet opens an escrow order with a contractor and funds it in ETH or an ERC-20 token. The wallet that sends the creating transaction is the order's client, whether it is an EOA or a contract wallet; there is no entry that opens an order for someone else. Every order starts with the forfeit policy Donate. Until the contractor accepts, the client alone may switch it between Donate and Lock, any number of times, funded or not; acceptance freezes the value current when it executes (issue #11). Anyone may add funds to an open order as a gift, and gains no rights by doing so.

## Sub-features

- `create-direct` creates an order whose client is the caller, with default windows and the default policy, then funds it with `depositEscrow`.
- `deposit-gift` lets a third party add escrow to an open order.
- `create-deposit-erc20` creates and funds an ERC-20 order with a fee in one call, then the client switches it to Lock.
- `set-forfeit-policy` lets the client switch the policy both ways while the order waits for acceptance, and refuses the contractor, an outsider, governance, the value 0 and a closed order.
- `create-wallet` has a contract wallet create and fund an order from its own balance, so the wallet, not the EOA that signed the outer transaction, is the client.
- `gift-rights` shows that a gifting third party cannot act on the order and that the refund goes to the client.
- `create-guards` covers self-dealing, an unknown order, ETH mismatch, ETH sent to an ERC-20 order, and deposits to a closed order.

## How to get to it (user POV)

- A client wallet calls `createOrder` and then `depositEscrow`, or `createAndDeposit` in one transaction. A contract wallet makes the same calls from its own address.
- Before the contractor accepts, the client wallet calls `setForfeitPolicy(orderId, 1|2)` (1 Donate, 2 Lock).
- Anyone can use two-argument `depositEscrow` before acceptance. The three-argument form is an explicit buyer increase authorizing immediate collection of the entire new amount.
- From a terminal, `cast send` as shown in `DEPLOYMENT_GUIDE.md`.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes and `nextOrderId` is 1.
- `client` and `outsider` hold ETH and 10^24 test tokens. The fee validator accepts every fee.
- `CONTRACTS/mocks/MockERC1271Wallet.sol` builds. The recipe deploys it as a contract wallet owned by `outsider`.

- **Direct create, then fund and gift.** The client opens ETH order 1 with zero windows, which means the defaults (1 day due, 1 day review, 7 days dispute). Creation takes no policy and the order starts as Donate. It deposits 1 ETH, and the outsider adds 0.5 ETH. Order 1 shows the client as `client`, state `Initialized`, escrow 1.5 ETH and policy Donate.

  ```bash
  $NESPV send create-direct client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=client --expect OrderCreated.dueSec=86400 --expect ForfeitPolicySet.policy=1
  $NESPV send deposit-client client core "depositEscrow(uint256,uint256)" 1 1000000000000000000 --value 1000000000000000000 --events EscrowDeposited --expect EscrowDeposited.from=client
  $NESPV send deposit-gift outsider core "depositEscrow(uint256,uint256)" 1 500000000000000000 --value 500000000000000000 --events EscrowDeposited --expect EscrowDeposited.from=outsider --expect EscrowDeposited.newEscrow=1500000000000000000
  $NESPV check-order order-1 1 client=client contractor=contractor state=Initialized escrow=1500000000000000000 dueSec=86400 revSec=86400 disSec=604800 forfeitPolicy=Donate
  ```

- **Create and fund an ERC-20 order with a fee, then choose Lock.** The client approves 5 tokens and calls `createAndDeposit` with a 2.5% fee to `feeto`. The receipt shows `OrderCreated`, a token `Transfer` from the client, `EscrowDeposited` and `ForfeitPolicySet` with Donate, last. The client then sets policy 2 on the funded order, which emits `ForfeitPolicySet` with Lock and moves no tokens. Order 2 records the fee terms and the Lock policy.

  ```bash
  $NESPV send approve-client client token "approve(address,uint256)" $CORE 5000000000000000000 --events Approval
  $NESPV send create-deposit-erc20 client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $FEETO 250 5000000000000000000 --events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet --expect Transfer.from=client --expect ForfeitPolicySet.policy=1
  $NESPV send set-lock-2 client core "$SET_FORFEIT_POLICY" 2 2 --events ForfeitPolicySet --expect ForfeitPolicySet.orderId=2 --expect ForfeitPolicySet.policy=2
  $NESPV check-order order-2 2 client=client tokenAddr=token feeRecipient=feeto feeBps=250 escrow=5000000000000000000 forfeitPolicy=Lock
  ```

- **A contract wallet creates and funds its own order.** The outsider deploys a wallet it owns. Governance mints the wallet 3 tokens. Through two `execute` calls signed by the outsider, the wallet approves the core and calls `createAndDeposit`. Order 3 belongs to the wallet, the tokens come from the wallet, and the outsider's own token balance does not move.

  ```bash
  WALLET=$($NESPV deploy wallet outsider CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet $OUTSIDER)
  $NESPV send mint-wallet gov token "mint(address,uint256)" $WALLET 3000000000000000000 --events Transfer
  $NESPV send wallet-approve outsider wallet "execute(address,uint256,bytes)" $TOKEN 0 "$(cast calldata "approve(address,uint256)" $CORE 3000000000000000000)" --events Approval
  $NESPV send create-wallet outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $ZERO 0 3000000000000000000)" --events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet --expect OrderCreated.client=wallet --expect Transfer.from=wallet --expect EscrowDeposited.from=wallet
  $NESPV check-order order-3 3 client=wallet contractor=contractor state=Initialized escrow=3000000000000000000 forfeitPolicy=Donate
  $NESPV send wallet-sets-lock outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$SET_FORFEIT_POLICY" 3 2)" --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  $NESPV expect-revert wallet-owner-sets-directly ErrUnauthorized outsider core "$SET_FORFEIT_POLICY" 3 1
  $NESPV check wallet-token token "balanceOf(address)(uint256)" $WALLET --equals 0
  $NESPV check outsider-token token "balanceOf(address)(uint256)" $OUTSIDER --equals 1000000000000000000000000
  ```

- **The client switches the policy, and nobody else can.** The client opens unfunded order 4, then sets Lock, Donate, Lock, and Lock again. Each call emits `ForfeitPolicySet`, even when the value does not change. The contractor, the outsider and governance are refused with `ErrUnauthorized`, as is the client on an order id that does not exist. The value 0 is refused with `ErrInvalidState`. Order 4 holds Lock.

  ```bash
  $NESPV send create-4 client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet --expect ForfeitPolicySet.policy=1
  $NESPV send set-lock-4 client core "$SET_FORFEIT_POLICY" 4 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  $NESPV send set-donate-4 client core "$SET_FORFEIT_POLICY" 4 1 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=1
  $NESPV send set-lock-4-again client core "$SET_FORFEIT_POLICY" 4 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  $NESPV send set-same-4 client core "$SET_FORFEIT_POLICY" 4 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  $NESPV expect-revert contractor-sets ErrUnauthorized contractor core "$SET_FORFEIT_POLICY" 4 1
  $NESPV expect-revert outsider-sets ErrUnauthorized outsider core "$SET_FORFEIT_POLICY" 4 1
  $NESPV expect-revert governance-sets ErrUnauthorized gov core "$SET_FORFEIT_POLICY" 4 1
  $NESPV expect-revert set-unknown-order ErrUnauthorized client core "$SET_FORFEIT_POLICY" 999 2
  $NESPV expect-revert set-default ErrInvalidState client core "$SET_FORFEIT_POLICY" 4 0
  $NESPV check-order order-4-lock 4 state=Initialized escrow=0 forfeitPolicy=Lock
  ```

- **A gift gives no rights, the refund goes to the client, and the cancel freezes the policy.** The outsider gifts 2 ETH to order 4. The outsider cannot cancel or accept order 4. The client cancels it, and the 2 ETH is credited to the client and withdrawn by the client. The outsider has nothing to withdraw. The client can no longer change the policy, and order 4 keeps Lock.

  ```bash
  $NESPV send gift-4 outsider core "depositEscrow(uint256,uint256)" 4 2000000000000000000 --value 2000000000000000000 --events EscrowDeposited --expect EscrowDeposited.from=outsider
  $NESPV expect-revert gifter-cancel ErrUnauthorized outsider core "cancelOrder(uint256,uint256)" 4 2000000000000000000
  $NESPV expect-revert gifter-accept ErrUnauthorized outsider core "acceptOrder(uint256)" 4
  $NESPV send client-cancel client core "cancelOrder(uint256,uint256)" 4 2000000000000000000 --events BalanceCredited,Cancelled --expect BalanceCredited.to=client --expect BalanceCredited.kind=Refund --expect BalanceCredited.amount=2000000000000000000
  $NESPV check gifter-withdrawable core "withdrawableOf(address,address)(uint256)" $ETH $OUTSIDER --equals 0
  $NESPV check client-withdrawable core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 2000000000000000000
  $NESPV send client-withdraw client core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.to=client
  $NESPV expect-revert gifter-withdraw ErrZeroAmount outsider core "withdraw(address)" $ETH
  $NESPV expect-revert set-after-cancel ErrInvalidState client core "$SET_FORFEIT_POLICY" 4 1
  $NESPV check-order order-4-frozen 4 state=Cancelled forfeitPolicy=Lock
  ```

- **Creation and deposit guards.** Each bad call reverts with its error. Zero contractor now succeeds, creating unassigned order 5; the other calls create no order (`nextOrderId` is 6).

  ```bash
  $NESPV expect-revert self-dealing ErrSelfDealing contractor core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0
  $NESPV send zero-contractor client core "$CREATE_ORDER" $ETH $ZERO 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
  $NESPV expect-revert unknown-order ErrOrderNotFound client core "depositEscrow(uint256,uint256)" 999 1000 --value 1000
  $NESPV expect-revert eth-mismatch "ETH mismatch" client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 1000 --value 999
  $NESPV expect-revert eth-on-erc20 "No ETH for ERC20" client core "depositEscrow(uint256,uint256)" 2 1000 --value 1000
  $NESPV expect-revert deposit-cancelled ErrFrozen client core "depositEscrow(uint256,uint256)" 4 1000 --value 1000
  $NESPV check next-order-id core "nextOrderId()(uint256)" --equals 6
  ```

- **Proof.** Core holds 1.5 ETH (order 1) and 8 tokens (orders 2 and 3). The balances table shows each role's wallet and withdrawable amounts.

  ```bash
  $NESPV check core-token token "balanceOf(address)(uint256)" $CORE --equals 8000000000000000000
  $NESPV balances create-and-fund-final
  ```

## Gotchas

- Zero windows mean defaults. Assert `dueSec=86400`, `revSec=86400` and `disSec=604800`, not zero.
- Creation emits `ForfeitPolicySet` with 1 (Donate) as its last event. `setForfeitPolicy` refuses 0 with `ErrInvalidState`; a value above 2 fails ABI decoding with empty revert data, which `expect-revert` cannot name, so this recipe leaves it to `TESTS/unit/ForfeitPolicy.t.sol`.
- The checks run in the order state, caller, value: on a closed order every caller gets `ErrInvalidState`, and on an open order a non-client gets `ErrUnauthorized` before the value is looked at. An unknown order id reads as an open order with no client, so it gets `ErrUnauthorized`.
- A contract wallet that is the client changes the policy through its own call (`execute`); its owner calling the core directly is an outsider.
- The create selectors equal the ones before issue #8 (no policy argument). The 8- and 9-argument selectors of #8 do not exist on this build and revert with empty data.
- The client is the wallet that sends the creating call. A contract wallet must make the call itself (here through `execute`); the EOA that signs the outer transaction gets no role. There is no on-behalf entry (`createOrderFor` and `createAndDepositFor` were removed by issue #9).
- ERC-20 funding pulls from the creating wallet, so that wallet approves the core.
- A fee needs both `feeRecipient` and `feeBps` non-zero and a fee validator. `AlwaysYesValidator` accepts everything, and a production validator may not.
- `--value` must equal the ETH amount exactly, or the call reverts with `ETH mismatch`.
- ETH balances include gas. Use token balances or `withdrawableOf` for exact funds proof.
