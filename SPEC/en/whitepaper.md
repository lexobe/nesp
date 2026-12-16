<!-- Derived from SPEC/zh/spec-full.md and SPEC/zh/whitepaper.md @ issue #25. -->
# A2A No-Arbitration Escrow Settlement Protocol (NESP) Whitepaper

Issue #25, expiry-first rules (option B). Unreleased local candidate. The [Chinese specification](../zh/spec-full.md) defines the protocol. Change records describe their respective historical versions. [Chinese whitepaper](../zh/whitepaper.md) · [Minimal example](../../EXAMPLES/en/minimal-flow.md)

**Trustless** applies to order settlement. Settlement does not depend on third-party discretion. The caller, authority, amount, stage and chain time determine the outcome. Governance can schedule a pause or resumption with a one-day timelock. A pause blocks only creation and deposits, including increases. The governance-configured `feeValidator` checks fee terms only when a fee-bearing order is created. It cannot change existing orders. Governance can use `withdrawDonation` up to the asset’s donation pool balance, but cannot withdraw permanently locked funds or decide an order’s outcome.

## 1. What each party commits to

A buyer escrows funds. Once the seller accepts and declares delivery, the buyer can pay or dispute during review. The seller can refund some or all of the remaining escrow but cannot initiate a dispute.

**Increasing escrow after acceptance lets the seller immediately settle the entire new amount, even before delivery.** If the buyer increases 100 to 120, the seller may settle on a gross basis of 120 within the active window. Delivery and dispute preserve this right. Avoid this operation if early payment is unacceptable.

The parties keep task details, identities and evidence outside the core. The contract records actions, time and accounting, without judging completion. Monitor review from the declaration of delivery, even for early or partial work.

### 1.1 Minimal Enshrinement
- Constraint: the settlement core must avoid discretion and value judgements. It MUST NOT enshrine arbitration, voting, or restaking dependencies. The chain stores only the verifiable minimum: order state, monetary amounts (A ≤ E, E measured before settlement), verifiable triggers, and consistent time windows.
- Boundary: identity, reputation, allocation, or mission-specific logic belongs to the application layer. When used, account abstraction / trusted relays (AA/2771/4337) act purely as call channels—they cannot alter monetary or timing semantics.
- Prohibited: embedding “who is right” logic on-chain, or using governance votes to determine settlement outcomes.

### 1.2 Credible Neutrality
- Constraint: deterministic windows, symmetric rules, and open events allow anyone to replay history for audit.
- Evidence: publicly consistent monetary/time semantics and minimal event fields make results verifiable even for non-trusting observers.

### 1.3 Verifiable & Replayable
- Minimal evidence set:
  - Reconcile actors, grants and amounts using Sections 3, 4 and 6.2.
  - Clocks & windows: unified time semantics and expiry judgements so any third party can replay execution paths.

### 1.4 Alignment with the A2A Lifecycle
- Principle: settlement adapts to the messaging semantics of the A2A workflow without reshaping them. Provide a clear mapping from application messages to settlement actions, and from settlement events back to threads or conversations.

### 1.5 Phased Opening with Guardrails
- Thresholds: the unified parameter set {W, θ, β, τ} governs acceptance checks and operational gates (windows, forfeiture ceiling, acceptance floor, settlement P95 cap) with explicit versioning.
- Actions: quotas, clearing cycles, buffers, and circuit breakers execute at the application layer; the core contract remains unchanged.
- Goal: maintain determinism, reproducibility, traceability, and rollback capability as adoption grows, preventing a slide back to discretionary control.
- The acceptance floor is pending review under §7.1.

## 2. Orders and clocks

### 2.1 Parties and amounts

B is the buyer (`client`), S the currently designated nonzero seller (`contractor`). They must differ. Each acts through its calling wallet, including a smart wallet. Anyone includes B, S and third parties.

Amounts use the smallest unit of the order's single asset. E is remaining `escrow`. A is gross settlement. R is the effective collection right returned by `contractorCanSettle(orderId)`, separate from the unchanged order tuple.

- Governance neither adjudicates orders nor alters settlement invariants.
- Public information: order state, timestamps, escrow value E, events, and logs.
- Private information: V (buyer value), C (seller cost), subjective quality signals.

### 2.2 Execution, review and dispute

- Absolute anchors: `startTime`, `readyAt`, `disputeStart`—set once and never rewound.
- Relative windows: `D_due`, `D_rev`, `D_dis` (seconds). `D_due` and `D_rev` may extend monotonically; `D_dis` is fixed once set.

- Deadlines are the exact integer sums `startTime + dueSec`, `readyAt + revSec` and `disputeStart + disSec`. An open window requires `block.timestamp < deadline`. Equality counts as expiry. The seller’s collection right expires immediately, but changing state and allocating funds require a transaction. Initialized has no clock.
- R requires an open execution, review or dispute window and the most recent adjustment to be the buyer's explicit increase. Acceptance alone grants nothing. Delivery, dispute and timely extensions preserve R. A reduction, expiry or terminal state ends it.

### 2.3 Amounts & Units
- E is remaining escrow, subject to §3.2.
- `A` (gross settlement amount): constrained by `0 ≤ A ≤ E` measured at settlement time.
- Units: monetary values use the smallest unit of the asset; time uses `block.timestamp` (seconds).

### 2.4 Terms & Symbols (Informative)
- `V`: buyer value; `C`: seller cost.
- `κ(t)`: availability/state coefficient (Executing ∈ [0,1]; Reviewing/Disputing = 1).
- `R(t)` / `I(t)`: seller opportunity return / buyer sunk cost. R(t) is distinct from the Boolean right R.

### 2.5 Assets & Tokens
- `tokenAddr` identifies the asset (ERC-20 or a sentinel for native ETH).
- ETH: deposit entry points are `payable` and MUST satisfy `msg.value == amount`; withdrawals use `call` and are `nonReentrant`.
- ERC-20: `msg.value == 0`; use SafeERC20 `transferFrom` and credit only upon exact receipt.
- Recommendation: support a WETH adapter layer as an engineering choice, but the normative spec MUST support native ETH.

### 2.6 Parameter Negotiation & Bounds (Normative)
- Negotiation scope & timing: `E`, `D_due`, `D_rev`, `D_dis` are agreed per order between Client and Contractor. Implementations MUST persist them at order creation/acceptance.
- Defaults: if `dueSec/revSec/disSec` are passed as 0, use protocol defaults `D_due = 1d = 86_400s`, `D_rev = 1d = 86_400s`, `D_dis = 7d = 604_800s`; store and emit the effective values.
- See §3.2 for permitted price and window changes.
- Finiteness: all three MUST be finite and greater than zero. To resist chain reorgs, enforce `D_dis ≥ 2 · T_reorg` (deployment-specific estimate). Deadlines `startTime + D_due`, `readyAt + D_rev` and `disputeStart + D_dis` MUST be computed as exact integer sums. For any anchor and window value their storage types allow, the computation MUST NOT overflow, revert or truncate, and the §3.3 guards apply as written.
- Contractor (normative, #20): both creation entries allow `contractor = address(0)` (unassigned), with ETH/ERC-20 funding still allowed. A nonzero contractor MUST NOT equal client. Only the existing order’s client may select, replace or clear it with `setContractor` while Initialized, funded or not; the same value is allowed. Leaving Initialized fixes the contractor. No funds or other order fields change; no assignment round is introduced.
- Forfeit policy `forfeitPolicy` (normative): every order holds one forfeit destination, `Donate` (agree to donate) or `Lock` (do not donate, lock forever). It only decides where the escrow goes after a G.E13 timeout forfeit (§4.3 INV.8). It does not change settlement, refunds, cancellation, deposits, or any timeout condition.
  - Default: the two creation entries take no policy argument and MUST store `Donate`. Creating an order only sets the rule; it moves no funds into the donation pool or the lock account.
  - Change: while the order is `Initialized`, `client` can switch it between `Donate` and `Lock` through `setForfeitPolicy(orderId, policy)` (§3.2 SIA4), in either direction, any number of times, funded or not. The persisted field only holds `Donate` or `Lock`.
  - Freeze: once the order leaves `Initialized` (`acceptOrder` to Executing, or `cancelOrder` to Cancelled), no entry point (governance included) MAY change it. `acceptOrder` freezes the value on chain when it executes, and `timeoutForfeit` routes by the frozen value. The state guard alone implements the freeze; there is no freeze flag, version number or metadata.
  - Observability: `getOrder` returns the current value; `ForfeitPolicySet(orderId, policy)` records the value at creation and on every successful change (§6.2).
  - Use and limits (informative): a counterparty can make "do not donate" a condition for accepting an order, for example by asking `client` to set `Lock` before accepting when the other side is the platform or an affiliate. If the order is then forfeited, the locked funds stay in the contract forever and the platform cannot recover them through a governance withdrawal. `acceptOrder(orderId)` carries no expected value, so the contractor's reads before accepting (a CLI re-read or a simulation included) are not atomic with the accepting transaction. If the client's change executes before the accept, the accept still succeeds and freezes the changed value; any change after the accept reverts. This ordering is allowed: the protocol adds no accept argument, expected-value check, extra signature or cooling-off period for it (CHG-2026-12-09). The contractor confirms the frozen value with `getOrder` after accepting, or from the last `ForfeitPolicySet` before `Accepted`. A contractor that does not accept the value uses the existing exits: decline or cancel before accepting (G.E2), cancel unilaterally in Executing after accepting (G.E7, full refund of remaining E to `client`), or ask for a new order. The protocol does not identify affiliated addresses and does not force any order to choose `Lock`.
- Timer zero-value convention: only creation entry points may take 0 as “use default” (`dueSec/revSec/disSec`); stored durations and duration arguments elsewhere MUST NOT hold zero, and `setForfeitPolicy` with `policy = Default(0)` MUST `revert`.

### 2.7 “Cannot Reach Agreement” Triggers (Normative & Informative)
- Normative trigger (sole): timeout expiry. WHEN `state = Disputing` AND `now ≥ disputeStart + D_dis`, `timeoutForfeit` MAY advance the state to `Forfeited`.
- Informative / optional triggers (non-normative): minimum verifiability failures, handshake breakdowns, etc. These support product diagnostics or external governance, but DO NOT enter contract guards or state transitions. Strong warning: informative triggers are for analysis only.


### 2.8 Asset policies and adapters (optional)

The core uses balance equality. An optional read-only asset policy may reject unsupported assets. It must not judge price, permanently deny native ETH or alter timing, amounts or events. Temporary restrictions belong in an operational adapter with documented exit conditions. If a preflight adapter returns success while rejecting an asset, it should emit AssetUnsupported only for an existing order, at most once per order and token per versioned configuration. A reverted core operation emits no such event. Wrappers can convert unsupported rebasing assets to exact accounting units. See §16.6. If the configured policy returns false, the call must revert under the policy rule (`ErrAssetUnsupported`). The reference core has no such hook. A receipt mismatch after transfer is a separate failure (§4.2).

## 3. State machine and guards

### 3.1 Allowed transitions

The [single permissions table](../commons/permissions-25.md) governs all order actions. The [state diagram](../commons/state-25.md) shows changes of stage. Check the caller, stage, deadline and terms at execution. Expired windows have priority. Overlapping roles confer no additional rights. Reject every unlisted action or caller.

E5 (direct dispute in execution) is retired. Pausing blocks both forms of creation and both deposit calls, including increases. Clocks and all other permitted actions including withdrawals continue.

### 3.2 Actions preserving the current stage

|Action|Condition and effect|Core events|
|---|---|---|
|SIA1 `extendDue(orderId,newDueSec)`|B strictly increases dueSec in open execution|DueExtended|
|SIA2 `extendReview(orderId,newRevSec)`|S strictly increases revSec in open execution or review|ReviewExtended|
|SIA3 `depositEscrow(orderId,amount)`|Anyone pays a positive amount only in Initialized. Gifts confer no rights. Refunds go to B. A late ordinary deposit reverts|EscrowDeposited|
|SIA4 `setForfeitPolicy(orderId,policy)`|B selects Donate(1) or Lock(2) in Initialized. Reject Default(0) and out-of-range values|ForfeitPolicySet|
|SIA5 `setContractor(orderId,newContractor)`|B selects, replaces or clears S in Initialized. Zero leaves S unassigned. Reject B as S|ContractorSet|
|SIA6 `depositEscrow(orderId,expectedE,amount)`|B pays a positive increment in an open window and grants S the right to settle all of E + amount immediately|EscrowDeposited → AmountAdjusted|
|SIA7 `decreaseAmount(orderId,expectedE,newE)`|S strictly reduces E to a positive target in an open window. Credit the difference to B immediately and clear R. See E14 for zero|AmountAdjusted → BalanceCredited(Refund)|

SIA4 and SIA5 remain available after funding, accept repeated values, emit on every success and change only the selected field. Leaving Initialized freezes both. Authority follows the current seller, even on reselection. Extensions cannot revive expired windows. Repeated or alternating adjustments preserve clocks, fee terms, asset and policy.

### 3.3 Guards and effects

- G.E1 `acceptOrder(orderId)` requires the current nonzero S. Enter Executing and set startTime. Acceptance checks no expected E or policy.
- G.E3 `markReady(orderId)` is available only to S before the execution deadline. Enter Reviewing and set readyAt.
- G.E10 `raiseDispute(orderId)` requires B and an open review window. Enter Disputing and set disputeStart. SIA6, SIA7 and E14 remain available.
- G.E4/E8/E12 `settle(orderId,expectedE)` pays all current E on the instruction of B or S with R under §3.1. B can pay the unchanged amount during dispute without a prior adjustment or counter-signature. B may still pay when execution expires.
- G.E2/E6/E7/E11/E15 `cancelOrder(orderId,expectedE)` permits either party before acceptance (E2), B after execution expires (E6), S throughout execution including expiry (E7), S during open review (E11) and S during open dispute (E15). After checking E, enter Cancelled and refund only the remaining E to B. Zero E is valid and R is unnecessary. Once review or dispute expires only its public timeout action remains.
- G.E9 `timeoutSettle(orderId)` pays all remaining E after review expires. G.E13 `timeoutForfeit(orderId)` enters Forfeited after dispute expires and routes remaining E by frozen policy.
- G.E14 `decreaseAmount(orderId,expectedE,0)` requires S, positive E and an open execution, review or dispute window. Use the same refund and Cancelled transition as seller cancellation. Before acceptance or after execution expires, only the applicable cancellation entry can refund the order.
- Cancellation, increases, reductions and direct settlement all require expectedE to equal pre-action E. Revert the entire call on mismatch. If E returns to an earlier value, current permissions and deadlines still apply. No round number is required. Token allowances and prior refunds cannot replace fresh funding.

### 3.4 Terminal constraints

Allocate remaining escrow only once. Terminal orders have E=0 and R=false. Reject all subsequent order writes. Prior credits remain allocated, whether withdrawn or not.

A zero order that stays at zero allows ordinary acceptance, delivery and dispute. Buyer payment or review timeout ends in Settled, cancellation in Cancelled and dispute timeout in Forfeited. None of these zero outcomes creates a credit or increases a pool.

## 4. Settlement and invariants

### 4.1 Amounts

- INV.1–3 Only Settled records a sale, with gross A equal to pre-action E. A=0 denotes free completion. A>0 denotes paid completion even if the fee rounds to zero or S receives zero net. A partial reduction refunds only the difference. Cancellation, including reduction to zero, refunds only remaining E to B and creates one Refund credit if positive.
- INV.14 Both creation entries fix feeRecipient and feeBps. Reject rates above 10000 without clamping for ETH and ERC-20, even with a zero recipient. A rate of 10000 passes the cap test. Two nonzero parameters still require approval from the global read-only validator. Replacing it cannot change existing orders. Compute `F = floor(A × feeBps / 10000)` separately per paid order. Either parameter zero makes F zero. The seller receives A−F. Never charge separately on funding, adjustments, refunds, cancellation, forfeiture or withdrawal.

### 4.2 Allocation of funds

- INV.4 Credit each reduction once. Multiple refunds per order are valid. Per order and asset, sum actual deposits as `current E + cumulative refund credits + seller net credits + fee credits + donated forfeits + locked forfeits`. Withdrawals never count a second time. Retain separate credit kinds for coincident payees.
- INV.5–6 Clear a wallet's entire balance for that asset before transfer, revert on failure or empty withdrawal and enforce the expiry columns of the table in §3.1.
- INV.7 Native ETH uses address zero with `msg.value == amount`. ERC-20 requires zero ETH, a SafeERC20 transfer from the caller and an exact increase in the core's token balance. Token withdrawals check the exact decrease in that balance.

(Informative) Non-standard ERC-20 reconciliation pseudocode
```
function _safeTransferIn(token, payer, amount) internal {
    uint256 pre = IERC20(token).balanceOf(address(this));
    SafeERC20.safeTransferFrom(IERC20(token), payer, address(this), amount);
    uint256 post = IERC20(token).balanceOf(address(this));
    if (post - pre != amount) revert ErrAssetUnsupported();
}
```
Note: for fee-on-transfer, rebase, pausable, or freezable assets, if the equality `post - pre == amount` cannot hold, the call MUST fail explicitly.

> Implementation difference ([specification §5](../zh/spec-full.md)). After the ERC-20 transfer succeeds, the core computes its balance increase. If this value differs from amount, the transaction reverts with `Error("Transfer amount mismatch")`. Chinese §§2.8 and 4.2 retain the `ErrAssetUnsupported` requirement. Section 5.2 allows equivalent error names, so integrations cannot assume that custom error selector.

### 4.3 Fund Destination & Compatibility
- INV.8 Forfeit destination: donation pool and permanent lock (normative):
  - Path: on Forfeited, `escrow` goes, by the order's `forfeitPolicy` (§2.6), to one of two in-contract logical accounts kept per `tokenAddr`: `Donate → donation pool donationBalance[tokenAddr]`, `Lock → permanent lock lockedForfeitBalance[tokenAddr]`. The split happens at forfeit time; locked funds never pass through the donation pool. Both stay in the contract balance.
  - Donation pool outflow (sole): with governance authorisation (protocol operations, or another use approved by a community mandate), the governance module MAY transfer donation-pool assets out through `withdrawDonation` (Chapter 6); one withdrawal MUST NOT exceed the current `donationBalance[tokenAddr]`.
  - Permanent lock (MUST): `lockedForfeitBalance[tokenAddr]` only grows. User withdrawals, donation-pool withdrawals and every other entry point cannot withdraw, unlock or reclassify locked funds; neither can governance. The lock MUST NOT be implemented as a transfer to the zero address or a token burn call, and no burn entry may be added for it.
  - Bookkeeping: on a positive forfeit, increase `donationBalance` or `lockedForfeitBalance` (one of them) by `tokenAddr` and amount; a donation-pool withdrawal decreases `donationBalance` accordingly; both MUST stay ≥ 0.
  - Separation: a donation-pool withdrawal does not touch any order's `owed/refund` or aggregated withdrawable balances and emits no `Balance{Credited,Withdrawn}`.
  - Retain the balance-delta requirement for both ETH and ERC-20. Reconcile each donation pool reduction with the actual outflow. See §12.1 for the difference between this audit and checks performed by the core.
  - Identity, per `tokenAddr`: `contract asset balance = Σ escrow of non-terminal orders + Σ aggregated user withdrawable balances + donationBalance + lockedForfeitBalance + extra assets`. "Non-terminal" means `state ∈ {Initialized, Executing, Reviewing, Disputing}`. "Extra assets" are assets that entered the contract without a creation or deposit entry (plain transfers, ETH received by `receive`, forced transfers); they belong to no order, user, donation pool or lock account, no entry point can withdraw them, they are reconciled separately, and they MUST NOT be treated as a withdrawable donation.
- INV.10 Pull semantics: state changes only credit claimable balances (`balance[token][addr]`). User transfers occur solely via `withdraw(token)`. State-changing entry points MUST NOT transfer value inline.
- INV.11 One-shot anchors: once `startTime/readyAt/disputeStart` are set, they MUST NOT be modified or rewound.
- INV.12 Timer rules: `D_due/D_rev` may extend monotonically (before entering Disputing); `D_dis` is fixed and inextensible.
- INV.13 Only §3 settlement paths apply. There is no signed relay.
#### Audit Tips (Informative)
- HOW (≤3):
  1) For forfeiture paths, group by `tokenAddr` and the order's `forfeitPolicy`, and verify "`donationBalance` delta = Σ(Forfeited.amount, Donate)" and "`lockedForfeitBalance` delta = Σ(Forfeited.amount, Lock)", with the order's `escrow` cleared and no new user credit at forfeiture. For donation-pool withdrawals, verify "`donationBalance` decrease == amount actually sent" with no user-balance outflow event.
  2) Confirm prior refunds and wallet credits remain available.
  3) Apply identical balance + event checks for ETH and ERC-20.
- WHAT: donated funds stay in the contract and the donation-pool governance withdrawal is their only outflow (Chapter 6 governance interface); locked funds stay in the contract forever with no outflow at all; no other external distribution or burn is allowed.

## 5. Security and threat model

### 5.1 Authority and transaction ordering

A buyer preparing to add 20 at E=100 must resubmit if a reduction to 60 executes first. A stale increase cannot execute against 60. An exact return to 100 does not revoke the transaction by round. See [specification §5](../zh/spec-full.md) for errors and rollback semantics.

### 5.2 Error Mapping (Unified)
- [Section 5 of the specification](../zh/spec-full.md) maps failures to reference errors. Equivalent error names may be used while preserving rollback semantics.

### 5.3 Call Order & Reentrancy
- Withdrawals (including donation-pool governance withdrawals) and the deposit entries (`depositEscrow/createAndDeposit`, whose ERC-20 pull calls the external token) are `nonReentrant` and follow the checks-effects-interactions (CEI) pattern. Apply the expiry columns of the table in §3.1 when overdue. Withdrawals use `call` and MUST check return values.
- CEI scope (normative): apart from withdrawal and ERC-20 `transferFrom`, all state-changing entry points MUST NOT transfer value to or call untrusted contracts inline. Every entry point obeys “validate → mutate → interact”.

### 5.4 Time Bounds & Residual Risks
- Use a unified block timestamp. `D_due/D_rev` may only extend monotonically; `D_dis` stays fixed.
- Residual risk: a destructive adversary may push forfeiture-driven externalities. Mitigate with social-layer qualification, reputation, audits, and operational guardrails.
  - Observation → action binding: when anomalies emerge (e.g., soaring forfeiture rate, collapsing legacy acceptance rate, pending review for #24), apply §7.2 `SLO_T(W)` and follow the CHG:SLO-Runbook for pause/whitelist/rollback actions.

Evidence commitments are an optional application extension outside the core.

## 6. API and events

### 6.1 Functions

- `createOrder(tokenAddr,contractor,dueSec,revSec,disSec,feeRecipient,feeBps)` returns orderId, emits OrderCreated then ForfeitPolicySet and starts with E=0.
- `createAndDeposit` appends amount, collects it from B and emits OrderCreated, EscrowDeposited then ForfeitPolicySet.
- See §3 for order operations. Only createAndDeposit and the two depositEscrow overloads are payable. Order IDs and amounts use uint256, durations and anchors uint48, fee rates uint16 and enums uint8.
- `contractorCanSettle(orderId)` returns R, false for an unknown order. `getOrder(orderId)` returns `(client, contractor, tokenAddr, state, dueSec, revSec, escrow, startTime, readyAt, disputeStart, disSec, feeRecipient, feeBps, forfeitPolicy)`.
- `withdrawableOf(tokenAddr,account)` aggregates payout, refund and fee credits. `withdraw(tokenAddr)` collects the caller's balance. `withdrawDonation(tokenAddr,to,amount)` requires governance and a positive amount within donationBalance. Read the two pools via `donationBalance(tokenAddr)` and `lockedForfeitBalance(tokenAddr)`.
- Governance can change the validator through setFeeValidator and nominate a nonzero successor through setGovernance. The successor must acceptGovernance. See §13 for pausing.

- Governance withdrawals reduce only the donation pool for the specified asset. A failed native call or mismatched token outflow reverts the entire transaction. Locked and excess assets remain inaccessible.

> Pending review. The prior Chinese §6.1 requires a nonzero validator. The implementation lets governance set it to zero, disabling new fee-bearing orders. The informative §16.7 does not expressly authorise this. Issue #25 leaves validator permissions unchanged and enforces the fee cap for all recipients.

### 6.2 Events and indexing

Use [INESPEvents](../../CONTRACTS/interfaces/INESPEvents.sol) for indexed fields. Separate chains, deployments, versions and orders. Process confirmed core logs in transaction and log order. Deduplicate by chain, block hash, transaction hash and log index. Reverse orphaned branches on reorganisation.

- Start from OrderCreated. Apply each ContractorSet and ForfeitPolicySet through Accepted. Accepted.escrow is a snapshot.
- Only `EscrowDeposited(orderId,from,amount,newEscrow,via)` counts as funding. The caller is from, via is zero. On increase, the following `AmountAdjusted(orderId,actor,previousAmount,newAmount)` confirms the amounts and buyer grant. On a partial reduction this event identifies the seller and precedes the refund credit.
- ReadyMarked, DisputeRaised, DueExtended and ReviewExtended update stage or timing. Read block timestamps and current windows for R. Expiry emits no independent revocation event.
- Count each positive `BalanceCredited(orderId,to,tokenAddr,amount,kind)` once. Payout=0, Refund=1 and Fee=2. Never deduplicate by order or kind.
- `Settled(orderId,amountToSeller,escrow,actor)` records A and pre-action E, which are equal. SettleActor contains only Client=0, Timeout=1 and Contractor=2. Positive net payout and fee credits precede Settled in that order. Index free and paid completions by whether A is zero, regardless of the fee and net amount.
- `Cancelled(uint256 indexed orderId,address cancelledBy,OrderState previousState,uint256 refund,bool viaDecrease)` records the calling wallet, prior stage, refunded pre-action E and cancellation route. Ordinary cancellation sets viaDecrease=false and reduction to zero sets it to true. If E>0, emit one BalanceCredited(Refund) then one Cancelled. If E=0 emit only Cancelled. Neither route emits AmountAdjusted or Settled. Use refund only to reconcile the credit. Never add it twice.
- `Forfeited(orderId,tokenAddr,amount)` records remaining E, including zero. Route it using the frozen policy. Use transaction call context for the timeout caller.
- BalanceWithdrawn and DonationWithdrawn reduce wallet balances and donation pools respectively, with no second allocation to individual orders.

- `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps)`: emitted on creation, recording the client, initial contractor, timing and fee parameters. The block timestamp is the creation time. The contractor may change only while Initialized; use `getOrder` and ordered `ContractorSet` logs for its current value.
- `ForfeitPolicySet(orderId, policy)`: records the order's effective forfeit policy (`Donate` or `Lock`). Each creation entry emits it once (`policy = Donate`) as the last event of the creating call (after OrderCreated and any EscrowDeposited); every later successful `setForfeitPolicy` call emits it again, also when the value is unchanged. An order can have several; the effective value is the last one before `Accepted`, which equals what `getOrder` reads after acceptance, and none follows `Accepted`. `OrderCreated` fields and meaning are unchanged.
- `ContractorSet(orderId, previousContractor, newContractor)`: all three fields are indexed; successful settings, including unchanged values, emit it. OrderCreated records the creation-time contractor, not necessarily the current one; getOrder and ordered change logs establish the current value, fixed after Accepted.
- `Accepted(orderId, escrow)`: emitted when the order enters Executing via acceptance; confirms current escrow and sets `startTime`.
- `ReadyMarked(orderId, readyAt)`: emitted when the contractor marks readiness, entering Reviewing and persisting `readyAt`.
- `DisputeRaised(orderId, by)`: emitted when entering Disputing, recording the initiator.
- `DueExtended(orderId, oldDueSec, newDueSec, actor)`: emitted when the client extends the performance window (strictly increasing). `actor` MUST equal the order’s client.
- `ReviewExtended(orderId, oldRevSec, newRevSec, actor)`: emitted when the contractor extends the review window (strictly increasing). `actor` MUST equal the order’s contractor.
- `BalanceWithdrawn(to, tokenAddr, amount)`: emitted on successful withdrawals.
- `DonationWithdrawn(tokenAddr, to, amount, actor)`: emitted on a successful donation-pool governance withdrawal; `actor` is the governance caller.
- Governance-only entries (such as `withdrawDonation`) do not accept forwarding or multi-hop calls; the governance address must call them directly (`msg.sender == governance`; if governance is a contract, any call whose `msg.sender` is that contract counts as direct).
- `FeeValidatorUpdated(prev, next)` records validator changes for future orders. Block timestamps supply event times.

- Track governance succession through `GovernanceTransferStarted(prevGovernance,newGovernance)` and `GovernanceTransferred(prevGovernance,newGovernance)`. Track pause changes through `PauseCancelled(actor)`, `PauseExecuted(paused,actor)`, `PauseScheduled(pauseState,eta,actor)`.

### 6.3 Authority

The direct calling wallet (`msg.sender`) acts for itself. Registration, gifts and historical relaying grant no additional authority.

> Pending review. The earlier Chinese §6.3 required ERC-4337 EntryPoint subject resolution. The reference core recognises only the directly calling smart wallet. Issue #25 adds no relay authority.

### 6.4 Read-Only Checks by an Outside Registrar (Informative)
- Scope: an upper-layer protocol (such as Ravenport) that registers an order after the buyer created it directly, or binds the seller's identity before the seller accepts, only reads existing NESP orders; it calls no NESP write entry and relays no funds (two-step flow: CHG-2026-12-08b).
- Order key: `(chainId, NESP contract address, orderId)`. The contract is not upgradeable and has no version getter; versions are told apart by deployment address, and orders on an old deployment finish under the old rules without migration.
- Read entry: `getOrder(orderId)` (§6.1); decode its 14 static fields in ABI order. An unknown `orderId` does not revert and returns an all-zero struct. Because creation sets `client = msg.sender ≠ address(0)` and nothing changes it later, `client == address(0)` holds exactly when the order does not exist (equivalently `orderId == 0 ∨ orderId ≥ nextOrderId`).
- State codes: `OrderState` is ABI-encoded as `uint8`: `Initialized=0, Executing=1, Reviewing=2, Disputing=3, Settled=4, Forfeited=5, Cancelled=6`. `Initialized` means created and not yet accepted; in it `client` may still deposit, and `client` or `contractor` may cancel; `acceptOrder` runs only in this state, by `contractor`, and moves the order to `Executing`. Reading `Initialized` at registration or binding does not guarantee it at acceptance; the accepting transaction checks G.E1 itself.
- Fixed fields: no entry changes `client/tokenAddr/feeRecipient/feeBps` after creation. The client may change contractor in Initialized; it is fixed after acceptance. Use client, not contractor, being zero to detect a missing order. External registrars must read the current contractor; an old identity binding is not current acceptance authority.
- Changeable setting: `forfeitPolicy` is not a fixed field. While the order is `Initialized`, `client` may change it either way through `setForfeitPolicy`; acceptance freezes it (§2.6). A value read at registration or binding is only the value at that time and MUST NOT be kept as a snapshot; the effective value is the last `ForfeitPolicySet` before `Accepted`, or `getOrder` after acceptance. A re-read or simulation before accepting is not an on-chain atomic guarantee.
- Fees: a fee is charged only when `feeRecipient != address(0) ∧ feeBps > 0 ∧ amountToSeller > 0` (INV.14), so `feeRecipient == address(0) ∧ feeBps == 0` is enough to establish a zero fee (and is stricter than the charging condition). The global validator only decides at creation, and only when both fields are non-zero, whether the order may be created; it does not rewrite the fields, and replacing it does not affect existing orders (§6.1 `setFeeValidator`).
- The intermediate states between the two transactions (created but not registered, bound but not accepted, cancelled after registration, and so on) do not change NESP's established state or fund rules; an upper layer's retry or compensation is not a rollback, and the two-step flow is not atomic on chain.

## 7. Observability & SLO (Public Audit)

### 7.1 Metrics (Definition / Unit / Window)
- MET.1 Settlement latency P95 and timeout trigger rate.
- MET.2 Withdrawal failure rate and retry rate.
- MET.3 Stranded balance levels.

> Pending review for #24. The old MET.4 acceptance rate was `#AmountSettled / #DisputeRaised`. Its numerator AmountSettled was retired with signatures. Neither Settled nor AmountAdjusted substitutes for it. Counts by dispute outcome and open cases may be reported separately. No new acceptance rate has been selected. GOV.2 retains its prior definition. Zero baselines, orders reaching both stages and ratios above one after increases need review. Gates and comparisons relying on MET.4, R1–R4 or success rates cannot be declared satisfied on that basis. Version #24 treated a reduction to zero as Settled. Version #25 records it as Cancelled. Keep versions separate. GOV.3 still excludes cancellations, including those during dispute.

- GOV.1 Terminal distribution (Settled / Forfeited / Cancelled).
- GOV.2 `A/E` baseline distribution, measured when entering Reviewing/Disputing.
- MET.5 Transition latency/throughput (non-terminal transitions such as E1/E3/E10).
- GOV.3 Dispute duration distribution: windowed statistics (P50/P95/histogram) of `DisputeRaised → Settled/Forfeited block timestamps` for orders that entered Disputing.

- GOV.4 Donation pool and permanent lock ledger (informative):
  - MET.FP1 Forfeit inflow (system level, not de-duplicated per order): `Σ(Forfeited.amount)` per window by `tokenAddr` and by the order's frozen `forfeitPolicy` (the same order's last `ForfeitPolicySet` before `Accepted`), reported as FP1(Donate) and FP1(Lock).
  - MET.FP2 Donation-pool outflow: `Σ(DonationWithdrawn.amount)` per window by `tokenAddr`.
  - MET.FP3 Donation-pool outstanding: `FP3 = cumulative FP1(Donate) − cumulative FP2`; must match on-chain `donationBalance[tokenAddr]`.
  - MET.FP4 Permanent-lock total: `FP4 = cumulative FP1(Lock)`; must match on-chain `lockedForfeitBalance[tokenAddr]` and never decreases.

#### Donation withdrawal recovery

Compare each DonationWithdrawn amount to the reduction in the corresponding pool. On failure review the recipient, available balance and transfer size. Verify that the locked total remains unchanged.

#### Counting & De-duplication Rules (Semantic Constraints)
- At most once per order: `OrderCreated`, `Accepted`, `ReadyMarked`, `DisputeRaised`, `Settled`, `Forfeited`, `Cancelled`.
- At least once per order: `ForfeitPolicySet` (once at creation, then once per successful change; the last one before `Accepted` is the effective value; do not de-duplicate it per order or keep the first value).
- See §6.2 for repeatable adjustment, deposit and refund events.

#### GOV.1 and GOV.2
Count each terminal state once per order. Report ratios against entry escrow under the versioned baseline. Count forfeits with A=0 and exclude cancellations.

#### Addition: GOV.3 Dispute Duration
- Definition: duration from `the DisputeRaised block timestamp` to terminal `Settled/Forfeited block timestamp`.
- Unit / window: seconds; aggregate via windowed P50/P95/histograms.
- Scope: include Settled and Forfeited; exclude Cancelled.

### 7.2 SLO & Rollback Playbooks
- Predicate: `SLO_T(W) := (forfeit_rate ≤ θ) ∧ (acceptance_rate ≥ β) ∧ (p95_settle ≤ τ)`. Parameters `θ/β/τ` and window `W` are defined in change artefacts (e.g., CHG:SLO-Runbook).
- Actions: breaching the predicate triggers the pause/whitelist/rollback playbook. Exit template: once the predicate holds throughout window `W`, execute the defined stop/exit/rollback steps (default timezone UTC).

#### Analytical Methods (Informative, Non-Normative)
- Monotonicity checks, quantile or rank regression, breakpoint or DiD analysis, and outlier alerts assist investigation and alarms but DO NOT alter contract semantics.

## 8. Versioning & Change Management

### 8.1 Semantic Versioning
- Any change to the state machine, invariants, APIs, or metrics increments at least the minor version. Breaking changes bump the major version.

### 8.2 Historical change records (rules at the time)
- Record impact radius (state machine → interfaces/events → invariants → metric chains), migration/rollback steps, and compatibility windows.
- CHG-2026-12-08 Forfeit policy and donation pool (issue #8):
  - Origin: issue #5 finally kept governance withdrawal of forfeits for protocol operations (closed 2026-12-06). Issue #8 adds, on that baseline, a permanent-lock destination each order can opt into; the user approved implementation on 2026-12-08. The former forfeit pool is renamed the donation pool.
  - Goal: a counterparty can make "do not donate" a condition for accepting an order and gets a queryable commitment that is immutable after creation (§2.6). Not a goal: guaranteeing that no order's forfeit ever returns to the platform. The protocol does not identify affiliated addresses, does not force a global lock, and adds no extra signature or acceptance parameter; the default stays donate.
  - Impact: §2.6 (new `forfeitPolicy` parameter) → §3.3 G.E13 and §3.4 (route by choice) → §4.3 INV.8 (donation pool and permanent lock; the identity adds the locked total and extra assets) → §6.1 (`forfeitPolicy` on the four creation entries; `withdrawForfeit` becomes `withdrawDonation`; `getOrder` gains a last field; two balance views) → §6.2 (new `ForfeitPolicySet`, the last event of each creation entry, so #4's existing order and adjacency `OrderCreated → OrderCreatedFor → EscrowDeposited` are unchanged; `ProtocolFeeWithdrawn` becomes `DonationWithdrawn`; `OrderCreated` and `Forfeited` unchanged) → §7.1 MET.FP1–FP4.
  - Migration and compatibility: ABI-incompatible (creation selectors, the governance withdrawal entry and its event); `getOrder` only appends `forfeitPolicy`, so its first 13 fields decode as before. A consumer that asserted the exact number of core events of a creation call sees one more (`ForfeitPolicySet`, last). The contract is not upgradeable: deploy as a new version; orders on an old version finish under the old rules and are not migrated.
  - Rollback: locked funds that cannot be unlocked are the point of this change, so there is no rollback inside a version; undoing it means replacing it with another new version.
- CHG-2026-12-08b Two-step flow: remove the on-behalf creation entries (issue #9):
  - Origin: on 2026-12-08 the user explicitly approved the two-step flow for implementation (issue #9, with Ravenport issue #25). This decision replaces #4's on-behalf creation requirement; #4's ERC-1271 signed settlement, PR #2's deposit reentrancy guard, the window overflow fix and #8's forfeit policy stay in force.
  - Two-step flow (informative): the buyer creates the order (optionally funding it) directly in NESP from its own wallet, then registers it with the upper-layer protocol; the seller first binds its identity there, then calls `acceptOrder` directly from its own wallet. NESP is unaware of the upper layer; delivery, approval, dispute, settlement, cancellation, extension, timeouts and withdrawal are all called directly under the existing guards. The two transactions leave intermediate states and are not atomic on chain (§6.4).
  - Impact: §2.6 HOW and forfeit policy (on-behalf item removed) → §5.1 (a contract wallet becomes `client` by creating directly) → §5.3 (deposit entries lose `createAndDepositFor`) → §6.1 (`createOrderFor/createAndDepositFor` and the on-behalf-only `client == address(0)` failure removed; two creation entries instead of four) → §6.2 (`OrderCreatedFor` removed; `ForfeitPolicySet` is still the last creation event) → §6.3 (the buyer is the calling wallet, never `tx.origin`; no whitelist, forwarder or accept-on-behalf entry) → new §6.4 (read-only checks by an outside registrar) → §7.1 counting rules → §12.2 → §16.2. Where CHG-2026-12-08 above says "four creation entries", there are two from this change on.
  - Migration and compatibility: ABI-incompatible (two selectors and one event removed). The contract is not upgradeable: deploy as a new version; orders on an old version (on-behalf orders included) finish under the old rules and are not migrated. The same capability is not kept under another name or a new entry.
  - Rollback: restoring on-behalf creation needs a separate change and a new deployment.
- CHG-2026-12-09 Forfeit policy defaults to Donate and can change before acceptance (issue #11):
  - Origin: on 2026-12-09 the user confirmed this and asked for it to be implemented (issue #11). It replaces the "chosen at creation, immutable afterwards" part of CHG-2026-12-08; that change's two accounts (donation pool and permanent lock), withdrawal isolation, four-bucket conservation and separate count of extra assets stay in force. CHG-2026-12-08b's two-step flow and retired on-behalf entries, ERC-1271, the deposit reentrancy guard and the window overflow fix are unchanged.
  - Rule: the creation entries drop the `forfeitPolicy` argument and store `Donate`; the new `setForfeitPolicy(orderId, policy)` lets only `client` switch either way while the order is `Initialized`, funded or not; once the order leaves `Initialized` no entry can change it (§2.6, §3.2 SIA4).
  - Trade-off: `acceptOrder(orderId)` stays as it is, with no expected-value argument, expected-value hash, extra signature, cooling-off period or wrapper entry. The user accepts the ordering between a read and an accept (when the client's change executes before the accept, the accept freezes the changed value) and leaves it to the existing mechanisms: declining, cancelling (G.E2/G.E7) and creating a new order. "Burn" still means the permanent lock: no token burn call, no transfer to the zero address and no new recipient address.
  - Impact: §2.6 (default, change, freeze and limits) → §3.2 SIA4 → §3.3 G.E1 (freeze) → §6.1 (both creation entries lose the argument; new `setForfeitPolicy`; `getOrder` read semantics) → §6.2 (`ForfeitPolicySet` can repeat) → §6.4 (`forfeitPolicy` moves from the fixed fields to a changeable setting) → §7.1 MET.FP1 and counting rules → §12.1, §12.2 → §16.1.
  - Migration and compatibility: ABI-incompatible (both creation entries lose an argument; `setForfeitPolicy` is new). The new creation selectors equal those of the versions before #8 with different semantics, so the ABI MUST be chosen by deployment address and version. Event signatures and the 14 fields of `getOrder` are unchanged. Consumers can no longer assume `forfeitPolicy` never changes after creation, or treat `ForfeitPolicySet` as once per order. The contract is not upgradeable: deploy as a new version; orders on an old version finish under the old rules and are not migrated.
  - Rollback: restoring "chosen at creation, immutable afterwards" needs a separate change and a new deployment.

- CHG-2026-12-10: fund before selecting a contractor (#20)
  - Only SIA5 and ContractorSet are added. Existing nonzero creation, permissionless gifts, refunds to client, acceptance and settlement-signature rules remain. A→B removes A’s current acceptance/contractor-cancellation authority. A→B→A restores that wallet’s authority without invalidating an old unused signature; the original state, parties, nonce, deadline and amount guards still apply.
  - Ordering: reassignment first makes the old wallet’s accept fail; acceptance first makes reassignment fail. Off-chain reads are not atomic. NESP does not enforce upper-layer registration/binding; such protocols must define their own order/wallet authorization semantics instead of assuming an immutable contractor.
  - Funding signal (informative): client may still cancel in Initialized; funds are not an irrevocable commitment. Third parties may deposit, so total escrow is not the client’s personal contribution. Read getOrder at a confirmed block for current escrow and EscrowDeposited.from for cumulative wallet contributions; logs, binding and acceptance do not prove delivery quality.
  - Version and acceptance: deploy a new address; old contracts are not upgraded and the old #13 run finishes unchanged. Cover unassigned ETH/ERC-20 funding/gifts, replacement/clearing/same value, authorization and fund preservation, rejection in later states, both transaction orderings and ordinary/contract-wallet regressions. Repeat the full new-version public timelocks, replay, budget and terminal-state acceptance; do not reuse old receipts.

### 8.3 CHG-2026-12-14 Repricing and dispute settlement (#24 revision 2, historical)

Remove `approveReceipt`, `settleWithSigs`, the settlement signature domain (DOMAIN_SEPARATOR), SETTLEMENT_TYPEHASH, settlement nonces and `AmountSettled`. There is no signature relay or compatibility alias. The topic of Settled is unchanged, but actor=2 used to mean Negotiated and now means Contractor. Select the ABI and log decoder by chain, deployment and version. Use full overload signatures. Explain immediate collection of all new E before the buyer increases it.

Use a separate address for new orders. Old orders finish under their own rules, with no migration of assets, signatures or nonces. Keep [historical TypedData](../../EXAMPLES/settlement_typed_data.json) and [legacy replays](../../TESTS/onchain/archive/3c68703/) separate. To roll back new routing, stop admitting new orders and maintain monitoring, settlement, withdrawals and indexing for each existing version.

### 8.4 CHG-2026-12-15 Checked cancellation and free completion (#25)

- The only cancellation entry is `cancelOrder(uint256 orderId,uint256 expectedE)`. A mismatch reverts with `ErrInvalidAmount`. Both creation entries reject excessive rates with `ErrUnauthorized`. Failed createAndDeposit rolls back creation and funding together. The event topic signature is `Cancelled(uint256,address,uint8,uint256,bool)`. Only orderId is indexed.
- The local #24 snapshot the #24 draft used `cancelOrder(uint256)` and `Cancelled(uint256,address)`. Direct cancellation in dispute was unavailable. Decode a historical reduction to zero as AmountAdjusted → BalanceCredited(Refund) → Settled.FullRefund (actor=3). Exclude it from #25 free completions. Use the signed ABI for the earlier `7b1eb5b` version. Both older implementations checked the cap only with fees enabled. The former zero-recipient exception ended in #25.
- Keep source, ABI, replay and proof records separate by version. The 291 historical assertion locations and any unproved results remain #24 evidence only.

## 9. Bargaining limits (informative)

After 100 drops to 60 and B withdraws 40, S may cancel during dispute or reduce to zero. Only 60 is refunded. From the dispute deadline only forfeiture of 60 remains. Alternatively, if B adds 20 before expiry and S settles 80 at an enabled 5% fee, deposits total 120, refunds 40, net proceeds 76 and fees 4. Two separate orders of 19 at 5% each round to zero fees. Foregone income and buyer losses need not be equal. No equilibrium or automatic execution is guaranteed.

## 10. Effectiveness Criteria & Parameters

> Historical R1–R4 arguments and affected metrics are pending review for #24. These retained criteria are not evidence of acceptance.

### 10.1 Predicate
- `Effectiveness(W) := (R1 ∧ R2 ∧ R3 ∧ R4) ∧ SLO_T(W) ∧ Δ_BASELINE(W) ≥ 0`.

### 10.2 Unified Parameter Table
- `W`: observation window (e.g., 7/14/30 days).
- `θ`: forfeiture-rate ceiling (`forfeit_rate ≤ θ`).
- `β`: acceptance-rate floor (`acceptance_rate ≥ β`).
- `τ`: settlement P95 latency cap (`p95_settle ≤ τ`).
- `f`: weighting function over success/forfeit/p95/acceptance. Record parameters and data sources in CHG artefacts (e.g., CHG:SLO-Runbook or Effective-Params) for versioning.

### 10.3 Evaluation Flow
- Validate `SLO_T(W)` first, then compute `Δ_BASELINE(W)`, and finally confirm evidence for R1–R4.

## 11. Baselines & Applicability

### 11.1 Comparable Metrics (Same Window / Source / Fields)
- `succ = #Settled / (#Settled + #Forfeited + #Cancelled)`.
- `forf = #Forfeited / (#Settled + #Forfeited + #Cancelled)`.
- `p95_settle` per metric definition.
- `acc` per metric definition.
- `Δ_BASELINE(W) = f(succ, forf, p95_settle, acc)_NESP − f(…)_Baseline`.

### 11.2 Selection Guidance

Participants need to monitor declarations and deadlines and accept the possibility of losing the remaining escrow on dispute expiry. External adjudication, budget-only increases after acceptance and signed dispute relays are outside this model.

- Prefer centralised escrow/arbitration (out of scope) when heavy evidence review, strong regulation/KYC, or platform fees and discretion are acceptable.
- Alternatives: atomic swaps or objective conditions → HTLC; high-frequency low-dispute flows → state channels; acceptable voted adjudication → decentralised arbitration (out of scope).

## 12. Engineering & Safety Guardrails

### 12.1 Minimal Engineering Checklist
- Implement the minimal interface, events, and errors defined in Chapter 6.
- Pull/CEI/authorisation/replay controls: zero balances before transfer, enforce `nonReentrant`, perform authorisation checks, and record provenance.
- **Specification requirement** Forfeit destination and donation-pool withdrawal: store `forfeitPolicy = Donate` at creation; `setForfeitPolicy` lets only `client` change it while `Initialized` and moves no funds; on forfeit credit `donationBalance` or `lockedForfeitBalance` by the choice; the donation-pool withdrawal has `onlyGovernance`, CEI with `nonReentrant`, an ETH/ERC-20 balance-delta check, and only decreases `donationBalance`; `lockedForfeitBalance` has no decreasing path; failures use custom errors (such as `ErrUnauthorized/ErrInsufficientDonation`).
  - Implementation difference ([specification §7](../zh/spec-full.md)). For ETH the core checks that `call{value: amount}` succeeds. For ERC-20 it verifies that its own balance falls by amount. The reference core omits the explicit ETH balance comparison required above. External reconciliation under §4.3 cannot substitute for it. Permission and pool-limit failures use custom errors. A failed ETH call returns `Error("ETH transfer failed")`.
- Non-standard assets: handle through adapter layers and whitelists; abnormal asset flows MUST fail explicitly.

### 12.2 Testing & Verification (Representative)

Follow the [trace matrix](../zh/spec-full.md). Cover both assets, checked cancellation during dispute, reductions to zero, free completion, the fee cap, per-order rounding, pause, assignment, third-party gifts, ordering, one second before, at and after each deadline, extensions, successive and alternating adjustments, withdrawal before settlement or forfeiture, zero amounts and the full fee rate. Check old and new replays separately.

- Direct creation (CHG-2026-12-08b): when an EOA or a contract wallet calls `createOrder/createAndDeposit`, the order's `client` is the calling wallet and the calling wallet pays the escrow; `contractor == client` reverts; a third party holds no subject-guarded permission and cancellation/settlement refunds go to `client`; events in order `OrderCreated → ForfeitPolicySet` and `OrderCreated → EscrowDeposited → ForfeitPolicySet`; the contract ABI has no `createOrderFor/createAndDepositFor/OrderCreatedFor`; the §6.4 read checks (an unknown order reads `client == address(0)`, the state codes, the fee fields) hold.
- Deposits and donation-pool withdrawals: an ordinary deposit to an unknown order reverts `ErrOrderNotFound`; reentering a deposit entry from a token callback is rejected; `withdrawDonation` reverts as a whole when the ERC-20 balance delta differs from `amount`.
- Forfeit destination (CHG-2026-12-08, CHG-2026-12-09): both creation entries (ETH and ERC-20) store `Donate` and the calls carry no policy argument; `client` can switch either way while `Initialized`, funded or not; other wallets, `contractor`, governance and unknown orders cannot change it; acceptance, cancellation and every state other than `Initialized` reject a change; acceptance freezes the value current at execution, and when the client's change executes before the accept the accept still succeeds and freezes the changed value, which is not a failure; escrow, user withdrawable balances, the donation pool, the locked total and the contract's asset balances do not change across a change; `Default` and out-of-range values revert; `timeoutForfeit` has the same guards and instant for both choices; donated funds only enter the donation pool and locked funds only the lock account, neither enters a user balance; a second forfeit reverts; no mixing across orders or assets; with donate 100 and lock 200 in one asset the donation pool pays out at most 100, after which the contract still holds 200 that no entry point can take out; directly transferred assets do not enter the donation pool; ETH and ERC-20 both covered; settlement, refunds, cancellation, and timeout conditions do not depend on the choice.

## 13. Phased Opening & Governance

- Three penetration tiers (low/medium/high) determine monitoring focus, threshold parameters (W/θ/β/τ), and opening actions.
- Bridge or operational measures (quotas, clearing, buffers, circuit breakers) run at the application layer without modifying the core.
- Track parameters and changes via versioned records of windows/thresholds/weights and baseline data sources. Provide change tickets and rollback playbooks.

### 13.1 Restricted pause (optional)

When using the restricted pause, retain multisignature governance, a timelock and two-step transfer. Every action requires event traceability. Disclose pause scope and permissions. Multisignature control belongs at the governance address.

Governance may schedulePause to pause or resume. After one day anyone may executePause. Governance may cancelPause before execution. Pausing only blocks creation and funding. Governance cannot adjudicate orders or unlock forfeits.

## 14. Risks & Residuals

- Behavioural externalities: sabotage, strategic oscillation, or failed negotiation leading to forfeiture-heavy periods.
- Technical & operational: MEV/order manipulation, non-standard asset precision or fees, spoofed authorisation on sponsorship paths.
- Mitigation & rollback: enforce guardrails (authorisation, freezes, windows), define SLO thresholds with pause/whitelist/rollback actions, and maintain auditability and reproducibility.

Review may begin early. With no declaration of delivery, B cannot dispute or cancel during open execution. Expiry still requires action. Disputing cannot revoke an increase.

## 15. Operational & Baseline Artefact Binding (Mandatory in CHG)

- Effective-Params: `{ W, θ, β, τ, f, version, updated_at }`.
- Baseline-Data: `{ source, fields_map, window = W, version }`.
- SLO-Runbook: `{ thresholds_ref, runbook_uri, rollback_steps, contacts }`.

## 16. Appendices

### 16.1 Glossary & Symbols (Selection)
- `E` escrow amount; `A` settlement amount; `V` buyer value; `C` seller cost.
- `D_due/D_rev/D_dis` performance/review/dispute windows; `startTime/readyAt/disputeStart` anchors.
- `forfeitPolicy` forfeit destination (`Donate` default / `Lock`; only `client` can change it through `setForfeitPolicy` while `Initialized`; frozen at acceptance); `DonationPool` donation pool (`donationBalance`, withdrawn only by governance through `withdrawDonation`, for protocol operations by default, other uses need a community mandate); permanent lock (`lockedForfeitBalance`, only grows, no outflow).

### 16.2 Metric & Event Catalogue (Summary)
- Events: `OrderCreated`, `EscrowDeposited`, `ForfeitPolicySet`, `Accepted`, `DisputeRaised`, `Settled`, `AmountAdjusted`, `Forfeited`, `Cancelled`, `Balance{Credited,Withdrawn}`, `DonationWithdrawn`.

### 16.3 Historical research (informative)

See [the Chinese bargaining notes](../zh/game-theory.md) and `git show 7b1eb5b:SPEC/en/whitepaper.md` for the earlier R1–R4 and equilibrium arguments in Sections 9 and 16.3. Their assumptions changed with #24.

### 16.4 Traceability

See [specification §12](../zh/spec-full.md) for the transition and observation matrix.

### 16.5 Goals and clauses

Sections 1.1–1.2 cover neutrality and arbitration, Sections 2–4 cover time and allocation, Sections 5–6 cover replay and authority, and Sections 7, 10, 13 and 15 cover operational governance.

### 16.6 Optional asset policy

`IAssetPolicy.isSupported(address token)` is a read-only boolean with no external state changes. The example setAssetPolicy setter and AssetPolicyUpdated event are optional, outside the core. A zero policy disables this check. Section 2.8 constrains its use.

### 16.7 Fee validator

`IFeeValidator.validate(address feeRecipient,uint16 feeBps)` is read-only. A false result rejects creation when both fee parameters are nonzero. A validator change affects only future creation. See §6.1 for the outstanding discrepancy about setting a zero validator.

## Copyright & Licensing
- For optional settlement fees see INV.14. This whitepaper follows the licence terms in `LICENSES/CC0.txt`.
