# 端到端最小流程（中文 · 占位）

- 创建订单 → 充值托管 → 承接 → 标记就绪 → 验收结清 → 提现
- 争议路径：发起争议 → settleWithSigs（EIP‑712；合约钱包按 ERC‑1271 校验；须在争议窗口到期前提交） → 提现
- 超时路径：发起争议 → timeoutForfeit
- 建单：买方钱包直接调用 `createOrder/createAndDeposit`，`client` 即调用钱包；订单的罚没去向初始为捐赠（`Donate`），建单不带去向参数
- 罚没去向（白皮书 §2.6）：订单处于 `Initialized` 时，`client` 可多次调用 `setForfeitPolicy(orderId, 1|2)`（`1` 捐赠，`2` 永久锁定）；`acceptOrder` 冻结执行时的值且不核对预期值，接单前读取不构成保证，接单后用 `getOrder` 确认
- 两步制（上层协议登记，信息性）：买方先在 NESP 直接建单，再到上层协议登记；卖方先在上层协议绑定身份，再由自己的钱包直接 `acceptOrder`；两笔交易不具有链上原子性（白皮书 §6.4）

TypedData 样例见 `EXAMPLES/settlement_typed_data.json`

