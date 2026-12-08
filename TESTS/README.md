# 测试指南

- 工具：Foundry
- 样例：直通结清（无争议）、签名协商结清、争议超时没收
- 守卫：时间窗口与主体约束（E1–E13），终态清零与三笔记账守恒

## 运行所有测试

建议关闭远程签名查询，避免在部分 macOS 环境触发 SystemConfiguration 崩溃：

```
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test
```

首次环境如需下载 solc，对网络有要求；此与 `FOUNDRY_DISABLE_REMOTE_LOOKUPS` 无冲突。

## 直接建单（issue #9，取代 issue #4 的代下单）

issue #9 删除了 `createOrderFor/createAndDepositFor` 与 `OrderCreatedFor`（白皮书 CHG‑2026‑12‑08b）。两个建单入口的 `client` 都是调用钱包 `msg.sender`。

- `TESTS/unit/DirectCreate.t.sol`（43 个，含 fuzz）取代 `TESTS/unit/CreateOrderFor.t.sol`（47 个，最后一次存在于 9a77b32）。仍适用的性质改在直接入口上测：买方是调用钱包（外部账户与合约钱包都测，`tx.origin` 不是买方）、出资方是调用方且不扣第三方的授权、事件顺序 `OrderCreated → (EscrowDeposited →) ForfeitPolicySet`、自成交/零 `contractor`/暂停/费用验证器回滚、为不属于自己的订单出资（`depositEscrow` 赠与）的地址在各状态均无权限也收不到记账、退款与结清归 `client`、建单时代币回调重入被拒绝；退役的选择器调用回滚；白皮书 §6.4 的只读核对（不存在的订单读出全零、状态取值 0–6、固定字段、零手续费判据）。
- 随代下单入口一起退役、未迁移的用例：存储指定的 `client`、与直接入口共用订单号序列、`OrderCreatedFor` 的发出与顺序（含 `client == 调用方` 时仍发）、零 `client` 回滚（2 个）、调用方可以是 `contractor`、代下单与 `createOrder` 的逐字段比对 fuzz。它们只描述已删除的入口；查看原文用 `git show 9a77b32:TESTS/unit/CreateOrderFor.t.sol`。
- `TESTS/invariant/`：Handler 的 `createAndDepositForETH/ERC20` 换成 `outsiderTopUp`（固定的 `outsider` 为随机订单赠与托管款），`invariant_CreatorHasNoClaims` 改为 `invariant_OutsiderHasNoClaims`（`outsider` 不会成为任何订单的当事方，也收不到任何记账）。
- `TESTS/formal/`：solc SMTChecker（CHC）形式化验证，不属于 `forge test`；运行方式与结果见 `TESTS/formal/README.md`。

## 罚没去向选择与捐赠池（issue #8）

- `TESTS/unit/ForfeitPolicy.t.sol`（13 个，含 fuzz）：两个建单入口对默认值与显式 `Donate/Lock` 的入库与事件、越界取值回滚、`getOrder` 第 14 个字段、选择不可变、按选择分流（ETH 与 ERC‑20）、重复罚没回滚、两种选择的超时守卫一致、捐赠 100 与锁定 200 时最多提取 100、只有治理能提取捐赠池、额外资产另计、非罚没路径与选择无关的差分检查。
- `TESTS/unit/ForfeitPool.t.sol`：默认路径（存为捐赠）的回归。
- `TESTS/invariant/`：新增 `invariant_LockedIsLockForfeits`、`invariant_DonationIsDonateForfeitsLessWithdrawn`、`invariant_PolicyFixedAtCreation`、`invariant_OnlyGovernanceWithdrawsDonation`；资金守恒加入锁定额与 `sendExtra` 送入的额外资产。

## 争议到期、充值防护与 ERC‑1271 相关测试

合入 PR #2 的合约修复（不含其 `.cursor/skills` 验证技能与 TLA+ 模型），并按 issue #4 §2 为 `settleWithSigs` 增加 ERC‑1271：

- `TESTS/unit/ERC1271Settlement.t.sol`（17 个，含 fuzz）：合约钱包作为 `client`（自己经 `execute` 调用 `createAndDeposit`）或 `contractor`（经 `execute` 承接、标记就绪、提现）均可协商结清，含手续费与双方都是钱包；钱包拒绝/撤销、回滚、返回数据不足、校验中写状态、未实现 ERC‑1271 的合约、跨订单重放、nonce 不符、非当事方冒充当事方、争议到期均回滚；有代码的签名者不回退 ECDSA；外部账户的高 `s` 签名仍被拒绝。钱包 mock 在 `CONTRACTS/mocks/MockERC1271Wallet.sol`。
- `TESTS/unit/DisputeExpiry.t.sol`（8 个，含 fuzz）：`now == disputeStart + D_dis` 起签名结清回滚 `ErrExpired`（签名 deadline 更晚也一样），前一秒仍可结清；到期后只能 `timeoutForfeit`，双方与第三方均无可提余额，非治理地址提取捐赠池回滚；`withdrawDonation` 的 ERC‑20 余额差不等于 `amount` 时整笔回滚。
- `TESTS/unit/DepositReentrancy.t.sol`（2 个，取自 PR #2）：`depositEscrow`/`createAndDeposit` 在代币回调中重入取消订单被拒绝。
- `TESTS/unit/ErrorCodes.t.sol`：新增 PR #2 的 2 个 `ErrOrderNotFound` 用例（ETH 与 ERC‑20）。
- `TESTS/unit/Signatures.t.sol`：原先注释掉的 `test_E12_RevertWhen_DisputeTimeout` 断言已启用，签名 deadline 设在争议到期之后。
- `TESTS/invariant/`：actor 中加入一个 ERC‑1271 钱包；新增动作 `driveToDispute`、`settleWithSigs`、`settleWithSigsAfterExpiry`、`withdrawDonationAsGovernance/AsNonGovernance`（#8 前名为 `withdrawForfeit*`）；新增不变量 `invariant_NoSignatureSettlementAfterDisputeExpiry`、`invariant_OnlyGovernanceWithdrawsDonation`。
- 签名测试的公共辅助在 `TESTS/SigTestBase.sol`。

单独运行：

```
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test --match-path 'TESTS/unit/{DirectCreate,ForfeitPolicy}.t.sol'
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test --match-path 'TESTS/unit/{ERC1271Settlement,DisputeExpiry,DepositReentrancy}.t.sol'
TESTS/formal/run-smtchecker.sh
```

## CI

本仓库已配置 GitHub Actions（.github/workflows/ci.yml），在 push/PR 时自动执行：
- `forge build --sizes`
- `forge test -vvv`

并设置 `FOUNDRY_DISABLE_REMOTE_LOOKUPS=1` 以提高稳定性。
