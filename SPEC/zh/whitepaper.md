# A2A 无仲裁托管结算协议（NESP）白皮书
副题：无信任 · 限时争议 · 对称没收威慑

## 版本说明
- 本白皮书为独立、可判定、可复现的完整文档；正文内自洽给出全部定义、判据与口径，不依赖外部引用。
- 本白皮书即为唯一规范性文档（唯一语义源），包含完整的规则、接口与指标口径。
## 1. 摘要
就像互联网的演化一样，唯有“自由创建（无审计）、自由发布（无预审）、自由交易（无许可）”，生态才会自发涌现并持续扩张。然而完全自由也可能滑向“劣币驱逐良币”的黑暗森林。为避免从自由坠入无序，需要设计一套A2A（Agent‑to‑Agent）的代理结算底座，其核心要求是：无仲裁，且能协作自促进。所谓无仲裁，是指结算层不设中心化裁判，不做价值判断与平台裁量，保持可信中立的制度承诺；所谓协作自促进，是指在不引入裁量的前提下，使理性的合作与妥协成为参与者自己的最优选择，从博弈结构上使得拖延、敲诈和欺骗的边际收益为零，甚至是亏损。

NESP 正是这样的底座：**链下协商，链上约束；以对称没收威慑为核心，促进链下最大限度合作与妥协的交易结算协议，并保持协议层的可持续发展。**

### 0.1 核心流程（快速导览，非规范）
- Step 1 托管：买方把应付款先存入托管账户（E）。
- Step 2 交付：卖方接单并完成交付/发货。
- Step 3 验收放款（无争议）：买方验收通过，托管款一次性全额打给卖方（E）。
- Step 4 发起争议（如有）：在限定时间内提出分歧。
- Step 5 限时协商：双方在争议期内商定付款数额 A（A≤E）→ 按 A 付款，剩余返还买方。
- Step 6 超时威慑：若超时仍未达成一致，则对称没收这笔托管款（双方都拿不到）。罚没款的去向由订单的罚没去向选择决定（创建时默认捐赠，接单前买方可改，接单后冻结）：捐赠时计入捐赠池（DonationPool），可由治理模块提取用于协议运营，其他用途须经社区决议授权；选择不捐赠时，罚没款永久锁定在合约内，任何人（含治理）都不能提取。详见 §2.6、§4.3 INV.8 与第 6 章“治理接口”。
说明：本小节为导览，规范性口径以第 3–6 章（状态机/不变量/安全/接口与事件）为准；本节中的“口径锚点”仅为阅读帮助，不构成规范条文。

## 1. 设计原则（Principles）

### 1.1 最小内置（Minimal Enshrinement）
- 约束：结算内核不承载裁量与价值判断，不引入仲裁/表决/再质押依赖；链上仅保存可验证的最小集合：状态（订单流转）、金额口径（A≤E，E 单调不减）、可被外界承认的触发信号，以及公开可验证的时钟/窗口。
- 边界：上层的身份/信誉/拍卖/任务分配/使命型机制在应用层实现；若使用账户抽象/可信转发（AA/2771/4337），仅作调用通道，不得改变金额/时间/事件口径。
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
- 有界性：三者必须为有限值且大于 0；为抵御重组，`D_dis ≥ 2·T_reorg`（由部署方按目标链给出估计）。截止时间 `startTime + D_due`、`readyAt + D_rev`、`disputeStart + D_dis` MUST 按精确整数和计算；锚点与窗口取存储类型允许的任意值时，该计算不得溢出、回滚或截断，§3.3 的守卫照常判定。
- 承包方（规范，#20）：两个建单入口允许 `contractor = address(0)`，表示待选，仍可先存 ETH/ERC‑20；非零地址不得等于 `client`。仅现存订单的 `client` 可在 `Initialized` 经 `setContractor` 指定、更换或清回零，已注资也可改，相同值也成功；离开 `Initialized` 后固定。只修改本单 contractor，不修改资金、其他字段或签名 nonce，不增加轮次。
- 罚没去向选择 `forfeitPolicy`（规范）：每笔订单持有一个罚没去向，取值 `Donate`（同意捐赠）或 `Lock`（不同意捐赠，永久锁定）。它只决定 G.E13 超时罚没后资金的去向（§4.3 INV.8），不改变结清、退款、取消、签名结清、充值与任何超时条件。
  - 默认：两个创建入口不接收去向参数，创建时 MUST 写入 `Donate`。建单只设置规则，不把任何资金转入捐赠池或锁定账户。
  - 修改：订单处于 `Initialized` 期间，`client` 可经 `setForfeitPolicy(orderId, policy)`（§3.2 SIA4）在 `Donate` 与 `Lock` 之间双向修改，次数不限，已注资的订单也可修改。持久化字段只取 `Donate` 或 `Lock`。
  - 冻结：订单离开 `Initialized`（`acceptOrder` 转入 Executing，或 `cancelOrder` 转入 Cancelled）后，任何入口（含治理）MUST NOT 修改。`acceptOrder` 冻结的是该交易执行时链上的生效值，`timeoutForfeit` 按冻结值分流。冻结由状态约束本身实现，不另设冻结标志、版本号或 metadata。
  - 可观测：`getOrder` 返回当前值；`ForfeitPolicySet(orderId, policy)` 在创建时与每次成功修改时记录生效值（§6.2）。
  - 用途与边界（信息性）：交易对手可以把“不捐赠”作为接单条件，例如对方是平台或其关联方时，要求 `client` 设为 `Lock` 后再接单。若订单最终被罚没，锁定款永久留在合约内，平台无法经治理提款收回。`acceptOrder(orderId)` 不携带预期值；接单方在接单前的读取（含 CLI 重读或模拟）与接单交易之间不具有原子性。`client` 的修改交易若先于接单交易执行，接单仍然成功并冻结修改后的值；接单之后的修改一律回滚。这一交易顺序是允许的，协议不为此增加接单参数、预期值核对、额外签名或冷静期（CHG‑2026‑12‑09）。接单方以接单后的 `getOrder`，或 `Accepted` 之前最后一条 `ForfeitPolicySet`，确认生效值；不接受该值时按既有退出规则处理：接单前不接单或取消（G.E2），接单后在 Executing 由 `contractor` 单方取消（G.E7，托管额全额退款给 `client`），或要求另建订单。协议不识别关联地址，不强制任何订单选择 `Lock`。
- 时间窗零值约定：仅在创建入口可传入 0 表示“采用默认值”（`dueSec/revSec/disSec`），其余接口与持久化字段不得为 0；`setForfeitPolicy` 的 `policy = Default(0)` MUST `revert`。
  - HOW（≤3，可复现）：
    1) Client 以自己的钱包直接调用 `createOrder/createAndDeposit`，提交 `{tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps}`（买方即调用钱包，见 §6.3），订单的罚没去向为 `Donate`；接单前 `client` 可经 `setForfeitPolicy` 修改；
    2) Contractor 通过 `acceptOrder` 表示对上述参数及执行时罚没去向的链上确认（隐式同意）；
    3) 自此参数固化：仅允许 `E` 单调增加与 `D_due/D_rev` 在“未进入 Disputing 前”单调延后（见 §3.2），罚没去向自接单起冻结，其余修改路径不提供；链下协商可作为 1)/2) 的前置，但不改变链上固化与守卫口径。

### 2.7 “不可达一致”触发器（规范与信息性）
- 规范性触发器（唯一）：限时到期。WHAT：当 `state=Disputing` 且 `now ≥ disputeStart + D_dis` 时，允许 `timeoutForfeit` 将状态置为 `Forfeited`。
- 信息性/可选触发器（非规范）：签名缺席/矛盾、最低可验证性失败、握手破裂等，可用于产品层诊断或外部治理，不进入合约守卫；其动作与罚则不在本规范内定义。
  强提醒：上述信息性触发器仅用于分析/诊断，不进入任何合约守卫或状态转换判据。

-### 2.8 资产策略与适配层（MAY）
- 内核最小化（默认）：NESP 内核不内置资产白名单/黑名单策略；仅以统一口径校验资产与转账恒等（见 §3.3 与 INV.7；资产软失败事件见 §6.2）。命中“非标准/不支持资产”（如 fee‑on‑transfer、rebase、返回值不标准导致恒等校验失败）时，主流程 MUST `revert`（`ErrAssetUnsupported`）。
- 可选策略钩子：部署方 MAY 挂接只读资产策略（示例：`IAssetPolicy.isSupported(tokenAddr)`，信息性示例，非规范），用于提前拒绝不支持资产；当策略返回 `false` 时，相关入口 MUST `revert`（`ErrAssetUnsupported`）。未配置该钩子时，按默认路径仅依赖恒等校验。
- 适配层/预检（软失败）：为不影响批处理或提高用户体验，部署方 MAY 提供“适配层/聚合器”在调用主流程前做资产预检；若判定不受支持且选择“成功返回”而非回滚，则应发射 `AssetUnsupported(orderId, tokenAddr)` 事件作为可观测信号；软失败事件要求 `orderId` 已存在（创建前的预检不产生链上事件）。一旦进入主流程并命中不支持资产，则为回滚路径且不发该事件（见 §6.2）。
- 策略边界：
  - 可信中立：资产策略仅应判定“是否支持”，不得引入价格/价值裁量；不改变金额/时间/事件口径。
  - ETH 口径：ETH 默认视为受支持；策略钩子不得常设拒绝 ETH。若因运营需要临时熔断，应在适配层执行 denylist（信息性），不改变内核语义。
  - 紧急熔断（信息性）：部署方可在适配层实施临时 denylist 作为运营熔断；是否采用与退出条件不构成本规范约束，但应在运行手册中记录（参见 §7）。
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
    - 订单不存在（`orderId` 未创建）MUST `revert`（建议错误名：`ErrOrderNotFound`）；
    - `state ∈ {Disputing, Settled, Forfeited, Cancelled}` MUST `revert`（`ErrFrozen` 或 `ErrInvalidState`）；
    - 资产/转账校验失败 MUST `revert`（`ErrAssetUnsupported` 或等效错误）。
- SIA4 `setForfeitPolicy(orderId, policy)`：
  - Condition：`state = Initialized`；`policy ∈ {Donate, Lock}`。
  - Subject：`client`。
  - Effects：订单 `forfeitPolicy ← policy`，发出 `ForfeitPolicySet(orderId, policy)`；与原值相同时同样成功并发出事件。不改变 `escrow`、任何用户可提余额、`donationBalance`、`lockedForfeitBalance` 或合约资产余额，不发生对外转账。受限暂停只拦新建订单与充值（§13.1），不阻止本入口。
  - Failure：依次判定。`state != Initialized` MUST `revert`（`ErrInvalidState`）；`subject != client`（含订单不存在）MUST `revert`（`ErrUnauthorized`）；`policy = Default(0)` MUST `revert`（`ErrInvalidState`）；越界取值 MUST `revert`。

- SIA5 `setContractor(orderId, newContractor)`（规范，#20）：
  - Subject：该订单的 `client`；Condition：订单存在且 `state = Initialized`，`newContractor != client`；零地址表示待选。
  - Effects：仅将本单 `contractor` 更新为输入，发出 `ContractorSet(orderId, previousContractor, newContractor)`，相同值也发事件；订单号、托管额、资产、时间/手续费/罚没条款、用户余额、池和签名 nonce 均不变，无转账。受限暂停不阻止本入口。
  - Failure（依次）：`client == address(0)` 回滚 `ErrOrderNotFound`；非 Initialized 回滚 `ErrInvalidState`；调用钱包不是 client 回滚 `ErrUnauthorized`；设为 client 回滚 `ErrSelfDealing`。入口 `nonReentrant`。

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
    - Condition：`state = Initialized` 且当前 `contractor != address(0)`。
    - Subject：执行时的当前 `contractor`（经受信路径解析后）。
    - Effects：状态转入 Executing，并设置 `startTime = now`；contractor 自此固定；订单当前的 `forfeitPolicy` 自此冻结（§2.6）。不接收也不核对预期去向。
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
    - Effects：状态转入 Forfeited，订单 `escrow` 清零；原托管额按订单的 `forfeitPolicy` 全额计入一处（§4.3 INV.8）：`Donate` 计入捐赠池（增加 `donationBalance[tokenAddr]`），`Lock` 计入永久锁定（增加 `lockedForfeitBalance[tokenAddr]`）。不记入任何用户余额，不发生对外转账。
    - 两种选择的 Condition、Subject、Failure 相同。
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
  - Forfeited：按订单的 `forfeitPolicy` 将原订单 `escrow` 全额计入 `donationBalance[tokenAddr]`（捐赠）或 `lockedForfeitBalance[tokenAddr]`（永久锁定），不记入任何用户余额。
  - Cancelled：将原订单 `escrow` 全额记入买方可提余额（Refund）。
- 注：捐赠池治理提款不属于用户提现路径；不改变订单维度的记账与聚合可提余额；不触发 `Balance{Credited,Withdrawn}` 事件；可在满足授权条件时独立执行。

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
- INV.8 罚没去向：捐赠池与永久锁定（规范）：
  - 路径与归集：Forfeited 时，`escrow` 按订单的 `forfeitPolicy`（§2.6）进入两个按 `tokenAddr` 记账的合约内逻辑账户之一：`Donate → 捐赠池 donationBalance[tokenAddr]`，`Lock → 永久锁定 lockedForfeitBalance[tokenAddr]`。分流在罚没时完成，锁定款不经过捐赠池。两者的资产都留存在合约余额中。
  - 捐赠池外流（唯一）：捐赠池资产仅能在满足治理授权（协议运营费用或经社区决议批准的其他用途）时，由治理模块通过 `withdrawDonation` 转出（见第 6 章）；单次转出 MUST NOT 超过当时的 `donationBalance[tokenAddr]`。
  - 永久锁定（MUST）：`lockedForfeitBalance[tokenAddr]` 只增不减。用户提现、捐赠池治理提款以及任何其他入口都不能提取、解锁或重新归类锁定款，治理也不能。锁定 MUST NOT 通过向零地址转账或调用代币销毁接口实现，也不得为此增加任何销毁入口。
  - 记账不变量：Forfeited 时按 `tokenAddr` 与金额增加 `donationBalance` 或 `lockedForfeitBalance` 之一；捐赠池治理提款时 `donationBalance` 相应减少；二者 MUST ≥ 0。
  - 分离与隔离：捐赠池治理提款不影响任何订单维度的 `owed/refund` 与聚合可提余额，不触发 `Balance{Credited,Withdrawn}`。
  - 资产一致性：ETH 与 ERC‑20 采用一致语义与余额差核验。
  - 审计判据：分 `tokenAddr` 比对全量资金恒等式：
    `合约资产余额 = Σ 未终态订单 escrow + Σ 用户聚合可提余额 + donationBalance + lockedForfeitBalance + 额外资产`；
    其中“未终态订单”指 `state ∈ {Initialized, Executing, Reviewing, Disputing}` 的订单集合；“额外资产”指未经创建或充值入口进入合约的资产（直接转账、`receive` 收到的 ETH、强制转入等），不计入任何订单、用户、捐赠池或锁定账户，任何入口都不能提取，须单独核对，MUST NOT 视为可提取的捐赠；
    对捐赠池治理提款，验证“`donationBalance` 减少量 == 实际转出量”，且无用户余额外流事件。
- INV.9 比例路径兼容（可选）：`amountToSeller = floor(escrow * num / den)`；余数全部计入买方退款。实现需使用安全“mulDiv 向下取整”或等效无溢出实现；任何溢出/下溢必须回滚；禁止四舍五入与提精度。
- INV.10 Pull 语义：状态变更仅“记账可领额”（聚合到 `balance[token][addr]`），实际转账仅在 `withdraw(token)` 发生；禁止在状态变更入口直接 `transfer`。适用范围：仅针对订单参与者路径（创建/受理/交付/争议/结清/取消/用户提现）；治理提款为系统级外流，不属于用户 `withdraw(token)`，不受本条限制，但须同时满足 §4.3 INV.8 与 §6（治理接口/授权/CEI/重入防护）的约束。
- INV.11 锚点一次性：`startTime/readyAt/disputeStart` 一旦设置，MUST NOT 修改或回拨。
- INV.12 计时器规则：`D_due/D_rev` 仅允许延后（单调增加，且在进入 Disputing 前）；`D_dis` 固定且不可延长。
- INV.13 唯一机制：无争议路径必须全额结清；争议路径采用签名金额结清；金额口径始终满足 `A ≤ E`，链上仅记录托管与结清。
#### 审计提示（信息性）
- HOW（≤3）：
  1) 对没收路径：按 `tokenAddr` 与订单的 `forfeitPolicy` 分组比对“`donationBalance` 增量 = Σ(Forfeited.amount，Donate)”与“`lockedForfeitBalance` 增量 = Σ(Forfeited.amount，Lock)”，且对应订单 `escrow` 清零；该订单维度随后无 `BalanceCredited/BalanceWithdrawn` 外流；
  2) 核对订单维度的 `owed/refund` 清零；
  3) 对 ETH 与 ERC‑20 采用一致口径（余额差 + 事件）。
- WHAT：捐赠款留存于合约，捐赠池治理提款为其唯一外流路径（见 §6 治理接口）；锁定款永久留存于合约，没有任何外流路径；不允许任何其他外部分配或销毁。

## 5. 安全与威胁模型

### 5.1 签名与重放
- 采用 EIP‑712/1271；Domain 至少包含 `{chainId, verifyingContract}`；消息结构（Settlement）至少包含 `{orderId, tokenAddr, amountToSeller(=A), proposer, acceptor, nonce, deadline}`。
- `amountToSeller ≤ E`；`nonce` 的作用域为 `{orderId, proposer}` 且一次性消费；`deadline` 基于 `block.timestamp` 判定（消费规则参见 §3.3 G.E12 与 §12.1：proposer 必须消费，acceptor 可选）。
- 签名校验（MUST）：签名者地址有合约代码时，以 ERC‑1271 `isValidSignature(digest, signature)`（`staticcall`）校验，仅当返回魔数 `0x1626ba7e` 时有效；调用回滚、返回其他值或返回数据不足均视为无效。签名者没有代码时，以 ECDSA 恢复校验，并 MUST 拒绝可塑签名（高 `s`）。有代码的签名者不回退到 ECDSA。无效签名 MUST `revert`（`ErrBadSig`）。
- 合约签名可撤销：以 `settleWithSigs` 执行时的校验结果为准。（信息性）因此合约钱包，包括直接调用创建入口而成为 `client` 的合约钱包，可以签署协商结算；EIP‑7702 委托账户有代码，其委托合约须实现 ERC‑1271。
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
- `ErrInvalidState`、`ErrExpired`、`ErrBadSig`、`ErrOverEscrow`、`ErrFrozen`、`ErrAssetUnsupported`、`ErrReplay`、`ErrUnauthorized`、`ErrOrderNotFound`。

### 5.3 交互顺序与重入
- 提现（含捐赠池治理提款）与充值入口（`depositEscrow/createAndDeposit`，其 ERC‑20 拉款会调用外部代币合约）`nonReentrant`，遵循 CEI；优先处理 `timeout*` 入口；提现使用 `call` 并检查返回。
- CEI 范围（规范）：除提现与 ERC‑20 `transferFrom` 外，所有状态变更入口禁止直接向外部地址转账或调用外部不受信任合约；所有状态变更入口均遵循“先校验、再记账、后交互”的顺序。

### 5.4 时间边界与残余风险
- 统一区块时间；`D_due/D_rev` 仅允许延后（单调），`D_dis` 固定且不可延长。
- 残余风险：破坏型对手导致的没收外部性 → 由社会层资质/信誉/稽核约束与运营护栏缓解。
 - 绑定（观测→动作）：当观测到异常模式（如没收率异常升高、协商接受率显著下降）时，按 §7.2 的 `SLO_T(W)` 判据与 CHG:SLO-Runbook 执行停写/白名单/回滚等动作。

## 6. API 与事件（最小充分集）
（统一说明）错误命名在本章为“示例化”（如 `ErrXxx`），部署可采用等价错误名，但须保持语义、守卫与回滚路径一致。

（信息性）证据承诺为可选扩展（NESP‑EVC：Evidence Commitments）；可在应用层增加扩展接口与合约实现，内核不强制，且不纳入本规范评审。

### 6.1 函数（最小集）
- `createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps)`：创建订单，订单的 `client` 为调用方 `subject`；固化资产/时间锚点与手续费参数（`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费；当二者均非零时，创建期 MUST 通过“唯一全局验证器”只读校验），罚没去向写入默认值 `Donate`（§2.6）。触发事件：`OrderCreated`，随后 `ForfeitPolicySet(orderId, Donate)`。 `contractor` 可为零待选，也可直接指定非零钱包；自成交仍回滚。
- `createAndDeposit(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps, amount)`（payable） ：创建并立即充值指定金额（ETH：`msg.value == amount`；ERC‑20：`SafeERC20.safeTransferFrom(subject, this, amount)`）。罚没去向同样写入 `Donate`。依次触发事件：`OrderCreated`、`EscrowDeposited`、`ForfeitPolicySet(orderId, Donate)`。
  - 注意（信息性）：两个创建入口的选择器与 #8 之前版本的同名入口相同，但所属部署的语义不同；按部署地址与版本选择 ABI，不能只凭选择器相同判断语义一致（CHG‑2026‑12‑09）。
  - Failure（以上两个创建入口共通）：
    - 当 `feeRecipient != 0 ∧ feeBps > 0` 时，如验证器地址未设置（零地址）或 `validate(...)` 返回 `false`，MUST `revert`（错误命名示例化）。
    - 当 `feeBps > 10_000`，MUST `revert`（建议错误名：`ErrFeeBpsTooHigh`）。
    - 当 `contractor == client` 时，MUST `revert`（建议错误名：`ErrSelfDealing`）。
  - 只有上述两个创建入口；内核不提供以参数指定买方或代付托管款的创建入口（CHG‑2026‑12‑08b）。
- `depositEscrow(orderId, amount)`（payable）：补充托管额，允许 client 或第三方赠与；入口遵守资产与冻结守卫；`orderId` 不存在时 MUST `revert`（建议错误名：`ErrOrderNotFound`）。触发事件：`EscrowDeposited`。
- `setContractor(orderId, newContractor)`：仅 client、仅存在的 Initialized 订单，可指定/更换/清零；守卫与副作用见 SIA5。
- `setForfeitPolicy(orderId, policy)`：`client` 在 `Initialized` 期间修改订单的罚没去向（`policy ∈ {Donate, Lock}`，双向、不限次数、已注资也可）；守卫与失败口径见 §3.2 SIA4。不动任何资金。触发事件：`ForfeitPolicySet(orderId, policy)`。
- `acceptOrder(orderId)`：承接订单，需 `subject == contractor`，并设置 `startTime`；冻结执行时的 `forfeitPolicy`，不核对预期值。触发事件：`Accepted`。
- `markReady(orderId)`：卖方声明交付就绪，仅 `subject == contractor`，设置 `readyAt` 并启动评审窗口。触发事件：`ReadyMarked`。
- `approveReceipt(orderId)`：买方验证交付并触发结清（`subject == client`）。触发事件：`Settled(actor=Client)` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账；手续费按已固化 `feeRecipient, feeBps` 内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
- `timeoutSettle(orderId)`：在评审超时后由任意主体触发全额结清。触发事件：`Settled(actor=Timeout)` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账；手续费按已固化参数内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
- `raiseDispute(orderId)`：进入争议状态，`subject ∈ {client, contractor}`，记录 `disputeStart`。触发事件：`DisputeRaised`。
- `settleWithSigs(orderId, payload, sig1, sig2)`：争议期内按签名报文结清金额 A（守卫 `A ≤ escrow`）。触发事件：`AmountSettled` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（终态为 `Settled`）；手续费按已固化参数内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
  - 说明：`payload` 为 EIP‑712 TypedData（见 §5.1）；消息体至少包含 `{orderId, tokenAddr, amountToSeller(=A), proposer, acceptor, nonce, deadline}`，Domain 至少包含 `{chainId, verifyingContract}`；签名校验与防重放口径同 §5.1，签名者可为外部账户（ECDSA）或合约钱包（ERC‑1271）。
  - 争议窗口：`now ≥ disputeStart + D_dis` 时 MUST `revert`（`ErrExpired`），即使签名自身的 `deadline` 尚未到期（§3.3）；此后托管额只能经 `timeoutForfeit` 按订单的 `forfeitPolicy` 进入捐赠池或永久锁定（INV.8）。
- `timeoutForfeit(orderId)`：争议超时由任意主体触发对称没收。罚没款按订单的 `forfeitPolicy` 计入捐赠池或永久锁定（G.E13、INV.8）；两种选择的守卫与时间点相同。触发事件：`Forfeited(orderId, tokenAddr, amount)`。
- `cancelOrder(orderId)`：根据守卫（G.E6/G.E7/G.E11）由 client 或 contractor 取消订单。触发事件：`Cancelled`，与后续 `BalanceCredited（kind=Refund）` 记账。
- `withdraw(tokenAddr)`：提取累计收益或退款（Pull 语义，`nonReentrant`）；成功时触发 `BalanceWithdrawn` 事件。
 - （治理接口）`withdrawDonation(tokenAddr, to, amount)`：捐赠池治理提款，将捐赠池中的资产转出用于协议运营或经社区决议授权的其他用途。
   - Condition：`onlyGovernance`；`amount > 0`；`donationBalance[tokenAddr] ≥ amount`。
   - Subject：治理模块地址。
   - Effects：`donationBalance[tokenAddr] -= amount`；将资产转给 `to`；ETH 使用 `call{value:amount}`，ERC‑20 使用 `SafeERC20.safeTransfer`，且转出后合约自身余额的减少额 MUST 等于 `amount`，否则整笔回滚、`donationBalance` 不变（与 `withdraw` 同口径）。成功时触发 `DonationWithdrawn`。
   - 永久锁定款（`lockedForfeitBalance`）与额外资产不能经本入口提取（INV.8）；同一 `tokenAddr` 同时存在捐赠款与锁定款时，本入口最多转出 `donationBalance[tokenAddr]`。
   - Failure：MUST `revert`（`ErrUnauthorized/ErrAmountZero/ErrInsufficientDonation` 等）。上述错误命名为示例，实施可采用等价错误名，但语义与守卫必须一致。
- （治理接口）`setFeeValidator(validator)`：设置全局费用验证器地址（仅影响新创建订单）。
  - Condition：`onlyGovernance` 且 `validator != address(0)`。
  - Subject：治理模块地址。
  - Effects：更新全局验证器地址；对已存在订单无影响（仅影响新订单，不回溯）；验证器必须为只读合约（见 §12.1）。调用成功 MUST 触发事件 `FeeValidatorUpdated(prev, next)`。
  - Failure：MUST `revert`（`ErrUnauthorized/ErrZeroAddress` 等）。
- `getOrder(orderId) view`：只读查询并返回 `Order` 结构，ABI 字段顺序为 `(client, contractor, tokenAddr, state, dueSec, revSec, escrow, startTime, readyAt, disputeStart, disSec, feeRecipient, feeBps, forfeitPolicy)`；`forfeitPolicy` 追加在末尾，前 13 个字段的顺序与含义与 #8 之前一致；已创建订单的 `forfeitPolicy` 为 `Donate` 或 `Lock`，`Initialized` 期间读到的是当前值，可能在接单前被 `client` 修改，接单后读到的是冻结值；不存在的订单返回全零结构（`forfeitPolicy = 0`）。（#8 之前此处按字段含义列举，顺序与 ABI 不同；解码以此处 ABI 顺序为准。）
- `donationBalance(tokenAddr) view`、`lockedForfeitBalance(tokenAddr) view`：按资产读取捐赠池余额与永久锁定累计额（INV.8）。
- `withdrawableOf(tokenAddr, account) view`：读取聚合可提余额（涵盖 Payout/Refund/Fee），便于钱包等组件展示与核对。
- `extendDue(orderId, newDueSec)`：client 单调延长履约窗口。触发事件：`DueExtended`（记录 old/new）。
- `extendReview(orderId, newRevSec)`：contractor 单调延长评审窗口。触发事件：`ReviewExtended`（记录 old/new）。

（验证器错误语义与参考实现见附录 §16.7，信息性）

### 6.2 事件（最小字段）
- `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps)`：订单建立时触发，记录创建时角色、时间参数与手续费参数（`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费）。事件的 `block.timestamp` 视为 `startTime` 候选锚点。
- `ForfeitPolicySet(orderId, policy)`：记录订单罚没去向的生效值（`Donate` 或 `Lock`）。两个创建入口各触发一次（`policy = Donate`），是该创建入口发出的最后一条事件（位于同一订单的 `OrderCreated` 与 `EscrowDeposited` 之后）；此后 `setForfeitPolicy` 每次成功调用再触发一次（值未变也触发）。同一订单可能有多条；生效值以 `Accepted` 之前的最后一条为准，等于接单后 `getOrder` 读到的值；接单后不再出现。`OrderCreated` 的字段与含义不变。
- `ContractorSet(orderId, previousContractor, newContractor)`：orderId、前地址和新地址均 indexed；仅成功设置发出，相同值也发出。OrderCreated 中的 contractor 仅是创建时快照；当前值以有序事件或 getOrder 为准，Accepted 后固定。
- `EscrowDeposited(orderId, from, amount, newEscrow, via)`：托管额充值成功后触发，记录充值来源与调用通道；未启用受信路径时 `via = address(0)`。
- `Accepted(orderId, escrow)`：承接订单（进入 Executing）时触发，确认当前托管额；`block.timestamp` 可作为 `startTime` 实际值校验。
- `ReadyMarked(orderId, readyAt)`：卖方标记交付就绪时触发（进入 Reviewing），固化 `readyAt` 锚点。
- `DisputeRaised(orderId, by)`：进入争议状态时触发，记录争议发起方。
- `DueExtended(orderId, oldDueSec, newDueSec, actor)`：买方延长履约窗口时触发（单调增加，`actor == client`）。
- `ReviewExtended(orderId, oldRevSec, newRevSec, actor)`：卖方延长评审窗口时触发（单调增加，`actor == contractor`）。
- `Settled(orderId, amountToSeller, escrow, actor)`（`actor ∈ {Client, Timeout}`）：无争议或评审超时结清时触发；其中 `escrow` 指结清时刻的 E（订单变更前的托管额，用于计算 `Refund = escrow − amountToSeller`）；与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（`kind=Fee` 金额为 0 时可不发事件）。
- `AmountSettled(orderId, proposer, acceptor, amountToSeller, nonce)`：双方签名协商金额 A 后触发；与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（终态为 `Settled`）。
 - `AssetUnsupported(orderId, tokenAddr)`（可选）：适配层或预检流程判定资产不受支持且事务成功返回时触发；若主流程以 `ErrAssetUnsupported` 回滚则不发该事件。唯一性：同一 `orderId`/`tokenAddr` 在同一版本配置周期（见 §15）内最多发射一次，重复预检不得重复发射。
- `Forfeited(orderId, tokenAddr, amount)`：争议期超时被没收时触发；记录资产与没收金额（用于分资产对账与统计）。其中 `amount` 指没收时刻订单托管额（订单变更前的 E）。字段不变；资金去向由同一订单的 `forfeitPolicy`（见 `ForfeitPolicySet` 与 `getOrder`）决定。
- `Cancelled(orderId, cancelledBy)`（`cancelledBy ∈ {Client, Contractor}`）：订单被取消时触发；与后续 `BalanceCredited（kind=Refund）` 记账。
 - `BalanceCredited(orderId, to, tokenAddr, amount, kind)`（`kind ∈ {Payout, Refund, Fee}`）：结清/退款/手续费记账到可提余额时触发（`kind=Fee` 的金额为 0 时可不发事件）。
 - `BalanceWithdrawn(to, tokenAddr, amount)`：用户提现成功时触发。
 - `DonationWithdrawn(tokenAddr, to, amount, actor)`：捐赠池治理提款成功时触发；`actor` 为治理调用者。
- `FeeValidatorUpdated(prev, next)`：全局费用验证器更新时触发，仅影响后续新订单的创建期校验；不改变任何既有订单。
- 说明：事件不携带显式 `ts` 字段，默认以日志对应区块的 `block.timestamp` 作为时间锚点。
 - 事件 `via` 覆盖说明：最小事件集中仅 `EscrowDeposited` 携带 `via` 字段；其他状态变更事件不包含 `via`。实现者 MAY 增加审计型事件或扩展字段，但不得改变事件的最小充分语义与可重放性。

### 6.3 授权与来源（主体解析与审计）
- 规范目的（信息性）：本节仅定义“如何解析动作主体 subject 与记录来源 via”，用于审计与重放；是否信任第三方合约由用户自行授权，NESP 内核不对白名单/provider 做裁量或限制。
- MUST 支持的主体解析：
  - 直连/合约钱包：`subject = msg.sender`，`via = address(0)`。
  - ERC‑4337：若 `msg.sender == EntryPoint`，`subject = userOp.sender`，`via = EntryPoint`。
- MAY 支持的主体解析：
  - EIP‑2771（受信转发）：若实现选择支持，`subject = _msgSender()`，`via = forwarder`。是否登记 forwarder 属部署/实现细则，不构成规范性限制；实现应保证可重放与可审计。
  - 元交易签名：对需主体守卫的入口可提供 EIP‑712/1271 签名变体，任何地址可提交；核心仅验签与防重放；实现 MAY 记录 `via` 以便审计（最小事件集不要求在除 `EscrowDeposited` 外的事件中携带 `via`）。
- `depositEscrow` 始终为 permissionless；`via` 仅用于审计与归因，不作为授权判据。
- 当无法按上述规则确定 `subject` 时，所有需主体守卫的入口 MUST `revert`（`ErrUnauthorized`）；授权失败为回滚路径，不触发对应事件。
- 创建入口的买方与出资方（MUST）：
  - 买方：`createOrder`/`createAndDeposit` 的订单 `client` MUST 为 `msg.sender`，即直接调用创建入口的钱包（外部账户或合约钱包均可）；MUST NOT 以 `tx.origin`、受信转发解析结果或任何入参代替。
  - 出资：`createAndDeposit` 的托管款由 `msg.sender`（即 `client`）支付。
  - 权限：订单的全部主体守卫只认 `client` 与 `contractor`；其他地址只能调用本就无需主体的入口（`depositEscrow` 赠与、`timeoutSettle/timeoutForfeit` 触发、提交双方有效签名的 `settleWithSigs`）。
  - 内核不设白名单，不为任何上层合约提供代为建单、代付托管款或代为接单的入口，也不增加专用身份或 metadata 字段（CHG‑2026‑12‑08b）。

（需主体守卫的入口与签名变体覆盖，信息性）
- 需主体守卫的入口（最小集）：`setForfeitPolicy`（client）、`setContractor`（client）、`acceptOrder`（contractor）、`markReady`（contractor）、`approveReceipt`（client）、`raiseDispute`（client/contractor）、`extendDue`（client）、`extendReview`（contractor）、`cancelOrder`（client/contractor）。
- 签名路径：除已提供的 `settleWithSigs` 外，其余入口的签名变体为实现选项（MAY）；实现如提供签名版，MUST 满足 §5.1 的签名域与防重放口径，并记录 `via` 以便审计。

#### 审计建议（信息性）
- 可选工件：
  - 自定义错误签名：`ErrUnauthorized()`（或 `ErrUnauthorized(address caller, address via)`）。
  - 事件主题示例：`EscrowDeposited(uint256 orderId, address from, uint256 amount, uint256 newEscrow, address via)` 的主题 `keccak256` 值，供外部审计核对“未发事件”。

### 6.4 外部登记方的只读核对（信息性）
- 适用：上层协议（如 Ravenport）在买方直接建单之后登记订单、在卖方接单之前绑定卖方身份时，只读取已存在的 NESP 订单，不调用 NESP 的写入口，也不中转资金（两步流程见 CHG‑2026‑12‑08b）。
- 订单唯一键：`(chainId, NESP 合约地址, orderId)`。合约不可升级，也没有版本读接口；不同版本以部署地址区分，旧部署上的订单按旧规则结束，不迁移。
- 读取入口：`getOrder(orderId)`（§6.1），按其 ABI 顺序解码 14 个静态字段。不存在的 `orderId` 不回滚，返回全零结构；因为创建时 `client = msg.sender ≠ address(0)` 且之后不再改变，`client == address(0)` 当且仅当该订单不存在（等价判据：`orderId == 0 ∨ orderId ≥ nextOrderId`）。
- 状态取值：`OrderState` 的 ABI 编码为 `uint8`，`Initialized=0, Executing=1, Reviewing=2, Disputing=3, Settled=4, Forfeited=5, Cancelled=6`。`Initialized` 表示已建单、尚未接单；此状态下 `client` 可继续充值，`client` 或 `contractor` 可取消；`acceptOrder` 只在此状态由 `contractor` 调用并转入 `Executing`。登记或绑定时读到 `Initialized` 不保证接单时仍是，接单交易按 G.E1 自行校验。
- 不变字段：`client/tokenAddr/feeRecipient/feeBps` 建单后没有任何入口修改。`contractor` 在 Initialized 可由 client 改选，接单后固定；不存在订单仍以 client 为零判断，不能用 contractor 为零判断不存在。外部登记方必须重读当前 contractor，旧身份绑定不能当作当前接单权。
- 可变设置：`forfeitPolicy` 不是建单后不变的字段。`Initialized` 期间 `client` 可经 `setForfeitPolicy` 双向修改，接单后冻结（§2.6）。登记或绑定时读到的值只是当时的值，不得当作快照沿用；生效值以 `Accepted` 之前最后一条 `ForfeitPolicySet` 或接单后的 `getOrder` 为准。接单前的重读或模拟不是链上原子保证。
- 手续费：只有 `feeRecipient != address(0) ∧ feeBps > 0 ∧ amountToSeller > 0` 时才计费（INV.14）。因此 `feeRecipient == address(0) ∧ feeBps == 0` 足以判定零手续费（比实际计费条件更严）。全局验证器只在创建期、两项均非零时决定能否建单，不改写这两个字段，更换验证器不影响既有订单（§6.1 `setFeeValidator`）。
- 两笔交易之间的中间状态（建单后未登记、绑定后未接单、登记后订单被取消等）不改变 NESP 已成立的状态与资金规则；上层的重试或补偿不等于回滚，两步流程不具有链上原子性。

（治理接口调用来源说明，补充，不改变语义）
- 治理接口（如 `withdrawDonation`）不适用转发/多跳；必须由治理主体地址直接调用（判定口径：`msg.sender == governance`；若治理主体为合约，任何以该合约地址为 `msg.sender` 的内部模块/代理/委托调用均视为直接调用）。


## 7. 可观测性与 SLO（公共审计）

### 7.1 指标（定义/单位/窗口）
- MET.1 结清延迟 P95、超时触发率。
- MET.2 提现失败率、重试率。
- MET.3 资金滞留余额。
- MET.4 协商接受率 = `#AmountSettled / #DisputeRaised`（每单仅计首个 `AmountSettled`）。
  - 去重规则：`AmountSettled` 为每单仅一次事件（终态 Settled 的子事件）；因此“每单仅计首个”属于等价表述，实施时可按“每单最多一次”直接计数。
- MET.5 状态转换延迟/吞吐（E1/E3/E5/E10 等非终态转换的时延与速率）。
- GOV.1 终态分布（成功/没收/取消）。
- GOV.2 `A/E` 基线分布（以进入 Reviewing/Disputing 时的 E 为基线）。
- GOV.3 争议时长分布：`DisputeRaised` 与 `Settled/Forfeited` 事件区块时间之间的持续时间（仅对进入 Disputing 的订单），按窗口统计 P50/P95/直方。

（捐赠池与永久锁定可观测性，信息性）
- MET.FP1 罚没流入量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 与订单冻结后的 `forfeitPolicy`（取同一订单 `Accepted` 之前最后一条 `ForfeitPolicySet`）聚合 `Σ(Forfeited.amount)`，分别记为 FP1(Donate) 与 FP1(Lock)。
- MET.FP2 捐赠池流出量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 聚合 `Σ(DonationWithdrawn.amount)`。
- MET.FP3 捐赠池未提余额（outstanding，系统级，非订单维度去重）：`FP3 = FP1(Donate) 累计 − FP2 累计`，需与链上 `donationBalance[tokenAddr]` 对照一致。
- MET.FP4 永久锁定累计（系统级）：`FP4 = FP1(Lock) 累计`，需与链上 `lockedForfeitBalance[tokenAddr]` 对照一致；只增不减。

#### 计数与去重规则（口径约束）
- 每单仅一次：`OrderCreated/Accepted/ReadyMarked/DisputeRaised/Settled/AmountSettled/Forfeited/Cancelled`。
- 每单至少一次：`ForfeitPolicySet`（建单一次，之后每次成功修改一次；以 `Accepted` 之前最后一条为生效值，不按“每单一次”去重，也不沿用初始值）。

### 7.2 治理提款回退（信息性）
- 观测：订阅 `DonationWithdrawn` 事件并对比 `donationBalance[tokenAddr]` 变动，若在预期窗口内无成功提款或出现失败重试，触发告警。
- 触发：当治理提款交易 `revert` 或 Gas 耗尽、或因 `to` 地址不可达导致失败时，进入回退流程。
- 步骤：
  1) 若因 `to` 地址问题：治理模块更换 `to` 地址后重试；
  2) 若因 `amount > donationBalance`：重算可用余额后重试（锁定款不计入可用余额）；
  3) 按需分批提款以降低失败概率。
- 恢复：提款成功后，核对 `donationBalance` 的减少量与事件中 `amount` 一致，`lockedForfeitBalance` 不变；更新外部台账/治理参考号以完成闭环。
- `BalanceCredited`：按 `kind ∈ {Payout, Refund, Fee}` 去重——每单每种 kind 至多 1 次（因此每单最多 3 次：一次给卖方 Payout，一次给买方 Refund，一次手续费 Fee；`kind=Fee` 金额为 0 时可不发事件）。
- 可重复事件（订单维度）：
  - `EscrowDeposited`（允许多次充值或第三方赠与）
  - `BalanceWithdrawn`（余额领取可多次提取）
  - `DueExtended`、`ReviewExtended`（窗口仅允许单调延长，重复记录前后值轨迹）
 - 系统级事件（非订单维度）：
   - `DonationWithdrawn`（捐赠池治理提款），不计入订单维度的计数与去重。

#### GOV.1 终态分布
- 定义：统计观察窗口内 `Settled/Forfeited/Cancelled` 三类终态的占比。
- 单位/窗口：归一化比例；按 7/30 天滚动窗口或运营指定窗口输出。
- 说明：每笔订单仅记录其首个终态；重复取消/再结清视为异常，应在治理流程中单独标注。

#### GOV.2 `A/E` 基线分布
- 定义：对进入 Reviewing 或 Disputing 时刻的托管额 `E`，记录最终结清额 `A` 与 `E` 之比（`A/E`）。
- 单位/窗口：比例；按 P50/P95/直方等方式统计。
- 说明：当订单被没收时记 `A = 0`；取消订单不计入该指标。

#### GOV.3 争议时长
- 定义：从 `DisputeRaised` 事件区块时间到终态 `Settled/Forfeited` 事件区块时间的持续时间。
- 单位/窗口：秒；按窗口聚合（P50/P95/直方）。
- 说明：Forfeited 与 Settled 均纳入；取消不计。

### 7.2 SLO 与回滚剧本
- 判据：`SLO_T(W) := (forfeit_rate ≤ θ) ∧ (acceptance_rate ≥ β) ∧ (p95_settle ≤ τ)`；`θ/β/τ` 与窗口 `W` 由部署侧在 CHG 定义。
- 动作：超阈触发“切换白名单/停写/回滚”剧本；退出条件模板：若【唯一判据】在窗口 `W` 内持续满足，则执行【停止/退出/回滚】（默认 UTC）。

#### 分析方法（信息性，不进入守卫）
- 单调性检验、分位/秩回归、断点/DiD、离群点告警；用于分析与告警，不改变合约语义。

## 8. 版本化与变更管理

### 8.1 语义版本
- 状态机/不变量/API/指标任一变更 → 次版本以上；破坏性变更 → 主版本。
### 8.2 变更卡（CHG）
- 记录影响面（状态机→接口/事件→不变量→指标链路）、迁移/回滚步骤、兼容窗口。
- CHG‑2026‑12‑08 罚没去向选择与捐赠池（issue #8）：
  - 决定来源：issue #5 的最终决定是不锁死罚没款，继续由治理提取用于协议运营（2026‑12‑06 关闭）。issue #8 在这一基线上新增按订单主动选择的永久锁定去向，用户于 2026‑12‑08 批准实施；原罚没池改称捐赠池。
  - 目标：让交易对手可以把“不捐赠”作为接单条件，得到可查询、建单后不可变的可选承诺（§2.6）。不在目标内：保证所有订单的罚没款都不回流平台。协议不识别关联地址，不强制全局锁定，不增加双方另行签名或接单参数；默认仍为捐赠。
  - 影响面：§2.6（新参数 `forfeitPolicy`）→ §3.3 G.E13 与 §3.4（按选择分流）→ §4.3 INV.8（捐赠池与永久锁定两路记账；恒等式加入锁定额与额外资产）→ §6.1（四个创建入口新增 `forfeitPolicy`；`withdrawForfeit` 改为 `withdrawDonation`；`getOrder` 新增字段；新增两个余额读接口）→ §6.2（新增 `ForfeitPolicySet`，作为每个创建入口的最后一条事件，#4 既有事件的相对顺序与相邻关系不变；`ProtocolFeeWithdrawn` 改为 `DonationWithdrawn`；`OrderCreated` 与 `Forfeited` 不变）→ §7.1 MET.FP1–FP4。
  - 迁移与兼容：ABI 不兼容（创建入口选择器、治理提款入口与事件）；`getOrder` 只在末尾追加 `forfeitPolicy`，前 13 个字段可按原结构解码；按条数断言创建调用核心事件的消费者会多看到一条（`ForfeitPolicySet`，位于末尾）。合约不可升级，以新版本部署；旧版本上的订单按旧规则结束，不迁移。
  - 回滚：锁定款不可解锁是本变更的目的，新版本内没有回滚路径；撤销本变更只能以另一新版本替代。
- CHG‑2026‑12‑08b 两步制：移除代下单入口（issue #9）：
  - 决定来源：用户于 2026‑12‑08 明确批准两步制并转为实施（issue #9，配套 Ravenport issue #25）。本决定替代 #4 的代下单要求；#4 的 ERC‑1271 签名结算、PR #2 的充值重入防护与时间窗溢出修复、#8 的罚没去向选择继续有效。
  - 两步流程（信息性）：买方以自己的钱包直接在 NESP 建单（可同时充值），再到上层协议登记；卖方先在上层协议绑定身份，再以自己的钱包直接 `acceptOrder`。NESP 不感知上层协议，后续交付、确认、争议、结算、取消、延期、超时与提现均按原守卫直接调用。两笔交易之间存在中间状态，不具有链上原子性（§6.4）。
  - 影响面：§2.6 HOW 与罚没去向（删除代下单条目）→ §5.1（合约钱包作为 `client` 改为直接建单）→ §5.3（充值入口去掉 `createAndDepositFor`）→ §6.1（删除 `createOrderFor/createAndDepositFor` 与仅代下单的 `client == address(0)` 失败项；创建入口由四个变为两个）→ §6.2（删除 `OrderCreatedFor`；`ForfeitPolicySet` 仍是创建入口的最后一条事件）→ §6.3（买方即直接调用钱包，不以 `tx.origin` 代替，不设白名单、转发器或代为接单入口）→ 新增 §6.4（外部登记方只读核对）→ §7.1 计数规则 → §12.2 → §16.2。上方 CHG‑2026‑12‑08 中“四个创建入口”自本变更起为两个。
  - 迁移与兼容：ABI 不兼容（删除两个选择器与一个事件）。合约不可升级，以新版本部署；旧版本上的订单（含代下单订单）按旧规则结束，不迁移。也不以改名或新入口的方式保留同一能力。
  - 回滚：恢复代下单须另立变更并以新版本部署。
- CHG‑2026‑12‑09 罚没去向默认捐赠、接单前可改（issue #11）：
  - 决定来源：用户于 2026‑12‑09 确认并要求实施（issue #11）。本变更替代 CHG‑2026‑12‑08 中“创建时选择、建单后不可变”的部分；其捐赠池与永久锁定两路记账、提款隔离、四桶守恒与额外资产另计继续有效。CHG‑2026‑12‑08b 的两步制与代下单退役、ERC‑1271、充值重入防护与时间窗溢出修复不变。
  - 规则：创建入口去掉 `forfeitPolicy` 参数，创建时写入 `Donate`；新增 `setForfeitPolicy(orderId, policy)`，只有 `client` 能在 `Initialized` 期间双向修改，已注资也可；离开 `Initialized` 后任何入口都不能修改（§2.6、§3.2 SIA4）。
  - 取舍：保持 `acceptOrder(orderId)` 不变，不增加预期值参数、预期值哈希、额外签名、冷静期或包装入口。用户接受读取与接单之间的交易顺序（`client` 的修改先于接单执行时，接单冻结修改后的值），由拒绝接单、取消（G.E2/G.E7）与另建订单等既有机制处理。“销毁”仍指永久锁定，不调用代币销毁、不转零地址、不新增收款地址。
  - 影响面：§2.6（默认、修改、冻结与边界）→ §3.2 SIA4 → §3.3 G.E1（冻结）→ §6.1（两个创建入口去掉参数；新增 `setForfeitPolicy`；`getOrder` 读取语义）→ §6.2（`ForfeitPolicySet` 可多次出现）→ §6.3（主体守卫入口加入 `setForfeitPolicy`）→ §6.4（`forfeitPolicy` 从不变字段移到可变设置）→ §7.1 MET.FP1 与计数规则 → §12.1、§12.2 → §16.1。
  - 迁移与兼容：ABI 不兼容（两个创建入口去掉参数，新增 `setForfeitPolicy`）。新的创建入口选择器与 #8 之前版本相同而语义不同，必须按部署地址与版本选择 ABI。事件签名与 `getOrder` 的 14 个字段不变。消费者不能再假定 `forfeitPolicy` 自创建起不变，也不能按“每单一次”处理 `ForfeitPolicySet`。合约不可升级，以新版本部署；旧版本上的订单按旧规则结束，不迁移。
  - 回滚：恢复“创建时选择、建单后不可变”须另立变更并以新版本部署。
- CHG-2026-12-10：先托管后选承包方（#20）
  - 只新增 SIA5 和 ContractorSet；普通非零建单、第三方充值、取消后统一退款给 client、接单及结算签名规则不变。A→B 时旧钱包失去当前接单/承包方取消权限；A→B→A 恢复当前钱包权限，不自动撤销旧的未消费签名，仍由原状态、双方、nonce、期限和金额守卫裁定。
  - 交易按链上顺序：改选先执行则旧钱包接单失败；接单先执行则改选失败；链下重读不提供原子保证。NESP 不强制上层登记或绑定。上层应自行决定整单/钱包授权语义，不能沿用 contractor 永久不变假设。
  - 公开托管信号（信息性）：Initialized 中 client 可取消，故已出资不是不可撤承诺；任意第三方也可充值，总 escrow 不等于 client 亲自出资。以确认区块的 getOrder 及 EscrowDeposited.from 分别证明当前托管和钱包累计入金，事件、接单和身份绑定均不证明实际交付质量。
  - 版本与验收：使用新部署地址；旧部署不可升级，旧 #13 run 原样完成。必须验证待选 ETH/ERC‑20 建单/赠款、改选/清零/同值、权限与资金不动、各离开 Initialized 状态拒绝修改、两种交易顺序、普通及合约钱包回归，并重做新版完整公网真实时间锁/回放/预算/终态，不能复用旧回执。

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

### 10.1 判定谓词
- `Effectiveness(W) := (R1 ∧ R2 ∧ R3 ∧ R4) ∧ SLO_T(W) ∧ Δ_BASELINE(W) ≥ 0`。

### 10.2 统一参数表
- `W`：观测窗口（如 7/14/30 天）
- `θ`：没收率上限（`forfeit_rate ≤ θ`）
- `β`：协商接受率下限（`acceptance_rate ≥ β`）
- `τ`：结清 P95 延迟上限（`p95_settle ≤ τ`）
- `f`：对照加权函数（对 succ/forf/p95/acc 的加权）；上述参数/数据源应记录在 CHG 工件（例如 CHG:SLO-Runbook 或 Effective-Params）中便于版本化。

### 10.3 判定流程
- 先验收 `SLO_T(W)`，再计算 `Δ_BASELINE(W)`，最后核对 R1–R4 的观测证据。
## 11. 基线对照与适用性（Baselines & Applicability）

### 11.1 对照口径（相同窗口/来源/字段）
- `succ = #Settled / (#Settled + #Forfeited + #Cancelled)`
- `forf = #Forfeited / (#Settled + #Forfeited + #Cancelled)`
- `p95_settle`（按指标定义）
- `acc`（按指标定义）
- `Δ_BASELINE(W) = f(succ, forf, p95_settle, acc)_NESP − f(…)_Baseline`

### 11.2 选择指引
- 倾向 NESP：主观性交付/一次性交换，需最小内核/公共审计能力；需要 `A∈[0,E]` 的部分结清与对称威慑；可接受“限时协商 + 对称没收”。
- 倾向中心化托管/仲裁（类外）：复杂证据/强监管/KYC、可接受平台费与裁量。
- 其他：原子交换/客观条件 → HTLC；高频低争议 → 状态通道；投票裁决可接受 → 去中心化仲裁（类外）。
## 12. 工程实现与安全护栏（Engineering & Safety）

### 12.1 最小工程实现清单
- 接口/事件/错误：采用第 6 章最小充分集。
- 签名域绑定：订单/资产/数额/截止/链标识/随机数；跨单/跨链/过期/域错路径测试。
  - Nonce 存储与消费（MUST）：
    - 存储结构：`mapping(uint256 => mapping(address => uint256)) nonces`（作用域：`{orderId, proposer}`）。
    - 校验与消费：在签名入口（如 `settleWithSigs`）校验 `nonce == nonces[orderId][proposer]` 成立后，消费一次 `nonces[orderId][proposer]++`；旧签名在消费后失效。实现 MAY 额外维护 `acceptor` 侧的 nonce，但非必须。
- Pull/CEI/授权/重入：提现前清零、`nonReentrant`、授权校验与来源记录。
- 非标资产：由适配层与白名单策略（信息性，MAY）处理；异常资产路径显式失败。资产策略钩子的参考配置见附录 §16.6（信息性）。
- 罚没去向与捐赠池治理提款：创建时写入 `forfeitPolicy = Donate`；`setForfeitPolicy` 只允许 `client` 在 `Initialized` 期间修改，不动资金；罚没时按选择记入 `donationBalance` 或 `lockedForfeitBalance`；捐赠池提款实现 `onlyGovernance` 守卫、CEI 顺序与 `nonReentrant`、ETH/ERC‑20 余额差核验，且只减少 `donationBalance`；`lockedForfeitBalance` 没有任何减少路径；失败路径返回自定义错误（如 `ErrUnauthorized/ErrInsufficientDonation`）。
 - 手续费参数（创建期校验 + 结清内联计算）：
  - 存储：订单在创建时固化 `feeRecipient` 与 `feeBps`（`feeRecipient=0` 或 `feeBps=0` 表示不计费）。
  - 校验：当 `feeRecipient != 0 ∧ feeBps > 0` 时，创建期 MUST 通过“唯一全局验证器”的只读有效性校验；已固化订单在运行期不再依赖验证器。参考实现见附录 §16.7（信息性）。
  - 计算：结清时按 `fee = floor(A * feeBps / 10_000)` 内联计算并记账三笔 `Payout/Refund/Fee`；`fee=0` 的 `Fee` 事件可省略；Cancelled/Forfeited 不计费。

（费用验证器的参考配置见附录 §16.7，信息性。）

### 12.2 测试与验证（代表性）
- 代表性用例：
  - 无争议全额/签名金额/超时没收；覆盖 A≤E、计时器边界、Pull/CEI、授权与签名重放。
  - 手续费（BPS）结清三笔记账：`Payout=A−fee`、`Refund=E−A`、`Fee=floor(A*feeBps/10_000)`，且 `escrow=0`、每种 kind≤1。
  - 费率边界：`fee=0`（bps=0）与 `fee` 上限（`bps=bpsMax` 或 10_000）均应通过；签名结清（settleWithSigs）同样计费。
  - 直接下单（CHG‑2026‑12‑08b）：外部账户与合约钱包直接调用 `createOrder/createAndDeposit` 时，订单 `client` 等于调用钱包，托管款由调用钱包支付，`contractor == client` 回滚；第三方没有任何主体守卫权限，取消/结清的退款记入 `client`；事件顺序 `OrderCreated → ForfeitPolicySet` 与 `OrderCreated → EscrowDeposited → ForfeitPolicySet`；合约 ABI 中不存在 `createOrderFor/createAndDepositFor/OrderCreatedFor`；§6.4 的只读核对（不存在订单读出 `client == address(0)`、状态取值、手续费字段）成立。
  - 争议到期：`now == disputeStart + D_dis` 起 `settleWithSigs` 回滚 `ErrExpired`（即使签名 `deadline` 更晚），前一秒仍可结清；到期后只能 `timeoutForfeit`，罚没资金按订单选择进入捐赠池（只有治理可经 `withdrawDonation` 提取）或永久锁定（任何人都不能提取），双方均无可提余额。
  - 合约钱包签名（ERC‑1271）：钱包作为 `client` 或 `contractor` 均可协商结清；钱包拒绝、回滚、返回数据不足、校验中写状态以及未实现 ERC‑1271 的合约均回滚 `ErrBadSig`；有代码的签名者不回退 ECDSA；外部账户的高 `s` 签名仍被拒绝。
  - 充值与捐赠池提取：向不存在的订单充值回滚 `ErrOrderNotFound`；充值入口在代币回调中重入被拒绝；`withdrawDonation` 的 ERC‑20 余额差不等于 `amount` 时整笔回滚。
  - 罚没去向（CHG‑2026‑12‑08、CHG‑2026‑12‑09）：两个创建入口（ETH 与 ERC‑20）都写入 `Donate`，调用不携带去向参数；`client` 在 `Initialized` 期间（已注资与未注资）可双向修改，其他钱包、`contractor`、治理与不存在的订单都不能修改；接单、取消及其他非 `Initialized` 状态都不能修改；接单冻结执行时的实际值，`client` 的修改先于接单执行时接单仍成功并冻结修改后的值，这一顺序不视为失败；修改前后托管额、用户可提余额、捐赠池、永久锁定额与合约资产余额不变；`Default` 与越界取值回滚；两种选择的 `timeoutForfeit` 守卫与时间点一致；捐赠款只进捐赠池，锁定款只进锁定账户，都不进入任何用户余额；重复罚没回滚；不同订单与不同资产之间不串账；同一资产捐赠 100、锁定 200 时捐赠池最多提取 100，提取后合约仍持有 200 且任何入口都取不出；直接转入的资产不计入捐赠池；ETH 与 ERC‑20 均覆盖；结清、退款、取消、签名结清与超时条件不因选择而改变。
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

- Effective-Params：`{ W, θ, β, τ, f, version, updated_at }`
- Baseline-Data：`{ source, fields_map, window=W, version }`
- SLO-Runbook：`{ thresholds_ref, runbook_uri, rollback_steps, contacts }`

## 16. 附录（Appendices）

### 16.1 术语与符号表（选摘）
- `E` 托管额；`A` 结清额；`V` 买方价值；`C` 卖方成本；
- `D_due/D_rev/D_dis` 履约/评审/争议窗口；`startTime/readyAt/disputeStart` 锚点；
- `forfeitPolicy` 罚没去向选择（`Donate` 默认 / `Lock`；`Initialized` 期间仅 `client` 可经 `setForfeitPolicy` 修改，接单后冻结）；`DonationPool` 捐赠池（`donationBalance`，仅治理经 `withdrawDonation` 提取，默认用于协议运营，其他用途须经社区决议）；永久锁定（`lockedForfeitBalance`，只增不减，没有任何外流路径）。
- `feeRecipient/feeBps` 手续费参数（创建期固化；`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费）；费用验证器（FeeValidator，MAY，仅创建期只读校验）；`payoutToSeller = A − fee`。

### 16.2 指标与事件口径表（简）
- 事件：`OrderCreated/EscrowDeposited/ForfeitPolicySet/Accepted/DisputeRaised/Settled/AmountSettled/Forfeited/Cancelled/Balance{Credited(kind=Fee 含在内),Withdrawn}/DonationWithdrawn`。

### 16.3 博弈附录：立即妥协的唯一 SPE（信息性）
模型与前提（可检验）
- 争议期有限：存在 `D_dis`；超时未达成一致则进入没收 `Forfeited`，外部选项为买方 `U_b^D = −E`、卖方 `U_s^D = −C`（均严格更差）。
- 出价与可行集：在争议期内交替出价结清额 `A ∈ [0, E]`；买方效用 `U_b(A) = V − A`、卖方效用 `U_s(A) = A − C`，其中 `E ≥ C`、`V ≥ 0`。
- 等待代价（至少其一成立）：
  - 贴现：每期贴现因子 `δ_b, δ_s ∈ (0, 1)`；或
  - 硬截止：有限轮交替出价（最后一轮后即没收）。
- 可用性门控：在达成和解/结清前，买方不能完全、不可逆地实现全部 `V`（例如采用密钥后置/承诺‑揭示/访问令牌等工程手段），避免“先得 V 再谈价”破坏外部选项结构。

命题（唯一 SPE：立即妥协）
- 在上述前提下，交替出价博弈的子博弈完美均衡（SPE）唯一，并在最早可成约时刻达成（“立即妥协”）。

二期模型（逆推示例，显式解）
- 两轮模型：买方先出价（t=0），若拒绝则卖方最后一轮出价（t=1），若仍拒绝则没收（t=2）。
  1) 末轮（t=1）：卖方出价 `A = E`，买方接受（因 `−E < V − E` 对任何 `V ≥ 0` 成立）。卖方的贴现续期价值为 `δ_s · (E − C)`。
  2) 首轮（t=0）：为让卖方“现在接受”而非“等待一轮再提 E”，买方提出使卖方无差异的最小可接受报价：
     `A* = C + δ_s · (E − C)`，且满足 `C < A* < E`（贴现使解落在内点，体现“妥协”）。
  —— 由逆推法可唯一确定每个子博弈的接受阈值，因而均衡路径与 `A*` 唯一，且在 t=0 即达成。

一般情形（有限期/贴现 ⇒ 唯一与即时）
- 有限期限的多轮交替出价：自末轮起逆推得到唯一的接受阈值序列，均衡唯一并在最早可成约时刻达成（即时）。
- 无限期但存在贴现 `δ_b, δ_s ∈ (0, 1)`：Rubinstein 范式给出唯一 SPE，亦为即时达成；NESP 的没收仅改变外部选项值，不破坏“唯一与即时”的结构（参数不同，均衡分配不同）。

何时“不成立”（边界与反例）
- 无贴现且无限期（`δ_b=δ_s=1` 且无截止）：存在多重 SPE，拖延不吃亏，既无唯一性，也无法保证妥协出现在内点。
- 仅有硬截止、无贴现：虽可唯一，但常呈“一边倒”的首轮成交（由最后一轮提案方的威胁值主导），不一定是“妥协”的内点解。
- 买方先得全部 `V`：若在和解前买方已不可逆获得全部价值，其外部选项可能不劣于部分和解，破坏上述不等式与唯一性；工程上需通过可用性门控抑制该情形。

工程映射与参数校准（可操作）
- 有效贴现的现实来源：资本占用机会成本 `r` 与临近到期的失败/审查/拥堵风险 `λ`。可近似 `δ_eff ≈ exp(−(r+λ)·Δt)`（`Δt` 为一轮或决策间隔）。
- 窗口建议：选取 `D_dis` 与通知/缓冲策略，使 `δ_eff < 1` 在观察期内显著成立；避免“无限轮/无等待代价”的交互设计（例如禁止无限频率报价）。
- 可用性门控：采用密钥后置/加密交付/承诺‑揭示等手段，保持未结清前的买方有效收益不至于大于“没收”外部选项。

注与参考（信息性）
- 本附录与 §9“结果与性质（信息性）”一致：当窗口有界且可用性系数 `κ=1` 时，均衡路径有限步终止并偏向迅速达成一致。
- 经典交替出价均衡结构参考 Rubinstein（1982，AER）等；本附录仅给直观骨架，详证可见标准博弈论教材与论文。
- 指标：MET.1/2/3/4/5 与 GOV.1/2/3；窗口/来源版本化（CHG）。

### 16.4 Trace 示意（状态→接口/事件→不变量→指标）
- 示例 0：E3（Executing→Reviewing，markReady） → `ReadyMarked` →（锚点固化）→ GOV.3/时间路径重放。
- 示例 1：E4（Executing→Settled，approveReceipt） → `Settled` → INV.1 → MET.1/MET.3。
- 示例 2：E12（Disputing→Settled，settleWithSigs） → `AmountSettled`（终态 Settled） → INV.2 → MET.4。
- 示例 3：E13（Disputing→Forfeited，timeoutForfeit） → `Forfeited` → INV.8 → GOV.1/GOV.3（争议时长）。

### 16.5 目标与条款对照（WHY→WHAT）

* **无仲裁（最小内置）** → §1.1 禁止裁量清单、§3.1 允许转换清单、§3.3 守卫（Condition/Subject/Effects/Failure）、§6.1 最小函数集
* **协作自促进（对称没收威慑）** → §2.7 "不可达一致"触发器（限时到期）、§4.3 INV.8（罚没资产按订单选择计入捐赠池或永久锁定）、§9.1 性质 R1–R4、§16.3 唯一 SPE（立即妥协）
* **可信中立** → §1.2 确定性时间窗/对称规则/开放事件、§2.2 时间与计时器、§5.1 签名与重放、§7.1 指标（公共审计）
* **可验证与可重放** → §1.3 最小证据集、§2.3 金额口径（A≤E）、§4.2 不变量 INV.1–13、§6.2 事件（最小字段）
* **A2A 生命周期对接** → §1.4 调用路径、§6.3 授权与来源
* **分阶段开放与门槛治理** → §1.5 统一参数表 {W,θ,β,τ}、§10.2 有效性判据、§13 渗透度三档、§15 CHG 绑定（Effective-Params/Baseline-Data/SLO-Runbook）

### 16.6 参考配置 A：资产策略钩子（信息性）
- 说明：本附录与 §2.8“资产策略与适配层（MAY）”中的信息性示例相对应，仅提供参考 ABI/治理入口/事件，不构成规范性要求。
- 接口占位：`interface IAssetPolicy { function isSupported(address token) external view returns (bool); }`
- 语义：仅用于只读判定 `tokenAddr` 是否受支持；返回 `false` 时，相关主流程入口应回滚（`ErrAssetUnsupported`）。
- 治理入口（示例）：`setAssetPolicy(policy)`，更新事件 `AssetPolicyUpdated(prev, next)`；可设置为 `address(0)` 表示关闭策略钩子。此类 setter/事件不属于内核最小集，部署方可按需采用。
- 边界：
  - ETH 口径：ETH 默认视为受支持；若因运营需要临时熔断，建议在适配层以 denylist 实施（不改变内核语义）。
  - 可信中立：策略不得引入价格/价值裁量；不得改变金额/时间/事件口径。
  - 安全：只读、无外部状态变更与复杂回调；失败路径清晰可诊断。

### 16.7 参考配置 B：费用验证器（信息性）
- 说明：本附录与 §2.6/§6.1 的描述相对应，仅提供参考 ABI/治理入口/事件，不构成规范性要求。
- 接口占位：`interface IFeeValidator { function validate(address feeRecipient, uint16 feeBps) external view returns (bool ok); }`
- 语义：当且仅当 `feeRecipient != 0 ∧ feeBps > 0` 时参与创建期只读校验；若部署启用且返回 `false`，创建入口应回滚。`feeBps ≤ 10_000` 的硬上限仍在正文（INV.14 所在章节）。
- 治理入口（示例）：`setFeeValidator(validator)`，更新事件 `FeeValidatorUpdated(prev, next)`；更换仅影响新订单，不改变既有订单。
- 安全：只读、无状态变更；建议将 Gas 上限控制在合理范围（信息性）；错误命名可实现自定，但语义须可审计复现。

## 版权与许可
- 本白皮书遵循 `LICENSES/CC0.txt` 所载许可条款。
