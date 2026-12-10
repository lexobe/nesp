# A2A No-Arbitration Escrow Settlement Protocol (NESP) Whitepaper
Subtitle: Trust-Minimised · Timed Disputes · Symmetric Forfeiture Deterrence · Zero Protocol Fees

## Edition Notes
- This whitepaper is a self-contained, reproducible document. All definitions, criteria, and metrics are scoped inside the text without relying on external references.
- The whitepaper is the single source of normative semantics. It contains the complete rule set, interfaces, and metric definitions.

## 1. Abstract
As the internet evolved, permissionless creation, publication, and exchange proved essential for sustained growth. Yet unconstrained freedom can slide into a “bad money drives out good” wilderness. To avoid falling from freedom into disorder, an agent-to-agent (A2A) settlement substrate must stay neutral, arbitration-free, and self-reinforcing. “No arbitration” means the settlement core refuses discretionary judgement and centralised outcomes while committing to zero protocol fees. “Self-reinforcing cooperation” means rational participants find collaboration and compromise to be their dominant strategy; the game is designed so that delay, extortion, and deceit yield no marginal benefit—or even incur losses.

NESP delivers precisely that substrate: **negotiate off-chain, enforce on-chain. Symmetric forfeiture acts as the deterrent that pushes parties toward maximum cooperation, and the zero-fee pledge keeps the protocol neutral and sustainable.**

### 0.1 Core Flow (Quick Guide, Non-Normative)
- Step 1 Escrow: the buyer deposits the payable amount into escrow (E).
- Step 2 Delivery: the seller accepts the order and completes the work or ships the goods.
- Step 3 Approval & Full Payout (no dispute): the buyer approves the delivery and the protocol releases the entire escrow (E) to the seller.
- Step 4 Raise Dispute (optional): either party raises a dispute within the configured window.
- Step 5 Negotiated Settlement: during the dispute window the parties agree on a settlement amount A (A ≤ E); the contract pays A to the seller and refunds the remainder to the buyer.
- Step 6 Timeout Deterrence: if no agreement is reached by the deadline, the entire escrow is forfeited symmetrically (neither party gets it). Where the forfeited funds go follows the order's forfeit policy: `Donate` at creation, changeable by the buyer before the seller accepts, and frozen from acceptance on. Donated funds go to the DonationPool, which the governance module may withdraw for protocol operations; any other use requires a community mandate. If the frozen choice is not to donate, the funds stay locked in the contract forever and nobody, governance included, can withdraw them. See §2.6, §4.3 INV.8 and the governance interface in Chapter 6.

Note: This subsection is a reading aid. Chapters 3–6 (state machine, invariants, security, interfaces, and events) are normative. Anchor hints in this overview are non-normative.

## 1. Principles (Design Principles)

### 1.1 Minimal Enshrinement
- Constraint: the settlement core must avoid discretion and value judgements. It MUST NOT enshrine arbitration, voting, or restaking dependencies. The chain stores only the verifiable minimum: order state, monetary amounts (A ≤ E, E is non-decreasing), verifiable triggers, and consistent time windows.
- Boundary: identity, reputation, allocation, or mission-specific logic belongs to the application layer. When used, account abstraction / trusted relays (AA/2771/4337) act purely as call channels—they cannot alter monetary or timing semantics.
- Prohibited: embedding “who is right” logic on-chain, deducting protocol-level fees, or using governance votes to determine settlement outcomes.

### 1.2 Credible Neutrality
- Constraint: deterministic windows, symmetric rules, and open events allow anyone to replay history for audit.
- Evidence: publicly consistent monetary/time semantics and minimal event fields make results verifiable even for non-trusting observers.

### 1.3 Zero Protocol Fees
- Constraint: the settlement contract MUST NOT deduct any protocol fee from escrow E or settlement A. Participants only pay network gas.
- Evidence: zero-fee violations MUST remain at zero; any detected deduction MUST revert.
- Disclosure: external fees (wallet relays, batching, bridge spreads, routing premiums) may be disclosed but sit outside protocol semantics.

### 1.4 Verifiable & Replayable
- Minimal evidence set:
  - Signature commitments use structured signatures (EIP-712/EIP-1271). The domain MUST include {orderId, tokenAddr, amount, chainId, nonce, deadline} to prevent cross-order / cross-chain replay; wrong domain, wrong contract, or expired deadline MUST revert.
  - Monetary invariants: E is non-decreasing, A ≤ E.
  - Trigger families: define verifiable “cannot reach agreement” signals. Timeout is normative; inconsistent signatures, minimum verifiability failures, or handshake breakdowns are informative additions.
  - Clocks & windows: unified time semantics and expiry judgements so any third party can replay execution paths.

### 1.5 Alignment with the A2A Lifecycle
- Principle: settlement adapts to the messaging semantics of the A2A workflow without reshaping them. Provide a clear mapping from application messages to settlement actions, and from settlement events back to threads or conversations.
- Call paths: direct calls and gas-sponsored or relayed calls must record provenance (`via`) for auditability. Call channels MUST NOT modify settlement semantics.

### 1.6 Phased Opening with Guardrails
- Thresholds: the unified parameter set {W, θ, β, τ} governs acceptance checks and operational gates (windows, forfeiture ceiling, acceptance floor, settlement P95 cap) with explicit versioning.
- Actions: quotas, clearing cycles, buffers, and circuit breakers execute at the application layer; the core contract remains unchanged.
- Goal: maintain determinism, reproducibility, traceability, and rollback capability as adoption grows, preventing a slide back to discretionary control.

## 2. Model & Notation (A ≤ E Semantics)

### 2.1 Participants & Information Structure
- Participants: Client (buyer) and Contractor (seller).
- Public information: order state, timestamps, escrow value E, events, and logs.
- Private information: V (buyer value), C (seller cost), subjective quality signals.

### 2.2 Time & Timers
- Absolute anchors: `startTime`, `readyAt`, `disputeStart`—set once and never rewound.
- Relative windows: `D_due`, `D_rev`, `D_dis` (seconds). `D_due` and `D_rev` may extend monotonically; `D_dis` is fixed once set.

### 2.3 Amounts & Units
- `E` (escrow amount): non-decreasing and only increased through `depositEscrow`.
- `A` (settlement amount actually released): constrained by `0 ≤ A ≤ E` measured at settlement time.
- Units: monetary values use the smallest unit of the asset; time uses `block.timestamp` (seconds).

### 2.4 Terms & Symbols (Informative)
- `V`: buyer value; `C`: seller cost.
- `κ(t)`: availability/state coefficient (Executing ∈ [0,1]; Reviewing/Disputing = 1).
- `R(t)` / `I(t)`: seller opportunity return / buyer sunk cost.

### 2.5 Assets & Tokens
- `tokenAddr` identifies the asset (ERC-20 or a sentinel for native ETH).
- ETH: deposit entry points are `payable` and MUST satisfy `msg.value == amount`; withdrawals use `call` and are `nonReentrant`.
- ERC-20: `msg.value == 0`; use SafeERC20 `transferFrom` and credit only upon success.
- Recommendation: support a WETH adapter layer as an engineering choice, but the normative spec MUST support native ETH.

### 2.6 Parameter Negotiation & Bounds (Normative)
- Negotiation scope & timing: `E`, `D_due`, `D_rev`, `D_dis` are agreed per order between Client and Contractor. Implementations MUST persist them at order creation/acceptance.
- Defaults: if `dueSec/revSec/disSec` are passed as 0, use protocol defaults `D_due = 1d = 86_400s`, `D_rev = 1d = 86_400s`, `D_dis = 7d = 604_800s`; store and emit the effective values.
- Mutation rules: `E` may only increase; `D_due/D_rev` may extend monotonically before a dispute; `D_dis` is immutable once set.
- Finiteness: all three MUST be finite and greater than zero. To resist chain reorgs, enforce `D_dis ≥ 2 · T_reorg` (deployment-specific estimate). Deadlines `startTime + D_due`, `readyAt + D_rev` and `disputeStart + D_dis` MUST be computed as exact integer sums. For any anchor and window value their storage types allow, the computation MUST NOT overflow, revert or truncate, and the §3.3 guards apply as written.
- Contractor (normative, #20): both creation entries allow `contractor = address(0)` (unassigned), with ETH/ERC-20 funding still allowed. A nonzero contractor MUST NOT equal client. Only the existing order’s client may select, replace or clear it with `setContractor` while Initialized, funded or not; the same value is allowed. Leaving Initialized fixes the contractor. No funds, other order fields or signature nonces change; no assignment round is introduced.
- Forfeit policy `forfeitPolicy` (normative): every order holds one forfeit destination, `Donate` (agree to donate) or `Lock` (do not donate, lock forever). It only decides where the escrow goes after a G.E13 timeout forfeit (§4.3 INV.8). It does not change settlement, refunds, cancellation, signed settlement, deposits, or any timeout condition.
  - Default: the two creation entries take no policy argument and MUST store `Donate`. Creating an order only sets the rule; it moves no funds into the donation pool or the lock account.
  - Change: while the order is `Initialized`, `client` can switch it between `Donate` and `Lock` through `setForfeitPolicy(orderId, policy)` (§3.2 SIA4), in either direction, any number of times, funded or not. The persisted field only holds `Donate` or `Lock`.
  - Freeze: once the order leaves `Initialized` (`acceptOrder` to Executing, or `cancelOrder` to Cancelled), no entry point (governance included) MAY change it. `acceptOrder` freezes the value on chain when it executes, and `timeoutForfeit` routes by the frozen value. The state guard alone implements the freeze; there is no freeze flag, version number or metadata.
  - Observability: `getOrder` returns the current value; `ForfeitPolicySet(orderId, policy)` records the value at creation and on every successful change (§6.2).
  - Use and limits (informative): a counterparty can make "do not donate" a condition for accepting an order, for example by asking `client` to set `Lock` before accepting when the other side is the platform or an affiliate. If the order is then forfeited, the locked funds stay in the contract forever and the platform cannot recover them through a governance withdrawal. `acceptOrder(orderId)` carries no expected value, so the contractor's reads before accepting (a CLI re-read or a simulation included) are not atomic with the accepting transaction. If the client's change executes before the accept, the accept still succeeds and freezes the changed value; any change after the accept reverts. This ordering is allowed: the protocol adds no accept argument, expected-value check, extra signature or cooling-off period for it (CHG-2026-12-09). The contractor confirms the frozen value with `getOrder` after accepting, or from the last `ForfeitPolicySet` before `Accepted`. A contractor that does not accept the value uses the existing exits: decline or cancel before accepting (G.E2), cancel unilaterally in Executing after accepting (G.E7, full refund to `client`), or ask for a new order. The protocol does not identify affiliated addresses and does not force any order to choose `Lock`.
- Timer zero-value convention: only creation entry points may take 0 as “use default” (`dueSec/revSec/disSec`); persisted fields and other entry points MUST NOT hold zero, and `setForfeitPolicy` with `policy = Default(0)` MUST `revert`.

### 2.7 “Cannot Reach Agreement” Triggers (Normative & Informative)
- Normative trigger (sole): timeout expiry. WHEN `state = Disputing` AND `now ≥ disputeStart + D_dis`, `timeoutForfeit` MAY advance the state to `Forfeited`.
- Informative / optional triggers (non-normative): missing or conflicting signatures, minimum verifiability failures, handshake breakdowns, etc. These support product diagnostics or external governance, but DO NOT enter contract guards or state transitions. Strong warning: informative triggers are for analysis only.

## 3. State Machine & Guards

### 3.1 Allowed Transitions (No Others)
- E1 `Initialized -acceptOrder-> Executing` (actor: contractor).
- E2 `Initialized -cancelOrder-> Cancelled` (actor: client or contractor).
- E3 `Executing -markReady-> Reviewing` (actor: contractor).
- E4 `Executing -approveReceipt-> Settled` (actor: client).
- E5 `Executing -raiseDispute-> Disputing` (actor: client or contractor).
- E6 `Executing -cancelOrder-> Cancelled` (actor: client).
- E7 `Executing -cancelOrder-> Cancelled` (actor: contractor).
- E8 `Reviewing -approveReceipt-> Settled` (actor: client).
- E9 `Reviewing -timeoutSettle-> Settled` (actor: anyone).
- E10 `Reviewing -raiseDispute-> Disputing` (actor: client or contractor).
- E11 `Reviewing -cancelOrder-> Cancelled` (actor: contractor).
- E12 `Disputing -settleWithSigs-> Settled` (actor: counterparty—client or contractor).
- E13 `Disputing -timeoutForfeit-> Forfeited` (actor: anyone).

### 3.2 State-Invariant Actions (SIA)
- SIA1 `extendDue(orderId, newDueSec)` (client only) requires `newDueSec > current D_due` (strict extension).
- SIA2 `extendReview(orderId, newRevSec)` (contractor only) requires `newRevSec > current D_rev` (strict extension).
- SIA3 `depositEscrow(orderId, amount)` (`payable`) requires `amount > 0` and credits `escrow += amount`. Caller may be any address:
  - If the deployment configures trusted paths (e.g., 2771/4337), resolve the business subject `subject` accordingly and ensure `subject == client`, otherwise revert with `ErrUnauthorized`.
  - Other addresses count as unconditional gifts and bear the forfeiture risk; rights and obligations of the order do not change. The caller must provide or approve the assets as appropriate.
- Guard order: if `state ∈ {Disputing}` → `ErrFrozen`; if `state ∈ {Settled, Forfeited, Cancelled}` → `ErrInvalidState`; otherwise proceed to monetary/asset checks.
- Asset semantics: for ETH orders, require `msg.value == amount`; for ERC-20 orders, require `msg.value == 0`, set `payer ≡ subject`, and credit only after `SafeERC20.transferFrom(payer, address(this), amount)` succeeds. On trusted paths `payer = client`; on gifts the caller is the payer and must have prior approval.
- Applicability: SIA3 is allowed while the order is `Initialized`, `Executing`, or `Reviewing`. Deposits are forbidden in `Disputing` or any terminal state.
- Unknown order: depositing to an `orderId` that was never created MUST revert (suggested error: `ErrOrderNotFound`).
- SIA4 `setForfeitPolicy(orderId, policy)` (client only) requires `state = Initialized` and `policy ∈ {Donate, Lock}`. Effects: `forfeitPolicy = policy` and emit `ForfeitPolicySet(orderId, policy)`, also when the value is unchanged. It changes no `escrow`, user withdrawable balance, `donationBalance`, `lockedForfeitBalance` or asset balance and transfers nothing out. The restricted pause, which only blocks new orders and deposits, does not block it. Failures, checked in this order: `state != Initialized` reverts `ErrInvalidState`; `subject != client` (an unknown order included) reverts `ErrUnauthorized`; `policy = Default(0)` reverts `ErrInvalidState`; an out-of-range value reverts.

- SIA5 `setContractor(orderId, newContractor)` (#20): only the existing order’s client, only Initialized; zero means unassigned and a nonzero wallet must differ from client. It changes only contractor and emits `ContractorSet(orderId, previousContractor, newContractor)`, also for the same value. There is no transfer and no change to escrow, other fields, balances, pools or signature nonces. It is nonReentrant and the restricted pause does not block it. Failures in order: missing client → ErrOrderNotFound; later state → ErrInvalidState; other caller → ErrUnauthorized; selected client → ErrSelfDealing.

### 3.3 Guards & Side Effects
- Parameter persistence: persist `D_due/D_rev/D_dis` at order creation/acceptance. Do not rely on implicit defaults.
- One-time anchors: `startTime/readyAt/disputeStart` transition only from unset → set once.
- Resolved subject: direct call ⇒ `subject = msg.sender` (`via = address(0)`). When a deployment supports trusted forwarding, it MUST define `subject` per the chosen scheme (e.g., 2771 ⇒ `_msgSender()`, 4337 ⇒ `userOp.sender`).
- Subject constraints (MUST):
  - `markReady`, `extendReview`: `subject == contractor`.
  - `approveReceipt`, `extendDue`, `setForfeitPolicy`, `setContractor`: `subject == client`.
  - `raiseDispute`, `settleWithSigs`: `subject ∈ {client, contractor}`.
  - `cancelOrder`: enforce `subject == client` for G.E6, `subject == contractor` for G.E7/G.E11.
  - `timeoutSettle`, `timeoutForfeit`: any address may call.
  - G.E12: `settleWithSigs` requires `state = Disputing`, `amountToSeller ≤ E`, and valid EIP-712/1271 signatures, nonce, and deadline.
- G.E1: `acceptOrder` only in `state = Initialized`; resolved subject MUST equal the order’s `contractor` or revert `ErrUnauthorized`. Side effect: `startTime = now`, and the order's current `forfeitPolicy` is frozen from then on (§2.6). It takes and checks no expected policy. The contractor MUST be nonzero and current at execution, and becomes fixed on success.
- G.E3: `markReady` only when `now < startTime + D_due`; side effect: `readyAt = now` and start `D_rev`.
- G.E4/E8: `approveReceipt` applies only to `state ∈ {Executing, Reviewing}`.
- G.E9: `timeoutSettle` only when `state = Reviewing` AND `now ≥ readyAt + D_rev`.
- G.E5/E10: `raiseDispute` may be invoked in Executing/Reviewing; side effect: `disputeStart = now`. Once in Disputing, escrow E is frozen and any deposit MUST revert (`ErrFrozen`).
- G.E11: contractor `cancelOrder` only when `state = Reviewing`.
- G.E13: `timeoutForfeit` only when `state = Disputing` AND `now ≥ disputeStart + D_dis`. Effects: transition to Forfeited and clear the order's `escrow`; the full former escrow goes to exactly one place, chosen by the order's `forfeitPolicy` (§4.3 INV.8): `Donate` adds it to the donation pool (`donationBalance[tokenAddr]`), `Lock` adds it to the permanent lock (`lockedForfeitBalance[tokenAddr]`). Nothing is credited to any user balance and nothing is transferred out. Condition, subject and failure are the same for both choices.
- G.E6: client `cancelOrder` only when `readyAt` is unset AND `now ≥ startTime + D_due`.
- G.E7: contractor `cancelOrder` is permitted (no further guards).

### 3.4 Terminal Constraints
- `Settled`, `Forfeited`, and `Cancelled` are absorbing states. Once reached, further state changes or monetary adjustments are forbidden. Only withdrawal entry points may read and claim already credited balances.
- Forfeited: the full former `escrow` goes to `donationBalance[tokenAddr]` (donate) or `lockedForfeitBalance[tokenAddr]` (permanent lock), by the order's `forfeitPolicy`; it is never credited to a user balance.

## 4. Settlement & Invariants (Pull Semantics)

### 4.1 Monetary Calculations
- INV.1 Full settlement: `amountToSeller = escrow` (approve/timeout paths).
- INV.2 Negotiated settlement: `amountToSeller = A` with `0 ≤ A ≤ escrow` (signature path).
- INV.3 Refund: `refundToBuyer = escrow − amountToSeller` when `A < escrow`.

### 4.2 Fund Safety
- INV.4 Single credit: each order credits payout/refund into aggregate balances at most once (single_credit) to avoid double-counting withdrawable amounts.
- INV.5 Idempotent withdrawal: read and zero the credited balance before transfer; repeated calls observe zero and have no side effects.
- INV.6 Timeout precedence: entry points MUST prioritise `timeout*` operations when overdue to block delay attacks.
  - Audit criterion: if an entry runs while timeout conditions hold (e.g., `now ≥ readyAt + D_rev` or `now ≥ disputeStart + D_dis`), it MUST yield the relevant timeout result or revert with an expiry error. Failing to do so violates this invariant.
- INV.7 Asset reconciliation: combine SafeERC20 with balance delta checks. If non-standard tokens (fee-on-transfer, rebase, freezing) cannot satisfy `post - pre == amount`, revert with `ErrAssetUnsupported`.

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

### 4.3 Fund Destination & Compatibility
- INV.8 Forfeit destination: donation pool and permanent lock (normative):
  - Path: on Forfeited, `escrow` goes, by the order's `forfeitPolicy` (§2.6), to one of two in-contract logical accounts kept per `tokenAddr`: `Donate → donation pool donationBalance[tokenAddr]`, `Lock → permanent lock lockedForfeitBalance[tokenAddr]`. The split happens at forfeit time; locked funds never pass through the donation pool. Both stay in the contract balance.
  - Donation pool outflow (sole): with governance authorisation (protocol operations, or another use approved by a community mandate), the governance module MAY transfer donation-pool assets out through `withdrawDonation` (Chapter 6); one withdrawal MUST NOT exceed the current `donationBalance[tokenAddr]`.
  - Permanent lock (MUST): `lockedForfeitBalance[tokenAddr]` only grows. User withdrawals, donation-pool withdrawals and every other entry point cannot withdraw, unlock or reclassify locked funds; neither can governance. The lock MUST NOT be implemented as a transfer to the zero address or a token burn call, and no burn entry may be added for it.
  - Bookkeeping: on Forfeited, increase `donationBalance` or `lockedForfeitBalance` (one of them) by `tokenAddr` and amount; a donation-pool withdrawal decreases `donationBalance` accordingly; both MUST stay ≥ 0.
  - Separation: a donation-pool withdrawal does not touch any order's `owed/refund` or aggregated withdrawable balances and emits no `Balance{Credited,Withdrawn}`.
  - Identity, per `tokenAddr`: `contract asset balance = Σ escrow of non-terminal orders + Σ aggregated user withdrawable balances + donationBalance + lockedForfeitBalance + extra assets`. "Non-terminal" means `state ∈ {Initialized, Executing, Reviewing, Disputing}`. "Extra assets" are assets that entered the contract without a creation or deposit entry (plain transfers, ETH received by `receive`, forced transfers); they belong to no order, user, donation pool or lock account, no entry point can withdraw them, they are reconciled separately, and they MUST NOT be treated as a withdrawable donation.
- INV.9 Ratio settlement (optional): `amountToSeller = floor(escrow * num / den)` with the remainder refunded to the buyer. Implementations MUST use safe “mulDiv down” or equivalent overflow-safe logic; any overflow/underflow MUST revert. No rounding up or precision adjustments.
- INV.10 Pull semantics: state changes only credit claimable balances (`balance[token][addr]`). Actual transfers occur solely via `withdraw(token)`. State-changing entry points MUST NOT transfer value inline.
- INV.11 One-shot anchors: once `startTime/readyAt/disputeStart` are set, they MUST NOT be modified or rewound.
- INV.12 Timer rules: `D_due/D_rev` may extend monotonically (before entering Disputing); `D_dis` is fixed and inextensible.
- INV.13 Unique mechanisms: non-dispute paths always settle the full escrow; dispute paths settle via signed amounts. Monetary semantics always respect `A ≤ E`; the contract records only escrow and settlement figures.
- INV.14 Zero-fee identity: every settlement/forfeiture satisfies `escrow_before = amountToSeller + refundToBuyer` (or equals the forfeited amount). Any violation MUST revert with `ErrFeeForbidden`.

#### Audit Tips (Informative)
- HOW (≤3):
  1) For forfeiture paths, group by `tokenAddr` and the order's `forfeitPolicy`, and verify "`donationBalance` delta = Σ(Forfeited.amount, Donate)" and "`lockedForfeitBalance` delta = Σ(Forfeited.amount, Lock)", with the order's `escrow` cleared and no later `BalanceCredited/BalanceWithdrawn` outflow for that order. For donation-pool withdrawals, verify "`donationBalance` decrease == amount actually sent" with no user-balance outflow event.
  2) Confirm per-order `owed/refund` fields clear to zero.
  3) Apply identical balance + event checks for ETH and ERC-20.
- WHAT: donated funds stay in the contract and the donation-pool governance withdrawal is their only outflow (Chapter 6 governance interface); locked funds stay in the contract forever with no outflow at all; no other external distribution or burn is allowed.

## 5. Security & Threat Model

### 5.1 Signatures & Replay
- Use EIP-712/EIP-1271. The domain MUST include `{chainId, contract, orderId, tokenAddr, amountToSeller (=A), proposer, acceptor, nonce, deadline}`.
- Enforce `amountToSeller ≤ E`; the `nonce` scope is at least `{orderId, signer}` and consumes once; `deadline` evaluates against `block.timestamp`.
- Signature check (MUST): if the signer address has code, verify with ERC-1271 `isValidSignature(digest, signature)` (`staticcall`); the signature is valid only if it returns the magic value `0x1626ba7e`. A revert, any other return value, or short return data counts as invalid. If the signer has no code, verify by ECDSA recovery and MUST reject malleable (high-`s`) signatures. A signer with code gets no ECDSA fallback. An invalid signature MUST revert (`ErrBadSig`).
- Contract signatures are revocable: the result at `settleWithSigs` execution counts. (Informative) Contract wallets can therefore sign negotiated settlements, including a wallet that became `client` by calling a creation entry directly; an EIP-7702 delegated account has code, so its delegate must implement ERC-1271.
- Prevent cross-order, cross-contract, and cross-chain replay.

(Informative) EIP-712 TypedData sample (excerpt)
```
{
  "types": {
    "EIP712Domain": [
      {"name":"name","type":"string"},
      {"name":"version","type":"string"},
      {"name":"chainId","type":"uint256"},
      {"name":"verifyingContract","type":"address"}
    ],
    "Settlement": [
      {"name":"orderId","type":"uint256"},
      {"name":"tokenAddr","type":"address"},
      {"name":"amountToSeller","type":"uint256"},
      {"name":"proposer","type":"address"},
      {"name":"acceptor","type":"address"},
      {"name":"nonce","type":"uint256"},
      {"name":"deadline","type":"uint256"}
    ]
  },
  "primaryType": "Settlement",
  "domain": {
    "name": "NESP",
    "version": "1",
    "chainId": 1,
    "verifyingContract": "0x0000000000000000000000000000000000000000"
  },
  "message": {
    "orderId": 1,
    "tokenAddr": "0x0000000000000000000000000000000000000000",
    "amountToSeller": 1000000,
    "proposer": "0x0000000000000000000000000000000000000001",
    "acceptor": "0x0000000000000000000000000000000000000002",
    "nonce": 7,
    "deadline": 1924992000
  }
}
```

### 5.2 Error Mapping (Unified)
- `ErrInvalidState`, `ErrExpired`, `ErrBadSig`, `ErrOverEscrow`, `ErrFrozen`, `ErrFeeForbidden`, `ErrAssetUnsupported`, `ErrReplay`, `ErrUnauthorized`, `ErrOrderNotFound`.

### 5.3 Call Order & Reentrancy
- Withdrawals (including donation-pool governance withdrawals) and the deposit entries (`depositEscrow/createAndDeposit`, whose ERC-20 pull calls the external token) are `nonReentrant` and follow the checks-effects-interactions (CEI) pattern. Timeout entry points run before other actions when overdue. Withdrawals use `call` and MUST check return values.
- CEI scope (normative): apart from withdrawal and ERC-20 `transferFrom`, all state-changing entry points MUST NOT transfer value to or call untrusted contracts inline. Every entry point obeys “validate → mutate → interact”.

### 5.4 Time Bounds & Residual Risks
- Use a unified block timestamp. `D_due/D_rev` may only extend monotonically; `D_dis` stays fixed.
- Residual risk: a destructive adversary may push forfeiture-driven externalities. Mitigate with social-layer qualification, reputation, audits, and operational guardrails.
  - Observation → action binding: when anomalies emerge (e.g., soaring forfeiture rate, collapsing acceptance rate), apply §7.2 `SLO_T(W)` and follow the CHG:SLO-Runbook for pause/whitelist/rollback actions.

## 6. API & Events (Minimal Sufficient Set)

### 6.1 Functions (Minimal Set)
- `createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps) -> orderId`: creates an order whose `client` is the caller (`subject`), fixes the asset and timer anchors and the fee parameters, and stores the default forfeit policy `Donate` (§2.6). Emits `OrderCreated`, then `ForfeitPolicySet(orderId, Donate)`. Zero contractor means unassigned; a nonzero wallet may still be named directly.
- `createAndDeposit(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps, amount)` (payable): creates an order and immediately deposits `amount`. For ETH require `msg.value == amount`; for ERC-20 perform `SafeERC20.safeTransferFrom(subject, this, amount)`. The forfeit policy is likewise `Donate`. Emits, in order, `OrderCreated`, `EscrowDeposited`, `ForfeitPolicySet(orderId, Donate)`.
  - Note (informative): both creation selectors equal those of the same-named entries before #8, with different semantics. Choose the ABI by deployment address and version; equal selectors do not mean equal semantics (CHG-2026-12-09).
  - Failure (both creation entries): `contractor == client` MUST revert (suggested error: `ErrSelfDealing`).
  - These are the only two creation entries; the core offers no entry that names the buyer as an argument or pays escrow on a buyer's behalf (CHG-2026-12-08b).
- `depositEscrow(orderId, amount)` (payable): tops up escrow for the client or third-party gifts. Respects asset and freeze guards; an `orderId` that was never created MUST revert (suggested error: `ErrOrderNotFound`). Emits `EscrowDeposited`.
- `setContractor(orderId, newContractor)`: only the existing order’s client while Initialized may select, replace or clear its contractor; see SIA5.
- `setForfeitPolicy(orderId, policy)`: `client` changes the order's forfeit policy while it is `Initialized` (`policy ∈ {Donate, Lock}`, either direction, any number of times, funded or not); guards and failures in §3.2 SIA4. Moves no funds. Emits `ForfeitPolicySet(orderId, policy)`.
- `acceptOrder(orderId)`: contractor accepts the order, sets `startTime`, freezes the `forfeitPolicy` current at execution without checking an expected value, and emits `Accepted`.
- `markReady(orderId)`: contractor declares readiness, sets `readyAt`, starts the review window, and emits `ReadyMarked`.
- `approveReceipt(orderId)`: client approves delivery, triggers settlement, emits `Settled(actor = Client)`, and leads to `BalanceCredited` / refund bookkeeping.
- `timeoutSettle(orderId)`: any address may trigger full settlement after review expiry. Emits `Settled(actor = Timeout)` and subsequent `BalanceCredited`.
- `raiseDispute(orderId)`: enters Disputing for either party, records `disputeStart`, and emits `DisputeRaised`.
- `settleWithSigs(orderId, payload, sig1, sig2)`: during the dispute window, settles amount A via signatures (`A ≤ escrow`). Emits `AmountSettled` and the corresponding `BalanceCredited/Refund` (terminal state `Settled`). Signers may be externally owned accounts (ECDSA) or contract wallets (ERC-1271), see §5.1.
  - Dispute window: when `now ≥ disputeStart + D_dis` it MUST revert (`ErrExpired`), even if the signatures' own `deadline` is later (§3.3). From then on the escrow can only go, through `timeoutForfeit` and by the order's `forfeitPolicy`, to the donation pool or the permanent lock (INV.8).
- `timeoutForfeit(orderId)`: any address may trigger symmetric forfeiture after the dispute deadline. The forfeited escrow goes to the donation pool or the permanent lock by the order's `forfeitPolicy` (G.E13, INV.8); both choices have the same guards and the same instant. Emits `Forfeited(orderId, tokenAddr, amount)`.
- `cancelOrder(orderId)`: client or contractor cancels according to guards G.E6/G.E7/G.E11. Emits `Cancelled`.
- `withdraw(tokenAddr)`: withdraws accumulated payouts or refunds (pull semantics, `nonReentrant`). Emits `BalanceWithdrawn`.
- (Governance interface) `withdrawDonation(tokenAddr, to, amount)`: donation-pool governance withdrawal, for protocol operations or another use approved by a community mandate.
  - Condition: `onlyGovernance`; `amount > 0`; `donationBalance[tokenAddr] ≥ amount`.
  - Effects: `donationBalance[tokenAddr] -= amount`; transfer to `to` (ETH with `call{value:amount}`, ERC-20 with `SafeERC20.safeTransfer`); the contract's own balance MUST drop by exactly `amount`, otherwise the whole withdrawal reverts and `donationBalance` is unchanged (same rule as `withdraw`). Emits `DonationWithdrawn` on success.
  - Locked funds (`lockedForfeitBalance`) and extra assets cannot be withdrawn through this entry (INV.8); when one `tokenAddr` holds both donated and locked funds, this entry transfers at most `donationBalance[tokenAddr]`.
  - Failure: MUST `revert` (`ErrUnauthorized/ErrZeroAmount/ErrInsufficientDonation`, etc.; names are examples, semantics and guards are normative).
- `getOrder(orderId) view`: read-only query returning the `Order` struct; ABI field order `(client, contractor, tokenAddr, state, dueSec, revSec, escrow, startTime, readyAt, disputeStart, disSec, feeRecipient, feeBps, forfeitPolicy)`. `forfeitPolicy` is appended last, so the first 13 fields keep their pre-#8 order and meaning; an issued order holds `Donate` or `Lock`. While the order is `Initialized` the field is the current value, which `client` may still change before acceptance; after acceptance it is the frozen value. An unknown order returns the all-zero struct (`forfeitPolicy = 0`).
- `donationBalance(tokenAddr) view`, `lockedForfeitBalance(tokenAddr) view`: per-asset donation-pool balance and permanent-lock total (INV.8).
- `withdrawableOf(tokenAddr, account) view`: read-only query exposing the aggregated withdrawable balance (Payout/Refund) for wallets and monitoring tools.
- `extendDue(orderId, newDueSec)`: client extends the performance window monotonically. Emits `DueExtended` with old/new values.
- `extendReview(orderId, newRevSec)`: contractor extends the review window monotonically. Emits `ReviewExtended` with old/new values.

### 6.2 Events (Minimal Fields)
- `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps)`: emitted on creation, recording the client, initial contractor, timing and fee parameters. The block timestamp is the creation time. The contractor may change only while Initialized; use `getOrder` and ordered `ContractorSet` logs for its current value.
- `ForfeitPolicySet(orderId, policy)`: records the order's effective forfeit policy (`Donate` or `Lock`). Each creation entry emits it once (`policy = Donate`) as the last event of the creating call (after the same order's `OrderCreated` and `EscrowDeposited`); every later successful `setForfeitPolicy` call emits it again, also when the value is unchanged. An order can have several; the effective value is the last one before `Accepted`, which equals what `getOrder` reads after acceptance, and none follows `Accepted`. `OrderCreated` fields and meaning are unchanged.
- `ContractorSet(orderId, previousContractor, newContractor)`: all three fields are indexed; successful settings, including unchanged values, emit it. OrderCreated records the creation-time contractor, not necessarily the current one; getOrder and ordered change logs establish the current value, fixed after Accepted.
- `EscrowDeposited(orderId, from, amount, newEscrow, ts, via)`: emitted after escrow top-up; records funding source and call channel.
- `Accepted(orderId, escrow, ts)`: emitted when the order enters Executing via acceptance; confirms current escrow and sets `startTime`.
- `ReadyMarked(orderId, readyAt, ts)`: emitted when the contractor marks readiness, entering Reviewing and persisting `readyAt`.
- `DisputeRaised(orderId, by, ts)`: emitted when entering Disputing, recording the initiator.
- `DueExtended(orderId, oldDueSec, newDueSec, ts, actor)`: emitted when the client extends the performance window (strictly increasing). `actor` MUST equal the order’s client.
- `ReviewExtended(orderId, oldRevSec, newRevSec, ts, actor)`: emitted when the contractor extends the review window (strictly increasing). `actor` MUST equal the order’s contractor.
- `Settled(orderId, amountToSeller, escrow, ts, actor)` with `actor ∈ {Client, Timeout}`: emitted for non-dispute settlement or review timeout.
- `AmountSettled(orderId, proposer, acceptor, amountToSeller, nonce, ts)`: emitted when signatures agree on amount A.
- `Forfeited(orderId, tokenAddr, amount)`: emitted when the dispute times out and forfeiture occurs; `amount` is the order's escrow at that moment. Fields unchanged by #8; the destination follows from the same order's `forfeitPolicy` (see `ForfeitPolicySet` and `getOrder`).
- `Cancelled(orderId, ts, cancelledBy)` with `cancelledBy ∈ {Client, Contractor}`: emitted when an order is cancelled.
- `BalanceCredited(orderId, to, tokenAddr, amount, kind, ts)` with `kind ∈ {Payout, Refund}`: emitted when funds are credited to withdrawable balances.
- `BalanceWithdrawn(to, tokenAddr, amount, ts)`: emitted on successful withdrawals.
- `DonationWithdrawn(tokenAddr, to, amount, actor)`: emitted on a successful donation-pool governance withdrawal; `actor` is the governance caller.
- Governance entries (such as `withdrawDonation`) do not accept forwarding or multi-hop calls; the governance address must call them directly (`msg.sender == governance`; if governance is a contract, any call whose `msg.sender` is that contract counts as direct).

### 6.3 Authorisation & Provenance (optional trusted paths)
- `EscrowDeposited.via` defaults to `address(0)` for direct calls (`msg.sender == tx.origin`). Deployments MAY opt into trusted forwarding (e.g., ERC-2771 forwarders or ERC-4337 EntryPoints); when enabled, `via` captures the configured contract address.
- For each allowed forwarder/EntryPoint, record the address and ensure `isTrustedForwarder(via) = true` (2771) or `via == entryPoint` (4337). Other callers MUST revert with `ErrUnauthorized`.
- Multi-hop forwarding or nesting remains disallowed; detection MUST revert. On failed authorisation, revert without emitting `EscrowDeposited`.

- Buyer and payer of the creation entries (MUST):
  - Buyer: the `client` of an order created by `createOrder`/`createAndDeposit` MUST be `msg.sender`, the wallet that calls the entry (an externally owned account or a contract wallet); it MUST NOT be replaced by `tx.origin`, a trusted-forwarder result or any argument.
  - Funding: `createAndDeposit`'s escrow is paid by `msg.sender`, that is, by `client`.
  - Permissions: every subject guard of an order recognises only `client` and `contractor`; other addresses can only call the entries that need no subject (`depositEscrow` gifts, triggering `timeoutSettle/timeoutForfeit`, submitting `settleWithSigs` with valid signatures of both parties).
  - The core keeps no whitelist and offers no upstream contract an entry to create orders, pay escrow or accept orders on someone's behalf, and adds no dedicated identity or metadata field (CHG-2026-12-08b).

#### Definitions & Observable Anchors (Supplementary, Non-Normative)
- “Multi-hop” refers to routing through multiple relay contracts within the same call path (beyond the trusted forwarder or configured EntryPoint). Any such chain MUST revert with `ErrUnauthorized`.
- Suggested artefacts:
  - Custom error signature: `ErrUnauthorized()` (optionally `ErrUnauthorized(address caller, address via)`).
  - Event topic example: `EscrowDeposited(uint256 orderId, address from, uint256 amount, uint256 newEscrow, uint256 ts, address via)` hashed with `keccak256` so auditors can detect missing events.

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
- MET.4 Acceptance rate = `#AmountSettled / #DisputeRaised` (count the first `AmountSettled` per order).
- MET.5 Zero-fee violation count; target value = 0 (source: transactions reverting with `ErrFeeForbidden`).
- GOV.1 Terminal distribution (Settled / Forfeited / Cancelled).
- GOV.2 `A/E` baseline distribution, measured when entering Reviewing/Disputing.
- MET.6 Transition latency/throughput (non-terminal transitions such as E1/E3/E5/E10).
- GOV.3 Dispute duration distribution: windowed statistics (P50/P95/histogram) of `DisputeRaised.ts → Settled/Forfeited.ts` for orders that entered Disputing.
- GOV.4 Donation pool and permanent lock ledger (informative):
  - MET.FP1 Forfeit inflow (system level, not de-duplicated per order): `Σ(Forfeited.amount)` per window by `tokenAddr` and by the order's frozen `forfeitPolicy` (the same order's last `ForfeitPolicySet` before `Accepted`), reported as FP1(Donate) and FP1(Lock).
  - MET.FP2 Donation-pool outflow: `Σ(DonationWithdrawn.amount)` per window by `tokenAddr`.
  - MET.FP3 Donation-pool outstanding: `FP3 = cumulative FP1(Donate) − cumulative FP2`; must match on-chain `donationBalance[tokenAddr]`.
  - MET.FP4 Permanent-lock total: `FP4 = cumulative FP1(Lock)`; must match on-chain `lockedForfeitBalance[tokenAddr]` and never decreases.

#### Counting & De-duplication Rules (Semantic Constraints)
- Once per order: `OrderCreated`, `Accepted`, `ReadyMarked`, `DisputeRaised`, `Settled`, `AmountSettled`, `Forfeited`, `Cancelled`.
- At least once per order: `ForfeitPolicySet` (once at creation, then once per successful change; the last one before `Accepted` is the effective value; do not de-duplicate it per order or keep the first value).
- `BalanceCredited`: deduplicate by `kind ∈ {Payout, Refund}`—at most one per kind per order (max two credits per order).
- Repeatable events per order:
  - `EscrowDeposited` (multiple top-ups or gifts).
  - `BalanceWithdrawn` (withdrawals may repeat).
  - `DueExtended`, `ReviewExtended` (record each monotonic extension with before/after values).

#### Addition: GOV.3 Dispute Duration
- Definition: duration from `DisputeRaised.ts` to terminal `Settled/Forfeited.ts`.
- Unit / window: seconds; aggregate via windowed P50/P95/histograms.
- Scope: include Settled and Forfeited; exclude Cancelled.

### 7.2 SLO & Rollback Playbooks
- Predicate: `SLO_T(W) := (MET.5 = 0) ∧ (forfeit_rate ≤ θ) ∧ (acceptance_rate ≥ β) ∧ (p95_settle ≤ τ)`. Parameters `θ/β/τ` and window `W` are defined in change artefacts (e.g., CHG:SLO-Runbook).
- Actions: breaching the predicate triggers the pause/whitelist/rollback playbook. Exit template: once the predicate holds throughout window `W`, execute the defined stop/exit/rollback steps (default timezone UTC).

#### Analytical Methods (Informative, Non-Normative)
- Monotonicity checks, quantile or rank regression, breakpoint or DiD analysis, and outlier alerts assist investigation and alarms but DO NOT alter contract semantics.

## 8. Versioning & Change Management

### 8.1 Semantic Versioning
- Any change to the state machine, invariants, APIs, or metrics increments at least the minor version. Breaking changes bump the major version.

### 8.2 Change Tickets (CHG)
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

### 8.3 Compatibility Aliases (Informative)
- Reserved: to reduce integration breakage, minor release cycles may temporarily expose alias entry points with clear deprecation and removal timelines.

## 9. Outcomes & Properties (Game-Theoretic, Informative)

### 9.1 Definitions (R1–R4)
- R1 Payment non-inferiority: `E − A ≥ 0`; without dispute A = E; negotiated settlements satisfy A ≤ E.
- R2 Forfeiture is worse (common conditions): if `R(t) < A`, then seller payoff `A − R(t) > 0 ≥ −I(t)` and buyer payoff `V − A ≥ −E`.
- R3 Equilibrium path exists: when some `A ∈ (C, min(V, E)]` and `κ(Review/Dispute) = 1`, “deliver and settle” forms a subgame-perfect equilibrium path.
- R4 Top-up monotonicity: increasing `E` pushes the buyer’s preference from `forfeit/tie` toward `pay`.

### 9.2 Proof Sketch & Observability Anchors
- R1: follows directly from INV.1–3 and `A ≤ E`; observe via `Settled` and `Balance{Credited,Withdrawn}`.
- R2: seller prefers `A − R(t)` to forfeiture `−I(t)`; observe via `GOV.1` forfeiture rates and `MET.6` latency distributions.
- R3: bounded windows with `κ = 1` ensure finite termination; verify paths bounded by `D_due + D_rev + D_dis`.
- R4: `E` grows via `depositEscrow`; negotiation respects `A ≤ E`; observe via `GOV.2` (`A/E`) distribution and `EscrowDeposited` curves.

### 9.3 Counterexample Library (Informative)
- Mapping: Ex-1 → R1; Ex-2 → R3; Ex-3 → R4.

## 10. Effectiveness Criteria & Parameters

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
- Prefer NESP for subjective delivery or one-off exchanges requiring a minimal core, public auditability, zero protocol fees, partial settlement `A ∈ [0, E]`, and symmetric deterrence. Timed negotiation plus symmetric forfeiture is acceptable in this context.
- Prefer centralised escrow/arbitration (out of scope) when heavy evidence review, strong regulation/KYC, or platform fees and discretion are acceptable.
- Alternatives: atomic swaps or objective conditions → HTLC; high-frequency low-dispute flows → state channels; acceptable voted adjudication → decentralised arbitration (out of scope).

## 12. Engineering & Safety Guardrails

### 12.1 Minimal Engineering Checklist
- Implement the minimal interface, events, and errors defined in Chapter 6.
- Bind signature domains to order/asset/amount/deadline/chain identifiers/nonces; test cross-order, cross-chain, expired, and domain-mismatch failure paths.
- Pull/CEI/authorisation/replay controls: zero balances before transfer, enforce `nonReentrant`, perform authorisation checks, and record provenance.
- Forfeit destination and donation-pool withdrawal: store `forfeitPolicy = Donate` at creation; `setForfeitPolicy` lets only `client` change it while `Initialized` and moves no funds; on forfeit credit `donationBalance` or `lockedForfeitBalance` by the choice; the donation-pool withdrawal has `onlyGovernance`, CEI with `nonReentrant`, an ETH/ERC-20 balance-delta check, and only decreases `donationBalance`; `lockedForfeitBalance` has no decreasing path; failures use custom errors (such as `ErrUnauthorized/ErrInsufficientDonation`).
- Non-standard assets: handle through adapter layers and whitelists; abnormal asset flows MUST fail explicitly.

### 12.2 Testing & Verification (Representative)
- Representative scenarios: dispute-free full settlement, signed negotiated settlement, timeout forfeiture. Cover A ≤ E, timer boundaries, pull/CEI behaviour, authorisation, and replay resistance.
- Direct creation (CHG-2026-12-08b): when an EOA or a contract wallet calls `createOrder/createAndDeposit`, the order's `client` is the calling wallet and the calling wallet pays the escrow; `contractor == client` reverts; a third party holds no subject-guarded permission and cancellation/settlement refunds go to `client`; events in order `OrderCreated → ForfeitPolicySet` and `OrderCreated → EscrowDeposited → ForfeitPolicySet`; the contract ABI has no `createOrderFor/createAndDepositFor/OrderCreatedFor`; the §6.4 read checks (an unknown order reads `client == address(0)`, the state codes, the fee fields) hold.
- Dispute expiry: from `now == disputeStart + D_dis`, `settleWithSigs` reverts `ErrExpired` even with a later signature `deadline`, and still settles one second earlier; after expiry only `timeoutForfeit` applies, and the forfeited funds go by the order's choice to the donation pool (only governance can withdraw it, via `withdrawDonation`) or the permanent lock (nobody can withdraw it); neither party has a withdrawable balance.
- Contract-wallet signatures (ERC-1271): a wallet can settle as `client` or `contractor`; a wallet that rejects, reverts, returns short data, or writes state during the check, and a contract without ERC-1271, all revert `ErrBadSig`; a signer with code gets no ECDSA fallback; high-`s` EOA signatures are still rejected.
- Deposits and donation-pool withdrawals: depositing to an unknown order reverts `ErrOrderNotFound`; reentering a deposit entry from a token callback is rejected; `withdrawDonation` reverts as a whole when the ERC-20 balance delta differs from `amount`.
- Forfeit destination (CHG-2026-12-08, CHG-2026-12-09): both creation entries (ETH and ERC-20) store `Donate` and the calls carry no policy argument; `client` can switch either way while `Initialized`, funded or not; other wallets, `contractor`, governance and unknown orders cannot change it; acceptance, cancellation and every state other than `Initialized` reject a change; acceptance freezes the value current at execution, and when the client's change executes before the accept the accept still succeeds and freezes the changed value, which is not a failure; escrow, user withdrawable balances, the donation pool, the locked total and the contract's asset balances do not change across a change; `Default` and out-of-range values revert; `timeoutForfeit` has the same guards and instant for both choices; donated funds only enter the donation pool and locked funds only the lock account, neither enters a user balance; a second forfeit reverts; no mixing across orders or assets; with donate 100 and lock 200 in one asset the donation pool pays out at most 100, after which the contract still holds 200 that no entry point can take out; directly transferred assets do not enter the donation pool; ETH and ERC-20 both covered; settlement, refunds, cancellation, signed settlement and timeout conditions do not depend on the choice.

## 13. Phased Opening & Governance

- Three penetration tiers (low/medium/high) determine monitoring focus, threshold parameters (W/θ/β/τ), and opening actions.
- Bridge or operational measures (quotas, clearing, buffers, circuit breakers) run at the application layer without modifying the core.
- Track parameters and changes via versioned records of windows/thresholds/weights and baseline data sources. Provide change tickets and rollback playbooks.

## 14. Risks & Residuals

- Behavioural externalities: sabotage, strategic oscillation, or failed negotiation leading to forfeiture-heavy periods.
- Technical & operational: MEV/order manipulation, non-standard asset precision or fees, spoofed authorisation on sponsorship paths.
- Mitigation & rollback: enforce guardrails (authorisation, freezes, windows), define SLO thresholds with pause/whitelist/rollback actions, and maintain auditability and reproducibility.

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
- Events: `OrderCreated`, `EscrowDeposited`, `ForfeitPolicySet`, `Accepted`, `DisputeRaised`, `Settled`, `AmountSettled`, `Forfeited`, `Cancelled`, `Balance{Credited,Withdrawn}`, `DonationWithdrawn`.

### 16.3 Game-Theory Appendix: Immediate Compromise as the Unique SPE (Informative)
Model & premises (verifiable):
- Finite dispute window: `D_dis` exists; failure to agree before expiry leads to `Forfeited`, with outside options `U_b^D = −E` for the buyer and `U_s^D = −C` for the seller (strictly worse outcomes).
- Offers & feasible set: parties alternate offers for `A ∈ [0, E]`. Buyer utility `U_b(A) = V − A`; seller utility `U_s(A) = A − C`, assuming `E ≥ C` and `V ≥ 0`.
- Waiting costs (at least one holds):
  - Discounting: per-round factors `δ_b, δ_s ∈ (0, 1)`; or
  - Hard deadline: finite alternating offers where the post-deadline outcome is forfeiture.
- Availability gating: before settlement, the buyer cannot irreversibly realise full `V` (e.g., key release, commit-reveal, access tokens) to prevent “take V then negotiate” external options.

Proposition (unique SPE: immediate compromise):
- Under these premises, the alternating-offer game has a unique subgame-perfect equilibrium (SPE) that settles at the earliest feasible round (“immediate compromise”).

Two-period illustration (explicit backward induction):
- Two rounds: buyer offers at t = 0; if rejected, seller offers at t = 1; rejection again ⇒ forfeiture at t = 2.
  1) Final round (t = 1): seller offers `A = E`, buyer accepts because `−E < V − E` for any `V ≥ 0`. Seller’s discounted continuation value is `δ_s · (E − C)`.
  2) Initial round (t = 0): to make the seller accept now rather than wait and propose `E`, the buyer offers the minimum acceptable `A* = C + δ_s · (E − C)`, satisfying `C < A* < E` (discounting yields an interior compromise).
- Backward induction fixes a unique acceptance threshold for every subgame, so the equilibrium path and `A*` are unique and immediate.

General cases (finite horizon / discounting ⇒ uniqueness & immediacy):
- Finite alternating offers with a deadline: backward induction yields unique acceptance thresholds, leading to immediate agreement at the earliest opportunity.
- Infinite horizon with discounting `δ_b, δ_s ∈ (0, 1)`: Rubinstein bargaining yields a unique SPE that also settles immediately. NESP’s forfeiture changes outside option values but preserves uniqueness.

Failure modes (boundaries & counterexamples):
- No discounting and infinite horizon (`δ_b = δ_s = 1`, no deadline): multiple SPEs exist; delay has no cost, so uniqueness and compromise disappear.
- Hard deadline without discounting: unique outcome but often “one-sided” (dominated by the last mover) rather than an interior compromise.
- Buyer already realises full `V`: if the buyer irreversibly captures full value before settlement, outside options can dominate partial agreement. Engineering measures must block this via availability gating.

Engineering mapping & parameter calibration (operational):
- Effective discount arises from capital cost `r` plus imminent failure/audit/congestion risk `λ`. Approximate `δ_eff ≈ exp(-(r + λ) · Δt)` for round interval `Δt`.
- Window guidance: choose `D_dis` plus notification/buffer policies so that `δ_eff < 1` holds materially during observation; avoid “infinite rounds / zero waiting cost” designs (e.g., disallow unbounded-frequency offers).
- Availability gating: use key escrow, encrypted delivery, or commit-reveal so the buyer’s payoff before settlement stays below the forfeiture outside option.

Notes & references (informative):
- Consistent with §9 “Outcomes & Properties”: bounded windows and `κ = 1` yield finite termination and favour rapid agreement.
- Classical alternating-offer equilibrium structure follows Rubinstein (1982, AER); this appendix gives intuition—see standard game-theory texts for full proofs.
- Metrics: MET.1/2/3/4/5/6 and GOV.1/2/3/4 with window/source versioning documented in CHG artefacts.

### 16.4 Trace Examples (State → Interface/Event → Invariant → Metric)
- Example 0: E3 (Executing → Reviewing via `markReady`) → `ReadyMarked` → anchor fixation → GOV.3 / time-path replay.
- Example 1: E4 (Executing → Settled via `approveReceipt`) → `Settled` → INV.1 → MET.1 / MET.3.
- Example 2: E12 (Disputing → Settled via `settleWithSigs`) → `AmountSettled` (terminal Settled) → INV.2 → MET.4.
- Example 3: E13 (Disputing → Forfeited via `timeoutForfeit`) → `Forfeited` → INV.8 → GOV.1 / GOV.3 (dispute duration).
- Example 4: Donation-pool governance withdrawal (`withdrawDonation`) → `DonationWithdrawn` → INV.8 → GOV.4 / MET.FP2–FP3 (usage audit).

### 16.5 Goals-to-Clause Mapping (WHY → WHAT)

## Copyright & Licensing
- The zero-fee commitment applies at the contract layer. This whitepaper follows the licence terms in `LICENSES/CC0.txt`.
