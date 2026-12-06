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

单独运行：

```
FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 forge test --match-path TESTS/unit/CreateOrderFor.t.sol
TESTS/formal/run-smtchecker.sh
```

## CI

本仓库已配置 GitHub Actions（.github/workflows/ci.yml），在 push/PR 时自动执行：
- `forge build --sizes`
- `forge test -vvv`

并设置 `FOUNDRY_DISABLE_REMOTE_LOOKUPS=1` 以提高稳定性。
