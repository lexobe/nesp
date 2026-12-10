# Base Sepolia 测试网 CI/CD（issue #13）

本目录是 GitHub Actions 把 NESP 部署到 Base Sepolia（链 84532）并做公网验收的驱动。只用于公共测试网，没有主网入口，也不处理真实资金。

## 工作流

| 文件 | 触发 | 权限与密钥 | 作用 |
|---|---|---|---|
| `.github/workflows/ci.yml` | PR、push main、手动 | `contents: read`，无密钥 | 构建、全部 forge 测试、形式化模型防漂移与池帧检查、字节码清单（产物 `bytecode-manifest`）、本地链 journey a/b/c 与回放覆盖率（NESPCore 必须 100%） |
| `.github/workflows/testnet-rehearsal.yml` | 改动流水线的 PR、手动 | `contents: read`，无密钥 | 在链 ID 84532 的本地 anvil 上用公开测试助记词完整预演 testnet.yml（`rehearse.sh`） |
| `.github/workflows/formal.yml` | 改动合约或形式化的 PR、手动 | `contents: read`，无密钥 | 每个 Spec 合约跑一次 solc SMTChecker CHC；有反例或工具错误即失败，unknown 单列为未证明 |
| `.github/workflows/testnet.yml` | CI 在 main 上成功（workflow_run）、每 2 小时定时、手动 | 见下 | 公网部署与验收 |
| `.github/workflows/testnet-report.yml` | 由 testnet.yml 调用 | `issues: write`，无密钥 | 把运行的最新事件写到 #13，每个事件只写一次 |

testnet.yml 的作业：

1. `gate`（`contents: read`、`actions: read`，无密钥）。候选是 main 的当前提交，且必须有该提交 push 触发的成功 CI 运行；从该运行下载字节码清单。读取状态分支，决定继续进行中的运行、为新的 NESPCore 字节码开新运行，或什么都不做。运行在等暂停时间锁时，它读链上 `pauseEta` 与链上时间，离到期超过 `NESPV_MAX_WAIT`（900 秒）就不启动签名作业。这样签名作业最多空等 15 分钟（私有仓库按分钟计费），代价是时间锁到期后最多再等约 2 小时，由下一次定时作业继续。
   gate 同时决定签名作业检出哪份代码。main 当前提交的 CI 已通过时用它；否则用该运行自己的提交，前提是 `trusted_commit.sh` 确认这个提交在 main 上、且它推送到 main 时 CI 通过（状态分支没有保护，它记的提交不能直接信）。不满足时 gate 失败，并把原因写到 #13。
2. `deploy` 与 `run`（环境 `base-sepolia`，`contents: write` 只为推送状态分支，`actions: read` 只为下载清单）。只有这两个作业读得到环境密钥。`deploy` 部署、校验、给角色拨款后停止；`run` 继续 journey，直到完成或遇到时间锁。
3. `report-deploy` 与 `report`（`issues: write`，无密钥）把结果写到 #13。

环境 `base-sepolia` 的部署分支策略只允许 main，所以 PR、fork 和其他分支的作业拿不到密钥。工作流整体 `concurrency: nesp-base-sepolia`，同一时间只有一个运行在签名。第三方 action 都固定到提交 SHA，Foundry 固定为 v1.10.1。

## 环境配置

- 环境密钥 `NESP_TESTNET_MNEMONIC`：CI 专用、只放测试币的助记词。角色是 HD 索引 0 到 5（gov、client、contractor、newgov、outsider、feeto）。不得复用任何可能用于主网的助记词。
- 环境变量 `NESP_TESTNET_GOV`：该助记词索引 0 的地址。attach 在派生出的 gov 与它不一致时停止。
- 可选环境密钥 `BASE_SEPOLIA_RPC_URL`；不设时用 https://sepolia.base.org 。
- 仓库变量 `TESTNET_ISSUE`（可选，默认 13）。

## 运行阶段与状态分支

```
new -> attached -> part-a -> part-b -> part-c -> replayed -> swept -> done
```

- part-a 在 core2 上排期暂停；part-b 在第一个 `pauseEta` 之后执行暂停、核对 ErrPaused，并排期解除暂停；part-c 在第二个 `pauseEta` 之后执行解除暂停，核对终态（core2 未暂停、无待执行排期、治理为 newgov；core 从未暂停、治理为 gov），再验证充值恢复可用。时间锁从链上 `schedulePause` 收据所在区块的时间算起，用的是真实链上时间，不用 warp。
- replayed 导出全部链上交易，在 forge coverage 下回放，NESPCore 四项覆盖率必须 100%。
- swept 把各角色剩余的 ETH 转回 gov（每个角色最多留 1e13 wei 付转账费）。

状态分支 `testnet-state`（孤儿分支）保存 `current.json`（全部运行与当前运行）和 `runs/<run-id>/`（nespv 运行目录，不含 `state/mnemonic.txt`）：`state/run.json`、待确认的已签名交易 `state/pending/`、证据 `evidence/`、`evidence/deployment.json`（部署清单）、`status.json`。签名作业在每个阶段后和阶段中每 120 秒推送一次；推送前扫描助记词和六个角色私钥的十六进制（不分大小写），发现任何一个即拒绝推送。

## 中断、重复与重试

- 外部持久看护可用 `workflow_dispatch` 的 `resume_run_id` 固定到一个已有活动运行；gate 在 ID 不匹配（含已结束）或同时要求 `force_new` 时拒绝执行，不会转成新部署。
- `watchdog.py --run-id ID --state-dir DIR --until ISO_UTC` 可由现有电脑的用户 cron 每小时执行。它只读公开状态、链 ID 和链上 ETA，在距离 ETA 不超过 900 秒且没有活跃工作流时，从 main 调用上述限定恢复入口；遇 failed/blocked、活动 run 改变、结束或截止时间即停止调度。签名始终留在既有 GitHub 环境中。`--dry-run` 只记录决策。它是 GitHub schedule 缺席时的有限期后备，不能保证该电脑离线时触发。
- `audit_public.py --run-id ID --out FILE` 从 Git 的 `origin/testnet-state` 只读公开证据，逐笔复核回执、交易 calldata/金额/日志、规范区块与时间、五笔角色拨款及部署字节码与 CI 清单。预期回滚计入回滚数；错误数据和历史 view 返回值另由逐步回放验证。使用 `--ref` 可指定固定快照。
- `reconcile_public.py --run-id ID --out FILE` 在固定公共区块读所有订单和当事方可提余额，核对 ETH 与订单/已知测试币的资产是否覆盖 escrow、可提余额、捐赠池、锁定池。它依赖当前固定合约的 14 字段 Order ABI 和“只给订单当事方记账”的收款人集合；不会扫描任意外部代币。资产盈余单独报告，不当作订单充值或负债。可用 `--block` 与回执审计对齐。`direct-eth-to-core` 的 1 wei 直接转入不进入负债，不能声称合约资金已清零。
- `TESTS/onchain/runs/base-sepolia-bs-202612091955-8a368eb-part-a.json` 保存已验证的公共 part-a 序列：261 步、223 笔协议交易、89 次预期回滚，默认 forge 回放测试会核验它。五笔角色拨款另由回执审计核对。它尚未覆盖两次暂停执行，不能替代最终四项 100% 验收。

- runner 丢失：下一个作业从状态分支恢复，`nespv recover` 按各角色 nonce 找出已上链但未记录的交易，由原来的步骤认领，不重签；已有证据的步骤直接回放证据。
- 重复触发：同一 NESPCore 字节码已有结束的运行时，无论验收通过还是失败，gate 都不再自动部署，只有 workflow_dispatch 的 `force_new` 能重新部署；进行中的运行只会被继续。
- 失败：可重试的错误（RPC、回执超时）记为 `retry`，下一个定时作业重试，最多 4 次；步骤失败或余额不足记为 `failed` 或 `blocked`，修复后用 workflow_dispatch 的 `retry` 继续，或用 `force_new` 放弃并重新部署。
- 签名作业优先用 gate 选定的代码，前提是它构建出的字节码与该运行部署的相同；否则改用该运行自己的提交，且必须通过 `trusted_commit.sh`，不通过就把运行记为 blocked、不签名。每个作业的脚本提交记在 `jobs` 里。

## 信任边界

- 签名作业运行的代码只来自 main，且该提交推送到 main 时 CI 已通过。
- 平台限制：私有仓库在当前 GitHub 方案下不能给 main 设分支保护（API 返回 403）。所以"受信任的 main"实际等于有仓库写权限的人能推送的内容，状态分支 `testnet-state` 同理。解除这个限制需要付费方案或公开仓库，两者都未授权。
- 签名助记词只放测试币，与主网无关；资金上限就是 gov 地址里的余额。

## 预算

`TESTS/onchain/budget.json` 是全流程预演实测的 gas、交易数、最大 gas 上限和转出 ETH（`measure_budget.py` 生成）。`nespv budget base-sepolia` 按费率上限 0.05 gwei、1.3 倍 gas 余量、每笔 L1 费用（预言机上界，不低于 1e12 wei）乘 1.5 算出 gov 需要的总额。

## 本地预演

```bash
TESTS/onchain/ci/rehearse.sh /path/to/scratch     # anvil 链 84532，公开测试助记词，不推送
```
