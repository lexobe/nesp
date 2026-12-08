# Create and fund an order

A client opens an escrow order with a contractor and funds it in ETH or an ERC-20 token. A platform, relayer or any other caller (the creator) can instead open and fund an order on behalf of a named client. The creator pays and gains no rights over the order. Anyone may add funds to an open order as a gift.

## Sub-features

- `create-direct` creates an order whose client is the caller, then funds it with `depositEscrow`.
- `deposit-gift` lets a third party add escrow to an open order.
- `create-deposit-erc20` creates and funds an ERC-20 order with a fee in one call.
- `create-for-eth` creates and funds an order on behalf of a client, with the creator paying ETH.
- `create-for-erc20` does the same with the creator paying ERC-20 tokens.
- `create-for-only` creates an order on behalf of a client without funds, which the client funds later.
- `create-for-rights` shows that the creator cannot act on the order and that refunds go to the client.
- `create-guards` covers self-dealing, a zero client, an unknown order, ETH mismatch, ETH sent to an ERC-20 order, and deposits to a closed order.

## How to get to it (user POV)

- A client wallet calls `createOrder` and then `depositEscrow`, or `createAndDeposit` in one transaction.
- A creator (a platform contract or relayer) calls `createOrderFor` or `createAndDepositFor` with the client's address.
- Anyone calls `depositEscrow` to add funds to an order that is not disputed or closed.
- From a terminal, `cast send` as shown in `DEPLOYMENT_GUIDE.md`.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes and `nextOrderId` is 1.
- `client`, `creator` and `outsider` hold ETH and 10^24 test tokens. The fee validator accepts every fee.

- **Direct create, then fund and gift.** The client opens ETH order 1 with zero windows, which means the defaults (1 day due, 1 day review, 7 days dispute). It deposits 1 ETH, and the outsider adds 0.5 ETH. Order 1 shows the client as `client`, state `Initialized` and escrow 1.5 ETH.

  ```bash
  $NESPV send create-direct client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0 --events OrderCreated --expect OrderCreated.client=client --expect OrderCreated.dueSec=86400
  $NESPV send deposit-client client core "depositEscrow(uint256,uint256)" 1 1000000000000000000 --value 1000000000000000000 --events EscrowDeposited --expect EscrowDeposited.from=client
  $NESPV send deposit-gift outsider core "depositEscrow(uint256,uint256)" 1 500000000000000000 --value 500000000000000000 --events EscrowDeposited --expect EscrowDeposited.newEscrow=1500000000000000000
  $NESPV check-order order-1 1 client=client contractor=contractor state=Initialized escrow=1500000000000000000 dueSec=86400 revSec=86400 disSec=604800
  ```

- **Create and fund an ERC-20 order with a fee.** The client approves 5 tokens and calls `createAndDeposit` with a 2.5% fee to `feeto`. The receipt shows `OrderCreated`, a token `Transfer` from the client and `EscrowDeposited`, and order 2 records the fee terms.

  ```bash
  $NESPV send approve-client client token "approve(address,uint256)" $CORE 5000000000000000000 --events Approval
  $NESPV send create-deposit-erc20 client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $FEETO 250 5000000000000000000 --events OrderCreated,Transfer,EscrowDeposited --expect Transfer.from=client
  $NESPV check-order order-2 2 client=client tokenAddr=token feeRecipient=feeto feeBps=250 escrow=5000000000000000000
  ```

- **Create and fund on behalf of the client in ETH.** The creator calls `createAndDepositFor` naming `client` and pays 2 ETH. Events come in the order `OrderCreated` (client is `client`), `OrderCreatedFor` (creator is `creator`), then `EscrowDeposited` (from is `creator`). Order 3 belongs to the client.

  ```bash
  $NESPV send create-for-eth creator core "$CREATE_AND_DEPOSIT_FOR" $CLIENT $ETH $CONTRACTOR 0 0 0 $ETH 0 2000000000000000000 --value 2000000000000000000 --events OrderCreated,OrderCreatedFor,EscrowDeposited --expect OrderCreated.client=client --expect OrderCreatedFor.creator=creator --expect EscrowDeposited.from=creator
  $NESPV check-order order-3 3 client=client contractor=contractor state=Initialized escrow=2000000000000000000
  ```

- **Create and fund on behalf of the client in tokens.** The creator approves and pays 3 tokens. The token `Transfer` comes from the creator. The client's token balance and allowance do not move, and the creator's balance drops by exactly 3 tokens.

  ```bash
  $NESPV send approve-creator creator token "approve(address,uint256)" $CORE 3000000000000000000 --events Approval
  $NESPV send create-for-erc20 creator core "$CREATE_AND_DEPOSIT_FOR" $CLIENT $TOKEN $CONTRACTOR 0 0 0 $ETH 0 3000000000000000000 --events OrderCreated,OrderCreatedFor,Transfer,EscrowDeposited --expect Transfer.from=creator --expect EscrowDeposited.from=creator
  $NESPV check client-token token "balanceOf(address)(uint256)" $CLIENT --equals 999995000000000000000000
  $NESPV check client-allowance token "allowance(address,address)(uint256)" $CLIENT $CORE --equals 0
  $NESPV check creator-token token "balanceOf(address)(uint256)" $CREATOR --equals 999997000000000000000000
  ```

- **Create on behalf without funds, client funds later.** The outsider calls `createOrderFor` naming `client`. Order 5 starts with zero escrow, and the client's own `depositEscrow` funds it.

  ```bash
  $NESPV send create-for-only outsider core "$CREATE_ORDER_FOR" $CLIENT $ETH $CONTRACTOR 0 0 0 $ETH 0 --events OrderCreated,OrderCreatedFor --expect OrderCreated.client=client --expect OrderCreatedFor.creator=outsider
  $NESPV check-order order-5-empty 5 client=client state=Initialized escrow=0
  $NESPV send fund-for-only client core "depositEscrow(uint256,uint256)" 5 1000000000000000000 --value 1000000000000000000 --events EscrowDeposited
  $NESPV check-order order-5 5 escrow=1000000000000000000
  ```

- **The creator has no rights, and the refund goes to the client.** The creator cannot cancel or accept order 3. The client cancels it, and the 2 ETH that the creator paid is credited to the client and withdrawn by the client. The creator has nothing to withdraw.

  ```bash
  $NESPV expect-revert creator-cancel ErrUnauthorized creator core "cancelOrder(uint256)" 3
  $NESPV expect-revert creator-accept ErrUnauthorized creator core "acceptOrder(uint256)" 3
  $NESPV send client-cancel client core "cancelOrder(uint256)" 3 --events BalanceCredited,Cancelled --expect BalanceCredited.to=client --expect BalanceCredited.kind=Refund --expect BalanceCredited.amount=2000000000000000000
  $NESPV check creator-withdrawable core "withdrawableOf(address,address)(uint256)" $ETH $CREATOR --equals 0
  $NESPV check client-withdrawable core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 2000000000000000000
  $NESPV send client-withdraw client core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.to=client
  $NESPV expect-revert creator-withdraw ErrZeroAmount creator core "withdraw(address)" $ETH
  ```

- **Creation and deposit guards.** Each bad call reverts with its error, and no order is created (`nextOrderId` stays 6).

  ```bash
  $NESPV expect-revert self-dealing-for ErrSelfDealing creator core "$CREATE_ORDER_FOR" $CONTRACTOR $ETH $CONTRACTOR 0 0 0 $ETH 0
  $NESPV expect-revert self-dealing-direct ErrSelfDealing contractor core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ETH 0
  $NESPV expect-revert zero-client ErrZeroAddress creator core "$CREATE_AND_DEPOSIT_FOR" $ZERO $ETH $CONTRACTOR 0 0 0 $ETH 0 1000 --value 1000
  $NESPV expect-revert unknown-order ErrOrderNotFound client core "depositEscrow(uint256,uint256)" 999 1000 --value 1000
  $NESPV expect-revert eth-mismatch "ETH mismatch" client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000 --value 999
  $NESPV expect-revert eth-on-erc20 "No ETH for ERC20" client core "depositEscrow(uint256,uint256)" 2 1000 --value 1000
  $NESPV expect-revert deposit-cancelled ErrFrozen client core "depositEscrow(uint256,uint256)" 3 1000 --value 1000
  $NESPV check next-order-id core "nextOrderId()(uint256)" --equals 6
  ```

- **Proof.** Core holds 2.5 ETH (order 1 and order 5) and 8 tokens (orders 2 and 4). The balances table shows each role's wallet and withdrawable amounts.

  ```bash
  $NESPV check core-token token "balanceOf(address)(uint256)" $CORE --equals 8000000000000000000
  $NESPV balances create-and-fund-final
  ```

## Gotchas

- Zero windows mean defaults. Assert `dueSec=86400`, `revSec=86400` and `disSec=604800`, not zero.
- On-behalf ERC-20 funding pulls from the caller. The creator approves the core, not the client. An approval from the client does nothing for `createAndDepositFor`.
- `createOrderFor` emits `OrderCreatedFor` even when the client equals the caller.
- A fee needs both `feeRecipient` and `feeBps` non-zero and a fee validator. `AlwaysYesValidator` accepts everything, and a production validator may not.
- `--value` must equal the ETH amount exactly, or the call reverts with `ETH mismatch`.
- ETH balances include gas. Use token balances or `withdrawableOf` for exact funds proof.
