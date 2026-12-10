# 形式化验证：NESPCore 建单入口、订单权限与托管账本

范围：两个建单入口 `createOrder`、`createAndDeposit`（白皮书 §6.1 至 §6.4；issue #9 后 `client` 恒为 `msg.sender`）创建的订单的买方身份、付款方、各入口的当事方权限与记账去向，全部资金与生命周期入口上的托管账本和罚没去向（issue #8），以及接单前修改罚没去向的 `setForfeitPolicy`（issue #11，白皮书 §2.6、§3.2 SIA4）。本目录不属于 `forge test`。

版本：合约 `CONTRACTS/core/NESPCore.sol` 与 `Types.sol` 自 `df0e33b`（issue #11）起未变。下文“最终运行”的模型与规约是 `fd772e2` 的版本，所有运行都用这一版本，日志在 `results/fd772e2/`，那里的 README 写明每个目录的命令与上限。issue #11 之前（合约 `9a3fd04`、规约 `e42a957`）的结果与 issue #4 代下单入口的旧证明，按适用版本保留在文末“历史结果”。

## 文件

| 文件 | 作用 |
|---|---|
| `extract_model.py` | 从 `NESPCore.sol` 生成两个模型；`--check` 在模型过时时失败 |
| `generated/NESPCoreModel.sol` | 生命周期模型，供 `DirectCreateSpec.sol` |
| `generated/NESPCoreEscrowModel.sol` | 托管账本模型，供 `EscrowLedgerSpec.sol` |
| `DirectCreateSpec.sol` | 建单、付款方、当事方权限，取消与结清的记账去向 |
| `EscrowLedgerSpec.sol` | 每个入口一个 `SpecLedger<入口>` 合约，性质 P0 至 P8 |
| `check_payouts_split.py` | 核对三个 payout 合约是 `307292f` 上 `SpecForPayouts` 的逐字拆分 |
| `check_pool_frame.py` | 从托管账本模型的调用图核对 13 个不写池的入口满足 P4、P5 |
| `LocalTimeoutSpec.sol`、`LocalForfeitSpec.sol`、`check_local_state.py` | 任意相关状态的局部调用补充证明；核对原证明正文、固定源码及 AST 存储访问范围，见下 |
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

最终运行：2026‑12‑09，solc 0.8.31，z3 4.13.3 经 `z3shim`，单查询 600 s（D8、D8′ 的重跑见表下）。日志在 `results/fd772e2/direct/` 及其重跑目录。

| 编号 | 性质 | 规约函数 | 结果 |
|---|---|---|---|
| D1 | `createOrder` 存储的 `client` 等于调用者；订单号递增，状态 Initialized，escrow 为 0，承接方与币种等于参数，策略为 Donate | `SpecDirectCreate.proveCreateStoresCallerAsClient` | 证明 8/8 |
| D2 | `contractor == 0` 或 `contractor == 调用者` 时不会建单 | `SpecDirectCreate.proveCreateRejectsInvalidParties` | 证明 2/2 |
| D3 | `createAndDeposit`（ETH）：`escrow == msg.value == amount > 0`，`client` 是调用者，策略为 Donate | `SpecDirectFunding.proveCreateAndDepositETHFundedByCaller` | 证明 6/6 |
| D4 | `createAndDeposit`（ERC‑20）：只扣款一次，扣款方是调用者，金额为 `amount`；`client` 是调用者 | `SpecDirectFunding.proveCreateAndDepositERC20FundedByCaller` | 证明 6/6 |
| D5 | `acceptOrder`、`markReady`、`extendReview` 仅限 contractor；`extendDue` 仅限 client；`raiseDispute`、`cancelOrder` 仅限双方 | `SpecPartyPermissions` 中除 `proveApproveOnlyClient`、`proveSetForfeitPolicyOnlyClientWhileInitialized` 外的 6 个 | 证明 6/6 |
| D6 | `approveReceipt` 仅限 client | `SpecPartyPermissions.proveApproveOnlyClient` | 证明 1/1 |
| D7 | `cancelOrder` 后状态 Cancelled、escrow 清零；escrow > 0 时恰好记账一笔，记给 `client`，金额等于原 escrow | `SpecCancelPayouts.proveCancelRefundsClient` | 证明 6/6 |
| D8 | 结清（`approveReceipt`、`timeoutSettle`）只记账给该单的 client、contractor、feeRecipient | `SpecApprovePayouts` 第 231 行、`SpecTimeoutPayouts` 第 241 行 | approve 由 CHC 证明；timeout 的整函数 CHC 仍 unknown。两个入口另有分解论证，包括 CHC 引理和基于模式匹配并固定代码哈希的结构检查；两者的组合步骤是人工推理（见下） |
| D8′ | 结清后 escrow 清零 | 同上，第 232、242 行 | 证明 2/2（approve 一条由聚焦重跑证明，见下） |
| D9 | `setForfeitPolicy` 只在订单处于 Initialized、调用者是其 client、输入不是 Default 时成功；成功后存储输入，状态、client、contractor 与 escrow 都不变（issue #11） | `SpecPartyPermissions.proveSetForfeitPolicyOnlyClientWhileInitialized` | 证明 7/7 |

合计 46 个断言：CHC 证明 45 个，unknown 1 个（`timeoutSettle` 的 D8），0 个反例。这 1 个 unknown 另有下面的分解论证，但整函数仍不算 CHC 证明。`check_payouts_split.py` 通过（三个 payout 合约逐字等于 `307292f` 上 `SpecForPayouts` 的拆分）。

D8 与 D8′ 的重跑（目录都在 `results/fd772e2/` 下）：
- 600 s：approve 证明 D8，D8′ unknown；timeout 两条都 unknown。
- `SpecApprovePayouts` 在 1800 s、3600 s 下重跑，D8′ 仍 unknown。聚焦重跑 `focus-approve-d8p/FocusPayoutsSpec.sol.txt` 逐字复制这个证明函数，只删去 D8 一条，单查询 3600 s 下 42 s 证明。删去断言只会让更多路径到达保留的断言，所以这个证明蕴含原函数中的 D8′。
- `SpecTimeoutPayouts` 在 3600 s 下证明 D8′，D8 仍 unknown。只保留 D8 的聚焦重跑（`focus-timeout-d8/`）在 187 s 时由求解器返回 unknown，没有用完时限。单查询 7200 s 的整合约重跑（`direct-7200s/`）用了 10200 s，D8′ 证明，D8 仍 unknown。
- **D8 的分解论证（issue #13）**：D8 与金额无关，所以拆成两部分，避开 `_settle` 中的手续费乘除。
  - 引理 C：`SettlePartiesSpec.sol` 的三个合约，由 CHC 证明，每条 12 至 13 s。内容是：从 `env*` 能设出的任意状态出发，收款方取自该单 client、contractor 或 feeRecipient 字段的一次 `_credit`，不增加局外记账计数。币种与金额任意。
  - 结构检查 S：`check_settle_parties.py`，在同一模型上检查五件事。S0：两个入口可达的代码恰好是 `approveReceipt`、`timeoutSettle`、`nonReentrant`、`_settle`、`_credit`、`_modelRecordCredit`，都不是 virtual，模型没有文件级函数、库或 using-for；这些代码与规约里相关函数的规范化文本，其 sha256 等于脚本中的 `PIN`。S1：计数只在 `_modelRecordCredit` 中、按当事方条件加一。S2：`_modelRecordCredit` 只由 `_credit` 调用，且原样传入自己的 `orderId` 和 `to`。S3：两个入口可达的每次 `_credit` 调用，都以 `orderId` 和 `_orders[orderId]` 的当事方字段为前两个参数；可达代码不写当事方字段，不整体赋值或删除订单，不声明 storage 指针。S4：两个证明函数先清零计数，调用入口一次，再断言。
  - 推理（人工，未由工具检查）：由 S，计数只能在每次 `_credit` 中变化；比较时 `to` 等于它被读出时的字段值。由 C，这样的一次记账不增加计数。所以在模型内，对任意输入与起始状态，D8 在两个入口上都成立，与 `_settle` 算出的金额无关。
  - 范围：D8 用局外计数定义，只观察经 `_credit` 的记账。不经 `_credit`、直接写 `_balances` 的付款不会被计数，整函数的 CHC 断言同样看不到。被固定的代码只经 `_credit` 付款；这些代码一旦改动，S0 就失败，需要人工重读推理、重跑缺陷注入与引理 C，再更新 `PIN`。
  - 能失败：17 个注入缺陷各使检查失败，只改注释和空白的对照通过。其中 9 个是作者自拟，模式检查（S1 至 S4）能报出；另外 8 个来自 PR #17 的非作者复核，包括元组赋值、带括号的左值、嵌套方括号下标、文件级 storage 函数、直接写 `_balances`、带括号的 delete，只有 S0 的哈希固定能报出。另外，把引理 C 的收款方换成任意地址，CHC 在 29 s 给出反例。
  - 未收敛的尝试：不加守卫、按入口原样直接调用 `_settle` 的引理，600 s 下仍 unknown。
  - 证据在 `results/fd772e2/d8-decomposition/`。这是"CHC 引理加代码结构检查"的论证，不是整函数的 CHC 证明；`SpecTimeoutPayouts` 第 241 行在 CHC 中仍记为 unknown。CI 每次运行结构检查，`formal.yml` 运行引理 C。
- issue #11 之前（`e42a957`），同一合约文本在 1800 s 与 3600 s 下证明了两条 D8。`timeoutSettle`、`_settle`、`_credit` 自 issue #9 起未变；模型多了 issue #11 的 `setForfeitPolicy`，建单也改了，Spacer 的结果随模型与 AST 编号波动。unknown 不是反例。D8 的行为另由单元测试与不变量 `invariant_OutsiderHasNoClaims`、`invariant_SingleCreditPerOrder` 覆盖，它们是抽样，不是证明。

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
  - P6：建单入口存储 Donate；`setForfeitPolicy` 只在订单处于 Initialized、调用者是其 client、输入不是 Default 时成功，成功后存储输入且不动资金（escrow、状态、client、全部幽灵总额与任意代币的两个池都不变）；其余入口都不改策略，所以订单离开 Initialized 后没有任何入口能改它；
  - P7：已签发订单的策略是 Donate 或 Lock，不会是 Default；
  - P8：`withdrawDonation` 只有治理能成功；该代币的捐赠池恰好减少支付额，其他捐赠池、所有锁定余额和订单都不变。
  P0、P2、P7 调用前假设、调用后证明，且在全零初始状态成立，所以对所有可达状态成立；P1 按调用累加，得到“escrow + 全部记账 + 全部罚没 == 全部充值”。
- **池帧条件的结构检查**：`check_pool_frame.py` 在同一个模型上建调用图（模型里所有外部调用都已换成内部 MODEL 函数，所以入口只会执行经内部调用与修饰器可达的代码），要求除 `timeoutForfeit`、`withdrawDonation` 外的 13 个入口（含 issue #11 的 `setForfeitPolicy`）可达的函数与修饰器都不赋值、增减或删除两个池和两个幽灵罚没总额，不以无下标形式引用池（防止存储别名），不含内联汇编；并要求 `_begin()` 把两个幽灵总额置零、规约的 `prove*` 函数不写它们。满足这些，这 13 个入口的 P4、P5 对任意输入与起始状态成立。它通过，且对 7 个人为注入的缺陷各报一次失败（建单写池、结清用嵌套下标写锁定余额、存储别名、充值写幽灵总额、撤单调用捐赠记录、`_begin()` 不清零、`extendDue` 删除池条目）。这是代码结构检查，不是 CHC 证明；它与 CHC 共享同一个模型及其抽象。

最终运行（2026‑12‑09，`ledger run`，单查询 600 s，内存上限 2.6 GB；规约与模型都是 `fd772e2` 的版本）：

| 合约 | 断言 | CHC 证明 | CHC unknown | 用时 |
|---|---|---|---|---|
| SpecLedgerCreateOrder | 8 | 6 | P5 两条（结构检查覆盖） | 1368 s |
| SpecLedgerCreateAndDeposit | 8 | 6 | P5 两条（结构检查覆盖） | 1395 s |
| SpecLedgerDepositEscrow | 8 | 6 | P5 两条（结构检查覆盖） | 1401 s |
| SpecLedgerAcceptOrder | 8 | 8 | 无 | 183 s |
| SpecLedgerMarkReady | 8 | 8 | 无 | 231 s |
| SpecLedgerRaiseDispute | 8 | 8 | 无 | 193 s |
| SpecLedgerExtendDue | 8 | 8 | 无 | 247 s |
| SpecLedgerExtendReview | 8 | 8 | 无 | 226 s |
| SpecLedgerApproveReceipt | 27 | 23（整合约 22，情形 2 的 P1 由聚焦重跑证明） | P5 四条（结构检查覆盖） | 1640 s；聚焦 106 s |
| SpecLedgerTimeoutSettle | 9 | 7 | P5 两条（结构检查覆盖） | 1422 s |
| SpecLedgerSettleWithSigs | 9 | 7 | P5 两条（结构检查覆盖） | 1539 s |
| SpecLedgerCancelOrder | 9 | 7 | P5 两条（结构检查覆盖） | 1381 s |
| SpecLedgerTimeoutForfeit | 9 | 8（整合约 7，捐赠池 P5 由聚焦重跑证明） | 锁定余额 P5 一条（不在结构检查范围内，见下） | 1415 s；重跑见下 |
| SpecLedgerSetForfeitPolicy | 14 | 14 | 无 | 260 s |
| SpecLedgerWithdrawDonation | 11 | 11 | 无 | 213 s |

合计 152 个断言：CHC 证明 135 个，unknown 17 个，0 个反例。16 个 unknown 是 7 个不写池的入口的 P5，由上述结构检查覆盖。另 1 个是 `timeoutForfeit` 的锁定余额 P5（第 434 行），其中 `probe` 等于订单币种的情形已证明，`probe` 是其他币种的情形仍是 unknown（整合约五次运行和三组聚焦重跑都没有证出），见下。P0 至 P4、P6 至 P8 全部由 CHC 证明；`createOrder` 的 P4 在 issue #11 之前是 unknown，这次由 CHC 证明。

读这张表要注意几点：
- **断言的先后**：在 Solidity 里断言失败会结束调用，所以 CHC 对一个断言的证明以同一函数中排在它前面的断言成立为前提。排在前面而 CHC 未证出的，一是不写池的入口的 P5，它们由结构检查成立；二是 `timeoutForfeit` 的第 434 行，所以该函数中排在它后面的 P6、P7 在“其他币种”情形下的证明以第 434 行成立为前提。
- **`approveReceipt` 情形 2 的 P1**：整合约两次运行（600 s）都在第 317 行 unknown。`results/fd772e2/focus-approve/FocusApproveSpec.sol.txt` 逐字复制该证明函数，只保留 P1（逐行核对过），单查询 1800 s 下 106 s 证明。P1 是该函数的第一个断言，所以函数中其余断言的证明也随之完整。
- **`timeoutForfeit` 的 P5**：整合约在 600 s（两次）和 1800 s 下两条 P5 都 unknown，其余 7 条证明。只保留两条 P5 的聚焦重跑（`focus-forfeit/`）证明了捐赠池一条，锁定余额一条仍 unknown。把锁定余额一条按起始状态拆成“`probe` 等于订单币种”与“不等于”（两个 require 合起来覆盖全部输入，`timeoutForfeit` 不写 `tokenAddr`）：前者 101 s 证明，后者 1800 s 下 unknown（`focus-forfeit-locked/`）。后者再按策略拆成 Lock 与非 Lock，两种都在 1800 s 下 unknown（`focus-forfeit-other/`）。之后按基线方式（600 s）把整合约又跑了两次，一次在负载约 6 时（`ledger-final/`），一次在负载约 1.5 时开始（`ledger-quiet/`，运行中负载回升到 4 左右），都仍是 7/9，两条 P5 unknown。所以这条 unknown 不只是负载造成的，更可能是求解器在当前模型上的难度（推断）。尚未得证的性质是“罚没不改变其他币种的锁定余额”。issue #11 之前（`e42a957`），这个合约在逐字相同的规约文本上 9/9 全部证明（335 s），模型中的 `timeoutForfeit` 只差一行注释。它另由 `invariant_LockedIsLockForfeits`（ETH 与 ERC‑20 的锁定余额分别等于各自 Lock 罚没之和）和 `ForfeitPolicyTest` 的罚没分流测试覆盖，它们是抽样，不是证明。
- **负载**：这次运行期间主机一直有其他会话的编译与测试（实测负载 4 至 9，2 核）。查询超时按墙钟计，所以部分 unknown 可能来自 CPU 不足；重跑与聚焦重跑也在这种负载下进行。这个解释不适用于 `timeoutSettle` 的 D8：它的聚焦重跑在 187 s 时由求解器返回 unknown，早于时限。也不足以解释 `timeoutForfeit` 的锁定余额 P5：低负载下开始的整合约运行仍是 unknown。

**规约修正（`e42a957`，issue #9 期间）**：`0f1e641` 为了让 `forge coverage` 的无优化构建能编译，把 `settleWithSigs` 的两个签名参数改成 `msg.data[0:0]`。变异检验发现，这样调用时 SMTChecker 把“争议已到期而签名结算成功”的路径当作不可达：去掉争议到期检查（M1）后 P3 仍报告“证明”。探针 `assert(!expired)` 放在一次成功的 `settleWithSigs` 之后，用切片时在 M1 下被“证明”，改用 `bytes calldata` 参数时得到反例。现在证明函数接收一个 `bytes calldata` 参数，同时作为两个签名传入；模型不读签名字节（变换 8），所以不丢行为。修正后同一探针在 M1 下有反例，在真实代码上得证；两个独立的 `bytes` 参数在无优化构建中仍会 stack too deep。`0f1e641` 上 `SpecLedgerSettleWithSigs` 的结果作废，issue #9 的结果采用修正后的重跑（见“历史结果”）。探针与日志在 `results/e42a957/probe-m1/`。

## 局部任意状态的补充证明（issue #13）

原 `DirectCreateSpec.sol`、`EscrowLedgerSpec.sol`、生成模型和生产合约保持不变。原整模型 CHC 的 unknown 数字也不改。新增两份规约使用完整原模型，在一次调用内显式初始化任意相关状态，随后逐字保留原证明正文和全部断言，没有增加 `require`、限制金额、策略、币种相等关系、订单字段、调用者或时钟。这样避开由多个 `env*` 事务重建任意初态的归纳推断。

本机 solc 0.8.31、z3 4.13.3，单查询 600 s 的补充结果：

| 规约 | 结果 | 与原性质的关系 |
|---|---|---|
| `SpecLocalTimeout.proveLocalTimeout` | D8 证明，D8′ unknown，0 反例/错误，30 s | 保留原两条断言；原 D8′ 已有其他聚焦证明。此处只新增 D8 的工具证据 |
| `SpecLocalForfeit.proveLocalForfeit` | 原九条断言全部证明，0 unknown/反例/错误，22 s | 包括两条 P5，`probe` 等于和不等于订单币种均未限制 |

**从原任意状态到局部初始化器的覆盖论证（人工推理，不由 CHC 自动证明）：**

1. D8：令 `initial` 等于原 `_orders[orderId]`；三个余额参数分别取该订单币种下 client、contractor、feeRecipient 的原 `_balances` 值。当前固定代码只访问这些余额条目和这一单的字段；其他订单或余额条目不影响这次调用。若当事方地址相同，让对应参数取同一个原值，连续赋值不会丢掉任何别名情形。`pausedBefore` 任意；幽灵量按原 `_resetGhosts()` 清零。手续费乘除仍是原代码，没有抽象或金额上限。
2. P5：令 `initial` 等于原 `_order`，`nextId` 等于原 `nextOrderId`，四个池参数分别取订单币种和 `probe` 的原捐赠/锁定值。当前固定可达代码只读写这两个键；其他键不影响调用。若两键相等，让对应参数取同一个原值，所以同币种及跨币种初态均被覆盖。随后执行原 `_begin()`，只施加原来的 P0/P2/P7 前提，幽灵总额按原方式清零。
3. 两者的 `msg.sender`、`msg.value`（原函数均不可 payable）、`block.timestamp` 和原调用参数保持原语义。私有重入锁 `_locked` 在构造时为 1，原 harness 的外部 setter 不改它；成功调用恢复为 1，回滚保持旧值。局部规约没有引入额外锁前提。

因此，对原 harness 能设置的每个初态，都能选择局部初始化器参数，令这次调用所观察的状态完全相同；原模型内的一次调用断言由补充结果及上述覆盖论证支持。这里仍信任既有模型抽象和 solc/SMT 编码；**这不是原整模型 CHC 运行的重新判定，也不是部署合约的全系统形式化证明**。输入覆盖论证须非作者复核。

`check_local_state.py` 用固定源码指纹、原证明正文/辅助函数/签名/初始化器比对，以及 solc AST 的可达函数和修饰器存储访问清单守护这段论证的前提。它拒绝汇编和外部调用，不是通用等价性证明器。源码或访问范围一变，需要重读覆盖论证、重跑负例与补充证明，再更新指纹。Formal 矩阵加入两个新合约并运行该检查；这两个查询固定为 600 s，使用同版原生 z3 CLI，且 timeout 的 D8、forfeit 的全部九条必须实际 safe 才能通过新增检查（只有局部 D8′ 可保留 unknown）。原基线查询的 unknown 仍按原方式逐项报告。日志、命令、负例及未收敛尝试见 `results/7bc40bb/local-state/`。

## 变异检验（最终版本）

在 `NESPCore.sol` 的副本上逐个注入缺陷，先跑 `forge test`（不含链上回放），再重新提取模型、运行对应合约，之后逐字节恢复（恢复后合约与两个模型都与仓库逐字节相同）。单查询 60 s，另注明者除外。主机负载 4 至 9，变异体以最低优先级运行；首轮没有得到反例的，在另一个副本上以单查询 300 s 只重跑 CHC。forge 失败数取 forge 汇总行的 failed 数（共 283 个测试）。

| 变异 | forge 失败 | 规约合约 | CHC 结果 |
|---|---|---|---|
| C1 `_createOrder` 存 `client = tx.origin` | 160 | SpecDirectCreate、SpecDirectFunding | 反例：D1；D3、D4 的 `client == msg.sender` |
| C2 删除自成交检查 | 4 | SpecDirectCreate | 反例：D2 `contractor != msg.sender` |
| C3 `createAndDeposit` 从 contractor 扣款 | 22 | SpecDirectFunding | 反例：D4 `modelLastDebitFrom == msg.sender` |
| L1 `timeoutForfeit` 的判断条件改成 `== Default`（Lock 订单的罚没进捐赠池） | 6 | SpecLedgerTimeoutForfeit | 60 s：无反例（4 证明、5 unknown）；300 s 重跑：反例 P4 |
| L2 `withdrawDonation` 扣减锁定余额而不是捐赠池 | 9 | SpecLedgerWithdrawDonation | 反例：P8 的捐赠池断言 |
| L3 `_createOrder` 给捐赠池加 1 | 34 | SpecLedgerCreateOrder | 反例：P5（捐赠池不变）；`check_pool_frame.py` 也报失败 |
| M1 `settleWithSigs` 去掉争议到期检查 | 7 | SpecLedgerSettleWithSigs | 120 s 与 300 s：P1 的查询报求解器交互错误，P3 unknown，无反例；只保留 P3 的聚焦运行（`M1-focus-p3/`，300 s）：反例 P3（114 s） |
| M2 `_settle` 付给承接方时不扣手续费 | 6 | SpecLedgerTimeoutSettle | 120 s：反例 P1 |
| M3 `_settle` 记账后不清零 escrow | 3 | SpecLedgerTimeoutSettle | 60 s：无反例（5 证明、4 unknown）；300 s 重跑：反例 P2 |
| M4 `_depositEscrow` 去掉 `ErrOrderNotFound` | 2 | SpecLedgerDepositEscrow | 反例：P0 |
| M5 `timeoutForfeit` 罚没后不清零 escrow | 3 | SpecLedgerTimeoutForfeit | 反例：P1、P2 |
| M6 `cancelOrder` 退款后不清零 escrow | 1 | SpecLedgerCancelOrder | 反例：P1、P2 |
| S1 `setForfeitPolicy` 不检查调用者 | 2 | SpecLedgerSetForfeitPolicy、SpecPartyPermissions | 反例：D9 `msg.sender == client`；SpecLedgerSetForfeitPolicy 14 条全部 unknown，无反例 |
| S2 `setForfeitPolicy` 不检查订单状态（接单后仍能修改） | 4 | SpecLedgerSetForfeitPolicy、SpecPartyPermissions | 60 s：两个合约都无反例；300 s 重跑：反例 P6 `stateBefore == Initialized`，SpecLedgerSetForfeitPolicy 其余 13 条证明；SpecPartyPermissions 中 D9 的同一断言仍 unknown |
| S3 `setForfeitPolicy` 给捐赠池加 1 | 9 | SpecLedgerSetForfeitPolicy | 反例：P5（捐赠池不变）；`check_pool_frame.py` 也报失败 |
| S4 建单存 Lock | 31 | SpecLedgerCreateOrder、SpecDirectCreate | 反例：P6（建单存 Donate）；D1 的策略断言 |
| S5 `setForfeitPolicy` 接受 Default | 2 | SpecLedgerSetForfeitPolicy、SpecPartyPermissions | 反例：P7（已签发订单不存 Default）；D9 `policy != ForfeitPolicy.Default` |
| S6 去掉 `setForfeitPolicy` 的 `nonReentrant` | 0 | 无（CHC 不检查重入） | `.cursor` 重入检查失败：`guard setForfeitPolicy=FALSE`，`test_deposit_callback_cannot_change_forfeit_policy` 失败，TLC 通过。主套件没有测这把锁；白皮书 §5.3 只要求提现与充值入口 `nonReentrant`，setter 的锁是合约多加的防护 |

L4（“Default 不再存为 Donate”）随 issue #11 退役：建单不再接收策略，没有 Default 可存；S4 检查建单存下的值。日志在 `results/fd772e2/mutants/`，300 s 的重跑在 `<编号>-rerun/`。

## 不在形式化范围内

#20 nonce 范围：新增 ledger setter 查询没有任意 nonce 初始化入口，nonce 断言仅证明该局部 harness 可达的零初态保持。通用的“不写 nonce”是另行阅读 setter/锁修饰器写集合的代码范围结论，不冒充任意初态 CHC 证明。TLC 的有限共享锁模型不含 setter 动作；setter 的真实权限回调锁由字节码测试覆盖，两者分开报告。

以下内容由 Foundry 测试覆盖（`TESTS/unit/DirectCreate.t.sol`、`TESTS/unit/ForfeitPolicy.t.sol`、`TESTS/invariant/` 等）：

- 事件及其顺序（SMTChecker 不检查事件）；
- `setForfeitPolicy` 在暂停期间可用，以及“接单前修改、接单冻结修改后的值”的先后顺序（`TESTS/unit/ForfeitPolicy.t.sol`）；
- 未知订单号上的 `setForfeitPolicy`：未知订单的 client 为 0，任何真实发送者都不等于它，所以调用回滚。证明里的调用者条件写作 `msg.sender == client`，模型不排除零地址发送者，因此这一点由单元测试与链上流程覆盖；
- `nonReentrant` 重入保护；
- 真实 ERC‑20 交互（SafeERC20、余额差校验）、ETH 的实际转账、`withdraw`、签名有效性（EIP‑712、ECDSA、ERC‑1271）、治理与暂停时间锁、手续费的精确数值；
- 跨订单的偿付能力：全部 `_balances`、escrow、捐赠池与锁定余额之和与合约实际持有的代币和 ETH 的比较；
- 活性，即订单总有离开的路径（2026‑12‑08 发现并已修复的 uint48 时间窗溢出曾让订单的所有出口回滚，账目仍守恒，所以这里的性质没有发现它，见 `TEST_SUMMARY.md` 第 15 节）；
- 生命周期归纳不变量“已签发订单的 client 非零且不等于 contractor”。CHC 需要对数组下标的全称不变式，未能自动找到，因此不在规约中。#20 中可由创建性质及 setContractor 的非自成交/现存订单守卫归纳推出；client 仍只在 `_createOrder` 写入，contractor 还可在 Initialized 的 setter 写入。`invariant_NoSelfDealing` 和 `invariant_ContractorLifecycleAndImmutableAnchors` 在含待选创建、改选、清零的随机序列中覆盖它；非零 contractor 只在已接单状态要求，取消前可保持待选。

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
.claude/skills/formal-escrow-ledger/scripts/ledger run                         # 托管账本的 15 个合约，单查询 600 s
python3 TESTS/formal/check_pool_frame.py                                       # P4、P5 的结构检查，约 1 s
python3 TESTS/formal/check_payouts_split.py                                    # payout 拆分核对
```

环境变量：`SMT_TIMEOUT_MS`（`run-smtchecker.sh` 默认 120000，`ledger run` 默认 600000）、`OUT_DIR`（默认 `out/smtchecker`，日志按合约分文件）。退出码：0 全部证明；1 有反例或工具错误；3 有断言未证出。

## 历史结果（按适用版本保留）

### issue #11 之前（规约与模型 `e42a957`，合约 `9a3fd04`）

当时建单入口接收策略参数，Default 存为 Donate，策略建单后不再改变，没有 `setForfeitPolicy`。2026‑12‑08 的最终运行：建单与权限 39 个断言全部证明（两条 D8 分别在单查询 1800 s、3600 s 下证明）；托管账本 14 个合约 138 个断言，CHC 证明 121 个，17 个 unknown 全部是 12 个不写池的入口的 P4、P5，由 `check_pool_frame.py` 覆盖；13 个变异体（C1 至 C3、L1 至 L4、M1 至 M6）全部在预期性质上得到反例；0 个反例。途中发现并修正了 `settleWithSigs` 证明中 `msg.data[0:0]` 造成的空真（见上文“规约修正”）。日志与每个结果所用的文件版本在 `results/e42a957/`。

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

## Issue #20: contractor selection before acceptance

The two original creation signatures allow zero as unassigned. The obsolete create-time nonzero assert is removed intentionally; self-dealing remains rejected. SpecContractorAssignment checks arbitrary-state client/Initialized guards, all unchanged order fields, counters and nextOrderId, and explicit unassigned creation. SpecPartyPermissions now checks nonzero current acceptance. SpecLedgerSetContractor checks ledger/pool/nonce preservation and no ghost transfers. Its frame check covers both pools for every probe token. Both new queries are required to return all asserts safe in CI (600000 ms); unknown is not sufficient for these new guarantees.

The two models add exactly the real assignment body, remove the old zero-creation guard and add the zero-acceptance guard. Local timeout/forfeit proof bodies, types and initializers are unchanged; only their inherited model and event fingerprints change. Re-review the normalized input hash delta and unchanged reachable timeout/forfeit bodies, then rerun all local positive queries and both negative controls. Original unknowns and the manual projection boundary remain explicit. The old #19 non-author conclusion does not by itself approve this new version.
