# Dispute and signed settlement

While an order is executing or in review, either party can raise a dispute. That freezes the escrow and starts a dispute window. The parties settle by both signing an EIP-712 `Settlement` that splits the escrow, and anyone can submit the two signatures. A party may be a contract wallet that signs through ERC-1271. Once the dispute window ends, signatures no longer work. The escrow can then only be forfeited, and the forfeit policy frozen at acceptance decides where it goes. A Donate order's escrow goes to the donation pool, which only governance can withdraw. A Lock order's escrow joins the locked total, which nothing can withdraw.

## Sub-features

- `raise-dispute` lets only the client or the contractor dispute, and freezes deposits.
- `settle-eoa` settles a split from two EOA signatures, submitted by anyone.
- `settle-guards` refuses a forged signature, a wrong nonce and a replay of a settled order.
- `settle-erc1271` settles with a contract wallet as client, honors revocation, and lets the wallet withdraw through its own call.
- `dispute-expiry` refuses signatures at and after the end of the dispute window, even with a later signature deadline.
- `timeout-forfeit` moves the escrow to the donation pool (Donate) or the locked total (Lock) after the window, callable by anyone.

## How to get to it (user POV)

- The client's or contractor's wallet calls `raiseDispute(orderId)`.
- Each party signs the `Settlement` typed data in its wallet (`eth_signTypedData_v4`). A contract wallet signs through its owner and answers `isValidSignature`.
- Any wallet or relayer submits `settleWithSigs` with both signatures.
- Any wallet or keeper calls `timeoutForfeit` after the dispute window.

## Driving it with nespv

Preconditions:

- Fresh launch. `nespv doctor` passes and `nextOrderId` is 1.
- `CONTRACTS/mocks/MockERC1271Wallet.sol` builds. The recipe deploys it as the client's contract wallet, owned by `outsider`.

- **Fund and start four orders.** The client funds orders 1, 3 and 4, which start as Donate, and switches order 4 to Lock before it is accepted. A contract wallet owned by the outsider opens order 2 itself through `execute`, so the wallet is its client, and the outsider funds it with a deposit. The contractor accepts all four.

  ```bash
  $NESPV send create-1 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  WALLET=$($NESPV deploy wallet outsider CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet $OUTSIDER)
  $NESPV send create-2-wallet outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0)" --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=wallet
  $NESPV send fund-2 outsider core "depositEscrow(uint256,uint256)" 2 1000000000000000000 --value 1000000000000000000 --events EscrowDeposited
  $NESPV check-order order-2 2 client=wallet escrow=1000000000000000000
  $NESPV send create-3 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ETH 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet
  $NESPV send create-4 client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 1000000000000000000 --value 1000000000000000000 --events OrderCreated,EscrowDeposited,ForfeitPolicySet --expect ForfeitPolicySet.policy=1
  $NESPV send set-lock-4 client core "$SET_FORFEIT_POLICY" 4 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
  for i in 1 2 3 4; do $NESPV send accept-$i contractor core "acceptOrder(uint256)" $i --events Accepted; done
  $NESPV expect-revert set-after-accept ErrInvalidState client core "$SET_FORFEIT_POLICY" 4 1
  $NESPV check-order order-4-frozen 4 state=Executing forfeitPolicy=Lock
  ```

- **Dispute and settle with EOA signatures.** An outsider cannot dispute. The client disputes order 1 and deposits are frozen. Both parties sign a 0.6 ETH split. A forged client signature and a wrong nonce are refused. The outsider submits the real pair, the contractor is credited 0.6 ETH and the client 0.4 ETH, and a replay is refused.

  ```bash
  $NESPV expect-revert outsider-dispute ErrUnauthorized outsider core "raiseDispute(uint256)" 1
  $NESPV send dispute-1 client core "raiseDispute(uint256)" 1 --events DisputeRaised --expect DisputeRaised.by=client
  $NESPV expect-revert deposit-frozen ErrFrozen client core "depositEscrow(uint256,uint256)" 1 1000 --value 1000
  DEADLINE=$(( $($NESPV now) + 3600 ))
  SIG_C=$($NESPV sign sig-1-client client 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE)
  SIG_K=$($NESPV sign sig-1-contractor contractor 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE)
  SIG_X=$($NESPV sign sig-1-forged outsider 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE)
  $NESPV expect-revert forged-sig ErrBadSig outsider core "$SETTLE_WITH_SIGS" 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE $SIG_X $SIG_K
  $NESPV expect-revert wrong-nonce ErrReplay outsider core "$SETTLE_WITH_SIGS" 1 600000000000000000 $CLIENT $CONTRACTOR 1 $DEADLINE $SIG_C $SIG_K
  $NESPV send settle-1 outsider core "$SETTLE_WITH_SIGS" 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE $SIG_C $SIG_K --events AmountSettled,BalanceCredited,BalanceCredited,Settled --expect Settled.actor=Negotiated
  $NESPV check contractor-due core "withdrawableOf(address,address)(uint256)" $ETH $CONTRACTOR --equals 600000000000000000
  $NESPV check client-due core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 400000000000000000
  $NESPV expect-revert replay-settled ErrInvalidState outsider core "$SETTLE_WITH_SIGS" 1 600000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE $SIG_C $SIG_K
  ```

- **Settle with an ERC-1271 wallet as client.** The contractor disputes order 2. The wallet's owner signs for the wallet. While the owner has switched the wallet to reject, the same signatures are refused. After switching back, the contractor submits them and the wallet is credited 0.7 ETH. The wallet withdraws through its own `execute` call, so the refund lands in the wallet.

  ```bash
  $NESPV send dispute-2 contractor core "raiseDispute(uint256)" 2 --events DisputeRaised
  DEADLINE=$(( $($NESPV now) + 3600 ))
  SIG_W=$($NESPV sign sig-2-wallet-owner outsider 2 300000000000000000 $WALLET $CONTRACTOR 0 $DEADLINE)
  SIG_K2=$($NESPV sign sig-2-contractor contractor 2 300000000000000000 $WALLET $CONTRACTOR 0 $DEADLINE)
  $NESPV send wallet-revoke outsider wallet "setMode(uint8)" 1
  $NESPV expect-revert wallet-rejects ErrBadSig contractor core "$SETTLE_WITH_SIGS" 2 300000000000000000 $WALLET $CONTRACTOR 0 $DEADLINE $SIG_W $SIG_K2
  $NESPV send wallet-restore outsider wallet "setMode(uint8)" 0
  $NESPV send settle-2 contractor core "$SETTLE_WITH_SIGS" 2 300000000000000000 $WALLET $CONTRACTOR 0 $DEADLINE $SIG_W $SIG_K2 --events AmountSettled,BalanceCredited,BalanceCredited,Settled --expect AmountSettled.proposer=wallet --expect BalanceCredited.to=wallet
  $NESPV send wallet-withdraw outsider wallet "execute(address,uint256,bytes)" $CORE 0 $(cast calldata "withdraw(address)" $ETH) --events BalanceWithdrawn --expect BalanceWithdrawn.to=wallet --expect BalanceWithdrawn.amount=700000000000000000
  $NESPV balances wallet-after-withdraw $WALLET
  ```

- **Dispute expiry, then forfeit.** The client disputes orders 3 and 4, and both parties sign order 3 with a deadline 30 days out. Forfeit is refused while the window is open. After seven days the signatures are refused with `ErrExpired` and the outsider forfeits both orders. Order 3 (Donate) puts 1 ETH in the donation pool, order 4 (Lock) puts 1 ETH in the locked total, and nothing is credited to either party.

  ```bash
  $NESPV send dispute-3 client core "raiseDispute(uint256)" 3 --events DisputeRaised
  $NESPV send dispute-4 client core "raiseDispute(uint256)" 4 --events DisputeRaised
  DEADLINE=$(( $($NESPV now) + 30 * 86400 ))
  SIG_C3=$($NESPV sign sig-3-client client 3 500000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE)
  SIG_K3=$($NESPV sign sig-3-contractor contractor 3 500000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE)
  $NESPV expect-revert early-forfeit ErrInvalidState outsider core "timeoutForfeit(uint256)" 3
  $NESPV warp 604800
  $NESPV expect-revert settle-after-expiry ErrExpired contractor core "$SETTLE_WITH_SIGS" 3 500000000000000000 $CLIENT $CONTRACTOR 0 $DEADLINE $SIG_C3 $SIG_K3
  $NESPV send forfeit-3 outsider core "timeoutForfeit(uint256)" 3 --events Forfeited --expect Forfeited.amount=1000000000000000000
  $NESPV check-order order-3 3 state=Forfeited escrow=0
  $NESPV send forfeit-4 outsider core "timeoutForfeit(uint256)" 4 --events Forfeited --expect Forfeited.amount=1000000000000000000
  $NESPV check-order order-4 4 state=Forfeited escrow=0 forfeitPolicy=Lock
  $NESPV check donation-pool core "donationBalance(address)(uint256)" $ETH --equals 1000000000000000000
  $NESPV check locked-total core "lockedForfeitBalance(address)(uint256)" $ETH --equals 1000000000000000000
  $NESPV check client-due-after-forfeit core "withdrawableOf(address,address)(uint256)" $ETH $CLIENT --equals 400000000000000000
  $NESPV balances dispute-final
  ```

## Gotchas

- `nespv sign` prints only the signature on stdout. Capture it with `$(...)`. Its typed data and signature are saved as evidence.
- The nonce is per order and per proposer, and starts at 0. A reverted settlement does not consume it.
- For a contract wallet, sign with the owner's role (`outsider` here) but pass the wallet address as proposer or acceptor. A wallet in Reject mode (`setMode(1)`) refuses even valid owner signatures.
- A contract wallet can only act through its owner's `execute` call. Withdraw with `cast calldata` wrapped in `execute`, or the funds stay credited in the core.
- `MockERC1271Wallet` stands in for a real smart account. It checks a raw ECDSA signature of the digest by its owner.
- The dispute window is checked before the signature deadline. A later deadline does not keep signatures alive past `disputeStart + disSec`.
- After a forfeit, only governance can withdraw the donation pool, and nothing can withdraw the locked total. See `governance.md`.
- A contract wallet becomes a client only by sending the creating call itself. There is no on-behalf entry (issue #9).
