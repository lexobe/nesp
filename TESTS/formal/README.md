# NESP 订单与托管账本的形式化验证

本版覆盖[订单权限表](../../SPEC/commons/permissions-25.md)对应的 31 个原生 CHC 证明合约、307 个断言位置。每组调用完整编译单元。每一项都须由 solc 返回 `safe`，子进程异常、未证、反例或遗漏均使验收失败。历史结果仅适用于各自版本。

## 复现

从仓库根运行，准备 Python 3.10 以上、solc 0.8.31+commit.fd3a2265 及 Z3 4.13.3 CLI，[Formal 工作流](../../.github/workflows/formal.yml)使用预装的 Ubuntu ARM64 工具，版本、安装文件摘要和预检见[运行器说明](../onchain/ci/README.md#自托管运行器)和[校验脚本](../onchain/ci/runner.py)。`SOLC` 可指定编译器路径。每轮都应使用新的输出目录。

```sh
python3 -B TESTS/formal/extract_model.py --check
python3 -B TESTS/formal/check_fee.py
python3 -B TESTS/formal/check_local_state.py
python3 -B TESTS/formal/check_native_lock.py
python3 -B TESTS/formal/test_prove_native.py -v
python3 -B TESTS/formal/prove_native.py --out out/native-chc
```

最后一条命令串行运行全部证明。追加证明合约名可只复跑一个完整组。CI 最多同时运行四组，另保留两个局部证明的日志检查与原有独立对照步骤。命令返回 3 表示有未证项，1 表示反例或错误。默认搜索参数的单独比较入口仍为 `run-smtchecker.sh`，不能拿不同轮次的已证项相加。

## 输入与回执

- [固定清单](native-lock.json)包括源码摘要、每个证明合约的 Z3 搜索参数与每个断言的源码及原题摘要。SpecLocalTimeout、SpecLocalForfeit、SpecRepricing、SpecContractorAssignment、SpecLedgerSetContractor 每题 600000 毫秒，其余 26 组每题 120000 毫秒。
- [清单核验](check_native_lock.py)从编译器 AST 定位每个断言和调用者，重新导出原始 CHC，核对表达式、源码片段及含时限和不含时限的 646 对候选摘要。编译器可能交换相邻的两个合取等式，核验仅枚举限定的打印次序。每个位置实际只求解一个原题。工具不自动接纳新摘要。
- [原生驱动](prove_native.py)沿用原运行脚本。逐条核实 solc 的选项、时限与查询字节，按合约预定的配置调用 Z3，完整转交输入和回复，不改写原题，不按单项重试。每个合约保存 `.log` 和 `.jsonl`，核对进程状态和每条源码诊断。对这类约束错误目标不可达的原题，Z3 正常返回 sat 对应 solc safe。不能将此方向套用到另行构造的可达式。
- 变更源码、模型、工具或参数时，须重新核对原题映射和锁定的摘要。新平台遇到不同查询或 `unknown` 时保留原始失败证据并调查。手工更新清单须同时更新驱动中的清单摘要，经独立核验再运行整个矩阵。

## 取消的独立编译单元

`SpecLedgerCancelOrder` 的原始规范仍是 [EscrowLedgerSpec.sol](EscrowLedgerSpec.sol) 第 431–450 行。原生检查对这个完整组单独编译 [CancelFrame.sol](generated/CancelFrame.sol)，其余 30 组仍编译原文件。原题 438–448 逐项对应生成单元 553–563，每条在锁内用 `origin_line` 记录原行。原式、顺序、原始调用次数、任意 `expectedE` 和 `probe` 均保留。原始源码与生成物分别固定摘要。前后池余额仍由两次独立的映射读取比较，要求任意币种的两个池都**精确相等**。

取消原题涉及跨过程映射关系。直接展开的依据是当前固定代码的调用图无递归，参数无副作用，持久状态的别名已由既有模型提取器消解。运行时按以下步骤验证。

1. [生成器](cancel_frame.py)从 solc AST 提取模型、原 harness 和完整证明函数。按声明引用及实参展开非重入修饰器、取消、时间窗、退款与事件。保留构造器、全部 env 设置器和原 `_begin()`，其 P0、P2、P7 前提不变。仅把无副作用的首匹配截止时间返回改为同序互斥赋值。
2. [等价检查](check_cancel_equivalence.py)在证明前重新生成并逐字节比对，独立解释真实合约、原账本模型与生成入口的取消 AST，核对首个错误、买方优先、到期等号、金额、锁、清权、退款对象与事件顺序。所支持语法之外的写入、调用和别名均拒绝。真实余额加法溢出会使实际交易回滚。原模型按既有口径记录成功入账总额，不给 CHC 增加余额上限前提。对两池的写集合排除是额外检查，不替代 P5 两条原生断言。
3. [映射核验](check_native_lock.py)同时核对原入口和生成入口的每条断言字节、位置与调用者。完整核验仍要求 31 个证明合约、307 项、646 对原题与带预算摘要。独立检查、正例和负对照不计入这 307 项。见 [正例](CancelFrame.t.sol) 和 [失败对照](test_cancel_frame.py)。

从仓库根运行，使用已固定的 OpenZeppelin 子模块、solc 0.8.31 与 Z3 4.13.3 CLI 及 Python 包。修改模型时先按正常流程重提取模型，再运行 `python3 -B TESTS/formal/cancel_frame.py` 重建。核验时禁止原地改写输入。

```sh
python3 -B TESTS/formal/cancel_frame.py --check
python3 -B TESTS/formal/check_cancel_equivalence.py
python3 -B TESTS/formal/test_prove_native.py -v
forge test --match-path TESTS/formal/CancelFrame.t.sol
python3 -B TESTS/formal/prove_native.py SpecLedgerCancelOrder --out out/cancel-proof
```

## 从实现到断言

| 实现及允许的动作 | 证明入口 | 断言边界 |
|---|---|---|
| 建单与接包前出资 | `SpecDirectCreate`、`SpecDirectFunding`、`SpecLedgerCreateOrder`、`SpecLedgerCreateAndDeposit`、`SpecLedgerDepositEscrow` | 建单身份、托管守恒、默认 Donate。账本建单输入包含任意时窗、费用参数和验证器判定。身份和付款方的直接证明仍使用零费建单 |
| 选择卖方、罚没去向、接单 | `SpecContractorAssignment`、`SpecPartyPermissions`、`SpecLedgerSetContractor`、`SpecLedgerSetForfeitPolicy`、`SpecLedgerAcceptOrder` | 允许未指定卖方。接单前买方修改，接单人必须是当前非零卖方。指定卖方保留授权位 |
| 接单后买方显式补差 | `SpecRepricing.proveTopUp`、`SpecLedgerTopUp` | 三参 `depositEscrow` 在两个模型内均名为 `topUp`，提取器精确核对两个重载。检查身份、预期旧额、正增量、实收抽象、整单授权、窗口及账本 |
| 卖方降额 | `SpecRepricing.proveDecrease`、`SpecLedgerDecrease` | 旧额匹配，严格减少，差额一次记给买方，关闭授权，正额降至零时与核额取消共用 _cancel，进入 Cancelled。多次操作由单步守恒累加，提现不再算分配 |
| 交付、争议、延长窗口 | `SpecSettlementRights`、`SpecPartyPermissions`、对应 `SpecLedger*` | 交付与争议分别检查调用方、有效期、时间戳、E 和授权保留。延期证明限角色及账本，时限拒绝和成功路径还需执行测试 |
| 自愿付款和验收超时 | `SpecSettlementRights.provePayment`、`SpecPartyPermissions.proveAuthorizedSettlement`、`SpecLedgerApproveReceipt`、`SpecApprovePayouts`、`SpecLedgerTimeoutSettle`、`SpecTimeoutPayouts` | 沿用的 Approve 测试类名现在调用 `settle(id,expectedE)`。买方履约到期仍可付款，卖方必须获权且在期内。账本按买方执行期、买方其他期、非买方三组覆盖输入。新版无旧签名入口 |
| 取消、争议到期与治理提款 | `SpecCancelPayouts`、`SpecLedgerCancelOrder`、`SpecLedgerTimeoutForfeit`、`SpecLedgerWithdrawDonation` | 买方退款，剩余 E 按冻结策略入池。治理提款检查权限、金额、两池、订单 E、状态和策略，未逐字段断言整个订单不变 |
| 收款方与任意探测币种 | 三个 `SpecCreditLemma*`、`check_settle_parties.py`、`check_pool_frame.py`、`SpecLocalTimeout`、`SpecLocalForfeit` | D8 和 P5 的辅助证据分别记录，不能抹掉原 CHC 的 unknown |

## #25 变化

新增争议期卖方取消，所有取消均核对 expectedE。SpecSettlementRights.proveCancel 检查成功取消的前态、角色、金额、退款总额、终态及清权。SpecLedgerCancelOrder、SpecLedgerTimeoutSettle、SpecLedgerTimeoutForfeit 明确断言各自终态和清权。SpecRepricing 另查加价阶段、身份与费参不变。两个本地投影仍保留原有 2 与 9 项。check_local_state.py 逐词核对投影加上三条指定新增断言后的完整证明体。

按合约、函数和断言字节范围对照 #24 第二版，保留 287 条，替换两条费率例外和两条降零终态断言，另增 16 条。每个版本都应重新求解全部原题。成功见证、逐地址分账、事件、延期和运行覆盖另行验收。

## 证明前提和未覆盖范围

- `extract_model.py --check` 对比提取结果。生命周期模型保留余额写入并记录借贷，账本模型固定订单 1，将入账替换为总额，并以 [0, 毛额] 的任意数抽象有费用的结算。两者只检查成功调用，不能证明每个期望的成功路径一定可达。ERC-20 成功精确到账、转出和验证器由模型抽象。事件、真实资产转移、跨订单总体偿付、个人提款、治理延迟、失败回滚和调用并发不在这些证明内。
- `check_fee.py` 对照创建守卫、存储和结算公式，以数学整数检查分拆乘法的中间值、费用范围和向下取整。两种建单的费率上限与费收方地址无关。先在整个 uint16 输入域检验超限不可成功，结清算术使用建单得到的 10,000 上限。整数公式与固定源码片段的对应需人工审阅。
- `SpecSettlementRights` 使用任意订单、暂停位和授权位，接单查询的前提是该单尚未授权。新 ID 的布尔默认值为 false，唯一写 true 的是活动期三参出资。其余调用删除或保留。该归纳前提来自源码复核。公共查询按链上时间判断，过期失效不要求有人先写回存储。
- `check_local_state.py` 核对原证明体、初始化、规范化指纹与 AST 存储足迹。#24 新增的 `_granted` 在验收到期结清及争议到期罚没中均只被删除，旧值未参与判断或计算，因此两份局部证明无需初始化它。这是投影论证的一部分，未自动证明两个模型等价。脚本还遍历两个调价入口的调用与修饰器，对固定生命周期模型检查订单和授权字段写入点。加价只写授权和 E，降价还可写状态，均无窗口、币种或罚没策略写入。该检查不证明写入的数值正确。
- 单步 P1 基于已成功调用、可表示的检查算术和 P0、P2、P7 前提。断言顺序有意义，前项失败会终止执行。后项已证的路径以先前断言通过为条件。结构检查可单独解释不写池入口的池余额保持，无法替代 CHC 证明。账本完整归纳需要所有前提及相应步骤均成立。
- `check_payouts_split.py` 读取历史提交 `307292f`，逐词比较保留下来的重置与断言，将旧确认和旧取消分别映射到带任意 expectedE 的新调用，并核对新增的授权和终态断言。它核对证明结构，不宣称两代业务入口等价。

## 历史记录

[既有报告](results/) 仅对应其各自注明的历史版本。已退役的签名入口、旧收款角色编码、单参数取消与零收款地址例外不能用于本版。

## #25 权限与分账补充

使用 z3py 4.13.3 和 solc 0.8.24，从仓库根运行以下脚本。将 FOUNDRY_SOLC 指向本地 0.8.24 编译器。仓库携带固定权限表、2,880 个代表输入、原生目标摘要和输出校验值，不需要其他工作树。

```sh
python3 -B TESTS/formal/model25/permissions/permissions.py
python3 -B TESTS/formal/model25/witnesses.py
```

前者检查 16 个动作、身份、时限、授权、暂停及 60 个错额取消样例。后者解释固定 Solidity AST 的相关子集，核对 59 项义务、266 个允许结果和 40 个身份组合。实际合约的事件、逐笔精确分账和收款地址重合在此单列。该辅助论证按单订单、代表新鲜槽、成功实收、时间可存入 uint48 和余额可表示建模。它不证明所有前态都可达，也不替代 307 个 CHC 断言或实际回放。
