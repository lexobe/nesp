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

## 不在形式化范围内

以下内容由 Foundry 测试覆盖（`TESTS/unit/CreateOrderFor.t.sol`、`TESTS/invariant/`）：

- 事件及其顺序（SMTChecker 不检查事件）；
- `nonReentrant` 重入保护；
- 真实 ERC‑20 交互（SafeERC20、余额差校验）、ETH 的实际转账、`withdraw`、`settleWithSigs`（含 ERC‑1271 签名校验与争议到期检查）、`withdrawForfeit`、治理；
- 生命周期归纳不变量"已签发订单的 client 非零且不等于 contractor"。CHC 需要对数组下标的全称不变式，未能自动找到，因此已从规约中移除。它可由 F1/F2 加上"client/contractor 只在 `_createOrder` 中写入"推出，并由 `invariant_NoSelfDealing` 覆盖。

BMC 引擎不适用于本模型：带分支内 revert 的嵌套路径会让 solc 在编码阶段耗尽内存。

## 工具链与运行

- 需要：python3；solc ≥ 0.8.30（只用于分析，合约仍按 `foundry.toml` 用 0.8.24 编译）；`z3` 可执行文件。
- 只有 libz3、没有 `z3` 可执行文件的主机：`z3shim/z3` 通过 ctypes 调用 libz3，实现 solc 所需的 `z3 -in -smt2` 接口。`run-smtchecker.sh` 在 PATH 中找不到 `z3` 时会自动使用它。
- solc 0.8.24/0.8.28 的静态二进制需要 libz3.so.4.12，加载不了 4.13，所以分析用 0.8.31。

```
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh                     # 全部合约
SOLC=/path/to/solc-0.8.31 TESTS/formal/run-smtchecker.sh SpecForFunding      # 单个合约
```

环境变量：`SMT_TIMEOUT_MS`（默认 120000）、`OUT_DIR`（默认 `out/smtchecker`，日志按合约分文件）。退出码：0 全部证明；1 有反例或工具错误；3 有断言未证出。全量运行在 2 核主机上约 7 分钟。
