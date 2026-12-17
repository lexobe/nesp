---
name: verify-timing
description: "Check NESP #25 execution, review and dispute clocks, effective collection rights, and strictly prospective extensions with bytecode and TLC."
---

# Verify NESP timing

Use [SPEC/zh/spec-full.md §§2.1 and 3](../../../SPEC/zh/spec-full.md) for the #25 working tree based on issue #24. Follow the [offline prerequisites](../verify-state-machine/SKILL.md) before running.

```bash
python3 .cursor/skills/verify-timing/scripts/check.py
forge test --offline -vv --match-path TESTS/unit/RepricingMatrix.t.sol
```

The script runs the independent bytecode harness and four TLC checks. Require exit 0 and `verdict=pass`. Read the configuration, Forge output and four TLC logs under `results/issue25/`. Older results under `results/issue24/` and directly under `results/` apply only to their historical version. Preserve any failure logs before rerunning. A solver or tooling failure leaves the check incomplete.

## Model mapping and limits

`model/Timing.tla` starts at execution time zero, one unit before the initial due time. E ranges over 0, 1 and 2. Only a positive E can have a prior grant. Tick advances through equality to one unit after expiry. Delivery anchors review at the actual execution time. A dispute anchors its own fixed clock. The three phase invariants compare actor-specific operation sets against the reference clocks. Cancellation uses the current amount, even when it is zero.

| Invariant | Clock | At equality and later |
|---|---|---|
| DueComplementary | startTime + dueSec | A buyer may pay or cancel. A seller may cancel. |
| ReviewComplementary | readyAt + revSec | Anyone may call timeoutSettle. |
| DisputeComplementary | disputeStart + disSec | Anyone may call timeoutForfeit. The seller may cancel only before expiry. |
| ExtensionContinuity | Active anchor plus updated duration | No delivery, dispute, extension or effective seller grant can revive the expired phase. |

Each trace permits up to two due extensions, two prospective review extensions before delivery and two further review extensions after delivery. Each adds one or two units. The counters bound exploration only. They introduce no protocol limit. The fourth invariant checks clock anchors, duration growth, phase progression, grant preservation and actual action enabledness. The bytecode harness follows a trace with six extensions, delivery after the old due time and dispute after the old review cutoff. It checks both seller cancellation one second before dispute expiry and rejection at equality and one second later.

`scripts/check.py` reads comparison and call-site indicators from NESPCore.sol. It checks the three-argument deposit overload, decreaseAmount, settle, raiseDispute, _checkAmountWindow and _deadline together. It checks the direct markReady, buyer cancellation and timeout comparisons, the common seller cancellation guard in review and dispute, and extendDue and extendReview for forward changes inside the active window. Indicators are textual checks. They cannot prove the behavior of arbitrary alternative code.

The harness checks E and R across timely extensions, expiry, missed delivery, review timeout and dispute forfeiture. The matrix separately executes all three clock positions with both assets, all actors and both pause settings. The timing model assumes correct asset and amount inputs and an unpaused order. It abstracts out governance scheduling, block production, timestamp drift, simultaneous transactions, arithmetic width, repricing and asset transfers. Use `TESTS/unit/WindowOverflow.t.sol` for wide timestamp sums and verify-state-machine for one-shot anchors and lifecycle ordering.
