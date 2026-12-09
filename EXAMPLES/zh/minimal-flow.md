# 端到端最小流程（中文 · 占位）

- 创建订单 → 充值托管 → 承接 → 标记就绪 → 验收结清 → 提现
- 争议路径：发起争议 → settleWithSigs（EIP‑712；合约钱包按 ERC‑1271 校验；须在争议窗口到期前提交） → 提现
- 超时路径：发起争议 → timeoutForfeit
- 代下单：调用方以 `createAndDepositFor(client, …)` 代付托管款 → 之后流程同上；订单权限与退款归 `client`

TypedData 样例见 `EXAMPLES/settlement_typed_data.json`

