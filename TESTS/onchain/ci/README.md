# Base Sepolia 测试网 CI/CD（issues #13 / #20 / #25）

本目录是 GitHub Actions 把 NESP 部署到 Base Sepolia（链 84532）并做公网验收的驱动。只用于公共测试网，没有主网入口，也不处理真实资金。

## 工作流

| 文件 | 触发 | 权限与密钥 | 作用 |
|---|---|---|---|
| `.github/workflows/ci.yml` | PR、push main、手动 | `contents: read`，无密钥 | 构建、全部 forge 测试、形式化模型防漂移与池帧检查、字节码清单（产物 `bytecode-manifest`）、本地链 journey a/b/c 与回放覆盖率（NESPCore 必须 100%） |
| `.github/workflows/testnet-rehearsal.yml` | 改动流水线的 PR、手动 | `contents: read`，无密钥 | 在链 ID 84532 的本地 anvil 上用公开测试助记词完整预演 testnet.yml（`rehearse.sh`） |
| `.github/workflows/formal.yml` | 改动合约或形式化的 PR、手动 | `contents: read`，无密钥 | 每个 Spec 合约跑一次 solc SMTChecker CHC；反例、工具错误、缺失及 unknown 均阻断 |
| `.github/workflows/testnet.yml` | CI 在 main 上成功（workflow_run）、每 2 小时定时、手动 | 见下 | 公网部署与验收 |
| `.github/workflows/testnet-report.yml` | 由 testnet.yml 调用 | `issues: write`，无密钥 | 把运行的最新事件写到对应 issue，每个事件只写一次 |

testnet.yml 的作业：

1. `gate`（`contents: read`、`actions: read`、`issues: read`，无密钥）。所有新部署使用同一非秘密仓库变量 `TESTNET_CANDIDATE_COMMIT` 固定候选，且必须有该提交 push 到 main 时成功的 CI；从该运行下载字节码清单。未登记有效 pin 或显式候选不匹配时跳过新部署；活动运行恢复优先，不依赖新版 pin。读取状态分支后决定继续活动运行、部署已固定的新字节码，或不做操作。运行在等暂停时间锁时，它读链上 `pauseEta` 与链上时间，离到期超过 `NESPV_MAX_WAIT`（900 秒）就不启动签名作业。这样签名作业最多空等 15 分钟，时间锁到期后由下一次定时作业继续。
   `workflow_gate.py` 是工作流实际执行的完整只读顺序：先读取固定的 testnet-state/current 快照，再决定恢复或新部署。活动/限定恢复路径不解析或校验任何新 pin；需要签名时仅验证该 run 原提交在 main、记录的 CI 为同提交成功 main push，下载它的真实 CI 清单并与运行清单/运行码匹配，精确检出原提交。没有恢复任务时才检查共同 pin、新提交 main 祖先/成功 push CI 及其真实清单。两种路径任一不满足自身来源验证均不签名，坏新候选不会卡住旧恢复。状态分支没有保护，记录本身不构成信任来源。
2. `deploy` 与 `run`（环境 `base-sepolia`，`contents: write` 只为推送状态分支，`actions: read` 只为下载清单）。只有这两个作业读得到环境密钥。`deploy` 部署、校验、给角色拨款后停止；`run` 继续 journey，直到完成或遇到时间锁。
3. `report-deploy` 与 `report`（`issues: write`，无密钥）把结果写到该次运行的 issue，未标注版本的旧运行仍为 #13。

环境 `base-sepolia` 的部署分支策略只允许 main，所以 PR、fork 和其他分支的作业拿不到密钥。工作流整体 `concurrency: nesp-base-sepolia`，同一时间只有一个运行在签名。第三方 action 都固定到提交 SHA，Foundry 固定为 v1.10.1。

## 自托管运行器

所有直接作业都要求 GitHub 的 `self-hosted`、`linux`、`ARM64` 和一个专用标签。仓库不回退到 GitHub 托管机。

|专用标签|作业|权限边界|
|---|---|---|
|`nesp-ci`|CI 构建与回放、Formal 的 prove 与 summary、本机预演|只读。PR 仅调度同仓库来源，包括汇总作业。fork 的跳过状态不能作为验收证据。|
|`nesp-testnet`|gate、deploy、run、audit-public、两个调用复用的 report|沿用 main 条件。仅 deploy、run 使用 `base-sepolia`，只有它们可以写状态分支。report 与公开审计没有签名环境。|

[标签匹配](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/use-in-a-workflow)只决定调度。运营方应对两池使用独立 VM 和不同的临时用户，每个作业使用新的无 sudo 账户、独立工作区和临时目录，作业结束后销毁。对不受信任代码使用隔离的可丢弃环境。不要挂载实际钱包、个人主目录或宿主控制接口。将测试网池限制为可信仓库和已审工作流，保留环境仅允许 main 的部署策略。仓库内的条件不能代替[运行器访问控制](https://docs.github.com/en/actions/reference/security/secure-use)。PR 仍需审查工作流变更。切换测试网须等适配提交在 main 通过原验收。

### 镜像与离线工具预检

预装 Ubuntu 24.04 ARM64、兼容现有固定 Actions 的运行器、Git 2.43 以上、Bash、tar、coreutils、grep、sed、iproute2 的 ss、CA 证书和可读的 /proc。工具和 venv 对作业账户只读。将 /opt/nesp/venv/bin 和 /opt/nesp/bin 放在 PATH 前端。只在制备镜像时获取工具。检出仓库和子模块、GitHub API、工件与获准的测试网访问仍需相应连接。

|位置|内容|
|---|---|
|`/opt/nesp/bin/`|[Foundry v1.10.1](https://github.com/foundry-rs/foundry/releases/tag/v1.10.1) linux_arm64 的 forge、cast、anvil、chisel。压缩包 SHA256 为 `a040ac0f6ec0953ede57a7a130d46b43f185a5167feb69856e37ef03710b230d`。|
|`/opt/nesp/bin/solc-0.8.24`|[Linux amd64 原件](https://binaries.soliditylang.org/linux-amd64/list.json) e11b9ed9，由 VM 中的 Rosetta 透明执行。保留原始 ELF，不能用同名包装器替换。通过 FOUNDRY_SOLC 显式供构建和 AST 检查。|
|`/opt/nesp/bin/solc-0.8.31`|[Linux ARM64 原件](https://binaries.soliditylang.org/linux-arm64/list.json) fd3a2265。仅原生 CHC 设置 SOLC。|
|`/opt/nesp/venv`|Python 3.12 和 [z3-solver 4.13.3.0](https://pypi.org/project/z3-solver/4.13.3.0/) manylinux_2_34_aarch64，wheel SHA256 为 `ab5057cb1f4680406a232d2c1d968daaf69fae10685baa0887b85ca8e938a5cf`。预检 bin/z3、z3py、lib/python3.12/site-packages/z3/lib/libz3.so。|
|`/opt/nesp/tla2tools-1.7.4.jar`|沿用仓内摘要，构建作业将验证过的 JAR 复制到三个 TLC 技能的 tools 目录。|
|`/usr/bin/java`、`/usr/bin/gh`|OpenJDK 21、GitHub CLI 2.x。|

安装文件摘要与运行时版本检查由 [runner.py](runner.py) 统一维护。在目标 VM 仓库根以作业用户先运行以下命令。第一条不修改环境。第二条核验预检拒绝条件、作业分流、依赖与四个并存 Anvil 的回环归属，仅查询链 ID，不提交交易。

```sh
/opt/nesp/venv/bin/python3 -I TESTS/onchain/ci/runner.py all
/opt/nesp/venv/bin/python3 -B TESTS/onchain/ci/test_runner.py -v
```

实际作业使用 `--actions` 按所需角色检验宿主、工具和检出身份。检查失败即停止，不自动安装或切换工具。每个作业使用运行器分配的临时账户和原始 HOME，保留 checkout 设置的 Git 临时认证。预演 Git 身份仅限该步骤。31337 旅程用 RUNNER_TEMP 下的独立目录。预演只运行一次性回环 Anvil，签名环境和实际测试账户不参与。预检通过不能替代完整回归、原生证明或链上验收。

31337 旅程与 84532 预演均从 127.0.0.1 动态选择可用端口。若提供 NESP_SLOT，须为 ci1 至 ci4 之一。它不决定端口。本机可显式设置 REHEARSE_PORT 复验指定端口。两个入口均先核对实际启动的 Anvil PID 持有该回环监听端点和预期链 ID，端口抢占、归属不符或节点提前退出时须停止。每槽工作用户与工作目录仍须隔离。

PR 作业检出 GitHub 的测试合并提交，核对 HEAD 与 GITHUB_SHA。CI 构建获取完整历史用于旧版独立回放。Formal 仍按原合约矩阵、并行上限 4、每题原预算、307 项完整求解和逐组回执审计验收，unknown 也会阻断。summary 只读本次工件。不能将未调度、失败或缺失的检查计为通过。

签名作业根目录仍检出 gate 选定的 code_ref，预检再核其提交。为兼容迁移前的历史版本，另从本次可信 main 工作流的 github.sha 稀疏检出 `.runner-adapter`，只使用其中的预检和复合动作。实际构建、清单、受信提交检查及 sign_job.sh 仍取自选定的根目录源码。原有历史恢复与候选 pin 分开，不能把运行器迁移提交自动当成部署候选。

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
- `TESTS/onchain/archive/7563208/` 原样保存改选功能之前的回放（含旧版公共 part-a 的 261 步、223 笔协议交易、89 次预期回滚）。按目录内指纹核对，用旧源 7563208 回放；新版默认回归只读 `runs/` 中独立生成的新证据。旧 part-a 尚未覆盖两次暂停执行，不能替代最终验收。旧 #13 的 `testnet-state`、地址、时间锁与续跑不因归档而改变。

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

## #25 发布顺序

本版预算使用 `628c93f` 的回环预演。373 步中有 310 笔交易（含 5 笔部署脚本交易）和 63 次读取。5 个测试角色已有夹具余额，无需分发。另有 5 笔归集，所以 `measure_budget.py` 记录 315 笔发送。计算时部署和角色成本分列，归集单独留费，另按最多 5 次分发预留。实际测试链费用和余额须在启动前重新核对。

复验用 `TESTS/onchain/ci/rehearse.sh` 和空的工作目录。核对 `done done`、覆盖率、账务及该目录的 `budget.json`。运行编号、区块时间与时锁等待会变化。测试链需要两次真实的 86400 秒等待，预演的时间跳转仅在本地生效。

新版使用 `release.json` 的 issue=25 和前序 `bs-202612120356-3c68703`。候选的源码、清单和成功 push CI 绑定到同一个受审 main 提交。现有活动运行优先恢复，旧 #13、#20 的地址、记录、回放和历史报告保持隔离。

#20 的部署提交为 `3c68703d2ef604c8d057a341c776738d3d6c01fb`，执行工作流为 49211681398，终态快照为 `23e1fd1376274b92dfbbcc2e658148b8e106a323`，终态区块为 71501545。按 [公开审计恢复](AUDIT-RECOVERY.md) 运行独立的仅审计工作流，以该次 `final-public-audit` 和真实非作者最终签收为依据，由维护者通过 PR 登记 `acceptances/bs-202612120356-3c68703.json`。仅有 done/done、原执行的收据审计或本机证明都不足以通过门禁。

在登记和候选均获审合并、对应 main push CI 成功后，才可固定新版候选。沿用原有保护环境、预算、唯一活动运行、两期 86400 秒时间锁和全回放覆盖要求。每次公网验收独立创建运行与地址。预演仅在回环 RPC 且禁用状态推送时免查公网前序，报告归属仍取本版 issue。旧版 `release_watch.py` 只供原 #20 队列使用，不用于启动 #25。

## #20 串行候选与持久队列（历史）

全局锁、单个 `active` 和六个共享签名账户保持不变。`release.json` 要求
`bs-202612091955-8a368eb` 的 stage/status 为 done，且最后一次工作流（含回执审计和报告）成功，
才可部署不同字节码；`force_new` 不能跳过旧运行优先门禁。旧运行恢复若与 main 构建不同，
仍回退其受信任原提交 8a368eb，不用新版 ABI/旅程驱动旧地址。

审核合入并且 main push CI 成功后，才把最终完整 SHA 登记到非秘密仓库变量
`TESTNET_CANDIDATE_COMMIT`，同时核对本机队列中的相同 SHA。schedule、workflow_run 及
无显式输入的 workflow_dispatch 全部选择这个 pin；main 从 A 前移到 B 也仍选择 A，
包括 A/B 字节码相同的情况。显式 `candidate_commit=B` 不会默默改成 A；gate 拒绝新部署，
已有活动运行仍按原 run 恢复。无 pin 时仅允许活动恢复，不按当前 main 补开新部署。
gate 和签名驱动在创建新 run 前都要求候选精确等于 pin；Runner 在读取签名配置前还核对本地 Git HEAD 等于请求提交。本机队列也读取同一仓库变量，
不匹配即停派。`test_candidate_pin.py` 检查跨入口选择，`test_workflow_gate.py` 执行真实编排器和 trusted_commit.sh，使用模拟 git/gh 与只读本机假 RPC 检查完整顺序、旧可信清单及拒签路径，不改生产 pin 或广播。

候选必须已在 main 上、拥有成功 push CI。gate 从该提交读取发布策略和 CI 清单；
新部署精确检出该版本。所有签名仍只在已有
`base-sepolia` 环境内进行，不向托管 runner 复制本机终端访问配置。

本机 `release_watch.py` 使用原 :21 续接调度，配置保存在仓库外持久目录。
preparing 不读取公网或派发；审核合入后记录版本、runtime SHA-256、CI 和非作者链接才启用。
PR 提交后 review_pending 仅订阅固定 HEAD 的三类 CI 结果与新评论/复核，关键结果
留证并唤醒原线程；收到评论不是复核通过，且该状态绝不进入部署选择。
它在旧 run 成功后重新检查公共 gas/预算和六个角色 latest/pending nonce，向已有工作流请求新版；
每次请求及通知先保存意图，同键不盲目重复。新 run 的 issue=20、独立地址及
`audit_start_block` 隔离旧回执，绝不重置共享钱包 nonce。审计以锚点 nonce 到最终区块 nonce
为完整区间；已结束运行固定 final.block，后续新版交易不会污染旧验收。

阶段变化先留 #20 链接再通知 mac/t1，并校验原 Tony 终端身份后唤醒同一线程。
送达不代表执行完成，stage done 也不代表非作者终验完成。拒绝/不确定不强制重试。
此队列及 mainnet-test-ready 独立待办不随旧 #13 关闭或原看护截止移除；新版就绪必须使用
#20 同版公网 b/c、真实时间锁、回放、资金/治理、CI、非作者及形式化剩余项门槛。
若需要协调，记录具体阻碍；旧运行通过不能报新版可准备正式链测试。

固定候选是发布元数据，不能写入助记词、RPC 凭据或私钥。登记属于既有 CI/CD 配置，
不增加外部系统或 runner 权限；仓库写权限持有者可改 pin，与既有 main 的信任边界一致。

## 本地预演

```bash
TESTS/onchain/ci/rehearse.sh /path/to/scratch     # anvil 链 84532，公开测试助记词，不推送
```

新本地节点没有旧公网运行。rehearse 显式设置 TESTNET_REHEARSAL=1，其空前驱策略仅在
loopback RPC 且 TESTNET_STATE_PUSH=0 时生效，否则拒绝。公共前驱优先、失败、审计工作流
门禁由 test_resume_guards.py 和 test_release_queue.py 独立检查；本地 warp 不计真实时间锁。
预演结束前输出完整部署与旅程测量到 scratch/budget.json，供核对后更新预算基线。

### Runner 的保证边界

独立CLI的HEAD/pin及调用者提供的本地/CI清单一致性检查，不等于远端来源授权，不能拿自行构造的清单证明受信任。只有受保护Actions通道先验证main祖先、成功main push CI、从该运行下载的真实清单及精确checkout，才提供这里描述的签名来源绑定。旧恢复与新部署分别验证，且旧恢复不依赖新pin有效。
