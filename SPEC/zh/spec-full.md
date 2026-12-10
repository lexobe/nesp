# A2A 无仲裁托管结算协议（NESP）规范
English Title: A2A No‑Arbitration Escrow Settlement Protocol (NESP)
副题：信任最小化 · 限时争议 · 对称没收威慑 (Trust‑Minimized · Timed‑Dispute · Symmetric‑Forfeit (Deterrence))

发布状态：正式颁布版（Release）
版本：0.1
发布日期：2025-09-30

概述（信息性）
- NESP 是面向 A2A 的无仲裁托管结算协议：买方先将应付资金 E 托管至合约，卖方接单并交付；无争议一次性全额放款 E；发生分歧则在争议期内以可验证签名协商结清金额 A（A≤E），差额返还买方；逾期未合意则对称没收托管资金 E 以形成威慑。

核心流程
- Step 1 托管：买方把应付款先存入托管账户（E）。
- Step 2 交付：卖方接单并完成交付/发货。
- Step 3 验收放款（无争议）：买方验收通过，托管款一次性全额打给卖方（E）（若订单固化了 `feeRecipient, feeBps`，卖方实际可提为 `E − fee`，其中 `fee = floor(E * feeBps / 10_000)`；详见 §4 INV.14）。
- Step 4 发起争议（如有）：在限定时间内提出分歧。
- Step 5 限时协商：双方在争议期内商定付款数额 A（A≤E）→ 按 A 付款，剩余返还买方。
- Step 6 超时威慑：若超时仍未达成一致，则对称没收这笔托管款（双方都拿不到）。罚没款按订单接单时冻结的罚没去向分流（创建时默认捐赠，接单前买方可改）：捐赠时计入捐赠池（DonationPool），可由治理模块提取用于协议运营，其他用途须经社区决议授权；选择不捐赠时永久锁定在合约内，任何人（含治理）都不能提取（白皮书 §2.6、§4.3 INV.8）。
- 说明：无平台仲裁。

## 0) 规范与追溯锚点
- 规范用语：MUST/SHOULD/MAY/MUST NOT。
- 语义优先级：本规范的“状态机与守卫” > 模型与记号 > 不变量 > API/事件 > 安全 > SLO > 治理数据 > 版本/变更 > 附录。
- ID 约定：
  - 状态转移边：E.x；不变量：INV.x；接口/事件：API.x/EVT.x；指标：MET.x（社会侧可用 GOV.x）；版本口径：VER.x；错误：ERR.x；结论：PR.x。
- Trace 原则（MUST）：每条 E.x 至少映射到一个 API/EVT，并覆盖相关 INV.x 与至少一项 MET.x/GOV.x。
- 发起方术语：client=买方，contractor=卖方，任意=任何 EOA 或合约地址（permissionless）。
- 术语大小写：client/contractor 与 Client/Contractor 等同（不区分大小写）。

## 1) 设计原则与非目标（Minimal Enshrinement）
- MUST NOT：将仲裁、信誉、治理投票等社会层逻辑内置到共识。
- MUST：协议仅提供可验证状态、事件与记账（Pull 结算）。
- MUST：金额口径仅以托管额 E 与结清额 A 表达（链上仅记录托管与结清）。
- MUST：唯一机制：线下协商应付金额 → 买方上链托管相应资金 E；线下验收 → 链上确认，全额结清；争议路径采用签名协商金额结清（见 §4）。
- MUST：资金仅经由 `depositEscrow` 单调增加；不支持减少或替换托管；订单创建不要求金额（escrow 初始为 0）。
- SHOULD：`acceptOrder`（承接）仅在“托管额满足线下协商的应付金额”时进行（产品层闸门），实现层可选检查 `escrow > 0`。
- SHOULD：参数渐进、可观测驱动；保持实现简单、可审计。

注：NESP 的命名来源于 No‑Arbitration（无仲裁）原则。

链上仅记录托管与结清（规范性）
- MUST：协议在接口/存储/事件中仅记录托管额 E 与结清额 A，且始终满足 `A ≤ E`。
- MUST NOT：任何守卫与状态转移除状态、`E`、`D_*` 与签名校验外，不得依赖其他外部金额字段。
- MUST：无争议结清按当前 E 全额放款（`approveReceipt/timeoutSettle => amountToSeller = E`）。
- MUST：争议结清仅校验签名与 `A ≤ E`。

## 2) 模型与记号（A ≤ E 口径）
- 参与者：Client、Contractor。
- 时间与计时器：`startTime, readyAt, disputeStart`；`D_due, D_rev, D_dis`（相对时长，单位：秒；其中 `D_due/D_rev` 允许“单调延后”，`D_dis` 固定且不可延长）。
- 资金与金额：`E`（托管额，单调不减、不可减少）、`A`（实际结清额，0 ≤ A ≤ E）。
- 结清判定：结清动作发生时（验收或超时放款，或签名协商被对手方接受后上链），以当时的 E 计算 `A` 与退款。
 - 术语与符号（信息性）：
  - `V`：买方价值（与 E/A 同口径）；`C`：卖方成本（与 E/A 同口径）。
  - `κ(t)`：可用性/状态系数（Executing∈[0,1]；Reviewing/Disputing=1）。
  - `R(t)`/`I(t)`：卖方/买方的机会收益/沉没成本项（用于收益比较，非结算口径的一部分）。
 - 可用性与成本：`κ(t)`（Executing∈[0,1]；Reviewing/Disputing=1）、`R(t)`、`I(t)`；收益 `(V−A, A−C)`。
- 对手与信息结构：自利/半理性；公开 `state/times/escrow`；协商采用可验证签名（EIP‑712/1271）。
- 单位与时间：金额以 token 最小单位计价；时间以 `block.timestamp`（秒）计；区块时间抖动不作为纠纷判断依据；命名约定：
  - `*Sec` 后缀仅用于 API/输入参数的相对时长（秒）（如 `newDueSec/newRevSec`）；API 参数命名 MUST 使用 `*Sec` 后缀；
  - 模型参数使用 `D_*` 命名（如 `D_due/D_rev/D_dis`），表示相对时长（秒）（MUST）；
  - `startTime/readyAt/disputeStart` 为绝对时间（时间戳）。
- 记号约定：文中 `now ≡ block.timestamp`；CEI ≡ checks–effects–interactions。

- 资产与代币（MUST）：
  - `tokenAddr` 表示资产标识（ERC‑20 合约地址或“原生 ETH”哨兵标识）。
  - 原生 ETH 支持：当订单资产为 ETH 时，`depositEscrow`/`createAndDeposit` 为 `payable`，要求 `msg.value == amount`；提现使用 `call` 且 `nonReentrant`。
  - ERC‑20 资产：要求 `msg.value == 0`，并使用 SafeERC20 `transferFrom` 扣划 `amount`（或在 `createAndDeposit` 中一并完成）。
  - 建议（SHOULD）：部署方可提供“封装 ETH（WETH）适配层”作为工程选项，但规范层面必须支持原生 ETH。
  - ETH 口径：ETH 默认视为受支持资产；若部署方需要临时熔断，应在适配层执行 denylist（信息性），不得通过常设策略钩子长期拒绝 ETH（保持“ETH 一等公民”）。
  - 可选策略钩子（MAY）：部署方可挂接只读资产策略 `IAssetPolicy`；当配置的 `policy.isSupported(tokenAddr) == false` 时，相关入口 MUST `revert`（`ErrAssetUnsupported`）。未配置该钩子时，默认仅依赖恒等对账（见 INV.7）。

### 2.1 参数协商与范围（规范性）
- 协商主体与生效时点（MUST）：`E`、`D_due`、`D_rev`、`D_dis` 由 Client 与 Contractor 针对“每一笔订单”达成一致；实现必须在订单建立/接受时将其作为“订单字段”固化存储。
- 默认值（MUST）：协议定义以下默认值，用于调用方未显式指定时：`D_due = 1 day = 86_400s`、`D_rev = 1 day = 86_400s`、`D_dis = 7 days = 604_800s`。采用默认时，必须在订单创建时将“生效值”固化存储并在 `OrderCreated` 事件中记录。
- 修改规则（MUST）：
  - `E` 仅可通过 `depositEscrow` 单调增加，不得减少；
  - `D_due` 与 `D_rev` 仅允许在争议发生前“单调延后”（见 SIA1/SIA2），不得缩短；
  - `D_dis` 自设置后固定，协议层不提供延长入口（禁止 `extendDispute`）。
- 有界性（MUST）：存储口径下，三者必须为有限值且大于 0；为抵御链上重组，`D_dis ≥ 2·T_reorg`（由部署方按目标链给出 `T_reorg` 估计）。截止时间 `startTime + D_due`、`readyAt + D_rev`、`disputeStart + D_dis` MUST 按精确整数和计算；锚点与窗口取存储类型允许的任意值时，该计算不得溢出、回滚或截断，§3.2 的守卫照常判定。
- 零值约定（MUST）：允许在 `createOrder/createAndDeposit` 时传入 `dueSec/revSec/disSec = 0` 表示“采用协议默认值”；实现收到零值时必须以内置默认替换后再存储与发事件。除上述入口的零值语义外，其他接口与持久化字段不得为 0（`setForfeitPolicy` 的 `policy = Default(0)` MUST `revert`）。
- 罚没去向选择（MUST）：`forfeitPolicy ∈ {Donate, Lock}`。创建入口不接收去向参数，创建时写入 `Donate`；`Initialized` 期间只有 `client` 可经 `setForfeitPolicy` 双向修改（SIA4，已注资也可）；离开 `Initialized` 后任何入口（含治理）不得修改，`acceptOrder` 冻结执行时的值且不核对预期值。只决定 G.E13 的资金去向，不改变其他任何路径与守卫。口径、交易顺序边界与用途说明见白皮书 §2.6。
- 建议（SHOULD）：产品/客户端可根据场景提供“参数模板/推荐区间”，默认可预填为 `1d/1d/7d`，但应允许用户覆盖。

## 3) 状态机与守卫（规范性，SSOT）

注：变量与时间相关的副作用统一见 3.2 “守卫与副作用”。下列每条转移标注发起方：client、contractor、任意（三类含义：买方、卖方、无主体限制）。
### 3.0 允许的转换（除此之外无其他，MUST）
- E1 Initialized -acceptOrder-> Executing（发起方：contractor）
- E2 Initialized -cancelOrder-> Cancelled（发起方：client/contractor）
- E3 Executing -markReady-> Reviewing（发起方：contractor）
- E4 Executing -approveReceipt-> Settled（发起方：client）
- E5 Executing -raiseDispute-> Disputing（发起方：client/contractor）
- E6 Executing -cancelOrder-> Cancelled（发起方：client）
- E7 Executing -cancelOrder-> Cancelled（发起方：contractor）
- E8 Reviewing -approveReceipt-> Settled（发起方：client）
- E9 Reviewing -timeoutSettle-> Settled（发起方：任意）
- E10 Reviewing -raiseDispute-> Disputing（发起方：client/contractor）
- E11 Reviewing -cancelOrder-> Cancelled（发起方：contractor）
- E12 Disputing -settleWithSigs-> Settled（发起方：对手方（client 或 contractor 之一））
- E13 Disputing -timeoutForfeit-> Forfeited（发起方：任意）


### 3.1 状态不变动作（SIA，MUST）
- SIA1 `extendDue(orderId, newDueSec)`：
  - Condition：`newDueSec > 当前 D_due`（严格延后）。
  - Subject：`client`。
  - Effects：`D_due` 更新为 `newDueSec` 并发出 `DueExtended`。
  - Failure：条件未满足 MUST `revert`（`ErrInvalidState`）。
- SIA2 `extendReview(orderId, newRevSec)`：
  - Condition：`newRevSec > 当前 D_rev`（严格延后）。
  - Subject：`contractor`。
  - Effects：`D_rev` 更新为 `newRevSec` 并发出 `ReviewExtended`。
  - Failure：条件未满足 MUST `revert`（`ErrInvalidState`）。
- SIA3 `depositEscrow(orderId, amount)`（`payable`）：
  - Condition：`amount > 0`；`state ∈ {Initialized, Executing, Reviewing}`；当订单资产为 ETH 时 MUST `msg.value == amount`，为 ERC‑20 时 MUST `msg.value == 0` 且 `SafeERC20.transferFrom(subject, this, amount)` 成功。
  - Subject（MUST）：permissionless。允许任意地址作为调用者/扣款主体（subject）。若实现支持 2771/4337，则解析后的最终用户地址作为 `subject`；否则以 `msg.sender` 为 `subject`；均不得因调用通道或调用者类型而拒绝入金。
  - Effects：`escrow ← escrow + amount`（单调增加），触发 `EscrowDeposited`。
  - Failure：
    - 订单不存在（`orderId` 未创建）MUST `revert`（`ErrOrderNotFound`）；
    - `state ∈ {Disputing, Settled, Forfeited, Cancelled}` MUST `revert`（`ErrFrozen` 或 `ErrInvalidState`）；
    - 资产/转账校验失败 MUST `revert`（`ErrAssetUnsupported` 或等效错误）。
- SIA4 `setForfeitPolicy(orderId, policy)`：
  - Condition：`state = Initialized`；`policy ∈ {Donate, Lock}`。
  - Subject（MUST）：`client`。
  - Effects：`forfeitPolicy ← policy`，触发 `ForfeitPolicySet(orderId, policy)`（与原值相同也成功并触发）；不改变 `escrow`、用户可提余额、`donationBalance`、`lockedForfeitBalance` 或资产余额，无对外转账；受限暂停不阻止本入口。
  - Failure（依次判定）：`state != Initialized` MUST `revert`（`ErrInvalidState`）；`subject != client`（含订单不存在）MUST `revert`（`ErrUnauthorized`）；`policy = Default(0)` MUST `revert`（`ErrInvalidState`）；越界取值 MUST `revert`。

- SIA5 `setContractor(orderId, newContractor)`（#20）：
  - Condition：订单存在（`client != address(0)`）、`state = Initialized`，且 `newContractor != client`；零地址表示待选。
  - Subject（MUST）：`client`，包括直接调用的合约钱包。
  - Effects：只写入 contractor 并发出 `ContractorSet(orderId, previousContractor, newContractor)`，允许同值及清零；无转账，不改其他订单字段、账户、池或签名 nonce，nonReentrant，受限暂停不阻止。
  - Failure（依次判定）：不存在 → `ErrOrderNotFound`；非 Initialized → `ErrInvalidState`；非 client → `ErrUnauthorized`；新 contractor 等于 client → `ErrSelfDealing`。

### 3.2 守卫与副作用（MUST）
- 统一规则（MUST）：所有守卫以 `{Condition, Subject, Effects, Failure}` 描述，未列出的路径一律禁止。
- 参数持久化（MUST）：订单建立/接受时必须固化 `D_due/D_rev/D_dis` 的实际值；不得依赖链上“隐式默认”。
- 锚点一次性（MUST）：`startTime/readyAt/disputeStart` 设置后不得回拨或覆写；`D_due/D_rev` 仅允许单调延长，协议不提供 `extendDispute`。
- 调用主体（Resolved Subject）定义：
  - 直连：`subject = msg.sender`，`via = address(0)`；
  - EIP‑2771：若 `isTrustedForwarder(msg.sender)=true`，`subject = _msgSender()`；
  - EIP‑4337：若 `msg.sender == EntryPoint`，`subject = userOp.sender`。

- 守卫条目（MUST）：
  - G.E1 `acceptOrder`：
    - Condition：`state = Initialized` 且当前 `contractor != address(0)`。
    - Subject：执行时的当前 `contractor`（经受信路径解析后）。
    - Effects：状态转入 Executing，并设置 `startTime = now`；contractor 自此固定；订单当前的 `forfeitPolicy` 自此冻结，不核对预期值。
    - Failure：条件未满足 MUST `revert`（`ErrInvalidState` 或 `ErrUnauthorized`）。
  - G.E3 `markReady`：
    - Condition：`state = Executing` 且 `now < startTime + D_due`。
    - Subject：`contractor`。
    - Effects：状态转入 Reviewing，并设置 `readyAt = now`（重新起算 `D_rev`）。
    - Failure：条件未满足 MUST `revert`。
  - G.E4/G.E8 `approveReceipt`：
    - Condition：`state ∈ {Executing, Reviewing}`。
    - Subject：`client`。
    - Effects：结清金额 `amountToSeller = escrow`，状态转入 Settled；与 3.3 终态资金口径一致：记账三笔（`Payout=amountToSeller−fee`、`Refund=escrow−amountToSeller`、`Fee=floor(amountToSeller*bps/10_000)`），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E5 `raiseDispute`（执行阶段）：
    - Condition：`state = Executing` 且 `now < startTime + D_due`。
    - Subject：`client` 或 `contractor`。
    - Effects：状态转入 Disputing，设置 `disputeStart = now`，托管额 E 冻结（禁止后续充值）。
    - Failure：条件未满足 MUST `revert`。
  - G.E10 `raiseDispute`（评审阶段）：
    - Condition：`state = Reviewing` 且 `now < readyAt + D_rev`。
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
    - Effects：结清金额 `amountToSeller = escrow`，状态转入 Settled；与 3.3 终态资金口径一致：记账三笔并清零 `escrow`。
    - Failure：条件未满足 MUST `revert`。
  - G.E11 `cancelOrder`（contractor，评审阶段）：
    - Condition：`state = Reviewing`。
    - Subject：`contractor`。
    - Effects：状态转入 Cancelled；将订单 `escrow` 全额按退款口径记账至买方可提余额（Refund），订单 `escrow` 清零。
    - Failure：条件未满足 MUST `revert`。
  - G.E12 `settleWithSigs`：
    - Condition：`state = Disputing`，`now < disputeStart + D_dis`，`amountToSeller ≤ escrow`，并通过 EIP‑712/1271 签名、`nonce`、`deadline` 校验。
    - Subject：`client` 或 `contractor`。
    - Effects：按签名金额结清（`amountToSeller = A`），状态转入 Settled；与 3.3 终态资金口径一致：记账三笔并清零 `escrow`。
    - Failure：条件未满足 MUST `revert`（`ErrBadSig/ErrReplay/ErrExpired/ErrOverEscrow` 等）。
- G.E13 `timeoutForfeit`：
    - Condition：`state = Disputing` 且 `now ≥ disputeStart + D_dis`。
    - Subject：任意地址。
    - Effects：状态转入 Forfeited，订单 `escrow` 清零；原托管额按订单的 `forfeitPolicy` 全额计入 `donationBalance[tokenAddr]`（Donate）或 `lockedForfeitBalance[tokenAddr]`（Lock），不记入任何用户余额，不发生对外转账。两种选择的 Condition、Subject、Failure 相同。
    - Failure：条件未满足 MUST `revert`。

### 3.3 终态约束（MUST）
- `Settled/Forfeited/Cancelled` 为终态；到达终态后不得再改变状态或资金记账；仅允许提现型入口读取并领取既有可领额（若有）。

## 4) 结算与不变量（Pull 支付）
- 金额计算
  - INV.1 全额结清：`amountToSeller = escrow`（approve/timeout）。
  - INV.2 金额型结清：`amountToSeller = A` 且 `0 ≤ A ≤ escrow`（签名协商）。
  - INV.3 退款：`refundToBuyer = escrow − amountToSeller`（若 A < escrow）。
- 资金安全
- INV.4 单次入账：每单至多一次将结清额/退款额入账至聚合余额（single_credit），防止重复计入可提余额。
  - INV.5 幂等提现：提现前先读取并清零聚合余额，转账成功即完成；重复调用无可提余额，返回无副作用。
  - INV.6 入口前抢占：外部入口先处理 `timeout*`，防延迟攻击。
  - INV.7 资产与对账：SafeERC20 + 余额差核验；必要时采用白名单/适配层。对“费率/重基/非标准”代币如无法保证恒等对账，MUST `revert`（ErrAssetUnsupported）。
- 资金去向与兼容
  - INV.8 Forfeited：`escrow` 按订单的 `forfeitPolicy` 进入捐赠池（`Donate → donationBalance[tokenAddr]`）或永久锁定（`Lock → lockedForfeitBalance[tokenAddr]`），`owed/refund` 清零；分流在罚没时完成。两者都是合约内逻辑账户，资产留存在合约余额；ETH 与 ERC‑20 采用一致语义。
    - 捐赠池：仅能在满足治理授权（协议运营费用或经社区授权的用途）时，由治理模块经 `withdrawDonation` 转出，单次不超过 `donationBalance[tokenAddr]`。
    - 永久锁定：`lockedForfeitBalance[tokenAddr]` 只增不减；任何入口（含用户提现、捐赠池提款与治理）都不能提取、解锁或重新归类；不得以零地址转账、代币销毁或新增销毁入口实现。
    - 记账不变量：Forfeited 时增加二者之一；捐赠池提款时 `donationBalance` 减少；二者 MUST ≥ 0。
    - 全量资金恒等式（审计）：分 `tokenAddr` 核对“合约资产余额 = Σ 未终态订单 escrow + Σ 用户聚合可提余额 + donationBalance + lockedForfeitBalance + 额外资产”。额外资产指未经创建或充值入口进入合约的资产（直接转账、`receive` 收到的 ETH、强制转入等），单独核对，不计入任何账户，任何入口都不能提取，不视为可提取捐赠。
  - INV.9 比例路径兼容（可选）：`amountToSeller = floor(escrow * num / den)`；余数全部计入买方退款。实现 MUST 使用安全的“mulDiv 向下取整”或等效无溢出实现；任何溢出/下溢 MUST revert；禁止四舍五入与精度提升。
- INV.10 Pull 语义：状态变更仅“记账可领额”（聚合到 `balance[token][addr]`），实际转账仅在 `withdraw(token)` 发生；治理提款为系统级外流，不属于用户 `withdraw(token)`，但须满足 INV.8 与安全约束；禁止在状态变更入口直接 `transfer`。
  - INV.14 手续费（BPS 内联）：当订单处于 Settled 终态时，若已固化 `feeRecipient, feeBps`，则按 `fee = floor(amountToSeller * feeBps / 10_000)` 计入 `feeRecipient` 的可提余额；必须满足 `0 ≤ fee ≤ amountToSeller`，且守恒成立：`(amountToSeller − fee) + (escrow − amountToSeller) + fee = escrow`。当 `feeRecipient = address(0)` 或 `feeBps = 0` 时，`fee = 0`，不产生 Fee 记账与事件；Cancelled/Forfeited 不计费（不产生任何手续费）。
    - 取整与资产：`floor` 固定向下取整，与代币小数位无关；金额计算在整数域进行，采用“先乘后除”或等效安全 `mulDiv` 向下取整实现，禁止四舍五入与提精度；任何溢出/下溢 MUST `revert`。
  - INV.11 锚点一次性：`startTime/readyAt/disputeStart` 一旦设置，MUST NOT 修改或回拨（仅允许“未设置 → 设置一次”）。
  - INV.12 计时器规则：`D_due/D_rev` 仅允许延后（单调增加，且在进入 Disputing 前）；`D_dis` 固定且不可延长。
  - INV.13 唯一机制：无争议路径必须全额结清；争议路径采用签名金额结清；金额口径始终满足 `A ≤ E`，链上仅记录托管与结清。


## 5) 安全与威胁模型
- 签名与重放（MUST）：采用 EIP‑712/1271；签名域至少包含 `{chainId, contract, orderId, amountToSeller(=A), proposer, acceptor, nonce, deadline}`；`amountToSeller ≤ E`；`nonce` 的作用域至少为 `{orderId, signer}` 且一次性消费；`deadline` 基于 `block.timestamp` 判定。必须防止跨订单/跨合约/跨链重放。签名者有合约代码时以 ERC‑1271 `isValidSignature` 校验（`staticcall`，仅魔数 `0x1626ba7e` 有效），否则以 ECDSA 校验并拒绝高 `s` 可塑签名；有代码的签名者不回退 ECDSA（口径见白皮书 §5.1）。
- 错误映射（MUST）：统一的失败→错误码映射如下：
  - 签名不匹配/域不符 → `ErrBadSig`
  - `nonce` 已用/冲突 → `ErrReplay`
  - 报文超期（`deadline < now`）→ `ErrExpired`；争议窗口到期（`now ≥ disputeStart + D_dis`）后的签名结清 → `ErrExpired`
  - 向不存在的订单充值 → `ErrOrderNotFound`
  - （保留）授权失败 → `ErrUnauthorized`（不适用于 `depositEscrow`；`depositEscrow` 为 permissionless）
  - 争议冻结期充值 → `ErrFrozen`
  - 终态/非法状态的入口调用 → `ErrInvalidState`
  - 托管不足/超额 → `ErrOverEscrow`
  - 非标准/不支持资产 → `ErrAssetUnsupported`
  - 费用验证器未设置（创建期）→ `ErrFeeValidatorUnset`
  - 费用验证失败（创建期）→ `ErrFeeValidationFailed`
  - 费率超上限（`feeBps > 10_000`）→ `ErrFeeBpsTooHigh`
- 重入与交互顺序：提现（含捐赠池治理提款）与充值入口（`depositEscrow/createAndDeposit`）`nonReentrant`，遵循 CEI。
- 时间边界：统一区块时间；`D_due/D_rev` 仅允许延后（单调），`D_dis` 固定且不可延长。
- 残余风险：破坏型对手导致的没收外部性 → 由社会层资质/信誉/稽核约束。

## 6) 收益比较与均衡（SPE 概要）
- PR.1 付款不劣：`u_C(pay) − u_C(forfeit) = E − A ≥ 0`；当 `A<E` 时严格 > 0。
 - PR.2 卖方没收为劣：若 `R(t) < A`，则 `A − R(t) > 0 ≥ −I(t)`。
- PR.3 SPE（充分条件）：存在 `A ∈ (C, min(V, E)]` 且 `κ(Review/Dispute)=1`，则“交付并结清”为子博弈完美均衡路径。
- PR.4 比较静态：Top‑up 单调把买方偏好由 `forfeit/tie` 推向 `pay`。

## 7) API 与事件契约（映射状态机/不变量）
- 函数（最小集）：
  - `createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps) -> orderId`
    - 买方（MUST）：订单 `client = msg.sender`，即直接调用创建入口的钱包（外部账户或合约钱包）；不以 `tx.origin`、转发解析结果或入参代替（白皮书 §6.3）。
    - 零值采用默认（MUST）：若 `dueSec/revSec/disSec` 传入 0，表示采用协议默认值（`1d/1d/7d`）；事件 `OrderCreated` 中的 `dueSec/revSec/disSec` 必须记录替换后的“生效值”（非 0）。
    - 罚没去向（MUST）：创建时写入 `Donate`，`ForfeitPolicySet` 记录该值；不接收去向参数。
    - 选择器（信息性）：与 #8 之前版本的同名入口相同但语义不同，须按部署地址与版本选择 ABI（白皮书 CHG‑2026‑12‑09）。
    - 非零费参校验（MUST）：当 `feeRecipient != 0 ∧ feeBps > 0` 且部署启用“费用验证器”（MAY）时，创建期必须通过只读校验；`feeBps ≤ 10_000`；若启用且校验失败 MUST `revert`。
  - `createAndDeposit(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps, amount)`（payable）→ 创建并充值（ETH: `msg.value==amount`；ERC‑20: `SafeERC20.safeTransferFrom` amount）
    - Failure（两入口共通）：
      - 当启用费用验证器且 `feeRecipient != 0 ∧ feeBps > 0` 时，如验证器地址未设置或 `validate(...)` 返回 `false`，MUST `revert`（错误命名示例化）。
      - 当 `feeBps > 10_000`，MUST `revert`（建议错误名：`ErrFeeBpsTooHigh`）。
      - `contractor == address(0)` 表示待选，允许建单及立即注资；仅当 `contractor == client` 时 MUST `revert`（`ErrSelfDealing`）。
    - 出资（MUST）：`createAndDeposit` 的托管款由 `msg.sender`（即 `client`）支付。
    - 事件：`createOrder` 依次 `OrderCreated`、`ForfeitPolicySet(orderId, Donate)`；`createAndDeposit` 依次 `OrderCreated`、`EscrowDeposited`、`ForfeitPolicySet(orderId, Donate)`。
    - 只有上述两个创建入口；不提供以参数指定买方或代付托管款的创建入口（白皮书 CHG‑2026‑12‑08b）。
  - `depositEscrow(orderId, amount)`（payable；同上资产规则）
    - 权限（MUST）：permissionless。允许任意 EOA 或合约调用，不得因为调用通道（`via`）而拒绝入金。
    - 资产策略钩子（MAY）：当已配置 `IAssetPolicy` 且 `policy.isSupported(order.tokenAddr) == false` 时，MUST `revert`（`ErrAssetUnsupported`）。
    - 扣款主体（MUST）：
      - ERC‑20：从“主体 subject”扣至核心合约（`SafeERC20.safeTransferFrom(subject, this, amount)`），subject 解析见下方 `EscrowDeposited` 事件的 `from/via` 口径；
      - ETH：`msg.value == amount`。
  - `setContractor(orderId, newContractor)`：现存订单、仅 client、仅 Initialized；允许零待选/更换/同值，禁止等于 client；只改 contractor 并发 ContractorSet。错误依次为 ErrOrderNotFound / ErrInvalidState / ErrUnauthorized / ErrSelfDealing；无转账、其他字段及 nonce 不变，nonReentrant，受限暂停不阻止。
  - `setForfeitPolicy(orderId, policy)`：仅 `client`、仅 `Initialized`，`policy ∈ {Donate, Lock}` 双向修改，不动资金（SIA4）。
  - `acceptOrder(orderId)`（冻结执行时的 `forfeitPolicy`，不接收预期值）；`markReady(orderId)`；`approveReceipt(orderId)`；`timeoutSettle(orderId)`
  - `raiseDispute(orderId)`；`settleWithSigs(orderId, payload, sig1, sig2)`；`timeoutForfeit(orderId)`
  - `cancelOrder(orderId)`
  - `withdraw(tokenAddr)`：提取累计收益或退款（Pull 语义，`nonReentrant`），成功时触发 `BalanceWithdrawn`。
  - `withdrawDonation(tokenAddr, to, amount)`：治理模块调用，从捐赠池中提取指定资产，`amount ≤ donationBalance[tokenAddr]`（否则 `ErrInsufficientDonation`）；ERC‑20 转出后合约自身余额的减少额 MUST 等于 `amount`，否则整笔回滚；成功时触发 `DonationWithdrawn`。永久锁定款与额外资产不可经本入口或任何其他入口提取。
  - （治理 setter 与更新事件）关于费用验证器与资产策略的参考配置见附录 §12.A/§12.B（信息性；不属最小函数集）。
  - `extendDue(orderId, newDueSec)`；`extendReview(orderId, newRevSec)`（单调延后）
  - `getOrder(orderId) view`：返回 `Order` 结构，ABI 字段顺序为 `(client, contractor, tokenAddr, state, dueSec, revSec, escrow, startTime, readyAt, disputeStart, disSec, feeRecipient, feeBps, forfeitPolicy)`（`forfeitPolicy` 追加在末尾；`Initialized` 期间为当前值，接单后为冻结值）；不存在的订单返回全零结构，外部只读核对口径见白皮书 §6.4。
  - `donationBalance(tokenAddr) view`；`lockedForfeitBalance(tokenAddr) view`：捐赠池余额与永久锁定累计额。
  - `withdrawableOf(tokenAddr, account) view`：读取聚合可提余额（涵盖 `Payout/Refund/Fee`）。
- 事件（建议的最小充分字段；单一清单）：
  - `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps)`
  - `ContractorSet(orderId, previousContractor, newContractor)`：三个参数 indexed，设置成功（含同值）发出；OrderCreated 的卖方为创建快照，当前卖方以 getOrder/有序改选日志为准，接单后固定。
  - `ForfeitPolicySet(orderId, policy)`：两个创建入口各触发一次（`Donate`），是该入口的最后一条事件；`setForfeitPolicy` 每次成功调用再触发一次（值未变也触发）。同一订单可有多条，生效值以 `Accepted` 之前最后一条为准。
  - `EscrowDeposited(orderId, from, amount, newEscrow, via)`；`Accepted(orderId, escrow)`；`ReadyMarked(orderId, readyAt)`；`DisputeRaised(orderId, by)`
    - 字段口径（更新）：
      - `via` 表示调用通道来源：`address(0)` 为直连（`msg.sender == tx.origin`）；否则等于本次调用的 `msg.sender`（任意合约，包括 2771/4337/Router 等）。`via` 仅用于审计溯源，不作为授权判据。
      - `from` 表示扣款主体 subject：若实现支持 2771/4337，则解析后等于最终用户地址；否则等于 `msg.sender`。无论是否支持转发，均不得仅因 `via` 取值而拒绝 `depositEscrow`。
      - 信息性：部署侧可配置受信转发器/EntryPoint 白名单用于归因与遥测，但不是规范性约束；是否拒绝“多跳/嵌套”由实现策略决定（信息性）。授权失败仍为回滚路径且不发事件。
  - `DueExtended(orderId, oldDueSec, newDueSec, actor)`（`actor == client`）；`ReviewExtended(orderId, oldRevSec, newRevSec, actor)`（`actor == contractor`）
  - `Settled(orderId, amountToSeller, escrow, actor)`（`actor ∈ {Client, Timeout}`）
  - `AmountSettled(orderId, proposer, acceptor, amountToSeller, nonce)`
  - `AssetUnsupported(orderId, tokenAddr)`（可选；仅当适配层在配置/预检流程中判定资产不支持且事务成功返回时发射；主流程内若以 `ErrAssetUnsupported` 回滚则不发。唯一性：同一 `orderId`/`tokenAddr` 在同一版本配置周期内最多发射一次，重复预检不得重复发射。）
  - `Forfeited(orderId, tokenAddr, amount)`；`Cancelled(orderId, cancelledBy)`（`cancelledBy ∈ {Client, Contractor}`）
  - `BalanceCredited(orderId, to, tokenAddr, amount, kind)`（`kind ∈ {Payout, Refund, Fee}`）
  - `BalanceWithdrawn(to, tokenAddr, amount)`
  - `DonationWithdrawn(tokenAddr, to, amount, actor)`
  - （验证器/资产策略更新类事件见附录 §12.A/§12.B，信息性）
- 说明：事件不再携带显式时间字段，统一以日志所在区块的 `block.timestamp` 作为时间锚点。

（参考接口与 setter/事件）费用验证器与资产策略的 ABI 见附录 §12.A/§12.B（信息性）。

#### 7.A 证据承诺（可选扩展，NESP‑EVC）
证据承诺不属于内核规范；接口/事件与实现建议见 NESP‑EVC 扩展文档。
- 错误（示例）：ERR.1 `ErrInvalidState`；ERR.2 `ErrGuardFailed`；ERR.3 `ErrAlreadyPaid`；ERR.4 `ErrExpired`；ERR.5 `ErrBadSig`；ERR.6 `ErrOverEscrow`；ERR.7 `ErrFrozen`；ERR.8 `ErrAssetUnsupported`；ERR.9 `ErrReplay`；ERR.10 `ErrUnauthorized`。
- 映射规则（MUST）：E.x ↔ API/EVT ↔ INV.x ↔ MET.x/GOV.x 一一可追溯。
 - （工程建议）资产支持与适配层细节见平台工程文档。

 

## 8) 可观测性与 SLO
- 指标（示例）：
  - MET.1 结清延迟 P95、超时触发率；
  - MET.2 提现失败率、重试率；
  - MET.3 资金滞留余额；
  - MET.4 争议时长分布、协商接受率（公式：协商接受率 = `AmountSettled` 事件数 / `DisputeRaised` 事件数；建议观测窗口 7/30 天滚动；撤销/过期不计入分子；每单仅计首个 `AmountSettled`；跨窗口滚动按事件时间戳归属；分母按“同一订单在结清/没收前的首次 `DisputeRaised` 计 1 次”，重复触发/撤销不重复计数）。
  - MET.5 状态转换延迟/吞吐（E1/E3/E5/E10 等非终态转换的时延与速率）；
  - GOV.1 终态分布（成功/没收/取消）；
（EVC 指标见扩展文档 NESP‑OPS/NESP‑EVC）。
- GOV.2 `A/E` 基线分布（以进入 Reviewing 或 Disputing 时的 E 为基线，见 VER）。
- GOV.4 捐赠池与永久锁定台账：按 `forfeitPolicy` 分别统计没收累计额；统计捐赠池提现金额，校验 `donationBalance` 不为负；核对 `lockedForfeitBalance` 只增不减；公开捐赠池用途分类（协议运营/社区授权用途）。
- SLO（示例）：提现成功率 ≥ 99.9%；结清到账 P50 < 1 区块、P95 < 3 区块；资金滞留余额 < 0.1%（周）。
- 熔断/回滚：超阈触发“切换白名单/停写/回滚”剧本（与第10、11章联动）。

## 9) 治理与数据（社会层）
- 口径版本化（VER）：明确窗口（如 7 天）、基线定义（进入 Reviewing/Disputing 时的 E）、字段来源与版本号。
- 隐私与可解释：最小披露、可验证日志；保留 `nonce/deadline/proposer` 证据链；提供申诉/审计通道（模板化）。

## 10) 版本化与变更管理
- 语义版本：状态机/INV/API/MET 任一变更 → 次版本以上；破坏性变更 → 主版本。
- 变更卡（CHG）：记录影响面（4→5→7→8 链路）、迁移/回滚步骤、兼容窗口。
- 兼容别名（信息性）：为降低集成断裂，提供一个小版本周期（例如 0.1.x）别名支持：`acceptBySig`（→ `settleWithSigs`）、`PriceSettled`（→ `AmountSettled`）。别名仅作为入口别名（不重复发事件），在 0.2.0 起移除；ABI/SDK 应同时暴露别名与规范名并标注 deprecated；遥测/日志应可区分别名与规范入口（例如记录函数选择器/方法名）。

## 11) 渐进路线图
- T0（MVP）：状态机完整、Pull 结算、不变量与基础指标；
- T1：批量提现、事件驱动自动领取、最小代付（4337/2771）；
- T2：非常规代币适配层与白名单策略、跨域回退工具；
- T3：接口标准化与生态协作，保持“最小内置”。

## 12) 附录（追溯矩阵）
风格说明：本节“转换箭头”的规范写法为 ASCII `->`；如渲染为 Unicode 箭头（→），视为等价显示，不改变含义。
信息性示例（Trace）：
 - Trace.1：E4（Executing->Settled，approveReceipt） -> API: `approveReceipt` -> INV.1 -> EVT: `Settled` -> MET: 结清延迟/资金滞留。
 - Trace.2：E12（Disputing->Settled，settleWithSigs） -> API: `settleWithSigs` -> INV.2 -> EVT: `AmountSettled, Settled` -> MET: 争议时长/协商接受率。
 - Trace.3：E13（Disputing->Forfeited，timeoutForfeit） -> API: `timeoutForfeit` -> EVT: `Forfeited` -> GOV: 没收率/争议时长。
- Trace.4：捐赠池治理提现 -> API: `withdrawDonation` -> INV.8 -> EVT: `DonationWithdrawn` -> GOV: GOV.4（用途审计）。
全量映射（覆盖所有允许的转换；至少一项指标；编号对齐）：
- E1 Initialized->Executing（acceptOrder） -> API: `acceptOrder` -> INV: INV.11 -> EVT: `Accepted` -> MET: MET.5（接单延迟）。
- E2 Initialized->Cancelled（cancel） -> API: `cancelOrder` -> INV: INV.3（退款计算） -> EVT: `Cancelled` -> GOV: GOV.1。
- E3 Executing->Reviewing（markReady） -> API: `markReady` -> INV: INV.11 -> EVT: `ReadyMarked` -> MET: MET.5（执行->评审时延）。
- E4 Executing->Settled（approveReceipt） -> API: `approveReceipt` -> INV.1 -> EVT: `Settled` -> MET: MET.1/MET.3。
 - E5 Executing->Disputing（raiseDispute） -> API: `raiseDispute` -> INV: INV.11 -> EVT: `DisputeRaised` -> MET: MET.5（争议触发时延）。
- E6 Executing->Cancelled（cancel: Client 条件） -> API: `cancelOrder` -> INV: INV.3 -> EVT: `Cancelled` -> GOV: GOV.1。
- E7 Executing->Cancelled（cancel: Contractor） -> API: `cancelOrder` -> INV: INV.3 -> EVT: `Cancelled` -> GOV: GOV.1。
- E8 Reviewing->Settled（approveReceipt） -> API: `approveReceipt` -> INV: INV.1 -> EVT: `Settled` -> MET: MET.1/MET.3。
- E9 Reviewing->Settled（timeoutSettle） -> API: `timeoutSettle` -> INV: INV.1 -> EVT: `Settled` -> MET: MET.1。
 - E10 Reviewing->Disputing（raiseDispute） -> API: `raiseDispute` -> INV: INV.11 -> EVT: `DisputeRaised` -> MET: MET.5（争议触发时延）。
- E11 Reviewing->Cancelled（cancel: Contractor） -> API: `cancelOrder` -> INV: INV.3 -> EVT: `Cancelled` -> GOV: GOV.1。
- E12 Disputing->Settled（settleWithSigs） -> API: `settleWithSigs` -> INV: INV.2 -> EVT: `AmountSettled, Settled` -> MET: MET.4（协商接受率）。
- E13 Disputing->Forfeited（timeoutForfeit） -> API: `timeoutForfeit` -> INV: INV.8 -> EVT: `Forfeited` -> GOV: GOV.1/GOV.3（争议时长）。


---

### 12.A 参考配置：资产策略钩子（信息性）
- 接口占位：`interface IAssetPolicy { function isSupported(address token) external view returns (bool); }`
- 语义：仅用于只读判定 `tokenAddr` 是否受支持；返回 `false` 时，相关主流程入口应回滚（`ErrAssetUnsupported`）。
- 治理入口（示例）：`setAssetPolicy(policy)`，更新事件 `AssetPolicyUpdated(prev, next)`；可设置为 `address(0)` 表示关闭策略钩子。此类 setter/事件不属于内核最小集，部署方可按需采用。
- 边界与安全：
  - 可信中立：策略不得引入价格/价值裁量；不得改变金额/时间/事件口径。
  - 读路径：只读、无外部状态变更与复杂回调；失败路径清晰可诊断。
  - ETH 口径：ETH 默认视为受支持；若因运营需要临时熔断，建议在适配层以 denylist 实施（不改变内核语义）。

### 12.B 参考配置：费用验证器（信息性）
- 接口占位：`interface IFeeValidator { function validate(address feeRecipient, uint16 feeBps) external view returns (bool ok); }`
- 语义：当且仅当 `feeRecipient != 0 ∧ feeBps > 0` 时参与创建期只读校验；若部署启用且返回 `false`，创建入口应回滚。`feeBps ≤ 10_000` 的硬上限与手续费计算（INV.14）在正文。
- 治理入口（示例）：`setFeeValidator(validator)`，更新事件 `FeeValidatorUpdated(prev, next)`；更换仅影响新订单，不改变既有订单。
- 安全：只读、无状态变更；建议将 Gas 上限控制在合理范围（信息性）；错误命名可实现自定，但语义须可审计复现。

#20 承包方生命周期：contractor 仅在 Initialized 可由 client 改选；acceptOrder 必须有非零当前 contractor 且调用者等于它，之后固定。不以 contractor 为零判定订单不存在。详细 SIA5、A→B→A 签名及资金/索引边界见白皮书 CHG-2026-12-10；无轮次或新签名。
