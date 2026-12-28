# TEST v33 · Effective phases

The [rule sheet](../en/issue33.md) defines each guard. This view uses Y as a derived time window.

```mermaid
stateDiagram-v2
  [*] --> I
  I --> Cancelled: B or S before acceptance
  I --> X: S accepts and posts Q
  X --> V: S declares
  X --> Y: delivery deadline
  V --> D: B disputes
  Y --> Missed: B chooses refund or late period expires
  Y --> Settled: B pays
  V --> Settled: authorized review default
  D --> Forfeited: dispute expires
  X --> Settled: receipt or accepted proposal
  V --> Settled: receipt or accepted proposal
  D --> Settled: receipt or accepted proposal
```

All due outcomes require a successful call. Funding, offers and withdrawals of offers do not start a phase. X, V and D can retain two zero balances. All four closed states reject further order changes. Releasing credit to its owner is separate.
