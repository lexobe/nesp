# TEST NESP 33 · One live proposal and atomic settlement

Reference candidate based on 4cca363865937349ca9e4d37336022c6aef9e62b. The source comments retain the original specification path for exact compiler metadata. This is the v33 rule sheet for this tree. Only orders created on the new contract follow this version. Earlier deployments, orders and evidence keep their original meaning. The defaults below are candidate choices awaiting release review.

## 1. Rights

Negotiate off chain. Either actual party can submit the sole live offer. Submission is that party's consent. Only the other party may accept it. Successful acceptance allocates all remaining balances and closes in that transaction. There is no fully approved pending execution. Before acceptance of the order, the buyer or the current designated seller can cancel. After the seller accepts, neither party can cancel unilaterally. Even two empty balances can remain active. Only an agreed allocation or a previously agreed default can close an accepted order.

E is the remaining price and Q the actual remaining bond. Either may be zero. Assets may differ. The buyer may add to E or release Q to the seller. The seller may add to Q or return E to the buyer. A return credits the beneficiary immediately and is final. Use a proposal for a concession conditional on reciprocal action. For gross price x and buyer compensation y, price funds E−x to buyer, x−f to seller and f to the fee recipient. Bond funds Q−y to seller and y to buyer. Only x attracts a fee. Standard receipt uses (E,0). Mutual unwind uses (0,0).

## 2. Execution table and time

B denotes the buyer and S the current nonzero designated seller. No other actor has party rights. Compute the effective phase at execution before checking actor, amount and authorization. Reject unlisted actions. See the [diagram](../commons/state-33.md).

|Effective phase|Allowed actions|Timing|
|---|---|---|
|I=0 pending|Anyone may fund the price as a gift. B can designate S and select the forfeiture pool. B or S can cancel on the matched snapshot. S can accept that snapshot with exact bond in one call.|Acceptance starts X. Cancellation refunds only E to B. A gift creates no rights.|
|X=1 delivery|Active actions. S may declare readiness to enter V. B may extend delivery, S may prospectively extend review, within authorized limits.|From acceptance until the delivery deadline|
|V=2 review|Active actions. B can dispute to enter D. S may extend authorized review.|From declaration until the review deadline|
|D=3 dispute|Active actions only. No extension.|From dispute until its fixed deadline|
|Y=9 late choice|Only B may choose standard payment or missed delivery.|Starts at the delivery deadline and lasts the initial review duration|
|H=10, review due=11, dispute due=12|Anyone may respectively execute missed delivery, previously authorized standard payment, or forfeiture of both remaining balances.|Equality belongs to the new window. No separate freeze call.|
|Closed|4 settlement, 5 dispute forfeiture, 6 pending cancellation, 8 missed delivery|No order mutations. Existing credits remain withdrawable.|

Active actions are the four funding rights, buyer payment, a proposal or replacement by either party, exact withdrawal by its maker, and acceptance by the other party. Late choice excludes ordinary active actions. Missing declaration never forfeits buyer principal. Missed delivery refunds E and forfeits Q. Forfeitures go only to the chosen donation or permanent lock pool. No payment occurs until a successful trigger. Timely execution is not guaranteed. The review default requires prior explicit agreement. Negotiation and balance changes do not restart clocks.

## 3. Candidate defaults and authorization boundaries

1. Creation requires the exact consent mask. Bit 1 accepts the version's receipt, defaults, forfeiture and exposure on later deposits. Durations of zero default to one day, one day and seven days. A zero maximum leaves no extension room. An increased delivery cap requires bit 2 and an increased review cap requires bit 4. Both cover the longer funding exposure. No unused bits are permitted. Creation and matched acceptance commit the two parties. Extensions strictly increase durations from the original start and preserve the late choice length.
2. Each increase accepts the current exposure on that side and requires exact receipt of a positive amount in the original asset. Adding 30 to 100 gives S no immediate collection right. If review expires, gross payment becomes 130. Added collateral bears the agreed risk too. Conditional funding stays off chain. A return checks its own expected balance and a positive amount at most that balance. Pause blocks creation, inflows and positive-bond acceptance. Returns, proposals, settlement and withdrawals remain available.
3. Each order starts at revision 1. Every successful order action advances it without reuse. The full snapshot binds version, chain, core, order ID, full order and current proposal. Use it for acceptance, pre-acceptance cancellation, submission, replacement, withdrawal and confirmation. The proposal stores only maker, x and y. A counteroffer starts with its new maker's consent alone. Execution order controls races. Repeated text is a new version. Balance, phase and valid clock changes and closure invalidate the old proposal. Time alone can make a stored offer ineligible. Failures, reads and credit withdrawals do not modify the order.
4. Standard receipt checks B, effective phase and expected E, returning all current Q. Declaration, dispute and expiry ignore proposal versions. An increase binds the side, balance, phase, deadlines and economic terms through exposureHash, excluding the unrelated proposal and opposite amount. Active receipt, agreed settlement and the authorized default have distinct causes. Only an accepted proposal permits positive y.
5. Zero asset address means ETH. Require 0 ≤ x ≤ E, 0 ≤ y ≤ Q. Fee f is floor(x × effective bps / 10000) in integer base units. Terms allow 0–10000 bps, with no fee when either fee field is zero. Validate a nonzero pair at creation. Preserve source legs even when assets or recipients coincide. Aggregate withdrawable credits by asset and beneficiary. For each asset, price received equals still held plus refunds, net proceeds, fee and price forfeiture. Bond received equals still held plus returned bond, compensation and bond forfeiture. Withdrawals never reallocate. Transfer failures revert. The inherited exact-transfer checks assume standard assets and cannot guarantee arbitrary tokens can be paid out. Governance, delayed pause operations and two-step handoff retain existing behavior.

## 4. Bargaining histories

Assume one asset, buyer-funded E=1000, Q=10 and zero fee. The contract observes declarations, disputes, binding offers, acceptance and time. It cannot measure delivery or quality.

|Off-chain history|Observable path|Result|
|---|---|---|
|Seller does nothing|No declaration. B leaves late choice unused.|After execution B gets 1000 and 10 is forfeited. Time and replacement costs remain possible.|
|Declaration without useful work|B disputes and neither settles, or B misses review.|The first path forfeits both 1000 and 10. The latter pays S 1010 under the accepted default.|
|Useful partial delivery|The same declaration and dispute, then agreement on x=400, y=3.|B receives 600+3 and S receives 400+7. No completion percentage follows from those amounts.|
|B retains completed work|B pays or disputes and leaves it unresolved.|Payment gives B zero and S 1010. Dispute expiry gives both zero and the pool 1010. Inaction without dispute still pays S.|

Against mutual return, both lose principal, 1000 for B and 10 for S. Against standard payment, the marginal on-chain cost to B can be zero while S loses 1010. Before delivery S may control time and alternatives. After delivery B can retain irreversible value. Both effects can coexist. These examples cannot prove fairness, monotonic bargaining shifts or equal utility. Reversing the exposure to E=10 and Q=1000 reverses the principal at risk. A zero side can leave only one exposed party. Different tokens cannot be compared by their unit counts. No valuation, arbiter, mandatory ratio, dispute surcharge or incentive fee is added.

## 5. Integration

Against [v29](issue29.md), pending cancellation now also binds the full snapshot. Remove unilateral exit after acceptance, W and action 19. A full return leaves an active order. No top-up collection grant or seller collection entry remains. A seller can add collateral and an agreed payout can compensate B. No automatic migration or shared order namespace.

See the [permission table](../../TESTS/issue33/matrix/TEST-permissions.csv), [derivation](../../TESTS/issue33/matrix/TEST-matrix.md) and [client and verification notes](../../TESTS/issue33/README.md). For 100/20 and x=60, y=5 at 10 bps with sufficient precision, B gets 40 and 5, S gets 59.94 and 15 and the fee is 0.06. For 100 and 20 base units, the fee on 60 rounds down to zero. Neither the finite table nor formal checks imply production acceptance.
