<!-- 由 SPEC/zh/spec-full.md §3 和 SPEC/commons/permissions-25.md @ #25生成。 -->
# 订单状态图 · Order transitions

[唯一权限表 / Permissions](permissions-25.md) · [中文规范 §3](../zh/spec-full.md) · [English §3](../en/whitepaper.md)

此图仅展示状态变化。每条边均须满足权限表的全部条件。截止等号即到期，到期本身不改变状态。所有主动付款、凭权结清、取消和调价均核对操作前 E。B 为买方，S 为当前非零卖方，R 为卖方有效收款权。

Only changes of state are shown. All permission guards apply. Equality means expiry, which alone does not move the order. Check expectedE on all direct settlements, cancellations and price changes. B is the buyer, S the current nonzero seller and R the effective collection right.

```mermaid
stateDiagram-v2
    [*] --> Initialized : createOrder / createAndDeposit
    Initialized --> Executing : E1 S acceptOrder
    Initialized --> Cancelled : E2 B or S cancelOrder
    Executing --> Reviewing : E3 S markReady before expiry
    Executing --> Settled : E4 B or S with R
    Executing --> Cancelled : E6 B at expiry / E7 S anytime
    Executing --> Cancelled : E14 S reduce to zero before expiry
    Reviewing --> Disputing : E10 B raiseDispute before expiry
    Reviewing --> Settled : E8 B or S with R before expiry
    Reviewing --> Settled : E9 anyone timeoutSettle at expiry
    Reviewing --> Cancelled : E11 S cancel / E14 S reduce to zero before expiry
    Disputing --> Settled : E12 B or S with R before expiry
    Disputing --> Cancelled : E15 S cancel / E14 S reduce to zero before expiry
    Disputing --> Forfeited : E13 anyone timeoutForfeit at expiry
```

图中「到期」包含截止时刻及之后。E4 的买方付款在履约到期后仍可执行。E14 仅适用于期内正额，进入 Cancelled。原本零额的订单可以免费完成、取消或罚没，三种终态的 E=0、R=false。

“At expiry” includes the deadline and later. E4 still permits B to pay after execution expires. E14 requires positive E and an open window and ends in Cancelled. An order that stays at zero can finish free, be cancelled or be forfeited. All terminal states have E=0 and R=false.
