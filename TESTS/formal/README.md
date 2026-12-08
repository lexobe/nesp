# 形式化验证：NESPCore 建单入口、订单权限与托管账本

范围：两个建单入口 `createOrder`、`createAndDeposit`（白皮书 §6.1 至 §6.4；issue #9 后 `client` 恒为 `msg.sender`）创建的订单的买方身份、付款方、各入口的当事方权限与记账去向，以及全部资金与生命周期入口上的托管账本和罚没去向（issue #8）。本目录不属于 `forge test`。

版本：合约 `CONTRACTS/core/NESPCore.sol` 自 `9a3fd04` 起未变。下文“最终运行”的模型与规约是 `e42a957` 的版本，日志在 `results/e42a957/`，那里的 README 逐项写明每个结果所用的文件版本。issue #4 代下单入口的旧证明随 #9 退役，旧结果按适用版本保留在文末“历史结果”。

## 文件

| 文件 | 作用 |
|---|---|
| `extract_model.py` | 从 `NESPCore.sol` 生成两个模型；`--check` 在模型过时时失败 |
| `generated/NESPCoreModel.sol` | 生命周期模型，供 `DirectCreateSpec.sol` |
| `generated/NESPCoreEscrowModel.sol` | 托管账本模型，供 `EscrowLedgerSpec.sol` |
| `DirectCreateSpec.sol` | 建单、付款方、当事方权限，取消与结清的记账去向 |
| `EscrowLedgerSpec.sol` | 每个入口一个 `SpecLedger<入口>` 合约，性质 P0 至 P8 |
| `check_payouts_split.py` | 核对三个 payout 合约是 `307292f` 上 `SpecForPayouts` 的逐字拆分 |
| `check_pool_frame.py` | 从托管账本模型的调用图核对 12 个不写池的入口满足 P4、P5 |
| `run-smtchecker.sh`、`z3shim/` | 运行器；只有 libz3 的主机用的 z3 适配 |
| `results/` | 正式运行的日志，按适用版本分目录 |

## 方法

- **工具**：solc SMTChecker 的 CHC 引擎（z3 Spacer）。"proved safe"是对所有调用者、`msg.value`、参数和存储状态成立的证明，不是抽样测试。
- **模型提取**：`extract_model.py` 从 `CONTRACTS/core/NESPCore.sol` 逐字复制订单生命周期代码，生成 `generated/NESPCoreModel.sol`。它只做六项机械变换，每项都有锚点校验，源码一变就报错：
  1. 被提取函数改为 `internal`、去掉 `payable`，由规约在内部调用，`msg.sender`/`msg.value` 保持为交易本身的值；
  2. 内联局部别名 `Order storage order = _orders[id]`（SMTChecker 经局部存储指针会报虚假反例）；
  3. `_depositEscrow` 中的 ERC‑20 拉款（SafeERC20 + 余额差校验）换成 `_modelTransferFrom`：一次成功的 transferFrom，记录扣款方与金额；
  4. `revert ErrX()` 改为 `revert("ErrX")`（SMTChecker 不支持自定义错误，会把这类 revert 当成不回滚）；
  5. 费用验证器的 view 调用换成"对每组输入任意但固定"的判定（对未知代码的外部调用会让编码爆炸）；
  6. `_credit` 末尾加一次 `_modelRecordCredit`，只写幽灵变量（记给谁、多少、收款方是否为该单的当事方）。
- **第二个模型**：同一脚本的 `escrow` 配置另外生成 `generated/NESPCoreEscrowModel.sol`，供托管账本规约使用，见下文“托管账本”。
- **防漂移**：`extract_model.py --check` 在合约已改而模型未重新生成时失败；`run-smtchecker.sh` 每次运行前先做这项检查。合约改动后运行 `python3 TESTS/formal/extract_model.py`，复核生成的 diff 后再验证。
- **任意状态**：`AnyStateHarness` 用 `env*` 事务把订单字段、可提余额、暂停位和费用验证器设为任意值，因此每条性质在任意存储状态下成立，而不只是在生命周期能走到的状态下成立。
- **规约**：`DirectCreateSpec.sol`（生命周期模型）与 `EscrowLedgerSpec.sol`（托管账本模型）。每个 `prove*` 函数在内部调用真实入口，然后断言；能执行到断言，说明调用没有回滚。


## 建单与权限（`DirectCreateSpec.sol`）

最终运行：2026‑12‑08，solc 0.8.31，z3 4.13.3 经 `z3shim`，单查询 600 s（D8 另见表下）。日志在 `results/e42a957/direct/`、`direct-1800s/`、`direct-3600s/`。

| 编号 | 性质 | 规约函数 | 结果 |
|---|---|---|---|
| D1 | `createOrder` 存储的 `client` 等于调用者；订单号递增，状态 Initialized，escrow 为 0，承接方与币种等于参数，策略为解析后的输入（Default 存为 Donate） | `SpecDirectCreate.proveCreateStoresCallerAsClient` | 证明 8/8 |
| D2 | `contractor == 0` 或 `contractor == 调用者` 时不会建单 | `SpecDirectCreate.proveCreateRejectsInvalidParties` | 证明 2/2 |
| D3 | `createAndDeposit`（ETH）：`escrow == msg.value == amount > 0`，`client` 是调用者，策略为解析后的输入 | `SpecDirectFunding.proveCreateAndDepositETHFundedByCaller` | 证明 6/6 |
| D4 | `createAndDeposit`（ERC‑20）：只扣款一次，扣款方是调用者，金额为 `amount`；`client` 是调用者 | `SpecDirectFunding.proveCreateAndDepositERC20FundedByCaller` | 证明 6/6 |
| D5 | `acceptOrder`、`markReady`、`extendReview` 仅限 contractor；`extendDue` 仅限 client；`raiseDispute`、`cancelOrder` 仅限双方 | `SpecPartyPermissions` 中除 `proveApproveOnlyClient` 外的 6 个 | 证明 6/6 |
| D6 | `approveReceipt` 仅限 client | `SpecPartyPermissions.proveApproveOnlyClient` | 证明 1/1 |
| D7 | `cancelOrder` 后状态 Cancelled、escrow 清零；escrow > 0 时恰好记账一笔，记给 `client`，金额等于原 escrow | `SpecCancelPayouts.proveCancelRefundsClient` | 证明 6/6 |
| D8 | 结清（`approveReceipt`、`timeoutSettle`）只记账给该单的 client、contractor、feeRecipient | `SpecApprovePayouts` 第 215 行、`SpecTimeoutPayouts` 第 225 行 | 证明 2/2（见下） |
| D8′ | 结清后 escrow 清零 | 同上，第 216、226 行 | 证明 2/2 |

合计 39 个断言全部证明，0 个反例。D8 的两条在 600 s 下 unknown，单独重跑后证明：`SpecApprovePayouts` 在单查询 1800 s 下（1298 s），`SpecTimeoutPayouts` 在单查询 3600 s 下（2565 s）。`check_payouts_split.py` 通过（三个 payout 合约逐字等于 `307292f` 上 `SpecForPayouts` 的拆分）。D8 的行为另由单元测试与不变量 `invariant_OutsiderHasNoClaims`、`invariant_SingleCreditPerOrder` 覆盖；它们是抽样，不是证明。

**与退役证明的对应**：D1 取代 F1 与 F3（F1 证明的是“`client` 等于参数”，入口已删除）；D2 取代 F2 中 contractor 的两条，F2 的“`client == 0` 时回滚”随参数一起退役（`msg.sender` 不会是零地址）；D3、D4 取代 F4、F5，其中“`client` 等于参数、扣款方不是 client”改为“`client` 与扣款方都是调用者”；D5 至 D8′ 依次对应 F6、F6′、F7、F8、F8′，性质不变。

## 托管账本（`EscrowLedgerSpec.sol`）

范围：一笔订单的托管资金与两个罚没池在全部资金与生命周期入口上的守恒，包括 `settleWithSigs` 与 `withdrawDonation`。维护方式见 `.claude/skills/formal-escrow-ledger/SKILL.md`（覆盖清单、同步提交、运行与判读）。

- **模型**：`extract_model.py` 的 `escrow` 配置生成 `generated/NESPCoreEscrowModel.sol`。在上面第 1 至 5 项变换之外，再做：(7) 充值、记账、罚没累加到幽灵总额，罚没按 `timeoutForfeit` 走的分支记入捐赠或锁定总额；`_credit` 只记幽灵总额、不写 `_balances`（被提取的函数都不读它，去掉它的溢出回滚只会增加执行路径）；(8) `settleWithSigs` 的 EIP‑712 摘要与两次签名校验换成一个任意判定，状态、到期、截止时间、金额、当事方与 nonce 校验保留；(9) `_settle` 的手续费取 `[0, amountToSeller]` 内任意值；(10) 订单 mapping 换成单个槽位 `_order`，提取器校验所有访问都是 `_orders[orderId]`，规约只用订单 1；(11) `withdrawDonation` 的 ETH 发送或 ERC‑20 转出换成一次成功的转账，记录金额。
- **规约**：每个入口一个 `SpecLedger<入口>` 合约，从 `env*` 能设出的任意状态出发调用一次，断言：
  - P1：调用后 escrow + 本次记账 + 本次捐赠罚没 + 本次锁定罚没 == 调用前 escrow + 本次充值；
  - P2：Settled、Forfeited、Cancelled 的订单 escrow 为 0；
  - P0：尚未签发的订单号没有 client，也没有 escrow；
  - P3：从已到期争议出发的调用不记账，订单只能留在 Disputing 或进入 Forfeited（在 approve、timeoutSettle、settleWithSigs、cancel、timeoutForfeit、withdrawDonation 上检查）；
  - P4：罚没只进订单策略指定的账户，Lock 不增加捐赠总额，Donate 不增加锁定总额；
  - P5：对任意代币 `probe`，`timeoutForfeit` 只把本单的罚没额加到策略指定的、本单币种的池上；除 `withdrawDonation` 外的其他入口不改变任何代币的两个池；
  - P6：策略建单后不变；建单入口存储解析后的输入，Default 存为 Donate；
  - P7：已签发订单的策略是 Donate 或 Lock，不会是 Default；
  - P8：`withdrawDonation` 只有治理能成功；该代币的捐赠池恰好减少支付额，其他捐赠池、所有锁定余额和订单都不变。
  P0、P2、P7 调用前假设、调用后证明，且在全零初始状态成立，所以对所有可达状态成立；P1 按调用累加，得到“escrow + 全部记账 + 全部罚没 == 全部充值”。
- **池帧条件的结构检查**：`check_pool_frame.py` 在同一个模型上建调用图（模型里所有外部调用都已换成内部 MODEL 函数，所以入口只会执行经内部调用与修饰器可达的代码），要求除 `timeoutForfeit`、`withdrawDonation` 外的 12 个入口可达的函数与修饰器都不赋值、增减或删除两个池和两个幽灵罚没总额，不以无下标形式引用池（防止存储别名），不含内联汇编；并要求 `_begin()` 把两个幽灵总额置零、规约的 `prove*` 函数不写它们。满足这些，这 12 个入口的 P4、P5 对任意输入与起始状态成立。它通过，且对 7 个人为注入的缺陷各报一次失败（建单写池、结清用嵌套下标写锁定余额、存储别名、充值写幽灵总额、撤单调用捐赠记录、`_begin()` 不清零、`extendDue` 删除池条目）。这是代码结构检查，不是 CHC 证明；它与 CHC 共享同一个模型及其抽象。

最终运行（2026‑12‑08，`ledger run`，单查询 600 s，内存上限 2.6 GB）：

| 合约 | 断言 | CHC 证明 | CHC unknown | 所用规约文件 | 用时 |
|---|---|---|---|---|---|
| SpecLedgerCreateOrder | 8 | 5 | P4、P5 两条（结构检查覆盖） | `0f1e641` | 2166 s |
| SpecLedgerCreateAndDeposit | 8 | 6 | P5 两条（结构检查覆盖） | `0f1e641` | 1455 s |
| SpecLedgerDepositEscrow | 8 | 6 | P5 两条（结构检查覆盖） | `0f1e641` | 1508 s |
| SpecLedgerAcceptOrder | 8 | 8 | 无 | `0f1e641` | 270 s |
| SpecLedgerMarkReady | 8 | 8 | 无 | `0f1e641` | 334 s |
| SpecLedgerRaiseDispute | 8 | 8 | 无 | `0f1e641` | 148 s |
| SpecLedgerExtendDue | 8 | 8 | 无 | `0f1e641` | 132 s |
| SpecLedgerExtendReview | 8 | 8 | 无 | `0f1e641` | 131 s |
| SpecLedgerApproveReceipt | 27 | 23 | P5 四条（结构检查覆盖） | `e42a957` | 647 s |
| SpecLedgerTimeoutSettle | 9 | 7（两次运行合并，见下） | P5 两条（结构检查覆盖） | `e42a957`、`0f1e641` | 2215 s、2328 s |
| SpecLedgerSettleWithSigs | 9 | 7（整合约 5，聚焦重跑补 P1、P7，见下） | P5 两条（结构检查覆盖） | `e42a957` | 2575 s、487 s |
| SpecLedgerCancelOrder | 9 | 7 | P5 两条（结构检查覆盖） | `0f1e641` | 1424 s |
| SpecLedgerTimeoutForfeit | 9 | 9 | 无 | `0f1e641` | 335 s |
| SpecLedgerWithdrawDonation | 11 | 11 | 无 | `0f1e641` | 225 s |

合计 138 个断言：CHC 证明 121 个，unknown 17 个，0 个反例。17 个 unknown 全部是 12 个不写池的入口的 P4、P5，由上述结构检查覆盖；P0 至 P3、P6 至 P8 全部由 CHC 证明。

读这张表要注意几点：
- **规约文件版本**：`0f1e641` 与 `e42a957` 的 `EscrowLedgerSpec.sol` 只差 `SpecLedgerSettleWithSigs` 一处（`results/e42a957/spec-diff-0f1e641-e42a957.txt`），模型与合约代码没有变化，所以在 `0f1e641` 上得到的其他合约的结果适用于 `e42a957`。
- **断言的先后**：在 Solidity 里断言失败会结束调用，所以 CHC 对一个断言的证明以同一函数中排在它前面的断言成立为前提。排在前面而 CHC 未证出的只有 P4、P5，它们由结构检查成立，所以排在后面的 P6、P7 的证明是完整的。
- **`SpecLedgerTimeoutSettle` 的两次运行**：合约文本两次相同。`e42a957` 上的运行（机器较空）证明了 P1，P7 unknown；`0f1e641` 上的运行（主机负载约 6）证明了 P7，P1 unknown。每个断言都至少在一次运行中得证，按上一条合起来成立。
- **`SpecLedgerSettleWithSigs` 的聚焦重跑**：整合约运行中 P1 与 P7 在 600 s 下 unknown。`results/e42a957/focus-settlewithsigs/FocusSigsSpec.sol.txt` 逐字复制了这个证明函数，只保留 P1 和 P7 两个断言（逐行核对过）。去掉其他断言只会让更多路径到达这两个断言，不会让证明变容易。单查询 1800 s 下两个断言都在 487 s 内得证。
- **负载**：部分运行期间主机还有其他会话的测试在跑（实测负载最高约 6，2 核）。查询超时按墙钟计，所以 unknown 可能来自 CPU 不足；`e42a957` 上的三次重跑与聚焦重跑在其他会话让出 CPU 后进行。

**规约修正（`e42a957`）**：`0f1e641` 为了让 `forge coverage` 的无优化构建能编译，把 `settleWithSigs` 的两个签名参数改成 `msg.data[0:0]`。变异检验发现，这样调用时 SMTChecker 把“争议已到期而签名结算成功”的路径当作不可达：去掉争议到期检查（M1）后 P3 仍报告“证明”。探针 `assert(!expired)` 放在一次成功的 `settleWithSigs` 之后，用切片时在 M1 下被“证明”，改用 `bytes calldata` 参数时得到反例。现在证明函数接收一个 `bytes calldata` 参数，同时作为两个签名传入；模型不读签名字节（变换 8），所以不丢行为。修正后同一探针在 M1 下有反例，在真实代码上得证；两个独立的 `bytes` 参数在无优化构建中仍会 stack too deep。`0f1e641` 上 `SpecLedgerSettleWithSigs` 的结果作废，上表是修正后的重跑。探针与日志在 `results/e42a957/probe-m1/`。

## 变异检验（最终版本）

在 `NESPCore.sol` 的副本上逐个注入缺陷，重新提取模型，运行对应合约，之后逐字节恢复（恢复后模型与仓库中的逐字节相同）。单查询 60 s，另注明者除外。

| 变异 | 规约合约 | 结果 |
|---|---|---|
| C1 `_createOrder` 存 `client = tx.origin` | SpecDirectCreate、SpecDirectFunding | 反例：D1 `client == msg.sender`；D3、D4 `client == msg.sender` |
| C2 删除自成交检查 | SpecDirectCreate | 反例：D2 `contractor != msg.sender` |
| C3 `createAndDeposit` 从 contractor 扣款 | SpecDirectFunding | 反例：D4 `modelLastDebitFrom == msg.sender` |
| L1 `timeoutForfeit` 把 Lock 订单的罚没记入捐赠池（判断条件改成 `== Default`） | SpecLedgerTimeoutForfeit | 反例：P4 |
| L2 `withdrawDonation` 扣减锁定余额而不是捐赠池 | SpecLedgerWithdrawDonation | 反例：P8 两条（锁定余额不变、捐赠池恰好减少） |
| L3 `_createOrder` 给捐赠池加 1 | SpecLedgerCreateOrder | 反例：P5（捐赠池不变）；`check_pool_frame.py` 也报失败 |
| L4 Default 不再存为 Donate | SpecDirectCreate、SpecLedgerCreateOrder | 反例：D1 的策略断言；P6、P7 |
| M1 `settleWithSigs` 去掉争议到期检查 | SpecLedgerSettleWithSigs | `0f1e641` 的规约、60 s：无反例，P3 被“证明”（空真，见上文“规约修正”）；`e42a957`、120 s：反例 P3 |
| M2 `_settle` 付给承接方时不扣手续费 | SpecLedgerTimeoutSettle | 60 s：P1 的查询报“Error during interaction with the solver”，无反例；120 s 重跑：反例 P1 |
| M3 `_settle` 记账后不清零 escrow | SpecLedgerTimeoutSettle | 反例：P1、P2 |
| M4 `_depositEscrow` 去掉 `ErrOrderNotFound` | SpecLedgerDepositEscrow | 反例：P0 |
| M5 `timeoutForfeit` 罚没后不清零 escrow | SpecLedgerTimeoutForfeit | 反例：P1、P2 |
| M6 `cancelOrder` 退款后不清零 escrow | SpecLedgerCancelOrder | 反例：P1、P2 |

13 个变异体全部在预期的性质上得到反例。除 M1、M2 的重跑外，都在 `0f1e641` 的规约文件上运行；这些合约的文本到 `e42a957` 没有变化。运行时主机有其他负载（负载 4 至 6）。日志在 `results/e42a957/mutants/`。

## 不在形式化范围内

以下内容由 Foundry 测试覆盖（`TESTS/unit/DirectCreate.t.sol`、`TESTS/unit/ForfeitPolicy.t.sol`、`TESTS/invariant/` 等）：

- 事件及其顺序（SMTChecker 不检查事件）；
- `nonReentrant` 重入保护；
- 真实 ERC‑20 交互（SafeERC20、余额差校验）、ETH 的实际转账、`withdraw`、签名有效性（EIP‑712、ECDSA、ERC‑1271）、治理与暂停时间锁、手续费的精确数值；
- 跨订单的偿付能力：全部 `_balances`、escrow、捐赠池与锁定余额之和与合约实际持有的代币和 ETH 的比较；
- 活性，即订单总有离开的路径（2026‑12‑08 发现并已修复的 uint48 时间窗溢出曾让订单的所有出口回滚，账目仍守恒，所以这里的性质没有发现它，见 `TEST_SUMMARY.md` 第 15 节）；
- 生命周期归纳不变量“已签发订单的 client 非零且不等于 contractor”。CHC 需要对数组下标的全称不变式，未能自动找到，因此不在规约中。它可由 D1、D2 加上“client、contractor 只在 `_createOrder` 中写入”推出，并由 `invariant_NoSelfDealing` 覆盖。

BMC 引擎不适用于本模型（2026‑12‑07 实测，当时的模型还含代下单入口；solc 0.8.31，z3 4.13.3 经 `z3shim`，主机 7.5 GB）：
- 瓶颈在 solc 的 BMC 编码阶段，不在 z3。BMC 会分析合约里的每个函数，所以整个模型会被最重的几个入口拖住。整模型的 `approveReceipt` 查询从 510 s 起停在 2.23 GB，一次求解器调用都没发出，25 分钟超时。
- 在临时的单入口裁剪模型上，`depositEscrow`、`acceptOrder`、`markReady`、`raiseDispute`、`extendDue`、`extendReview`、`cancelOrder`、`timeoutForfeit` 8 个入口能在 8 s、239 MB 内跑完；`createOrder`、`createOrderFor`、`createAndDeposit`、`createAndDepositFor`、`approveReceipt`、`timeoutSettle`、`settleWithSigs` 7 个跑不完。单入口 `approveReceipt` 在 5.5 GB 上限下涨到 4976 MB 后 `bad_alloc`（682 s）。只编码不求解（`smtlib2` 输出）同样卡住，把结构体拆平反而更慢。
- 结论：加内存不能保证跑完，CHC 已对全部入口给出结果，所以不在仓库里维护 BMC 运行脚本。issue #8 期间 `SpecLedgerTimeoutForfeit` 的一次 BMC 尝试在 20 分钟、3.4 GB 后 `bad_alloc`（`results/9a77b32-partial/bmc/`）。

## 工具链与运行

- 需要：python3；solc ≥ 0.8.30（只用于分析，合约仍按 `foundry.toml` 用 0.8.24 编译）；`z3` 可执行文件。
- 只有 libz3、没有 `z3` 可执行文件的主机：`z3shim/z3` 通过 ctypes 调用 libz3，实现 solc 所需的 `z3 -in -smt2` 接口。`run-smtchecker.sh` 在 PATH 中找不到 `z3` 时会自动使用它。
- solc 0.8.24/0.8.28 的静态二进制需要 libz3.so.4.12，加载不了 4.13，所以分析用 0.8.31。
- 查询超时按墙钟计。主机有其他负载时求解器只分到部分 CPU，原本能证明的断言会变成 unknown。正式运行前先看 `uptime`；本机 2 核，最多同时跑两个合约。

```
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh                       # 全部合约，单查询 120 s
SOLC=/path/to/solc-0.8.31 SMT_TIMEOUT_MS=600000 TESTS/formal/run-smtchecker.sh SpecDirectFunding   # 单个合约
.claude/skills/formal-escrow-ledger/scripts/ledger run                         # 托管账本的 14 个合约，单查询 600 s
python3 TESTS/formal/check_pool_frame.py                                       # P4、P5 的结构检查，约 1 s
python3 TESTS/formal/check_payouts_split.py                                    # payout 拆分核对
```

环境变量：`SMT_TIMEOUT_MS`（`run-smtchecker.sh` 默认 120000，`ledger run` 默认 600000）、`OUT_DIR`（默认 `out/smtchecker`，日志按合约分文件）。退出码：0 全部证明；1 有反例或工具错误；3 有断言未证出。

## 历史结果（按适用版本保留）

### issue #4 代下单入口（`CreateOrderForSpec.sol`，至 `307292f`；已随 issue #9 退役）

原规约见 `git show 307292f:TESTS/formal/CreateOrderForSpec.sol`。下面的编号 F1 至 F8′ 是当时的编号，对应关系见上文“建单与权限”。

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


#### 当时的变异检验

在 `NESPCore.sol` 的副本上逐个注入缺陷，重新提取模型，再运行 CHC（单查询超时 60 s）。每个变异体都在预期的断言处得到反例：

| 变异 | 规约合约 | 反例位置 |
|---|---|---|
| M1 `createAndDepositFor` 改为从 `client` 扣款 | SpecForFunding | F5 `modelLastDebitFrom == msg.sender` |
| M2 自成交检查改为比较调用者 | SpecForCreate | F2 `contractor != client` |
| M3 `createOrderFor` 把调用者记为 `client` | SpecForCreate | F1 `client == 参数`，F2 两条 |
| M4 删除零 `client` 检查 | SpecForCreate | F2 `client != address(0)` |
| M8 取消退款改为记给调用者 | SpecForPayouts | F7 `modelLastCreditTo == client` |
| M9 删除 `acceptOrder` 的承接方守卫 | SpecForPermissions | F6 `msg.sender == contractor` |


### 托管账本，issue #8 之前（至 `bb824c0`）

当时只有 P0 至 P3，罚没只有一个池（`modelForfeited`）。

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


### issue #8 期间的部分运行（`9a77b32`，被 issue #9 中断）

单查询 120 s，主机有其他负载。`SpecLedgerCreateOrder` 6/8（P5 两条 unknown），`SpecLedgerTimeoutForfeit` 7/9（2 条 unknown），`SpecLedgerWithdrawDonation` 11/11；`SpecLedgerCreateOrderFor` 在运行中被中断，日志为空。0 个反例。日志在 `results/9a77b32-partial/`。这些结果只适用于 `9a77b32` 的模型与规约，不计入最终结果。
