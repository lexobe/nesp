<!-- 依据 SPEC/zh/spec-full.md @ #25。协议变更请先改中文规范。 -->
# 先退 40，再处理剩余 60

[权限表](../../SPEC/commons/permissions-25.md) · [状态图](../../SPEC/commons/state-25.md) · [中文规范 §3–4](../../SPEC/zh/spec-full.md)

B 为买方，S 为另一钱包，Z 为零地址，P 为验证器认可的非零费收方。金额为资产最小单位。示例每行终局独立执行。

1. B 调用 `createOrder(Z,S,0,0,0,P,500)` 得到 id。默认罚没去向为 Donate。如需永久锁定，B 在接单前调用 `setForfeitPolicy(id,2)`。
2. 第三方调用 `depositEscrow(id,100)` 并附 100 wei。S 调用 `acceptOrder(id)`。E=100，`contractorCanSettle(id)` 返回 false。若先接单，普通入金回滚。
3. S 在履约期调用 `markReady(id)`，B 在验收期调用 `raiseDispute(id)`。S 在争议期调用 `decreaseAmount(id,100,60)`，B 调用 `withdraw(Z)` 提走 40。
4. S 迟到的 `cancelOrder(id,100)` 因 E=60 回滚，状态、余额和日志不变。以下任选一行。

|动作|结果|
|---|---|
|争议期 S 调用 `cancelOrder(id,60)`|再退 60，然后 Cancelled，viaDecrease=false|
|争议期 S 调用 `decreaseAmount(id,60,0)`|同样只再退 60，然后 Cancelled，viaDecrease=true|
|争议期 B 调用 `settle(id,60)`|付费成交，S 可提 57，P 可提 3|
|争议期 B 调用 `depositEscrow(id,60,20)` 附 20 wei，S 随即调用 `settle(id,80)`|累计实收 120，已退 40，S 可提 76，P 可提 4|
|争议截止时或之后任何人调用 `timeoutForfeit(id)`|仅 60 按冻结去向罚没|

两种全退均先发一次 BalanceCredited(Refund)，再发一次 Cancelled，不发 AmountAdjusted 或 Settled。入金只计 EscrowDeposited。加价即授权 S 在有效期内结清全部新 E，交付前也一样。

## 零额与费率

另建同样订单且不入金。接单后 B 调用 `settle(id,0)` 或在交付后由任何人于验收到期调用 `timeoutSettle(id)` 即免费完成。若进入争议，S 在期内可调用 `cancelOrder(id,0)` 取消，无退款分录。若争议到期则只能触发零额罚没。零额不能再降。

两笔 19 按每单 500 bps 各收 0，不能合并计费。1 单位按 10000 bps 收 1 时仍是付费成交。两种建单即使 P 换成 Z 也拒绝 10001 或 65535 bps。ERC-20 示例将资产参数换成代币地址，每位付款人先授权核心合约，入金不附 ETH，提款用 `withdraw(tokenAddr)`。上层登记、身份绑定与核心交易仍非原子操作。
