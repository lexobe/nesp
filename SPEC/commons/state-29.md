<!-- Derived from SPEC/zh/issue29.md, candidate on d70448d7. -->
# TEST NESP 29 · State transitions

A live phase ends at equality. A call executes the selected outcome. The chart treats Y and H as projections of X.

```mermaid
stateDiagram-v2
    [*] --> I
    I --> C : buyer or assigned seller cancels
    I --> X : seller accepts and deposits the agreed bond
    X --> V : seller declares delivery before due
    X --> Y : due reached without delivery or exit
    Y --> L : buyer pays before H
    Y --> M : buyer refunds before H
    Y --> H : choice expires at equality
    H --> M : anyone
    V --> D : buyer disputes before review ends
    V --> L : anyone at review expiry
    D --> F : anyone at dispute expiry
    X --> L : buyer pays or authorized seller collects
    V --> L : buyer pays or authorized seller collects
    D --> L : buyer pays or authorized seller collects
    X --> W : seller exits with residual bond
    V --> W : seller exits with residual bond
    D --> W : seller exits with residual bond
    X --> C : seller exits with zero bond
    V --> C : seller exits with zero bond
    D --> C : seller exits with zero bond
    W --> C : buyer clears bond or anyone at frozen expiry
```

- I has no active bond. A quoted zero bond is valid for both paid and free orders. An unassigned seller cannot accept.
- X, V and D permit buyer increases, seller reductions and buyer bond releases before expiry. An increase authorizes immediate collection of the entire new balance. A reduction clears that right. Releasing bond does not change that right. A seller reduction to zero selects the same exit as cancellation.
- W cannot reopen for payment, repricing, dispute or extension. Y ends at H, the effective delivery deadline plus the original review duration. Seller extensions do not shift the choice interval. Each extension uses its original anchor and pre-agreed cap. D has a fixed duration.
- C returns residual principal to the respective parties. L pays the net proceeds and fee and returns remaining collateral. M refunds the price and forfeits remaining collateral. F forfeits both residual amounts. The same agreed pool policy applies to each amount in its own asset. Terminal states have no order writes.
