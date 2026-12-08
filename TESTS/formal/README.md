# 形式化验证：代下单入口（issue #4）

范围：`createOrderFor` / `createAndDepositFor`（白皮书 §6.1–§6.3），以及这些入口创建的订单在后续入口中的权限与资金去向。本目录不属于 `forge test`。

## 方法

- **工具**：solc SMTChecker 的 CHC 引擎（z3 Spacer）。"proved safe"是对所有调用者、`msg.value`、参数和存储状态成立的证明，不是抽样测试。
- **模型提取**：`extract_model.py` 从 `CONTRACTS/core/NESPCore.sol` 逐字复制订单生命周期代码，生成 `generated/NESPCoreModel.sol`。它只做六项机械变换，每项都有锚点校验，源码一变就报错：
  1. 被提取函数改为 `internal`、去掉 `payable`，由规约在内部调用，`msg.sender`/`msg.value` 保持为交易本身的值；
  2. 内联局部别名 `Order storage order = _orders[id]`（SMTChecker 经局部存储指针会报虚假反例）；
  3. `_depositEscrow` 中的 ERC‑20 拉款（SafeERC20 + 余额差校验）换成 `_modelTransferFrom`：一次成功的 transferFrom，记录扣款方与金额；
  4. `revert ErrX()` 改为 `revert("ErrX")`（SMTChecker 不支持自定义错误，会把这类 revert 当成不回滚）；
  5. 费用验证器的 view 调用换成"对每组输入任意但固定"的判定（#4 未改动费用路径；对未知代码的外部调用会让编码爆炸）；
  6. `_credit` 末尾加一次 `_modelRecordCredit`，只写幽灵变量（记给谁、多少、收款方是否为该单的当事方）。
- **第二个模型**：同一脚本的 `escrow` 配置另外生成 `generated/NESPCoreEscrowModel.sol`，供托管账本规约使用，见下文“托管账本”。
- **防漂移**：`extract_model.py --check` 在合约已改而模型未重新生成时失败；`run-smtchecker.sh` 每次运行前先做这项检查。合约改动后运行 `python3 TESTS/formal/extract_model.py`，复核生成的 diff 后再验证。
- **任意状态**：`AnyStateHarness` 用 `env*` 事务把订单字段、可提余额、暂停位和费用验证器设为任意值，因此每条性质在任意存储状态下成立，而不只是在生命周期能走到的状态下成立。
- **规约**：`CreateOrderForSpec.sol`。每个 `prove*` 函数在内部调用真实入口，然后断言；能执行到断言，说明调用没有回滚。

## 性质与结果

运行于 2026‑12‑06：solc 0.8.31、z3 4.13.3（经 `z3shim`），单查询超时 120 s。合入 PR #2 的合约修复（`depositEscrow`/`createAndDeposit` 加 `nonReentrant`、向不存在订单充值回滚）后重新提取模型并重跑：合计 36 个断言，35 个证明，1 个未证出，0 个反例。上一轮（改动前）为 34 个证明、2 个未证出，F6′ 从 unknown 变为证明；Spacer 的结果对模型细节敏感。

| 编号 | 性质 | 规约函数 | 结果 |
|---|---|---|---|
| F1 | `createOrderFor` 存储的 `client` 等于参数，与调用者无关；订单号递增，状态为 Initialized，escrow 为 0 | `SpecForCreate.proveForStoresDesignatedClient` | 证明（7/7） |
| F2 | `client == 0`、`contractor == 0` 或 `contractor == client` 时不会建单 | `SpecForCreate.proveForRejectsInvalidParties` | 证明（3/3） |
| F3 | `createOrder` 的 `client` 仍是调用者（旧入口不变） | `SpecForCreate.proveDirectEntryClientIsCaller` | 证明（1/1） |
| F4 | `createAndDepositFor`（ETH）：`escrow == msg.value == amount > 0`，`client` 等于参数 | `SpecForFunding.proveForETHFundedByCaller` | 证明（5/5） |
| F5 | `createAndDepositFor`（ERC‑20）：只扣款一次，扣款方是调用者，金额为 `amount`；从不扣 `client` | `SpecForFunding.proveForERC20FundedByCaller` | 证明（5/5） |
| F6 | `acceptOrder/markReady/extendReview` 仅限 contractor；`extendDue` 仅限 client；`raiseDispute/cancelOrder` 仅限双方 | `SpecForPermissions` 中除 `proveApproveOnlyClient` 外的 6 个 `prove*` | 证明（6/6） |
| F6′ | `approveReceipt` 仅限 client | `SpecForPermissions.proveApproveOnlyClient` | 证明（1/1；上一轮为 unknown） |
| F7 | `cancelOrder` 后状态为 Cancelled、escrow 清零；escrow > 0 时恰好记账一笔，记给 `client`，金额等于原 escrow | `SpecForPayouts.proveCancelRefundsClient` | 证明（6/6） |
| F8 | 结清（`approveReceipt`/`timeoutSettle`）只记账给该单的 client、contractor、feeRecipient | `SpecForPayouts.proveSettleCreditsOnlyParties` | 证明（1/1） |
| F8′ | 结清后 escrow 清零 | `SpecForPayouts.proveSettleCreditsOnlyParties` | **未证出**（求解器返回 unknown） |

由 F1、F5、F6、F7、F8 可得 issue #4 的核心结论：代下单的调用者（`creator`）既不会被记为买方，也不获得任何订单权限，取消和结清时也不会收到任何记账。

2026‑12‑06 加入托管账本规约后，模型与本规约均未改动，重跑 `SpecForPayouts` 得到 6 个证明、2 个未证出：F7 的 `modelCreditCount == 1`（第 185 行）和 F8 返回 unknown，F8′ 反而证明。Spacer 的结果会随运行波动，unknown 不是反例。

2026‑12‑08 重跑全部规约（模型与规约未改，solc 0.8.31，z3 4.13.3 经 `z3shim`，单查询 120 s，与其它会话共用主机，合计约 45 分钟）：`SpecForCreate` 11/11、`SpecForFunding` 10/10、`SpecForPermissions` 7/7、`SpecForPayouts` 6 证明 2 未证出（第 185 行 F7 的 `modelCreditCount == 1`，第 195 行 F8），托管账本 15 个合约 58/58，0 个反例，脚本退出码 3。

修复 uint48 时间窗溢出（`bb824c0`，9 处截止时间改为 uint256 相加）后，模型重新生成并全部重跑：`SpecForCreate` 11/11、`SpecForFunding` 10/10、`SpecForPermissions` 7/7、`SpecForPayouts` 6/8（第 185、195 行仍是 unknown，单查询放宽到 600 s 也不变），托管账本 14 个合约在 120 s 下全部证明，`SpecLedgerApproveReceipt` 在 120 s 下 10/12（第 198、209 行的 P1 超时），600 s 下 12/12。0 个反例。`.claude/skills/formal-escrow-ledger/scripts/ledger run` 已按合约给 `SpecLedgerApproveReceipt` 600 s，全量一次通过（58/58，退出码 0）。

未证出的 F8′ 要经过 `_settle` 的手续费乘除（非线性算术），Spacer 返回 unknown；上一轮把单查询超时放宽到 600 s 后，仍在 65 s 内返回 unknown，所以加长超时没有用。它不是反例。对应行为由单元测试覆盖：现有结清用例中的 escrow 清零断言，以及不变量 `invariant_SingleCreditPerOrder`。

## 变异检验

在 `NESPCore.sol` 的副本上逐个注入缺陷，重新提取模型，再运行 CHC（单查询超时 60 s）。每个变异体都在预期的断言处得到反例：

| 变异 | 规约合约 | 反例位置 |
|---|---|---|
| M1 `createAndDepositFor` 改为从 `client` 扣款 | SpecForFunding | F5 `modelLastDebitFrom == msg.sender` |
| M2 自成交检查改为比较调用者 | SpecForCreate | F2 `contractor != client` |
| M3 `createOrderFor` 把调用者记为 `client` | SpecForCreate | F1 `client == 参数`，F2 两条 |
| M4 删除零 `client` 检查 | SpecForCreate | F2 `client != address(0)` |
| M8 取消退款改为记给调用者 | SpecForPayouts | F7 `modelLastCreditTo == client` |
| M9 删除 `acceptOrder` 的承接方守卫 | SpecForPermissions | F6 `msg.sender == contractor` |

## 托管账本（`EscrowLedgerSpec.sol`）

范围：一笔订单的托管资金在所有资金与生命周期入口上的守恒，包括 `settleWithSigs`。维护方式见 `.claude/skills/formal-escrow-ledger/SKILL.md`（覆盖清单、同步提交、运行与判读）。

- **模型**：`extract_model.py` 的 `escrow` 配置生成 `generated/NESPCoreEscrowModel.sol`。在上面第 1–5 项变换之外，再做：(7) 充值、记账、罚没累加到幽灵总额，`_credit` 只记幽灵总额、不写 `_balances`（被提取的函数都不读它，去掉它的溢出回滚只会增加执行路径）；(8) `settleWithSigs` 的 EIP‑712 摘要与两次签名校验换成一个任意判定，状态、到期、截止时间、金额、当事方与 nonce 校验保留；(9) `_settle` 的手续费取 `[0, amountToSeller]` 内任意值；(10) 订单 mapping 换成单个槽位 `_order`，提取器校验所有访问都是 `_orders[orderId]`，规约只用订单 1。
- **规约**：每个入口一个 `SpecLedger<入口>` 合约，从 `env*` 能设出的任意状态出发调用一次，断言：
  - P1：调用后 escrow + 本次记账 + 本次罚没 == 调用前 escrow + 本次充值；
  - P2：Settled、Forfeited、Cancelled 的订单 escrow 为 0；
  - P0：尚未签发的订单号没有 client，也没有 escrow；
  - P3：从已到期争议出发的调用不记账，订单只能留在 Disputing 或进入 Forfeited（只在 approve、timeoutSettle、settleWithSigs、cancel、timeoutForfeit 上检查）。
  P0、P2 调用前假设、调用后证明，且在全零初始状态成立，所以对所有可达状态成立；P1 按调用累加，得到“escrow + 全部记账 + 全部罚没 == 全部充值”。
- **结果**（2026‑12‑06，solc 0.8.31，z3 4.13.3 经 `z3shim`，单查询 120 s）：15 个合约 58 个断言全部证明，0 个未证出，0 个反例，共 910 s。`approveReceipt` 拆成三种情形证明（client 从 Executing、client 从其他状态、其他调用者），三者合起来覆盖全部输入。上面未证出的 F8′“结清后 escrow 清零”在这里作为 P2 得到证明（手续费按区间抽象）。
- **变异检验**（在 `NESPCore.sol` 上注入、重新提取、运行对应合约，之后逐字节恢复）：

| 变异 | 规约合约 | 反例 |
|---|---|---|
| M1 `settleWithSigs` 去掉争议到期检查 | SpecLedgerSettleWithSigs | P3 |
| M2 `_settle` 付给承接方时不扣手续费 | SpecLedgerTimeoutSettle | P1 |
| M3 `_settle` 记账后不清零 escrow | SpecLedgerTimeoutSettle | P1、P2 |
| M4 `_depositEscrow` 去掉 `ErrOrderNotFound`（PR #2 的修复） | SpecLedgerDepositEscrow | P0 |
| M5 `timeoutForfeit` 罚没后不清零 escrow | SpecLedgerTimeoutForfeit | P1、P2 |
| M6 `cancelOrder` 退款后不清零 escrow | SpecLedgerCancelOrder | P1、P2 |

- **不覆盖**：活性，即订单总有离开的路径（2026‑12‑08 发现并已修复的 uint48 时间窗溢出曾让订单的所有出口回滚，账目仍守恒，所以这里的性质没有发现它，见 `TEST_SUMMARY.md` 第 15 节）；`withdraw`、`withdrawForfeit`；跨订单的偿付能力（全部 `_balances`、escrow、罚没池之和与合约实际持有的代币和 ETH 的比较）；签名有效性（EIP‑712、ECDSA、ERC‑1271）、治理、暂停时间锁、事件、重入、手续费的精确数值。

## 不在形式化范围内

以下内容由 Foundry 测试覆盖（`TESTS/unit/CreateOrderFor.t.sol`、`TESTS/invariant/`）：

- 事件及其顺序（SMTChecker 不检查事件）；
- `nonReentrant` 重入保护；
- 真实 ERC‑20 交互（SafeERC20、余额差校验）、ETH 的实际转账、`withdraw`、`settleWithSigs` 的签名校验（含 ERC‑1271；其资金去向与争议到期检查见上文“托管账本”）、`withdrawForfeit`、治理；
- 生命周期归纳不变量"已签发订单的 client 非零且不等于 contractor"。CHC 需要对数组下标的全称不变式，未能自动找到，因此已从规约中移除。它可由 F1/F2 加上"client/contractor 只在 `_createOrder` 中写入"推出，并由 `invariant_NoSelfDealing` 覆盖。

BMC 引擎不适用于本模型（2026‑12‑07 实测，solc 0.8.31，z3 4.13.3 经 `z3shim`，主机 7.5 GB）：
- 瓶颈在 solc 的 BMC 编码阶段，不在 z3。BMC 会分析合约里的每个函数，所以整个模型会被最重的几个入口拖住。整模型的 `approveReceipt` 查询从 510 s 起停在 2.23 GB，一次求解器调用都没发出，25 分钟超时。
- 在临时的单入口裁剪模型上，`depositEscrow`、`acceptOrder`、`markReady`、`raiseDispute`、`extendDue`、`extendReview`、`cancelOrder`、`timeoutForfeit` 8 个入口能在 8 s、239 MB 内跑完；`createOrder`、`createOrderFor`、`createAndDeposit`、`createAndDepositFor`、`approveReceipt`、`timeoutSettle`、`settleWithSigs` 7 个跑不完。单入口 `approveReceipt` 在 5.5 GB 上限下涨到 4976 MB 后 `bad_alloc`（682 s）。只编码不求解（`smtlib2` 输出）同样卡住，把结构体拆平反而更慢。
- 结论：加内存不能保证跑完，CHC 已对全部 15 个入口给出证明，所以不在仓库里维护 BMC 运行脚本。

## 工具链与运行

- 需要：python3；solc ≥ 0.8.30（只用于分析，合约仍按 `foundry.toml` 用 0.8.24 编译）；`z3` 可执行文件。
- 只有 libz3、没有 `z3` 可执行文件的主机：`z3shim/z3` 通过 ctypes 调用 libz3，实现 solc 所需的 `z3 -in -smt2` 接口。`run-smtchecker.sh` 在 PATH 中找不到 `z3` 时会自动使用它。
- solc 0.8.24/0.8.28 的静态二进制需要 libz3.so.4.12，加载不了 4.13，所以分析用 0.8.31。

```
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh                     # 全部合约
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh SpecForFunding      # 单个合约
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh 'SpecLedger*'       # 托管账本的 15 个合约
```

环境变量：`SMT_TIMEOUT_MS`（默认 120000）、`OUT_DIR`（默认 `out/smtchecker`，日志按合约分文件）。退出码：0 全部证明；1 有反例或工具错误；3 有断言未证出。不带参数时运行 `TESTS/formal/*Spec.sol` 中全部 `Spec*` 合约，2 核主机上约 22 分钟（托管账本约 15 分钟）。
