<!-- TEST 36 mirror of SPEC/zh/issue36.md. Contract reference 3437c27693254e3bc73e9bb1df0b4dfe189bc327. -->
# TEST NESP 36 · Forfeiture destination and delivery

[Chinese source](../zh/issue36.md) · [States and transitions](../commons/state-36.md) · [Permissions](../../TESTS/issue36/TEST-permissions.csv) · [Reference contract](../../CONTRACTS/issue36/TESTNESP36.sol)

This version applies only to orders on the new contract. **Every order starts on Donate. An eligible party can switch it to Burn once.** The switch selects where future actual forfeitures go. Order closure, a credit, successful sink delivery and a beneficiary withdrawal are separate facts. Historical contracts and orders retain their original meaning.

## 1. Parties and commitment

- B is the buyer who creates the order. S is the current nonzero designated seller and must differ from B. Either party can act alone where indicated. Anyone includes B, S and other nonzero callers. Former sellers, donors, operators, governance and fee recipients have no additional policy rights. Evaluate the caller's actual role at execution.
- E is the remaining price and Q the remaining posted bond. Each ledger uses its asset address and integer base units. The zero address means native ETH on this chain. The assets may coincide and either balance may be zero. Before acceptance `bondRequired` is a quote and no bond is held.
- Creation sets `VERSION=36`, `revision=1` and `forfeitPolicy=1`, emitting `OrderCreated` and `ForfeitPolicySet(id,1)`. Combined creation follows with an atomic deposit. B can assign, change or clear the seller. Anyone may fund the pending price as a gift. Refunds always go to B.
- S accepts the complete current terms and posts the exact required bond in the same transaction. Native inflows require the exact attached value. Token inflows require zero ETH and the exact increase in the core's balance. Zero-bond acceptance collects nothing. Failure reverts the transaction. Deposits and returns require positive amounts apart from zero-bond acceptance.
- Durations use seconds. Zero delivery, review and dispute inputs default to 86400, 86400 and 604800. The late choice length g equals the initial effective review duration. A zero delivery or review maximum means its initial duration. Reject lower maxima. `consent` must equal 1 plus the applicable bits. Base bit 1 covers standard receipt, defaults, the forfeiture switch and exposure on later increases. Add 2 for a higher delivery maximum and 4 for a higher review maximum, covering the additional time and funds at stake. No other bits are valid. The parties accept these terms through creation and matched acceptance.

## 2. Phases and expiry

Let t be the execution block timestamp. X₀ is acceptance time plus current delivery duration. H=X₀+g. V₀ is declaration time plus current review duration. D₀ is dispute start plus fixed dispute duration. Each new start must fit uint48. Deadline comparisons use full precision. `getOrder` returns the stored state. `phaseOf` gives the phase effective at t. Nonexistent orders cannot be acted upon.

|Stored state|Effective phase|Order actions in addition to the switch in section 3|
|---|---|---|
|I=0 pending|0|Fund, assign or accept. B or designated S may cancel against the current snapshot, crediting E to B and entering C|
|X=1 delivery|1 at `t < X₀`|Active actions. S may declare readiness to enter V. B may extend delivery. S may extend future review|
|X=1 delivery|Y=9 at `X₀ ≤ t < H`|Only B may pay in full to reach L or choose `lateRefund` against E to reach M|
|X=1 delivery|10 at `t ≥ H`|Anyone may call `timeoutDelivery` to reach M|
|V=2 review|2 at `t < V₀`|Active actions. S may extend review. B may open a dispute to enter D|
|V=2 review|11 at `t ≥ V₀`|Anyone may call `timeoutSettle` to reach L under the pre-agreed full-payment default|
|D=3 dispute|3 at `t < D₀`|Active actions. No extension of dispute|
|D=3 dispute|12 at `t ≥ D₀`|Anyone may call `timeoutForfeit` to reach F|
|L=4 settled, F=5 dispute forfeiture, C=6 cancelled, M=8 missed delivery|Same as stored|No order mutation or second allocation. Independent withdrawals and delivery retries under section 5 remain possible|

Active actions apply only in 1, 2 and 3. They comprise the balance actions, proposal operations and buyer receipt in section 4. There is no unilateral cancellation, bond-wait state or release timer after acceptance. An extension must strictly increase the duration from the original start without exceeding the authorized cap. It cannot reset the start or g. Missing a declaration cannot forfeit buyer principal. A declaration starts review and proves no quality claim.

## 3. One switch

The v36 entry point handles action 2 directly through `setBurn(uint256 id, bytes32 observed)`. At execution the policy must still be Donate and observed must equal the current `termsHash(id)`. Only B can switch during I. A designated S cannot bind a successor. After acceptance either B or the actual S can switch in stored states 1, 2 and 3, including effective phases 9, 10, 11 and 12. Pause, zero balances and an eligible exit leave this right intact. Burn=2 is irreversible. Reject repeated, unauthorized, stale or post-close requests. No governance override, reversal to Donate or change of sink is available.

If an offer is stored, a successful switch emits `ProposalCleared(id,oldRevision,2)` and clears it. The switch sets the policy, increments the revision once, then emits `Revised(id,newRevision,2,caller)` followed by `ForfeitPolicySet(id,2)`. The switch transfers nothing, charges nothing and creates no forfeiture or pending delivery. It leaves existing credits, bond quote, clocks, phase and deadlines intact.

Equality belongs to the new window. No preliminary freeze call is needed. Actual execution order governs same-second and same-block races. If the switch succeeds first, an eligible exit remains immediately callable and Burn applies to the forfeited portion. If the exit succeeds first, its result stands and a later switch fails. Standard buyer payment and returns check their own conditions and survive a policy change alone. If an offer is accepted first, the switch fails. If the switch wins, even the new hash cannot accept the cleared offer. Time alone never posts a payment. An eligible call must succeed.

## 4. Two balances and settlement

- B can increase E or release Q to S. S can increase Q or refund E to B. Each return checks its own prior balance and may exhaust it without exceeding it. The clocks stay unchanged. Increases grant no unilateral collection right. Both balances may be zero while active. Earlier credits cannot be reclaimed.
- Only maker, x and y are stored for the current proposal. Either party may propose or replace. Only the other party may accept. Only the maker may withdraw the offer. All three operations check the full observed snapshot. Acceptance allocates, clears and closes atomically. Every successful ordinary order action clears any stored proposal and advances revision. A proposal submission then creates the new offer. Reads, reverted actions, credit withdrawals and retries do not advance revision.
- Settlement requires `0 ≤ x ≤ E` and `0 ≤ y ≤ Q`. Deduct `f=floor(x × effective bps / 10000)` from the gross price x paid to S. At creation bps cannot exceed 10000. A nonzero recipient and rate pair must pass validation. Either field zero makes the fee zero. B receives price refund E−x and bond compensation y. S receives net price x−f and bond return Q−y. The fee recipient receives f. Only joint agreement permits positive y. Mutual unwind uses (0,0). Standard buyer receipt checks the effective phase and current E and allocates (E,0). Review expiry uses the same full allocation with its own cause. Neither L nor C forfeits anything.
- M credits remaining E to B and forfeits only remaining Q. F forfeits remaining E and Q separately in their original assets. Forfeiture never pays the opponent, caller or fee recipient. Zero amounts create no fictitious entries. Refunds, net proceeds, fees, returned bond and compensation are beneficiary credits. `withdraw(asset)` pulls the caller's full credit for that asset. A failed transfer reverts the withdrawal.

## 5. Destination, delivery and retry

Donate credits only the actual forfeiture to `donationBalance` for the asset and emits `PoolCredited`. Only governance can use `withdrawDonation` within that balance. Burn transfers solely to the conventional same-chain address `BURN_SINK=0x000000000000000000000000000000000000dEaD`. No alternative address, rescue, governance withdrawal, bounty or fallback to Donate exists. Delivery does not guarantee reduced token supply or compatibility with arbitrary assets.

Each leg is identified by `(orderId,asset,fromBond)`, false for price and true for bond, even for a common asset. A successful outer exit records the terminal state and applicable credits and emits `Closed` before processing forfeiture. Burn books all positive legs in `pendingBurn` before the first external call, then attempts price followed by bond. The following rules apply independently to each leg.

1. Only the core itself during a guarded action can call `deliverBurn`. The pending amount must be positive and the sent amount zero. Callbacks cannot reenter other guarded mutations. Readers should rely on the successful outer receipt and post-transaction state.
2. A native call must succeed. A token must have code. The transfer call must succeed and return either nothing or exactly one 32-byte word equal to 1. Both endpoint balances must be readable before and after the transfer. Each token balance query must succeed and return 32 bytes. The core's decrease and the sink's increase must both equal the exact leg amount.
3. Success clears this pending leg, sets `sentBurn` and emits `BurnDelivered`. Child failure, invalid return, wrong balance change or exhaustion of the child budget rolls back all side effects of that leg. The parent retains the original pending amount and emits `BurnPending`. Valid credits, another successful leg and the terminal outcome commit with the successful parent transaction.
4. Anyone may call `retryBurn(id,asset,fromBond)`, including during pause. It attempts the entire outstanding amount of that key. No pending balance means rejection. Delivery returns true. A completed outer retry whose delivery still fails returns false. It cannot deliver twice or mutate the order. A permanently incompatible token may remain pending indefinitely.

The caller must fund sufficient outer gas. At admission the remaining gas must be at least `240000 × positive leg count + 60000`, hence 300000 for one leg or a retry and 540000 for two. Each isolated child call requests 240000. Transaction and bookkeeping costs before admission are additional. Do not use the threshold as the transaction gas limit. Insufficient remaining gas rejects the entire call. If the parent reverts, no new credit, terminal state or pending entry commits. When Donate can still become Burn, clients should budget for the costlier branch while an exit is pending.

## 6. Pause, indexing and verification

Governance sets the validator, nominates its successor and schedules or cancels a pause change. Authority passes only on acceptance by the nominee. Each pause or resume schedule has a 86400 second delay. Anyone may execute it from equality onward. Pause blocks creation, new inflows and positive-bond acceptance. Zero-bond acceptance, policy switch, returns, proposals, settlement, due actions, withdrawals and retries stay available. Unsolicited ETH sent to the core grants no order rights.

Clients must select the ABI by chain, contract, VERSION and order ID. Historical value 2 meant Lock only in the earlier version. v36 has no `setForfeitPolicy` or `lockedForfeitBalance`. The `termsHash` binds version, chain, core, ID, the full stored order and the stored proposal. Time alone leaves it unchanged. After expiry `getProposal` can hide the old offer still included in the hash. Do not substitute the empty view. Read again before and after a switch. The `exposureHash` binds the selected balance and side, economic terms including policy, effective phase and time limits, excluding unrelated offers and the opposite balance. A switch invalidates old increase snapshots for both sides.

Use canonical transaction and log order. Preserve `BalanceCredited` kinds 0 net price, 1 refund, 2 fee, 3 bond return and 4 compensation. `Closed` establishes the terminal reason only. Distinguish unattempted, pending and delivered amounts. Repeated `BurnPending` events describe the same outstanding liability. Never add them together. Require `BurnDelivered` and matching sent readback for evidence of delivery. On an unknown outcome, inspect the original transaction, canonical inclusion, events and both per-leg ledgers before deciding whether anything remains retryable.

For each asset and source, reconcile cumulative receipts to remaining custody, posted credits, cumulative donations, outstanding burns and completed sink transfers. Count each unit once. Posted credits include funds already withdrawn. Do not add credit or donation withdrawals again. Aggregate amounts only within the same asset. Keep local tests, forks, public execution and finality evidence separate. Verify on Base Sepolia before Base Mainnet. Use authorized non-destructive smoke checks on Mainnet. Never cause a deliberate real loss for coverage.

## 7. Decision examples

- E is 100 ETH and Q is 20 tokens. No readiness was declared and the choice period has expired. If Burn delivery of the tokens fails but the exit succeeds, B receives 100 ETH in withdrawable credit immediately. The order closes in M. Only the 20 tokens on the bond leg remain pending. Anyone may complete that leg if the token later permits delivery. The original credit stands.
- With the same balances, dispute expiry forfeits both. If price delivery succeeds and bond delivery fails, only the bond may be retried. Under Donate both positive amounts enter their respective donation pools. Standard receipt, negotiated settlement and pre-acceptance cancellation trigger no burn.
