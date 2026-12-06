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

## 代下单（issue #4）相关测试

- `TESTS/unit/CreateOrderFor.t.sol`：`createOrderFor/createAndDepositFor` 的 47 个用例（含 fuzz）。覆盖：买方取参数、调用方出资且不动 `client` 的余额与授权、事件顺序 `OrderCreated → OrderCreatedFor → EscrowDeposited`、零 `client`/自成交/暂停回滚、`creator` 在各状态均无权限、退款与结清归 `client`、重入保护、直接下单入口不变。
- `TESTS/invariant/`：Handler 新增 `createAndDepositForETH/ERC20`（由固定的 `creator` 代下单），新增不变量 `invariant_CreatorHasNoClaims`。
- `TESTS/formal/`：solc SMTChecker（CHC）形式化验证，不属于 `forge test`；运行方式与结果见 `TESTS/formal/README.md`。

## 争议到期、充值防护与 ERC‑1271 相关测试

合入 PR #2 的合约修复（不含其 `.cursor/skills` 验证技能与 TLA+ 模型），并按 issue #4 §2 为 `settleWithSigs` 增加 ERC‑1271：

- `TESTS/unit/ERC1271Settlement.t.sol`（17 个，含 fuzz）：合约钱包作为 `client`（经 `createAndDepositFor` 指定）或 `contractor`（经 `execute` 承接、标记就绪、提现）均可协商结清，含手续费与双方都是钱包；钱包拒绝/撤销、回滚、返回数据不足、校验中写状态、未实现 ERC‑1271 的合约、跨订单重放、nonce 不符、代下单调用方冒充当事方、争议到期均回滚；有代码的签名者不回退 ECDSA；外部账户的高 `s` 签名仍被拒绝。钱包 mock 在 `CONTRACTS/mocks/MockERC1271Wallet.sol`。
- `TESTS/unit/DisputeExpiry.t.sol`（8 个，含 fuzz）：`now == disputeStart + D_dis` 起签名结清回滚 `ErrExpired`（签名 deadline 更晚也一样），前一秒仍可结清；到期后只能 `timeoutForfeit`，双方与代下单调用方无可提余额，非治理地址提取罚没回滚；`withdrawForfeit` 的 ERC‑20 余额差不等于 `amount` 时整笔回滚。
- `TESTS/unit/DepositReentrancy.t.sol`（2 个，取自 PR #2）：`depositEscrow`/`createAndDeposit` 在代币回调中重入取消订单被拒绝。
- `TESTS/unit/ErrorCodes.t.sol`：新增 PR #2 的 2 个 `ErrOrderNotFound` 用例（ETH 与 ERC‑20）。
- `TESTS/unit/Signatures.t.sol`：原先注释掉的 `test_E12_RevertWhen_DisputeTimeout` 断言已启用，签名 deadline 设在争议到期之后。
- `TESTS/invariant/`：actor 中加入一个 ERC‑1271 钱包；新增动作 `driveToDispute`、`settleWithSigs`、`settleWithSigsAfterExpiry`、`withdrawForfeitAsGovernance/AsNonGovernance`；新增不变量 `invariant_NoSignatureSettlementAfterDisputeExpiry`、`invariant_OnlyGovernanceWithdrawsForfeit`。
- 签名测试的公共辅助在 `TESTS/SigTestBase.sol`。

单独运行：

```
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test --match-path TESTS/unit/CreateOrderFor.t.sol
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test --match-path 'TESTS/unit/{ERC1271Settlement,DisputeExpiry,DepositReentrancy}.t.sol'
TESTS/formal/run-smtchecker.sh
```

## CI

本仓库已配置 GitHub Actions（.github/workflows/ci.yml），在 push/PR 时自动执行：
- `forge build --sizes`
- `forge test -vvv`

并设置 `FOUNDRY_DISABLE_REMOTE_LOOKUPS=1` 以提高稳定性。
