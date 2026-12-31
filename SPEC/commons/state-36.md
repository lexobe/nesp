<!-- TEST 36 transition view from SPEC/zh/issue36.md and its English mirror. Contract reference 3437c27693254e3bc73e9bb1df0b4dfe189bc327. -->
# TEST NESP 36 · State transitions

[Rule sheet](../en/issue36.md) · [Permission matrix](../../TESTS/issue36/TEST-permissions.csv)

## Order

```mermaid
stateDiagram-v2
    [*] --> I
    I --> C: B or designated S cancels
    I --> X: S accepts and posts quoted bond
    X --> V: S declares readiness
    V --> D: B disputes
    X --> L: buyer receipt or accepted offer
    V --> L: buyer receipt or accepted offer
    D --> L: buyer receipt or accepted offer
    X --> Y: delivery deadline
    Y --> L: buyer pays
    Y --> M: buyer chooses refund
    Y --> MissedDue: choice ends
    MissedDue --> M: public trigger
    V --> ReviewDue: review ends
    ReviewDue --> L: public trigger
    D --> DisputeDue: dispute ends
    DisputeDue --> F: public trigger
```

|Stored state|Effective phase|Who can switch while Donate|Who can close and how|
|---|---|---|---|
|I 0|0|B|B or current designated S cancels into C|
|X 1|1 before delivery cutoff|B or S|B pays or the other party accepts an offer into L|
|X 1|Y 9 from delivery cutoff to before choice end|B or S|B pays into L or takes the refund into M|
|X 1|MissedDue 10 from choice end|B or S|Anyone triggers M|
|V 2|2 before review cutoff|B or S|B pays or the other party accepts an offer into L|
|V 2|ReviewDue 11 from review cutoff|B or S|Anyone triggers L|
|D 3|3 before dispute cutoff|B or S|B pays or the other party accepts an offer into L|
|D 3|DisputeDue 12 from dispute cutoff|B or S|Anyone triggers F|
|L 4, F 5, C 6, M 8|Same|Nobody|Nobody|

Time arrows describe effective phases. They perform no storage write. The next phase begins at equality. The cutoff does not require its own transaction. An eligible successful call closes the order. A successful policy switch never moves an arrow, extends a deadline or blocks an eligible refund. Proposals and funding do not start phases. A switch still works during pause.

## Destination and delivery

Every order starts with Donate. The only change is Donate → Burn. If the exit commits first, no change is possible. If the switch commits first, Burn applies only to amounts actually forfeited. Neither direction creates a waiting phase.

|Terminal state|Price E|Bond Q|
|---|---|---|
|C pending cancellation|Credit buyer|Quote never collected|
|L settlement|Credit buyer refund, seller net and any fee|Credit seller return and any agreed buyer compensation|
|M missed delivery|Credit buyer|Forfeit Q|
|F unresolved dispute|Forfeit E|Forfeit Q|

For each positive forfeiture, identify the source by order ID, asset and `fromBond`. Zero amounts create no leg. The following diagram is an accounting view per leg, independent of the order state.

```mermaid
stateDiagram-v2
    [*] --> DonationPool: Donate
    [*] --> Attempt: Burn books pending
    Attempt --> Sent: exact delivery
    Attempt --> Pending: child rolls back
    Pending --> Pending: failed retry
    Pending --> Sent: successful retry
```

The initial attempt occurs in the exit transaction. The diagram assumes the outer call commits. A reverted outer call leaves the pre-call state intact. Only Pending admits a retry, callable by anyone. A failed retry leaves the same amount outstanding. Sent and Pending cannot both hold the same leg. An order stays closed across every retry. See section 5 of the rule sheet for gas admission, sink identity and transfer checks.
