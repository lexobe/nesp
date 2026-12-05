# A2A 无仲裁托管结算协议（NESP）白皮书
副题：无信任 · 限时争议 · 对称没收威慑

## 版本说明
- 本白皮书与下列组成文档一起，构成独立、可判定、可复现的完整规范；全部定义、判据与口径在其中自洽给出，不依赖外部引用。
- 本白皮书与 api.md、ops.md 共同构成唯一规范性来源（唯一语义源）。本白皮书统领全局：原则、模型、状态机、不变量、安全口径与工程护栏在此定义，并约束各组成文档。
- 文档组成：
  - [api.md](./api.md)：第 6 章 API 与事件（含 §6.4 外部引用字段）与附录 §16.6–§16.7 参考配置；规范性。
  - [ops.md](./ops.md)：第 7 章可观测性与 SLO、第 10 章有效性判据、第 11 章基线对照、第 15 章变更卡绑定与附录 §16.2；规范性。
  - [game-theory.md](./game-theory.md)：博弈分析，含附录 §16.3 立即妥协的唯一 SPE；信息性。
- 组成文档沿用本白皮书的章节编号；其中出现的、不属于该文档的章节编号（如 §3.3、§5.1、INV.x）均指本白皮书。
## 1. 摘要
就像互联网的演化一样，唯有“自由创建（无审计）、自由发布（无预审）、自由交易（无许可）”，生态才会自发涌现并持续扩张。然而完全自由也可能滑向“劣币驱逐良币”的黑暗森林。为避免从自由坠入无序，需要设计一套A2A（Agent‑to‑Agent）的代理结算底座，其核心要求是：无仲裁，且能协作自促进。所谓无仲裁，是指结算层不设中心化裁判，不做价值判断与平台裁量，保持可信中立的制度承诺；所谓协作自促进，是指在不引入裁量的前提下，使理性的合作与妥协成为参与者自己的最优选择，从博弈结构上使得拖延、敲诈和欺骗的边际收益为零，甚至是亏损。

NESP 正是这样的底座：**链下协商，链上约束；以对称没收威慑为核心，促进链下最大限度合作与妥协的交易结算协议，并保持协议层的可持续发展。**

### 0.1 核心流程（快速导览，非规范）
- Step 1 托管：买方把应付款先存入托管账户（E）。
- Step 2 交付：卖方接单并完成交付/发货。
- Step 3 验收放款（无争议）：买方验收通过，托管款一次性全额打给卖方（E）。
- Step 4 发起争议（如有）：在限定时间内提出分歧。
- Step 5 限时协商：双方在争议期内商定付款数额 A（A≤E）→ 按 A 付款，剩余返还买方。
- Step 6 超时威慑：若超时仍未达成一致，则对称没收这笔托管款（双方都拿不到，划入 ForfeitPool，罚没资产默认沉淀于协议，可由治理模块提取用于协议费用；其他用途须经社区决议授权）。详见 [api.md](./api.md) 第 6 章“治理接口”。
说明：本小节为导览，规范性口径以第 3–6 章（状态机/不变量/安全/接口与事件）为准；本节中的“口径锚点”仅为阅读帮助，不构成规范条文。

## 1. 设计原则（Principles）

### 1.1 最小内置（Minimal Enshrinement）
- 约束：结算内核不承载裁量与价值判断，不引入仲裁/表决/再质押依赖；链上仅保存可验证的最小集合：状态（订单流转）、金额口径（A≤E，E 单调不减）、可被外界承认的触发信号，以及公开可验证的时钟/窗口。
- 边界：上层的身份/信誉/拍卖/任务分配/使命型机制在应用层实现；若使用账户抽象/可信转发（AA/2771/4337），仅作调用通道，不得改变金额/时间/事件口径。内核可以原样记录上层提供的身份与业务引用（[api.md](./api.md) §6.4），但不解释、不校验，也不让它们影响任何状态、金额或守卫。
- 禁止项：把“谁对谁错”的裁量写入合约、以治理投票决定结算结果等。

### 1.2 可信中立（Credible Neutrality）
- 约束：确定性时间窗、对称规则、开放事件；任意第三方可重放审计。
- 证据：公开统一金额/时间口径与最小事件字段，保证“别人不必相信我们，但可以检验我们”。

### 1.3 可验证与可重放（Verifiable & Replayable）
- 最小证据集：
  - 签名承诺：采用结构化签名，域至少包含 {orderId, tokenAddr, amount, chainId, nonce, deadline}，防跨单/跨链/重放；合约/域错/过期均为统一回滚路径。
  - 金额与会计：E 单调不减、A≤E；
  - 触发器族：定义“不可达一致”的可验证触发信号（限时只是其一；亦可包含签名缺席/矛盾、最低可验证性失败、握手破裂等）；
  - 时钟与窗口：统一时间口径与到期判定，任何人可据此重放路径与结果。

### 1.4 与 A2A 生命周期的对接（Lifecycle Alignment）
- 原则：结算适配不改变 A2A 的消息语义；提供清晰的“消息→结算动作”映射与“结算事件→会话回填”路径，使会话/线程与订单上下文同源一致。
- 调用路径：默认支持直连；若部署选择代付/转发（AA/2771/4337），应记录 `via` 以便审计与归因，同时保持结算语义不变。

### 1.5 分阶段开放与门槛治理（Phased Opening）
- 门槛：以统一参数表 {W, θ, β, τ} 设定阶段验收与运行门槛（窗口、没收率上限、协商接受率下限、P95 结清上限），并版本化管理。
- 动作：额度/清算/缓冲/熔断等运营动作位于应用层执行，内核不变。
- 目标：随着渗透提升，保持可判定/可复现/可对照与可回退，避免规模外溢把系统推回裁量与黑箱。

## 2. 模型与记号（A ≤ E 口径）

### 2.1 参与者与信息结构
- 参与者：Client（买方）、Contractor（卖方）。
- 系统角色：治理模块（Governance）。不驱动订单状态机，不改变结算不变量。
- 公开信息：状态、时间戳、托管额 E、事件与日志；
- 私人信息：V（买方价值）、C（卖方成本）、质量主观信号。

### 2.2 时间与计时器
- 绝对锚点：`startTime, readyAt, disputeStart`（一次性设置后不可回拨）；
- 相对窗口：`D_due, D_rev, D_dis`（单位秒；`D_due/D_rev` 允许“单调延后”，`D_dis` 固定且不可延长）。

### 2.3 金额与单位
- `E`（托管额）：单调不减、不可减少，仅经 `depositEscrow` 增加；
- `A`（实际结清额）：0 ≤ A ≤ E（以结清时刻的 E 计）；
- 单位与时间：金额以 token 最小单位计价；时间以 `block.timestamp`（秒）。

### 2.4 术语与符号（信息性）
- `V`：买方价值；`C`：卖方成本；
- `κ(t)`：可用性/状态系数（Executing∈[0,1]；Reviewing/Disputing=1）；
- `R(t)`/`I(t)`：卖方/买方的机会收益/沉没成本项。

### 2.5 资产与代币
- `tokenAddr` 表示资产标识（ERC‑20 或“原生 ETH”哨兵）；
- ETH 资产：充值入口为 `payable`，MUST 满足 `msg.value == amount`；提现使用 `call` 且 `nonReentrant`；
- ERC‑20：`msg.value == 0`，使用 `SafeERC20.safeTransferFrom(...)` 成功后记账；
- 建议：支持“WETH 适配层”作为工程选项，但规范层必须支持原生 ETH。

### 2.6 参数协商与范围（规范）
 - 协商主体与生效时点：`E`、`D_due`、`D_rev`、`D_dis` 由 Client 与 Contractor 针对“每一笔订单”达成一致；实现必须在订单建立/接受时固化存储。订单在创建时固化手续费参数 `feeRecipient` 与 `feeBps`（基点，1/10_000）；当 `feeRecipient != 0 ∧ feeBps > 0` 时，创建期 MUST 通过“唯一全局验证器”的只读有效性校验；一旦固化，不可修改。约定：当 `feeRecipient = address(0)` 或 `feeBps = 0` 时表示不计费，可跳过验证器校验。
  - 上限：`feeBps ≤ 10_000`（MUST）。
  - 失败语义：当 `feeRecipient != 0 ∧ feeBps > 0` 时，如验证器地址未设置（零地址）或 `validate(...)` 返回 `false`，创建入口 MUST `revert`（错误命名示例化，语义须一致）。
- 默认值：若 `dueSec/revSec/disSec` 传入 0，则采用协议默认 `D_due=1d=86_400s`、`D_rev=1d=86_400s`、`D_dis=7d=604_800s`；入库与事件需记录替换后的“生效值”。
- 修改规则：`E` 仅可单调增加；`D_due/D_rev` 仅允许在争议发生前单调延后；`D_dis` 自设置后固定，不提供延长入口。
- 有界性：三者必须为有限值且大于 0；为抵御重组，`D_dis ≥ 2·T_reorg`（由部署方按目标链给出估计）。
- 零值约定：仅在创建入口可传入 0 表示“采用默认值”，其余接口与持久化字段不得为 0。
  - HOW（≤3，可复现）：
    1) Client 在 `createOrder/createAndDeposit` 提交 `{tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps}`；
    2) Contractor 通过 `acceptOrder` 表示对上述参数的链上确认（隐式同意）；
    3) 自此参数固化：仅允许 `E` 单调增加与 `D_due/D_rev` 在“未进入 Disputing 前”单调延后（见 §3.2），其余修改路径不提供；链下协商可作为 1)/2) 的前置，但不改变链上固化与守卫口径。

### 2.7 “不可达一致”触发器（规范与信息性）
- 规范性触发器（唯一）：限时到期。WHAT：当 `state=Disputing` 且 `now ≥ disputeStart + D_dis` 时，允许 `timeoutForfeit` 将状态置为 `Forfeited`。
- 信息性/可选触发器（非规范）：签名缺席/矛盾、最低可验证性失败、握手破裂等，可用于产品层诊断或外部治理，不进入合约守卫；其动作与罚则不在本规范内定义。
  强提醒：上述信息性触发器仅用于分析/诊断，不进入任何合约守卫或状态转换判据。

-### 2.8 资产策略与适配层（MAY）
- 内核最小化（默认）：NESP 内核不内置资产白名单/黑名单策略；仅以统一口径校验资产与转账恒等（见 §3.3 与 INV.7；资产软失败事件见 [api.md](./api.md) §6.2）。命中“非标准/不支持资产”（如 fee‑on‑transfer、rebase、返回值不标准导致恒等校验失败）时，主流程 MUST `revert`（`ErrAssetUnsupported`）。
- 可选策略钩子：部署方 MAY 挂接只读资产策略（示例：`IAssetPolicy.isSupported(tokenAddr)`，信息性示例，非规范），用于提前拒绝不支持资产；当策略返回 `false` 时，相关入口 MUST `revert`（`ErrAssetUnsupported`）。未配置该钩子时，按默认路径仅依赖恒等校验。
- 适配层/预检（软失败）：为不影响批处理或提高用户体验，部署方 MAY 提供“适配层/聚合器”在调用主流程前做资产预检；若判定不受支持且选择“成功返回”而非回滚，则应发射 `AssetUnsupported(orderId, tokenAddr)` 事件作为可观测信号；软失败事件要求 `orderId` 已存在（创建前的预检不产生链上事件）。一旦进入主流程并命中不支持资产，则为回滚路径且不发该事件（见 [api.md](./api.md) §6.2）。
- 策略边界：
  - 可信中立：资产策略仅应判定“是否支持”，不得引入价格/价值裁量；不改变金额/时间/事件口径。
  - ETH 口径：ETH 默认视为受支持；策略钩子不得常设拒绝 ETH。若因运营需要临时熔断，应在适配层执行 denylist（信息性），不改变内核语义。
  - 紧急熔断（信息性）：部署方可在适配层实施临时 denylist 作为运营熔断；是否采用与退出条件不构成本规范约束，但应在运行手册中记录（参见 [ops.md](./ops.md) §7）。
  - 包装资产：对 rebase/利息型等不满足恒等对账的资产，建议通过“包装（wrapper）”将其等额化后再入金；否则属于“非支持资产”。

## 3. 状态机与守卫

### 3.1 允许的转换（除此之外无其他）
- E1 Initialized -acceptOrder-> Executing（发起：contractor）
- E2 Initialized -cancelOrder-> Cancelled（发起：client/contractor）
- E3 Executing -markReady-> Reviewing（发起：contractor）
- E4 Executing -approveReceipt-> Settled（发起：client）
- E5 Executing -raiseDispute-> Disputing（发起：client/contractor）
- E6 Executing -cancelOrder-> Cancelled（发起：client）
- E7 Executing -cancelOrder-> Cancelled（发起：contractor）
- E8 Reviewing -approveReceipt-> Settled（发起：client）
- E9 Reviewing -timeoutSettle-> Settled（发起：任意）
- E10 Reviewing -raiseDispute-> Disputing（发起：client/contractor）
- E11 Reviewing -cancelOrder-> Cancelled（发起：contractor）
- E12 Disputing -settleWithSigs-> Settled（发起：对手方（client 或 contractor 之一））
- E13 Disputing -timeoutForfeit-> Forfeited（发起：任意）

### 3.2 状态不变动作（SIA）
- SIA1 `extendDue(orderId, newDueSec)`：
  - Condition：`state != Disputing` 且 `newDueSec > 当前 D_due`（严格延后；仅允许在未进入争议前延长）。
  - Subject：`client`。
  - Effects：`D_due` 更新为 `newDueSec` 并发出 `DueExtended`。
  - Failure：条件未满足 MUST `revert`（`ErrInvalidState`）。
- SIA2 `extendReview(orderId, newRevSec)`：
  - Condition：`state != Disputing` 且 `newRevSec > 当前 D_rev`（严格延后；仅允许在未进入争议前延长）。
  - Subject：`contractor`。
  - Effects：`D_rev` 更新为 `newRevSec` 并发出 `ReviewExtended`。
  - Failure：条件未满足 MUST `revert`（`ErrInvalidState`）。
- SIA3 `depositEscrow(orderId, amount)`（`payable`）：
  - Condition：`amount > 0`；`state ∈ {Initialized, Executing, Reviewing}`；订单资产为 ETH 时 MUST `msg.value == amount`，为 ERC‑20 时 MUST `msg.value == 0` 且 `SafeERC20.safeTransferFrom(subject, this, amount)` 成功。
  - Subject（权限，MUST）：permissionless。允许任意地址调用本入口，不因调用通道或调用者类型而拒绝入金。
    - 主体解析与归因（信息性）：若实现支持 2771/4337，则解析得到的 `subject` 作为扣款主体并记录于事件 `from`；否则以 `msg.sender` 作为 `from`；`via` 记录调用通道来源，供审计溯源，不作为授权判据。
  - Effects：`escrow ← escrow + amount`（单调增加），触发 `EscrowDeposited`。
  - Failure：
    - `state ∈ {Disputing, Settled, Forfeited, Cancelled}` MUST `revert`（`ErrFrozen` 或 `ErrInvalidState`）；
    - 资产/转账校验失败 MUST `revert`（`ErrAssetUnsupported` 或等效错误）。

### 3.3 守卫与副作用
- 时间窗口边界与优先级（MUST）：在任一窗口到期的精确时刻（`now == deadline`），仅允许对应的超时路径；所有非超时路径 MUST `revert`（建议错误名：`ErrExpired`）。
  - 履约窗口：`deadline_due = startTime + D_due`。当 `now == deadline_due` 时，仅允许 `cancelOrder`（G.E6）；`markReady`（G.E3）与 `raiseDispute(Executing)`（G.E5）必须失败。
  - 评审窗口：`deadline_rev = readyAt + D_rev`。当 `now == deadline_rev` 时，仅允许 `timeoutSettle`（G.E9）；`approveReceipt`（E4/E8）与 `raiseDispute(Reviewing)`（G.E10）必须失败。
  - 争议窗口：`deadline_dis = disputeStart + D_dis`。当 `now == deadline_dis` 时，仅允许 `timeoutForfeit`（G.E13）；`settleWithSigs`（G.E12）必须失败。
  - 比较运算互补：非超时路径统一采用 `now < deadline`；超时路径统一采用 `now ≥ deadline`；二者互补，结合当前 `state`，保证任一时刻有且仅有一类路径可满足。
- 统一规则（MUST）：每条守卫条目以 `{Condition, Subject, Effects, Failure}` 描述；未列出的入口与路径一律视为禁止。
- 参数持久化（MUST）：在订单建立/接受时固化存储 `D_due/D_rev/D_dis` 的实际值；不得依赖“隐式默认”。
- 锚点一次性（MUST）：`startTime/readyAt/disputeStart` 仅允许“未设置→设置一次”，不得回拨或覆写。
- 调用主体解析（Resolved Subject）：
  - 直连：`subject = msg.sender`，`via = address(0)`；
  - 2771：若 `isTrustedForwarder(msg.sender)=true`，`subject = _msgSender()`；
  - 4337：若 `msg.sender == EntryPoint`，`subject = userOp.sender`。
- 守卫条目（MUST）：
  - G.E1 `acceptOrder`：
    - Condition：`state = Initialized`。
    - Subject：`contractor`（经受信路径解析后）。
    - Effects：状态转入 Executing，并设置 `startTime = now`。
    - Failure：条件未满足 MUST `revert`（`ErrInvalidState` 或 `ErrUnauthorized`）。
  - G.E2 `cancelOrder`（Initialized 阶段）：
    - Condition：`state = Initialized`。
    - Subject：`client` 或 `contractor`。
    - Effects：状态转入 Cancelled；若 `escrow > 0`，将订单 `escrow` 全额按退款口径记账至买方可提余额（Refund），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E3 `markReady`：
    - Condition：`state = Executing` 且 `now < startTime + D_due`（等号边界见本节“时间窗口边界与优先级”）。
    - Subject：`contractor`。
    - Effects：状态转入 Reviewing，并设置 `readyAt = now`（重新起算 `D_rev`）。
    - Failure：条件未满足 MUST `revert`。
  - G.E4/G.E8 `approveReceipt`：
    - Condition：`state ∈ {Executing, Reviewing}`。
    - Subject：`client`。
    - Effects：结清金额 `amountToSeller = escrow`，与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账，订单 `escrow` 清零，状态转入 Settled。
    - Failure：条件未满足 MUST `revert`。
  - G.E5 `raiseDispute`（执行阶段）：
    - Condition：`state = Executing` 且 `now < startTime + D_due`（等号边界见本节“时间窗口边界与优先级”）。
    - Subject：`client` 或 `contractor`。
    - Effects：状态转入 Disputing，设置 `disputeStart = now`，托管额 E 冻结（拒绝后续充值）。
    - Failure：条件未满足 MUST `revert`。
  - G.E10 `raiseDispute`（评审阶段）：
    - Condition：`state = Reviewing` 且 `now < readyAt + D_rev`（等号边界见本节“时间窗口边界与优先级”）。
    - Subject：`client` 或 `contractor`。
    - Effects：状态转入 Disputing，设置 `disputeStart = now`（锚点一次性），并冻结托管额。
    - Failure：条件未满足 MUST `revert`。
  - G.E6 `cancelOrder`（client）：
    - Condition：`state = Executing`、`readyAt` 未设置，且 `now ≥ startTime + D_due`。
    - Subject：`client`。
    - Effects：状态转入 Cancelled；将订单 `escrow` 全额按退款口径记账至买方可提余额（Refund），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E7 `cancelOrder`（contractor，执行阶段）：
    - Condition：`state = Executing`。
    - Subject：`contractor`。
    - Effects：状态转入 Cancelled；将订单 `escrow` 全额按退款口径记账至买方可提余额（Refund），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E9 `timeoutSettle`：
    - Condition：`state = Reviewing` 且 `now ≥ readyAt + D_rev`。
    - Subject：任意地址。
    - Effects：结清金额 `amountToSeller = escrow`，记账至卖方（Payout），订单 `escrow` 清零，状态转入 Settled。
    - Failure：条件未满足 MUST `revert`。
  - G.E11 `cancelOrder`（contractor，评审阶段）：
    - Condition：`state = Reviewing`。
    - Subject：`contractor`。
    - Effects：状态转入 Cancelled；将订单 `escrow` 全额按退款口径记账至买方可提余额（Refund），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E12 `settleWithSigs`：
    - Condition：`state = Disputing`，`now < disputeStart + D_dis`，`amountToSeller ≤ escrow`，并通过 EIP‑712/1271 签名、`nonce`、`deadline` 校验。
    - Subject：`client` 或 `contractor`。
    - Nonce 消费（MUST）：消费提议方 `proposer` 的 `nonces[orderId][proposer] += 1`；接受方 `acceptor` 不强制消费其 nonce（实现 MAY 额外维护）。
    - Effects：按签名金额结清（`amountToSeller = A`），分别记账至卖方（Payout=A）与买方退款（Refund=escrow−A），订单 `escrow` 清零，状态转入 Settled。
    - Failure：条件未满足 MUST `revert`（`ErrBadSig/ErrReplay/ErrExpired/ErrOverEscrow` 等）。
  - G.E13 `timeoutForfeit`：
    - Condition：`state = Disputing` 且 `now ≥ disputeStart + D_dis`。
    - Subject：任意地址。
    - Effects：状态转入 Forfeited，订单 `escrow` 全额计入 ForfeitPool（增加 `forfeitBalance[tokenAddr]`），订单 `escrow` 清零；罚没资产继续由治理模块托管，可在满足授权条件时提取。
    - Failure：条件未满足 MUST `revert`。

### 3.4 终态约束
- `Settled/Forfeited/Cancelled` 为终态；到达终态后不得再改变状态或资金记账；仅允许提现入口读取并领取既有可领额（若有）。
- 终态资金口径：到达任一终态时，订单 `escrow` MUST 置为 0，并按终态路径完成记账：
  - Settled：记账三笔：
    - 卖方 Payout：`payoutToSeller = amountToSeller − fee`（`0 ≤ fee ≤ amountToSeller`）；
    - 买方 Refund：`refundToBuyer = escrow − amountToSeller`；
    - 手续费 Fee：`fee` 记入 `feeRecipient`；其中 `fee = floor(amountToSeller * feeBps / 10_000)`；
    金额为 0 的 `Fee` 记账可省略事件；
    （单位与取整口径参见 §2.3）
  - Forfeited：将原订单 `escrow` 全额计入 `forfeitBalance[tokenAddr]`（罚没），不记入任何用户余额。
  - Cancelled：将原订单 `escrow` 全额记入买方可提余额（Refund）。
- 注：治理提款不属于用户提现路径；不改变订单维度的记账与聚合可提余额；不触发 `Balance{Credited,Withdrawn}` 事件；可在满足授权条件时独立执行。

## 4. 结算与不变量（Pull 语义）

### 4.1 金额计算
- INV.1 全额结清：`amountToSeller = escrow`（approve/timeout）。
- INV.2 金额型结清：`amountToSeller = A` 且 `0 ≤ A ≤ escrow`（签名协商）。
- INV.3 退款：`refundToBuyer = escrow − amountToSeller`（若 A < escrow）。
- INV.14 平台费（服务商）：当订单处于 Settled 终态时，若已固化 `feeRecipient, feeBps`，则按 `fee = floor(amountToSeller * feeBps / 10_000)` 计入 `feeRecipient` 可提余额；必须满足 `0 ≤ fee ≤ amountToSeller`，且守恒成立：`(amountToSeller − fee) + (escrow − amountToSeller) + fee = escrow`。Cancelled/Forfeited 不产生平台费。
  - 注：当 `feeRecipient = address(0)` 或 `feeBps = 0` 时，`fee = 0`，不产生 `kind=Fee` 的记账与事件（仍满足守恒式）。
  - 注（取整与资产）：`floor` 固定向下取整，与代币小数位无关；金额单位为对应 `token` 的最小单位，所有比例计算在整数域进行，先乘后除以避免精度丢失。

### 4.2 资金安全
- INV.4 单次入账：每单至多一次将结清额/退款额入账至聚合余额（single_credit），防止重复计入可提余额。
- INV.5 幂等提现：提现前先读取并清零聚合余额，转账成功即完成；重复调用无可提余额，返回无副作用。
- INV.6 入口前抢占（MUST）：外部入口在执行自身守卫检查之前，应优先判定并处理对应状态的超时条件，防止在超时已满足时以“过期入口”改变状态。
  - HOW（≤3）：
    1) 基于当前 `state` 判定到期：`state=Reviewing → now ≥ readyAt + D_rev`；`state=Disputing → now ≥ disputeStart + D_dis`（等号边界有效）。
    2) 若到期成立：MUST 直接走 `timeoutSettle/timeoutForfeit` 结果或对非超时入口返回 `ErrExpired`；
    3) 若未到期：再继续执行该入口的常规守卫与 Effects。
  - 适用入口（最小集）：
    - 在 `Reviewing` 状态：`approveReceipt`、`raiseDispute`、`cancelOrder(contractor)`；
    - 在 `Disputing` 状态：`settleWithSigs`；
    以上入口在“到期”时均视为“过期入口”，MUST 返回 `ErrExpired`（或等效错误），由任何人调用 `timeout*` 完成终态转换。
- INV.7 资产与对账：SafeERC20 + 余额差核验；对“费率/重基/非标准”代币如无法保证恒等对账，MUST `revert`（ErrAssetUnsupported）。

（信息性）非标准 ERC‑20 对账伪代码
```
function _safeTransferIn(token, subject, amount) internal {
    uint256 pre = IERC20(token).balanceOf(address(this));
    SafeERC20.safeTransferFrom(IERC20(token), subject, address(this), amount);
    uint256 post = IERC20(token).balanceOf(address(this));
    if (post - pre != amount) revert ErrAssetUnsupported();
}
```
注：对 fee‑on‑transfer/rebase/可冻结/可暂停等资产，若无法满足“余额差==amount”的恒等式，应显式失败。
  - 失败语义（MUST）：
    - 当 `safeTransferFrom` 自身失败时，由库函数回滚；
    - 当 `post - pre < amount`（通缩/扣费）时，MUST `revert(ErrAssetUnsupported)`；
    - 当 `post - pre > amount`（rebase/增发）时，MUST `revert(ErrAssetUnsupported)`；
    - 实现可将两种不等情形统一为“`post - pre != amount` 即 `ErrAssetUnsupported`”。

### 4.3 资金去向与兼容
- INV.8 没收去向与治理提款（规范）：
  - 路径与归集：`escrow → ForfeitPool`；ForfeitPool 为合约内逻辑账户，罚没资产默认留存于合约余额。
  - 治理外流（唯一）：罚没资产仅能在满足治理授权（协议运营费用或经社区决议批准的其他用途）时，由治理模块通过治理提款入口转出（见 [api.md](./api.md) 第 6 章）。
  - 记账不变量：维护 `forfeitBalance[tokenAddr]`；Forfeited 时按 `tokenAddr` 与金额增加；治理提款时相应减少；MUST 满足 `forfeitBalance[tokenAddr] ≥ 0`。
  - 分离与隔离：治理提款不影响任何订单维度的 `owed/refund` 与聚合可提余额，不触发 `Balance{Credited,Withdrawn}`。
  - 资产一致性：ETH 与 ERC‑20 采用一致语义与余额差核验。
  - 审计判据：分 `tokenAddr` 比对全量资金恒等式：
    `合约资产余额 = Σ 未终态订单 escrow + Σ 用户聚合可提余额 + forfeitBalance`；
    其中“未终态订单”指 `state ∈ {Initialized, Executing, Reviewing, Disputing}` 的订单集合；
    对治理提款，验证“`forfeitBalance` 减少量 == 实际转出量”，且无用户余额外流事件。
- INV.9 比例路径兼容（可选）：`amountToSeller = floor(escrow * num / den)`；余数全部计入买方退款。实现需使用安全“mulDiv 向下取整”或等效无溢出实现；任何溢出/下溢必须回滚；禁止四舍五入与提精度。
- INV.10 Pull 语义：状态变更仅“记账可领额”（聚合到 `balance[token][addr]`），实际转账仅在 `withdraw(token)` 发生；禁止在状态变更入口直接 `transfer`。适用范围：仅针对订单参与者路径（创建/受理/交付/争议/结清/取消/用户提现）；治理提款为系统级外流，不属于用户 `withdraw(token)`，不受本条限制，但须同时满足 §4.3 INV.8 与 [api.md](./api.md) §6（治理接口/授权/CEI/重入防护）的约束。
- INV.11 锚点一次性：`startTime/readyAt/disputeStart` 一旦设置，MUST NOT 修改或回拨。
- INV.12 计时器规则：`D_due/D_rev` 仅允许延后（单调增加，且在进入 Disputing 前）；`D_dis` 固定且不可延长。
- INV.13 唯一机制：无争议路径必须全额结清；争议路径采用签名金额结清；金额口径始终满足 `A ≤ E`，链上仅记录托管与结清。
#### 审计提示（信息性）
- HOW（≤3）：
  1) 对没收路径：按 `tokenAddr` 分组比对“`forfeitBalance` 增量 = Σ(Forfeited.amount)”且对应订单 `escrow` 清零；该订单维度随后无 `BalanceCredited/BalanceWithdrawn` 外流；
  2) 核对订单维度的 `owed/refund` 清零；
  3) 对 ETH 与 ERC‑20 采用一致口径（余额差 + 事件）。
- WHAT：罚没资产默认留存于合约，通过治理提款为唯一外流路径（见 [api.md](./api.md) §6 治理接口）；不允许除治理提款外的任何外部分配或销毁。

## 5. 安全与威胁模型

### 5.1 签名与重放
- 采用 EIP‑712/1271；Domain 至少包含 `{chainId, verifyingContract}`；消息结构（Settlement）至少包含 `{orderId, tokenAddr, amountToSeller(=A), proposer, acceptor, nonce, deadline}`。
- `amountToSeller ≤ E`；`nonce` 的作用域为 `{orderId, proposer}` 且一次性消费；`deadline` 基于 `block.timestamp` 判定（消费规则参见 §3.3 G.E12 与 §12.1：proposer 必须消费，acceptor 可选）。
- 必须防止跨订单/跨合约/跨链重放。

（信息性）EIP‑712 TypedData 样例（摘录）
```
{
  "types": {
    "EIP712Domain": [
      {"name":"name","type":"string"},
      {"name":"version","type":"string"},
      {"name":"chainId","type":"uint256"},
      {"name":"verifyingContract","type":"address"}
    ],
    "Settlement": [
      {"name":"orderId","type":"uint256"},
      {"name":"tokenAddr","type":"address"},
      {"name":"amountToSeller","type":"uint256"},
      {"name":"proposer","type":"address"},
      {"name":"acceptor","type":"address"},
      {"name":"nonce","type":"uint256"},
      {"name":"deadline","type":"uint256"}
    ]
  },
  "primaryType": "Settlement",
  "domain": {
    "name": "NESP",
    "version": "1",
    "chainId": 1,
    "verifyingContract": "0x0000000000000000000000000000000000000000"
  },
  "message": {
    "orderId": 1,
    "tokenAddr": "0x0000000000000000000000000000000000000000",
    "amountToSeller": 1000000,
    "proposer": "0x0000000000000000000000000000000000000001",
    "acceptor": "0x0000000000000000000000000000000000000002",
    "nonce": 7,
    "deadline": 1924992000
  }
}
```

### 5.2 错误映射（统一）（命名示例化，允许等价错误名）
- `ErrInvalidState`、`ErrExpired`、`ErrBadSig`、`ErrOverEscrow`、`ErrFrozen`、`ErrAssetUnsupported`、`ErrReplay`、`ErrUnauthorized`。

### 5.3 交互顺序与重入
- 提现（含治理提款）`nonReentrant`，遵循 CEI；优先处理 `timeout*` 入口；提现使用 `call` 并检查返回。
- CEI 范围（规范）：除提现与 ERC‑20 `transferFrom` 外，所有状态变更入口禁止直接向外部地址转账或调用外部不受信任合约；所有状态变更入口均遵循“先校验、再记账、后交互”的顺序。

### 5.4 时间边界与残余风险
- 统一区块时间；`D_due/D_rev` 仅允许延后（单调），`D_dis` 固定且不可延长。
- 残余风险：破坏型对手导致的没收外部性 → 由社会层资质/信誉/稽核约束与运营护栏缓解。
 - 绑定（观测→动作）：当观测到异常模式（如没收率异常升高、协商接受率显著下降）时，按 [ops.md](./ops.md) §7.2 的 `SLO_T(W)` 判据与 CHG:SLO-Runbook 执行停写/白名单/回滚等动作。

## 6. API 与事件（最小充分集）
本章（§6.1–§6.4：函数、事件、授权与来源、外部引用字段）见 [api.md](./api.md)。

## 7. 可观测性与 SLO（公共审计）
本章（§7.1–§7.2）见 [ops.md](./ops.md)。

## 8. 版本化与变更管理

### 8.1 语义版本
- 状态机/不变量/API/指标任一变更 → 次版本以上；破坏性变更 → 主版本。
### 8.2 变更卡（CHG）
- 记录影响面（状态机→接口/事件→不变量→指标链路）、迁移/回滚步骤、兼容窗口。
### 8.3 兼容别名（信息性）
- （预留）为降低集成断裂，可在小版本周期内提供入口别名，明确弃用周期与移除时点。
## 9. 结果与性质（博弈观点，信息性）

### 9.1 定义（R1–R4）
- R1 付款不劣：`E − A ≥ 0`；无争议 A=E；协商 A≤E。
- R2 没收为劣（常见条件）：若 `R(t) < A`，则卖方 `A − R(t) > 0 ≥ −I(t)`；买方 `V−A ≥ −E`。
- R3 均衡路径存在：存在 `A ∈ (C, min(V,E)]` 且 `κ(Review/Dispute)=1` 时，“交付并结清”为子博弈完美均衡路径。
- R4 Top‑up 单调：`E` 单调增加把买方偏好由 `forfeit/tie` 推向 `pay`。

### 9.2 证明草图与观测锚点
- R1：由 INV.1–3 与 `A≤E` 直接得出；观测：`Settled/Balance{Credited,Withdrawn}`。
- R2：对卖方 `A−R(t)` 相对没收 `−I(t)` 优；观测：`GOV.1` 没收率与 `MET.5` 时延分布。
- R3：窗口有界与 `κ=1` 支撑有限步终止；观测：最长时长 ≤ `D_due+D_rev+D_dis` 的路径覆盖。
- R4：`E` 通过 `depositEscrow` 单调增加，协商在 `A ≤ E` 守卫下进行；观测：`GOV.2` 的 `A/E` 分布与 `EscrowDeposited` 曲线。

### 9.3 反例库（信息性）
反例映射（信息性）：
- Ex‑1 → R1；Ex‑2 → R3；Ex‑3 → R4。

## 10. 有效性判据与参数（Effectiveness）
本章见 [ops.md](./ops.md)。
## 11. 基线对照与适用性（Baselines & Applicability）
本章见 [ops.md](./ops.md)。
## 12. 工程实现与安全护栏（Engineering & Safety）

### 12.1 最小工程实现清单
- 接口/事件/错误：采用 [api.md](./api.md) 第 6 章最小充分集。
- 签名域绑定：订单/资产/数额/截止/链标识/随机数；跨单/跨链/过期/域错路径测试。
  - Nonce 存储与消费（MUST）：
    - 存储结构：`mapping(uint256 => mapping(address => uint256)) nonces`（作用域：`{orderId, proposer}`）。
    - 校验与消费：在签名入口（如 `settleWithSigs`）校验 `nonce == nonces[orderId][proposer]` 成立后，消费一次 `nonces[orderId][proposer]++`；旧签名在消费后失效。实现 MAY 额外维护 `acceptor` 侧的 nonce，但非必须。
- Pull/CEI/授权/重入：提现前清零、`nonReentrant`、授权校验与来源记录。
- 非标资产：由适配层与白名单策略（信息性，MAY）处理；异常资产路径显式失败。资产策略钩子的参考配置见 [api.md](./api.md) 附录 §16.6（信息性）。
- 治理提款：实现 `forfeitBalance` 记账、`onlyGovernance` 守卫、CEI 顺序与 `nonReentrant`、ETH/ERC‑20 余额差核验；失败路径返回自定义错误（如 `ErrUnauthorized/ErrInsufficientForfeit`）。
 - 手续费参数（创建期校验 + 结清内联计算）：
  - 存储：订单在创建时固化 `feeRecipient` 与 `feeBps`（`feeRecipient=0` 或 `feeBps=0` 表示不计费）。
  - 校验：当 `feeRecipient != 0 ∧ feeBps > 0` 时，创建期 MUST 通过“唯一全局验证器”的只读有效性校验；已固化订单在运行期不再依赖验证器。参考实现见 [api.md](./api.md) 附录 §16.7（信息性）。
  - 计算：结清时按 `fee = floor(A * feeBps / 10_000)` 内联计算并记账三笔 `Payout/Refund/Fee`；`fee=0` 的 `Fee` 事件可省略；Cancelled/Forfeited 不计费。

（费用验证器的参考配置见 [api.md](./api.md) 附录 §16.7，信息性。）

### 12.2 测试与验证（代表性）
- 代表性用例：
  - 无争议全额/签名金额/超时没收；覆盖 A≤E、计时器边界、Pull/CEI、授权与签名重放。
  - 手续费（BPS）结清三笔记账：`Payout=A−fee`、`Refund=E−A`、`Fee=floor(A*feeBps/10_000)`，且 `escrow=0`、每种 kind≤1。
  - 费率边界：`fee=0`（bps=0）与 `fee` 上限（`bps=bpsMax` 或 10_000）均应通过；签名结清（settleWithSigs）同样计费。
## 13. 分阶段开放与治理（Phased Opening & Governance）

### 13.1 透明安全阀（信息性，MAY）
- 允许引入**受限暂停**以应对重大漏洞，但必须遵守“无仲裁”原则：
  - **仅暂停新增订单/新增托管**；不得影响既有订单的结算与提现路径。
  - 由**多签 + 时间锁 + 两步转移**治理触发，所有动作必须事件可追踪。
  - 暂停范围与权限边界需在风险披露中明确。

- 渗透度三档（低/中/高）：观测重点、门槛字段（W/θ/β/τ）、开放动作。
- 开桥动作（应用层）：额度/清算/缓冲/熔断等均在应用层实施，不改变合约内核。
- 参数与变更：用版本化记录窗口/阈值/权重与对照数据源；提供变更卡与回退剧本。

## 14. 风险与残余（Risks & Residuals）

- 行为与外溢：破坏型对手、策略波动、协商失败导致的外部性（高没收期）。
- 技术与运行：MEV/排序、非标资产精度/费率、代付路径的授权/来源伪装。
- 缓解与回退：护栏（授权/冻结/时间窗）、SLO 阈值与停写/白名单/回滚动作、审计与复现。

## 15. 运行与对照的变更卡绑定（CHG 必须项）

本章见 [ops.md](./ops.md)。

## 16. 附录（Appendices）

### 16.1 术语与符号表（选摘）
- `E` 托管额；`A` 结清额；`V` 买方价值；`C` 卖方成本；
- `D_due/D_rev/D_dis` 履约/评审/争议窗口；`startTime/readyAt/disputeStart` 锚点；
- `ForfeitPool` 罚没逻辑账户（默认沉淀；仅治理提款；默认用于协议费用，其他用途须经社区决议）。
- `feeRecipient/feeBps` 手续费参数（创建期固化；`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费）；费用验证器（FeeValidator，MAY，仅创建期只读校验）；`payoutToSeller = A − fee`。

### 16.2 指标与事件口径表（简）
见 [ops.md](./ops.md)。

### 16.3 博弈附录：立即妥协的唯一 SPE（信息性）
见 [game-theory.md](./game-theory.md)（信息性）。

### 16.4 Trace 示意（状态→接口/事件→不变量→指标）
- 示例 0：E3（Executing→Reviewing，markReady） → `ReadyMarked` →（锚点固化）→ GOV.3/时间路径重放。
- 示例 1：E4（Executing→Settled，approveReceipt） → `Settled` → INV.1 → MET.1/MET.3。
- 示例 2：E12（Disputing→Settled，settleWithSigs） → `AmountSettled`（终态 Settled） → INV.2 → MET.4。
- 示例 3：E13（Disputing→Forfeited，timeoutForfeit） → `Forfeited` → INV.8 → GOV.1/GOV.3（争议时长）。

### 16.5 目标与条款对照（WHY→WHAT）

* **无仲裁（最小内置）** → §1.1 禁止裁量清单、§3.1 允许转换清单、§3.3 守卫（Condition/Subject/Effects/Failure）、[api.md](./api.md) §6.1 最小函数集
* **协作自促进（对称没收威慑）** → §2.7 "不可达一致"触发器（限时到期）、§4.3 INV.8（罚没资产留存合约）、§9.1 性质 R1–R4、[game-theory.md](./game-theory.md) §16.3 唯一 SPE（立即妥协）
* **可信中立** → §1.2 确定性时间窗/对称规则/开放事件、§2.2 时间与计时器、§5.1 签名与重放、[ops.md](./ops.md) §7.1 指标（公共审计）
* **可验证与可重放** → §1.3 最小证据集、§2.3 金额口径（A≤E）、§4.2 不变量 INV.1–13、[api.md](./api.md) §6.2 事件（最小字段）
* **A2A 生命周期对接** → §1.4 调用路径、[api.md](./api.md) §6.3 授权与来源
* **分阶段开放与门槛治理** → §1.5 统一参数表 {W,θ,β,τ}、[ops.md](./ops.md) §10.2 有效性判据、§13 渗透度三档、[ops.md](./ops.md) §15 CHG 绑定（Effective-Params/Baseline-Data/SLO-Runbook）

### 16.6 参考配置 A：资产策略钩子（信息性）
见 [api.md](./api.md)。

### 16.7 参考配置 B：费用验证器（信息性）
见 [api.md](./api.md)。

## 版权与许可
- 本白皮书遵循 `LICENSES/CC0.txt` 所载许可条款。
