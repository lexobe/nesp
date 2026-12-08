# 端到端最小流程（中文 · 占位）

- 创建订单 → 充值托管 → 承接 → 标记就绪 → 验收结清 → 提现
- 争议路径：发起争议 → settleWithSigs（EIP‑712；合约钱包按 ERC‑1271 校验；须在争议窗口到期前提交） → 提现
- 超时路径：发起争议 → timeoutForfeit
- 建单：买方钱包直接调用 `createOrder/createAndDeposit`，`client` 即调用钱包；`forfeitPolicy` 传 `0`（默认，存为捐赠）、`1`（捐赠）或 `2`（永久锁定），接单方可在 `acceptOrder` 前用 `getOrder` 核查
- 两步制（上层协议登记，信息性）：买方先在 NESP 直接建单，再到上层协议登记；卖方先在上层协议绑定身份，再由自己的钱包直接 `acceptOrder`；两笔交易不具有链上原子性（白皮书 §6.4）

TypedData 样例见 `EXAMPLES/settlement_typed_data.json`

