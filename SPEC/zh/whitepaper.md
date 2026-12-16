<!-- 依据 SPEC/zh/spec-full.md @ #25。协议变更请先改中文规范。 -->
# A2A 无仲裁托管结算协议（NESP）白皮书

#25 到期优先方案 B，未发布。中文规范入口。本版的合约行为由[完整规范](spec-full.md)定义，历史变更卡仅记录当时的规则。[英文镜像](../en/whitepaper.md) · [最小示例](../../EXAMPLES/zh/minimal-flow.md)

## 1. 交易双方承诺了什么

买方把款项托管给合约，卖方接单后可以声明交付。买方认可成果时可以付款，有异议时可以在验收期内提出争议。卖方不能主动发起争议，但可以立即退还一部分或全部款项。

**接单后的加价同时授权卖方立即结清全部新托管额，即使尚未交付。** 例如买方把 100 加到 120，卖方就能在有效期内收取以 120 为基数的款项。交付与争议均保留该权利。若不愿意提前放款，应避免使用加价入口。

上层协议负责任务说明、身份和凭证。合约记录时间、双方的动作及资金归属，不判定完成度。买方需从卖方声明交付时开始关注验收期限，哪怕实际交付早于约定日期或只有部分成果。

### 1.1 最小内置（Minimal Enshrinement）
- 约束：结算内核不承载裁量与价值判断，不引入仲裁/表决/再质押依赖；链上仅保存可验证的最小集合：状态（订单流转）、金额口径（A≤操作前 E，逐次入账守恒）、可被外界承认的触发信号，以及公开可验证的时钟/窗口。
- 边界：上层的身份/信誉/拍卖/任务分配/使命型机制在应用层实现；若使用账户抽象/可信转发（AA/2771/4337），仅作调用通道，不得改变金额/时间/事件口径。
- 禁止项：把“谁对谁错”的裁量写入合约、以治理投票决定结算结果等。

### 1.2 可信中立（Credible Neutrality）
- 约束：确定性时间窗、对称规则、开放事件；任意第三方可重放审计。
- 证据：公开统一金额/时间口径与最小事件字段，保证“别人不必相信我们，但可以检验我们”。

### 1.3 可验证与可重放（Verifiable & Replayable）
- 最小证据集：
  - 角色、授权与金额按 §3、§4、§6.2 核对。
  - 时钟与窗口：统一时间口径与到期判定，任何人可据此重放路径与结果。

### 1.4 与 A2A 生命周期的对接（Lifecycle Alignment）
- 原则：结算适配不改变 A2A 的消息语义；提供清晰的“消息→结算动作”映射与“结算事件→会话回填”路径，使会话/线程与订单上下文同源一致。

### 1.5 分阶段开放与门槛治理（Phased Opening）
- 门槛：以统一参数表 {W, θ, β, τ} 设定阶段验收与运行门槛（窗口、没收率上限、协商接受率下限、P95 结清上限），并版本化管理。
- 动作：额度/清算/缓冲/熔断等运营动作位于应用层执行，内核不变。
- 目标：随着渗透提升，保持可判定/可复现/可对照与可回退，避免规模外溢把系统推回裁量与黑箱。
- 协商接受率涉及待复核指标，见 §7.1。

## 2. 订单与时钟

### 2.1 参与者与金额

买方 B 为 `client`，卖方 S 为当前非零 `contractor`。两者 MUST 不同。主体为直接调用钱包 `msg.sender`，允许合约钱包。任何人包含 B、S 和第三方。
金额以单一订单资产的最小单位计。E 为 `escrow`，即当前剩余托管额。A 为结清毛额，实际分配见 §4。R 为 `contractorCanSettle(orderId)` 返回的当前有效收款权，不改变 `getOrder` 返回元组。

- 系统角色：治理模块（Governance）。不驱动订单状态机，不改变结算不变量。
- 公开信息：状态、时间戳、托管额 E、事件与日志；
- 私人信息：V（买方价值）、C（卖方成本）、质量主观信号。

### 2.2 时间与计时器
- 绝对锚点：`startTime, readyAt, disputeStart`（一次性设置后不可回拨）；
- 相对窗口：`D_due, D_rev, D_dis`（单位秒；`D_due/D_rev` 允许“单调延后”，`D_dis` 固定且不可延长）。

- 以交易执行时的 `block.timestamp` 为准。窗口内为严格小于截止，到期为大于或等于。到期即失去卖方收款权，无需等待超时交易。但状态和资金分配仍需交易改变。Initialized 无时钟。
- R 仅在有效履约、验收或争议期内且最近一次调价为买方明确加价时为真。接单不授予 R。交付、争议和有效延期不授予也不撤销 R。卖方降价、窗口到期和终局均关闭 R。

### 2.3 金额与单位
- E 是订单当时剩余托管额，允许按 §3.2 调整。
- `A`（结清毛额）：0 ≤ A ≤ E（以结清时刻的 E 计）；
- 单位与时间：金额以 token 最小单位计价；时间以 `block.timestamp`（秒）。

### 2.4 术语与符号（信息性）
- `V`：买方价值；`C`：卖方成本；
- `κ(t)`：可用性/状态系数（Executing∈[0,1]；Reviewing/Disputing=1）；
- `R(t)`/`I(t)`：卖方/买方的机会收益/沉没成本项。博弈记号 R(t) 与布尔收款权 R 分开使用。

### 2.5 资产与代币
- `tokenAddr` 表示资产标识（ERC‑20 或“原生 ETH”哨兵）；
- ETH 资产：充值入口为 `payable`，MUST 满足 `msg.value == amount`；提现使用 `call` 且 `nonReentrant`；
- ERC‑20：`msg.value == 0`，使用 `SafeERC20.safeTransferFrom(...)` 成功且余额增量等于 amount 后记账；
- 建议：支持“WETH 适配层”作为工程选项，但规范层必须支持原生 ETH。

### 2.6 参数协商与范围（规范）
 - 协商主体与生效时点：`E`、`D_due`、`D_rev`、`D_dis` 由 Client 与 Contractor 针对“每一笔订单”达成一致；实现必须在订单建立/接受时记录生效值。订单在创建时固化手续费参数 `feeRecipient` 与 `feeBps`（基点，1/10_000）；当 `feeRecipient != 0 ∧ feeBps > 0` 时，创建期 MUST 通过“唯一全局验证器”的只读有效性校验；一旦固化，不可修改。约定：当 `feeRecipient = address(0)` 或 `feeBps = 0` 时表示不计费，可跳过验证器校验。
  - 上限：`feeBps ≤ 10_000`（MUST）。
  - 失败语义：当 `feeRecipient != 0 ∧ feeBps > 0` 时，如验证器地址未设置（零地址）或 `validate(...)` 返回 `false`，创建入口 MUST `revert`（错误命名示例化，语义须一致）。
- 默认值：若 `dueSec/revSec/disSec` 传入 0，则采用协议默认 `D_due=1d=86_400s`、`D_rev=1d=86_400s`、`D_dis=7d=604_800s`；入库与事件需记录替换后的“生效值”。
- 修改规则见 §3.2，延期受当前阶段及期限限制。
- 有界性：三者必须为有限值且大于 0；为抵御重组，`D_dis ≥ 2·T_reorg`（由部署方按目标链给出估计）。截止时间 `startTime + D_due`、`readyAt + D_rev`、`disputeStart + D_dis` MUST 按精确整数和计算；锚点与窗口取存储类型允许的任意值时，该计算不得溢出、回滚或截断，§3.3 的守卫照常判定。
- 承包方（规范，#20）：两个建单入口允许 `contractor = address(0)`，表示待选，仍可先存 ETH/ERC‑20；非零地址不得等于 `client`。仅现存订单的 `client` 可在 `Initialized` 经 `setContractor` 指定、更换或清回零，已注资也可改，相同值也成功；离开 `Initialized` 后固定。只修改本单 contractor，不修改资金、其他字段，不增加轮次。
- 罚没去向选择 `forfeitPolicy`（规范）：每笔订单持有一个罚没去向，取值 `Donate`（同意捐赠）或 `Lock`（不同意捐赠，永久锁定）。它只决定 G.E13 超时罚没后资金的去向（§4.3 INV.8），不改变结清、退款、取消、充值与任何超时条件。
  - 默认：两个创建入口不接收去向参数，创建时 MUST 写入 `Donate`。建单只设置规则，不把任何资金转入捐赠池或锁定账户。
  - 修改：订单处于 `Initialized` 期间，`client` 可经 `setForfeitPolicy(orderId, policy)`（§3.2 SIA4）在 `Donate` 与 `Lock` 之间双向修改，次数不限，已注资的订单也可修改。持久化字段只取 `Donate` 或 `Lock`。
  - 冻结：订单离开 `Initialized`（`acceptOrder` 转入 Executing，或 `cancelOrder` 转入 Cancelled）后，任何入口（含治理）MUST NOT 修改。`acceptOrder` 冻结的是该交易执行时链上的生效值，`timeoutForfeit` 按冻结值分流。冻结由状态约束本身实现，不另设冻结标志、版本号或 metadata。
  - 可观测：`getOrder` 返回当前值；`ForfeitPolicySet(orderId, policy)` 在创建时与每次成功修改时记录生效值（§6.2）。
  - 用途与边界（信息性）：交易对手可以把“不捐赠”作为接单条件，例如对方是平台或其关联方时，要求 `client` 设为 `Lock` 后再接单。若订单最终被罚没，锁定款永久留在合约内，平台无法经治理提款收回。`acceptOrder(orderId)` 不携带预期值；接单方在接单前的读取（含 CLI 重读或模拟）与接单交易之间不具有原子性。`client` 的修改交易若先于接单交易执行，接单仍然成功并冻结修改后的值；接单之后的修改一律回滚。这一交易顺序是允许的，协议不为此增加接单参数、预期值核对、额外签名或冷静期（CHG‑2026‑12‑09）。接单方以接单后的 `getOrder`，或 `Accepted` 之前最后一条 `ForfeitPolicySet`，确认生效值；不接受该值时按既有退出规则处理：接单前不接单或取消（G.E2），接单后在 Executing 由 `contractor` 单方取消（G.E7，剩余托管额全额退款给 `client`），或要求另建订单。协议不识别关联地址，不强制任何订单选择 `Lock`。
- 时间窗零值约定：仅在创建入口可传入 0 表示“采用默认值”（`dueSec/revSec/disSec`），其余时长参数与持久化时长字段不得为 0；`setForfeitPolicy` 的 `policy = Default(0)` MUST `revert`。
  - HOW（≤3，可复现）：
    1) Client 以自己的钱包直接调用 `createOrder/createAndDeposit`，提交 `{tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps}`（买方即调用钱包，见 §6.3），订单的罚没去向为 `Donate`；接单前 `client` 可经 `setForfeitPolicy` 修改；
    2) Contractor 通过 `acceptOrder` 表示对上述参数及执行时罚没去向的链上确认（隐式同意）；
    3) 仅按 §3.2 调整金额或延长期限。

### 2.7 “不可达一致”触发器（规范与信息性）
- 规范性触发器（唯一）：限时到期。WHAT：当 `state=Disputing` 且 `now ≥ disputeStart + D_dis` 时，允许 `timeoutForfeit` 将状态置为 `Forfeited`。
- 信息性/可选触发器（非规范）：最低可验证性失败、握手破裂等，可用于产品层诊断或外部治理，不进入合约守卫；其动作与罚则不在本规范内定义。
  强提醒：上述信息性触发器仅用于分析/诊断，不进入任何合约守卫或状态转换判据。

### 2.8 资产策略与适配层（MAY）

下列策略拒绝与转账后实收不符是两种失败。参考实现未配置资产策略，实际入金错误编码见 §4.2。

- 内核最小化（默认）：NESP 内核不内置资产白名单/黑名单策略；仅以统一口径校验资产与转账恒等（见 §3.3 与 INV.7；资产软失败事件见 §6.2）。命中“非标准/不支持资产”（如 fee‑on‑transfer、rebase、返回值不标准导致恒等校验失败）时，主流程 MUST `revert`（`ErrAssetUnsupported`）。
- 可选策略钩子：部署方 MAY 挂接只读资产策略（示例：`IAssetPolicy.isSupported(tokenAddr)`，信息性示例，非规范），用于提前拒绝不支持资产；当策略返回 `false` 时，相关入口 MUST `revert`（`ErrAssetUnsupported`）。未配置该钩子时，按默认路径仅依赖恒等校验。
- 适配层/预检（软失败）：为不影响批处理或提高用户体验，部署方 MAY 提供“适配层/聚合器”在调用主流程前做资产预检；若判定不受支持且选择“成功返回”而非回滚，则应发射 `AssetUnsupported(orderId, tokenAddr)` 事件作为可观测信号；软失败事件要求 `orderId` 已存在（创建前的预检不产生链上事件）。一旦进入主流程并命中不支持资产，则为回滚路径且不发该事件（见 §6.2）。
- 策略边界：
  - 可信中立：资产策略仅应判定“是否支持”，不得引入价格/价值裁量；不改变金额/时间/事件口径。
  - ETH 口径：ETH 默认视为受支持；策略钩子不得常设拒绝 ETH。若因运营需要临时熔断，应在适配层执行 denylist（信息性），不改变内核语义。
  - 紧急熔断（信息性）：部署方可在适配层实施临时 denylist 作为运营熔断；是否采用与退出条件不构成本规范约束，但应在运行手册中记录（参见 §7）。
  - 包装资产：对 rebase/利息型等不满足恒等对账的资产，建议通过“包装（wrapper）”将其等额化后再入金；否则属于“非支持资产”。

## 3. 状态机与守卫

### 3.1 允许的转换

[唯一权限真值表](../commons/permissions-25.md)是本节的组成部分。[状态图](../commons/state-25.md)只展示跨状态的边。每笔操作按链上执行时的身份、阶段、期限和实际条款判定。到期已锁定的去向优先，角色重叠不增加订单权限。未列出的操作与主体 MUST 拒绝。金额和记账约束见 §3.2–3.3、§4。

E5（履约直接进入争议）已退役。暂停仅禁止两种创建及所有入金，包括加价。暂停不冻结时间，不阻止其余合法操作或提款。

### 3.2 状态不变动作

|编号与接口|条件与效果|核心事件|
|---|---|---|
|SIA1 `extendDue(orderId,newDueSec)`|B 在履约期内严格增加 dueSec|DueExtended|
|SIA2 `extendReview(orderId,newRevSec)`|S 在履约期内或验收期内严格增加 revSec|ReviewExtended|
|SIA3 `depositEscrow(orderId,amount)`|仅 Initialized，任何钱包实付正额，E 增加 amount。第三方赠与不取得权益，退款归 B。接单后执行必须回滚|EscrowDeposited|
|SIA4 `setForfeitPolicy(orderId,policy)`|B 在 Initialized 选择 Donate(1) 或 Lock(2)，拒绝 Default(0) 及越界值|ForfeitPolicySet|
|SIA5 `setContractor(orderId,newContractor)`|B 在 Initialized 选择、更换或清空 S，不得指定 B。零地址表示待选|ContractorSet|
|SIA6 `depositEscrow(orderId,expectedE,amount)`|B 在活动窗口内实付正增量 amount，E 增加 amount，S 即可在有效期内结清**全部新 E**，包括尚未交付时|EscrowDeposited → AmountAdjusted|
|SIA7 `decreaseAmount(orderId,expectedE,newE)`|S 在活动窗口内将 E 严格降至正额，立即把差额记入 B 可提余额，R 关闭。目标为零见 E14|AmountAdjusted → BalanceCredited(Refund)|

SIA4、SIA5 已注资时仍允许，允许同值，成功必发事件，仅改对应字段，离开 Initialized 后冻结。原卖方钱包被换走即失去卖方权限，重选回来后按执行时身份判定。延期不得复活过期窗口。调价允许连续与交替进行，MUST NOT 改变状态时钟、费参、资产或罚没去向。活动窗口指履约、验收或争议期间且未到期。

### 3.3 守卫与副作用

- G.E1 `acceptOrder(orderId)` 只允许当前非零 S。进入 Executing，记录 startTime。接单以执行时的 E、S 和去向为准，不校验预期值。读取、上层登记或模拟不能保证接单时不变。
- G.E3 `markReady(orderId)` 只允许 S 在履约期内声明交付，进入 Reviewing 并记录 readyAt。即使提前或部分交付也由此起算验收期。
- G.E10 `raiseDispute(orderId)` 只允许 B 在验收期内发起，进入 Disputing 并记录 disputeStart。禁止卖方发起或从履约直接进入争议。此时 E 仍可依 SIA6、SIA7、E14 调整。
- G.E4/E8/E12 `settle(orderId,expectedE)` 只允许 §3.1 所列 B 或具备 R 的 S。按当前 E 全额结清。B 不必等待调价或卖方同意，可在争议期内原额付款。履约到期保留 B 付款权。
- G.E2/E6/E7/E11/E15 `cancelOrder(orderId,expectedE)` 适用于待接单的双方（E2）、履约到期的 B（E6）、履约中的 S（含到期，E7）、验收期内的 S（E11）、争议期内的 S（E15）。核额成功后进入 Cancelled，退还剩余 E。允许 E=0，不要求 R。验收或争议到期只允许相应公共超时。
- G.E9 `timeoutSettle(orderId)` 在验收到期后按剩余 E 全额结清。G.E13 `timeoutForfeit(orderId)` 在争议到期后进入 Forfeited 并按冻结去向罚没剩余 E。
- G.E14 `decreaseAmount(orderId,expectedE,0)` 仅 S 可在活动窗口内对正 E 调用。与 S 取消共用退款及 Cancelled 终态逻辑。待接单或履约到期时即使可以取消也不能降零。
- 每次取消、加价、降价和主动结清均须 `expectedE == 操作前 E`。金额不符整笔回滚，调用者须重新确认。金额恢复到同值按当前身份、期限和权限重判，不设轮次。授权额度与可提余额均不替代新入金。

### 3.4 终态约束

每笔剩余托管只分配一次。终态 E=0、R=false，订单禁止继续写入，既有退款与其他余额无论是否提取均不再处分。

原本为零且仍为零的订单可正常接单、交付、争议。此时买方付款或验收到期结清进入 Settled，主动取消进入 Cancelled，争议到期执行罚没进入 Forfeited。这三种零额终局均无资金分录，也不增加任何池余额。

## 4. 结算与不变量

### 4.1 金额计算

- INV.1 普通与超时结清均取操作前 E 为 A。
- INV.2 只在 Settled 时记录成交毛额 A。A=0 为免费完成，A>0 为付费成交，包括手续费取整为零或卖方净额为零的情形。
- INV.3 部分降价只退差额。取消（含降零）只退操作前 E 给 B，正额只记一次 Refund，零额不记账。其他路径不退款。
- INV.14 两种建单均须在创建时固化 feeRecipient 与 feeBps。对 ETH、ERC-20 和任意费收方（含零地址），费率高于 10000 一律拒绝，不截断。10000 通过上限检查。两项均非零仍须通过全局验证器只读校验，之后更换验证器不影响旧单。仅正额成交逐单计算 `F = floor(A × feeBps / 10000)`，费收方或费率为零则 F=0。卖方净额为 A−F。按精确整数计算，先拆商余可避免溢出。入金、调价、退款、取消、罚没及提款不另收费。

### 4.2 资金归属

- INV.4 每次成功降价的差额只入账一次，允许同一订单多笔退款。逐单逐币种恒有
  `累计实际入金 = 当前 E + 累计退款入账 + 累计卖方净入账 + 累计费用入账 + 累计捐赠罚没 + 累计锁定罚没`。
  提款不二次计入分配，收款地址重合时仍按记账类型分别累计。
- INV.5 用户提取本币种全部余额，转账前清零，失败回滚，空余额再次提取回滚。
- INV.6 严格适用 §3.1 权限表的到期列，不得通过调价、取消或延期绕过公共超时终局。
- INV.7 ETH 使用零地址，`msg.value == amount`。ERC-20 要求 `msg.value == 0`，SafeERC20 从调用钱包扣款，核心余额增量必须等于 amount。ERC-20 提款要求核心余额减少额等于提款额。超出恒等对账范围的资产不在支持假设内。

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

> 实现差异（[完整规范 §5](spec-full.md)）。划转成功后，若核心余额增量可计算但不等于 amount，参考实现以 `Error("Transfer amount mismatch")` 整笔回滚。上列 `ErrAssetUnsupported` 要求保留。§5.2 允许等价错误名，集成方不能据此假定自定义错误选择器相同。

### 4.3 资金去向与兼容
- INV.8 罚没去向：捐赠池与永久锁定（规范）：
  - 路径与归集：Forfeited 时，`escrow` 按订单的 `forfeitPolicy`（§2.6）进入两个按 `tokenAddr` 记账的合约内逻辑账户之一：`Donate → 捐赠池 donationBalance[tokenAddr]`，`Lock → 永久锁定 lockedForfeitBalance[tokenAddr]`。分流在罚没时完成，锁定款不经过捐赠池。两者的资产都留存在合约余额中。
  - 捐赠池外流（唯一）：捐赠池资产仅能在满足治理授权（协议运营费用或经社区决议批准的其他用途）时，由治理模块通过 `withdrawDonation` 转出（见第 6 章）；单次转出 MUST NOT 超过当时的 `donationBalance[tokenAddr]`。
  - 永久锁定（MUST）：`lockedForfeitBalance[tokenAddr]` 只增不减。用户提现、捐赠池治理提款以及任何其他入口都不能提取、解锁或重新归类锁定款，治理也不能。锁定 MUST NOT 通过向零地址转账或调用代币销毁接口实现，也不得为此增加任何销毁入口。
  - 记账不变量：正额 Forfeited 时按 `tokenAddr` 与金额增加 `donationBalance` 或 `lockedForfeitBalance` 之一；捐赠池治理提款时 `donationBalance` 相应减少；二者 MUST ≥ 0。
  - 分离与隔离：捐赠池治理提款不影响任何订单维度的 `owed/refund` 与聚合可提余额，不触发 `Balance{Credited,Withdrawn}`。
  - 资产一致性：ETH 与 ERC‑20 采用一致语义与余额差核验。下述审计判据适用于两种资产。参考实现仅对 ERC‑20 在合约内显式比较余额差，ETH 仅检查定额调用成功，见 §12.1。
  - 审计判据：分 `tokenAddr` 比对全量资金恒等式：
    `合约资产余额 = Σ 未终态订单 escrow + Σ 用户聚合可提余额 + donationBalance + lockedForfeitBalance + 额外资产`；
    其中“未终态订单”指 `state ∈ {Initialized, Executing, Reviewing, Disputing}` 的订单集合；“额外资产”指未经创建或充值入口进入合约的资产（直接转账、`receive` 收到的 ETH、强制转入等），不计入任何订单、用户、捐赠池或锁定账户，任何入口都不能提取，须单独核对，MUST NOT 视为可提取的捐赠；
    对捐赠池治理提款，验证“`donationBalance` 减少量 == 实际转出量”，且无用户余额外流事件。
- INV.10 Pull 语义：状态变更仅“记账可领额”（聚合到 `balance[token][addr]`），实际转账仅在 `withdraw(token)` 发生；禁止在状态变更入口直接 `transfer`。适用范围：仅针对订单参与者路径（创建/受理/交付/争议/结清/取消/用户提现）；治理提款为系统级外流，不属于用户 `withdraw(token)`，不受本条限制，但须同时满足 §4.3 INV.8 与 §6（治理接口/授权/CEI/重入防护）的约束。
- INV.11 锚点一次性：`startTime/readyAt/disputeStart` 一旦设置，MUST NOT 修改或回拨。
- INV.12 计时器规则：`D_due/D_rev` 仅允许延后（单调增加，且在进入 Disputing 前）；`D_dis` 固定且不可延长。
- INV.13 结清只按 §3 直接执行，不提供签名代交。
#### 审计提示（信息性）
- HOW（≤3）：
  1) 对没收路径：按 `tokenAddr` 与订单的 `forfeitPolicy` 分组比对“`donationBalance` 增量 = Σ(Forfeited.amount，Donate)”与“`lockedForfeitBalance` 增量 = Σ(Forfeited.amount，Lock)”，且本次罚没不产生用户入账；
  2) 核对 E 清零，既有退款和可提现余额不受罚没影响；
  3) 对 ETH 与 ERC‑20 采用一致口径（余额差 + 事件）。
- WHAT：捐赠款留存于合约，捐赠池治理提款为其唯一外流路径（见 §6 治理接口）；锁定款永久留存于合约，没有任何外流路径；不允许任何其他外部分配或销毁。

## 5. 安全与威胁模型

### 5.1 授权与交易顺序

`expectedE` 对应交易执行前的金额。买方准备补 20，但卖方已把 E 从 100 降到 60 时，原调用因预期金额不符而回滚，不能按 60 加价。若之后恰好恢复到 100，仍需核对执行时的阶段、权限和截止时间。金额恢复时不提供逐轮撤销。失败条件与错误见[规范 §5](spec-full.md)。

### 5.2 错误映射（统一）（命名示例化，允许等价错误名）
- 新版映射见[规范 §5](spec-full.md)，保留原有状态、金额、授权及期限回滚语义。

### 5.3 交互顺序与重入
- 提现（含捐赠池治理提款）与充值入口（`depositEscrow/createAndDeposit`，其 ERC‑20 拉款会调用外部代币合约）`nonReentrant`，遵循 CEI；到期后按 §3.1 限定可调用入口；提现使用 `call` 并检查返回。
- CEI 范围（规范）：除提现与 ERC‑20 `transferFrom` 外，所有状态变更入口禁止直接向外部地址转账或调用外部不受信任合约；所有状态变更入口均遵循“先校验、再记账、后交互”的顺序。

### 5.4 时间边界与残余风险
- 统一区块时间；`D_due/D_rev` 仅允许延后（单调），`D_dis` 固定且不可延长。
- 残余风险：破坏型对手导致的没收外部性 → 由社会层资质/信誉/稽核约束与运营护栏缓解。
 - 绑定（观测→动作）：当观测到异常模式（如没收率异常升高、旧协商接受率异常，口径待复核）时，按 §7.2 的 `SLO_T(W)` 判据与 CHG:SLO-Runbook 执行停写/白名单/回滚等动作。

## 6. API 与事件（最小充分集）
（统一说明）错误命名在本章为“示例化”（如 `ErrXxx`），部署可采用等价错误名，但须保持语义、守卫与回滚路径一致。

（信息性）证据承诺为可选扩展（NESP‑EVC：Evidence Commitments）；可在应用层增加扩展接口与合约实现，内核不强制，且不纳入本规范评审。

### 6.1 函数

- `createOrder(tokenAddr,contractor,dueSec,revSec,disSec,feeRecipient,feeBps)` 返回 orderId，依次记录 OrderCreated、ForfeitPolicySet。
- `createAndDeposit` 在同一参数表末尾增加 amount，payable，依次记录 OrderCreated、EscrowDeposited、ForfeitPolicySet。
- §3.2–3.3 列明全部订单操作。仅两个 depositEscrow 重载及 createAndDeposit 为 payable。orderId 及金额为 uint256，时长与时间锚点为 uint48，费率为 uint16，枚举按 uint8 编码。
- `contractorCanSettle(orderId) view returns (bool)` 返回 R。不存在的订单返回 false。
- `withdraw(tokenAddr)`：提取累计收益或退款（Pull 语义，`nonReentrant`）；成功时触发 `BalanceWithdrawn` 事件。
 - （治理接口）`withdrawDonation(tokenAddr, to, amount)`：捐赠池治理提款，将捐赠池中的资产转出用于协议运营或经社区决议授权的其他用途。
   - Condition：`onlyGovernance`；`amount > 0`；`donationBalance[tokenAddr] ≥ amount`。
   - Subject：治理模块地址。
   - Effects：`donationBalance[tokenAddr] -= amount`；将资产转给 `to`；ETH 使用 `call{value:amount}`，ERC‑20 使用 `SafeERC20.safeTransfer`，且转出后合约自身余额的减少额 MUST 等于 `amount`，否则整笔回滚、`donationBalance` 不变（与 `withdraw` 同口径）。成功时触发 `DonationWithdrawn`。
   - 永久锁定款（`lockedForfeitBalance`）与额外资产不能经本入口提取（INV.8）；同一 `tokenAddr` 同时存在捐赠款与锁定款时，本入口最多转出 `donationBalance[tokenAddr]`。
   - Failure：MUST `revert`（`ErrUnauthorized/ErrZeroAmount/ErrInsufficientDonation` 等）。上述错误命名为示例，实施可采用等价错误名，但语义与守卫必须一致。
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

> 待复核。§6.1 旧条款对验证器地址有非零要求，§16.7 与参考实现允许治理清零。#25 只消除费率上限的零地址例外，不更改验证器权限。

- 治理可用 setFeeValidator 更新验证器，用 setGovernance 提名非零继任者，继任者调用 acceptGovernance 接受。治理可 schedulePause 安排暂停或恢复，等待 1 天后任何人可 executePause，执行前治理可 cancelPause。详见 [NESPCore](../../CONTRACTS/core/NESPCore.sol)。

### 6.2 事件与索引

精确参数与 indexed 字段见 [INESPEvents](../../CONTRACTS/interfaces/INESPEvents.sol)。按链、合约地址、版本及订单分区。在已确认区块中依交易及日志顺序处理核心事件，按链、区块哈希、交易哈希和日志序号去重，重组时撤销旧分支。

- `OrderCreated` 记录初始双方、资产、生效时长与费参。以历次 `ContractorSet`、`ForfeitPolicySet` 更新当时值。以 `Accepted` 前最后一条为冻结值，若未改选则用初始卖方。`Accepted.escrow` 为接单快照。
- `EscrowDeposited(orderId,from,amount,newEscrow,via)` 为唯一入金流水。from 是实际调用钱包，via 恒为零。加价随后发 `AmountAdjusted(orderId,actor,previousAmount,newAmount)`，只核对新旧金额、角色和授权，严禁重复计入。仅部分降价先发 AmountAdjusted，再发退款入账。actor 为调价钱包地址。
- `ReadyMarked`、`DisputeRaised` 记录阶段变化，`DueExtended`、`ReviewExtended` 记录时长变化。使用事件所在区块时间及有效时长判断 R，截止时无独立失权事件。
- `BalanceCredited(orderId,to,tokenAddr,amount,kind)` 为唯一用户入账流水。Payout=0、Refund=1、Fee=2，仅正额发出。逐笔累计，不能按 orderId 或 kind 合并去重。
- `Settled(orderId,amountToSeller,escrow,actor)` 只用于成交，金额均等于结清前 E。SettleActor 只有 Client=0、Timeout=1、Contractor=2。依次记入卖方净额和费用（只记正额）后发 Settled。索引按 A 是否为零区分免费完成与付费成交，不按净额或费用判断。
- `Cancelled(uint256 indexed orderId,address cancelledBy,OrderState previousState,uint256 refund,bool viaDecrease)` 记录调用钱包、操作前阶段、本次退款额（操作前 E）及入口。普通取消 viaDecrease=false，降零为 true。正额先发一次 BalanceCredited(Refund)，再发一次 Cancelled。零额只发 Cancelled。两种入口都不发 AmountAdjusted 或 Settled，refund 仅供核对，不得再次计入退款。
- `Forfeited(orderId,tokenAddr,amount)` 记录剩余 E，按冻结去向分池。零额仍发事件。超时发起地址从交易调用上下文获取，不能将枚举当作地址。
- `BalanceWithdrawn` 按资产和钱包冲减余额。`DonationWithdrawn` 只冲减同币种捐赠池。两者不按订单分摊。

- `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps)`：订单建立时触发，记录创建时角色、时间参数与手续费参数（`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费）。
- `ForfeitPolicySet(orderId, policy)`：记录订单罚没去向的生效值（`Donate` 或 `Lock`）。两个创建入口各触发一次（`policy = Donate`），是该创建入口发出的最后一条事件（位于 OrderCreated 和可选的 EscrowDeposited 之后）；此后 `setForfeitPolicy` 每次成功调用再触发一次（值未变也触发）。同一订单可能有多条；生效值以 `Accepted` 之前的最后一条为准，等于接单后 `getOrder` 读到的值；接单后不再出现。`OrderCreated` 的字段与含义不变。
- `ContractorSet(orderId, previousContractor, newContractor)`：orderId、前地址和新地址均 indexed；仅成功设置发出，相同值也发出。OrderCreated 中的 contractor 仅是创建时快照；当前值以有序事件或 getOrder 为准，Accepted 后固定。
- `Accepted(orderId, escrow)`：承接订单（进入 Executing）时触发，确认当前托管额；`block.timestamp` 可作为 `startTime` 实际值校验。
- `ReadyMarked(orderId, readyAt)`：卖方标记交付就绪时触发（进入 Reviewing），固化 `readyAt` 锚点。
- `DisputeRaised(orderId, by)`：进入争议状态时触发，记录争议发起方。
- `DueExtended(orderId, oldDueSec, newDueSec, actor)`：买方延长履约窗口时触发（单调增加，`actor == client`）。
- `ReviewExtended(orderId, oldRevSec, newRevSec, actor)`：卖方延长评审窗口时触发（单调增加，`actor == contractor`）。
 - `AssetUnsupported(orderId, tokenAddr)`（可选）：适配层或预检流程判定资产不受支持且事务成功返回时触发；若主流程以 `ErrAssetUnsupported` 回滚则不发该事件。唯一性：同一 `orderId`/`tokenAddr` 在同一版本配置周期（见 §15）内最多发射一次，重复预检不得重复发射。
 - `BalanceWithdrawn(to, tokenAddr, amount)`：用户提现成功时触发。
 - `DonationWithdrawn(tokenAddr, to, amount, actor)`：捐赠池治理提款成功时触发；`actor` 为治理调用者。
- `FeeValidatorUpdated(prev, next)`：全局费用验证器更新时触发，仅影响后续新订单的创建期校验；不改变任何既有订单。
- 说明：事件不携带显式 `ts` 字段，默认以日志对应区块的 `block.timestamp` 作为时间锚点。
 - 事件 `via` 覆盖说明：最小事件集中仅 `EscrowDeposited` 携带 `via` 字段；其他状态变更事件不包含 `via`。实现者 MAY 增加审计型事件或扩展字段，但不得改变事件的最小充分语义与可重放性。

- 治理交接记录见 `GovernanceTransferStarted(prevGovernance,newGovernance)`、`GovernanceTransferred(prevGovernance,newGovernance)`。暂停与恢复记录见 `PauseCancelled(actor)`、`PauseExecuted(paused,actor)`、`PauseScheduled(pauseState,eta,actor)`。

### 6.3 授权与来源

创建、调价、付款、降价和提款的主体都是直接调用钱包。上层登记方、资金赠与人和旧双签代交者均不因此获得交易权限。

> 既有差异待复核。旧中文 §6.3 要求 ERC-4337 EntryPoint 身份解析，参考实现仅支持合约钱包以自身地址直接调用。#25 不新增转发授权。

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
- 仅治理可用的接口（如 `withdrawDonation`）不适用转发/多跳；必须由治理主体地址直接调用（判定口径：`msg.sender == governance`；若治理主体为合约，任何以该合约地址为 `msg.sender` 的内部模块/代理/委托调用均视为直接调用）。


## 7. 可观测性与 SLO（公共审计）

### 7.1 指标（定义/单位/窗口）
- MET.1 结清延迟 P95、超时触发率。
- MET.2 提现失败率、重试率。
- MET.3 资金滞留余额。

> 沿用 #24 待复核项。旧 MET.4 协商接受率为 `#AmountSettled / #DisputeRaised`，分子 AmountSettled 已随双签退役。不能以 Settled 或 AmountAdjusted 代填。可按争议后各类终局与未决数提供观察值，未决定新的接受率。GOV.2 保留原定义。零基线、同单经历两阶段以及后续加价导致比值超过 1 时的汇总方式仍需复核。以 MET.4、R1–R4 或成功率为输入的门槛与对照不得据此判定通过。历史 #24 的降零进入 Settled，#25 已归入 Cancelled，跨版本统计须隔离。GOV.3 仍排除取消，含争议期取消。

- MET.5 状态转换延迟/吞吐（E1/E3/E10 等非终态转换的时延与速率）。
- GOV.1 终态分布（成功/没收/取消）。
- GOV.2 `A/E` 基线分布（以进入 Reviewing/Disputing 时的 E 为基线）。
- GOV.3 争议时长分布：`DisputeRaised` 与 `Settled/Forfeited` 事件区块时间之间的持续时间（仅对进入 Disputing 的订单），按窗口统计 P50/P95/直方。

（捐赠池与永久锁定可观测性，信息性）
- MET.FP1 罚没流入量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 与订单冻结后的 `forfeitPolicy`（取同一订单 `Accepted` 之前最后一条 `ForfeitPolicySet`）聚合 `Σ(Forfeited.amount)`，分别记为 FP1(Donate) 与 FP1(Lock)。
- MET.FP2 捐赠池流出量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 聚合 `Σ(DonationWithdrawn.amount)`。
- MET.FP3 捐赠池未提余额（outstanding，系统级，非订单维度去重）：`FP3 = FP1(Donate) 累计 − FP2 累计`，需与链上 `donationBalance[tokenAddr]` 对照一致。
- MET.FP4 永久锁定累计（系统级）：`FP4 = FP1(Lock) 累计`，需与链上 `lockedForfeitBalance[tokenAddr]` 对照一致；只增不减。

#### 计数与去重规则（口径约束）
- 每单至多一次：`OrderCreated/Accepted/ReadyMarked/DisputeRaised/Settled/Forfeited/Cancelled`。
- 每单至少一次：`ForfeitPolicySet`（建单一次，之后每次成功修改一次；以 `Accepted` 之前最后一条为生效值，不按“每单一次”去重，也不沿用初始值）。

- 调价、充值、退款逐笔处理，详见 §6.2。GOV.4 见[规范 §8](spec-full.md)。

#### 治理提款回退（信息性）

- 观测：订阅 `DonationWithdrawn` 事件并对比 `donationBalance[tokenAddr]` 变动，若在预期窗口内无成功提款或出现失败重试，触发告警。
- 触发：当治理提款交易 `revert` 或 Gas 耗尽、或因 `to` 地址不可达导致失败时，进入回退流程。
- 步骤：
  1) 若因 `to` 地址问题：治理模块更换 `to` 地址后重试；
  2) 若因 `amount > donationBalance`：重算可用余额后重试（锁定款不计入可用余额）；
  3) 按需分批提款以降低失败概率。
- 恢复：提款成功后，核对 `donationBalance` 的减少量与事件中 `amount` 一致，`lockedForfeitBalance` 不变；更新外部台账/治理参考号以完成闭环。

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
### 8.2 历史变更卡（CHG，按当时版本解读）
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

### 8.3 CHG-2026-12-14 结算与争议调价（#24 第二版，历史）

- 破坏性变更须升级主版本。本候选移除 `approveReceipt`、`settleWithSigs`、旧签名域 DOMAIN_SEPARATOR、SETTLEMENT_TYPEHASH、结算 nonces 读写和 `AmountSettled`，不支持旧签名代交。旧入口无别名。`Settled.actor=2` 在旧版为 Negotiated，在本版为 Contractor；事件主题相同也不可混用。两参入金保留选择器但收窄至接单前。客户端必须按完整签名区分入金重载，在加价前说明全部新 E 可立即结清。
- 订单键为 (chainId, 合约地址, orderId)。必须按部署与版本绑定 ABI、事件、签名及历史回放。旧订单仅在旧地址结束，不迁移订单、余额、签名或 nonce。旧版样例见 [历史 TypedData](../../EXAMPLES/settlement_typed_data.json)。历史回放见 [3c68703](../../TESTS/onchain/archive/3c68703/)。
- 新版须用独立部署地址。回退仅停止新订单路由，维持各已部署版本原有订单处理、监控、提款和索引。没有合约内回退或解锁途径。旧版以 MET.4 为条件的运营门槛缺少同义数据，须单独复核，不能以新事件代填。

### 8.4 CHG-2026-12-15 核额取消与免费完成（#25）

- #25 仅提供 `cancelOrder(uint256 orderId,uint256 expectedE)`。核额不符用 `ErrInvalidAmount`，建单超费率用 `ErrUnauthorized`。`createAndDeposit` 失败时建单与入金一起回滚。Cancelled 的 ABI 主题签名改为 `Cancelled(uint256,address,uint8,uint256,bool)`，仅 orderId 被索引。
- 历史 #24（第二版）保留单参 `cancelOrder(uint256)` 和 `Cancelled(uint256,address)` 的原始解释。争议期不能直接取消。降零按 AmountAdjusted → BalanceCredited(Refund) → Settled.FullRefund（actor=3）解码，不计为新版免费完成。更早的 `7b1eb5b` 按双签 ABI 解码。两版旧实现仅在启用费用时检查费率上限，零地址例外不适用于 #25。
- 三个版本的源码、ABI、回放和证明结论分开保留。#24 的 291 个断言位置及未证项仅作历史对照。

## 9. 协商的边界（信息性，不计入规范评审）

例如 100 降至 60，B 提走 40 后，S 可在争议期内核额取消或降零，只再退 60。等到争议截止，任何人只能触发罚没 60。若 B 在期限内实补 20 至 80，S 随即结清，费率 5% 且收费已启用，则累计入金 120，已退 40，卖方净入账 76，费用 4。两笔 19 同样按 5% 分别取整，费用各为 0。

争议超时后，B 损失剩余托管款，S 失去对应收款机会，实际经济损失可以不同。协议不能保证协商成功或自动执行终局。见[博弈说明](game-theory.md)。

## 10. 有效性判据与参数（Effectiveness）

> #24 的 R1–R4 旧论证以及受影响指标待复核，见 §7.1 和 §16。以下为保留判据，不能据此推定达标。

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
- 双方需能持续关注声明与期限，并接受争议超时后剩余托管款可能全部罚没。
- 倾向中心化托管/仲裁（类外）：复杂证据/强监管/KYC、可接受平台费与裁量。
- 其他：原子交换/客观条件 → HTLC；高频低争议 → 状态通道；投票裁决可接受 → 去中心化仲裁（类外）。
## 12. 工程实现与安全护栏（Engineering & Safety）

### 12.1 最小工程实现清单
- 接口/事件/错误：采用第 6 章最小充分集。
- Pull/CEI/授权/重入：提现前清零、`nonReentrant`、授权校验与来源记录。
- 非标资产：由适配层与白名单策略（信息性，MAY）处理；异常资产路径显式失败。资产策略钩子的参考配置见附录 §16.6（信息性）。
- **规范义务** 罚没去向与捐赠池治理提款：创建时写入 `forfeitPolicy = Donate`；`setForfeitPolicy` 只允许 `client` 在 `Initialized` 期间修改，不动资金；罚没时按选择记入 `donationBalance` 或 `lockedForfeitBalance`；捐赠池提款实现 `onlyGovernance` 守卫、CEI 顺序与 `nonReentrant`、ETH/ERC‑20 余额差核验，且只减少 `donationBalance`；`lockedForfeitBalance` 没有任何减少路径；失败路径返回自定义错误（如 `ErrUnauthorized/ErrInsufficientDonation`）。
  - 核验差异（[完整规范 §7](spec-full.md)）。ETH 以 `call{value: amount}` 成功为准，ERC‑20 要求合约自身余额减少量等于 amount。参考实现未执行上述 ETH 合约内余额差核验，§4.3 的外部对账不能替代此项。权限或额度不足返回自定义错误，ETH 调用失败则返回 `Error("ETH transfer failed")`。
 - 手续费参数（创建期校验 + 结清内联计算）：
  - 存储：订单在创建时固化 `feeRecipient` 与 `feeBps`（`feeRecipient=0` 或 `feeBps=0` 表示不计费）。
  - 校验：当 `feeRecipient != 0 ∧ feeBps > 0` 时，创建期 MUST 通过“唯一全局验证器”的只读有效性校验；已固化订单在运行期不再依赖验证器。参考实现见附录 §16.7（信息性）。
  - 计算：结清时按 `fee = floor(A * feeBps / 10_000)` 内联计算，只记正额，按 §6.2 记录；Cancelled/Forfeited 不计费。

（费用验证器的参考配置见附录 §16.7，信息性。）

### 12.2 测试与验证（代表性）

按[规范 §12](spec-full.md)逐项核对接口、事件与金额。在 ETH 与 ERC-20 上覆盖取消核额、争议期取消、降零归入取消、免费完成、费率上限与逐单取整、暂停、撤换卖方、第三方赠与、两种交易顺序、各截止前一秒与等号及后一秒、延期、连续和交替调价、先提退款再结清或罚没、零额和 100% 费率。旧版回放与新版回放分开核验。

  - 直接下单（CHG‑2026‑12‑08b）：外部账户与合约钱包直接调用 `createOrder/createAndDeposit` 时，订单 `client` 等于调用钱包，托管款由调用钱包支付，`contractor == client` 回滚；第三方没有任何主体守卫权限，取消/结清的退款记入 `client`；事件顺序 `OrderCreated → ForfeitPolicySet` 与 `OrderCreated → EscrowDeposited → ForfeitPolicySet`；合约 ABI 中不存在 `createOrderFor/createAndDepositFor/OrderCreatedFor`；§6.4 的只读核对（不存在订单读出 `client == address(0)`、状态取值、手续费字段）成立。
  - 充值与捐赠池提取：向不存在的订单两参充值回滚 `ErrOrderNotFound`；充值入口在代币回调中重入被拒绝；`withdrawDonation` 的 ERC‑20 余额差不等于 `amount` 时整笔回滚。
  - 罚没去向（CHG‑2026‑12‑08、CHG‑2026‑12‑09）：两个创建入口（ETH 与 ERC‑20）都写入 `Donate`，调用不携带去向参数；`client` 在 `Initialized` 期间（已注资与未注资）可双向修改，其他钱包、`contractor`、治理与不存在的订单都不能修改；接单、取消及其他非 `Initialized` 状态都不能修改；接单冻结执行时的实际值，`client` 的修改先于接单执行时接单仍成功并冻结修改后的值，这一顺序不视为失败；修改前后托管额、用户可提余额、捐赠池、永久锁定额与合约资产余额不变；`Default` 与越界取值回滚；两种选择的 `timeoutForfeit` 守卫与时间点一致；捐赠款只进捐赠池，锁定款只进锁定账户，都不进入任何用户余额；重复罚没回滚；不同订单与不同资产之间不串账；同一资产捐赠 100、锁定 200 时捐赠池最多提取 100，提取后合约仍持有 200 且任何入口都取不出；直接转入的资产不计入捐赠池；ETH 与 ERC‑20 均覆盖；结清、退款、取消与超时条件不因选择而改变。

## 13. 分阶段开放与治理（Phased Opening & Governance）

### 13.1 透明安全阀（信息性，MAY）
- 允许引入**受限暂停**以应对重大漏洞，但必须遵守“无仲裁”原则：
  - **仅暂停新增订单/新增托管**；不得影响既有订单的结算与提现路径。
  - 由**多签 + 时间锁 + 两步转移**治理触发，所有动作必须事件可追踪。
  - 暂停范围与权限边界需在风险披露中明确。

- 渗透度三档（低/中/高）：观测重点、门槛字段（W/θ/β/τ）、开放动作。
- 开桥动作（应用层）：额度/清算/缓冲/熔断等均在应用层实施，不改变合约内核。
- 参数与变更：用版本化记录窗口/阈值/权重与对照数据源；提供变更卡与回退剧本。

- 参考实现以治理地址排期并等待一天，任何人可执行，执行前治理可取消。多签需在治理地址层落实。

## 14. 风险与残余（Risks & Residuals）

- 行为与外溢：破坏型对手、策略波动、协商失败导致的外部性（高没收期）。
- 技术与运行：MEV/排序、非标资产精度/费率、代付路径的授权/来源伪装。
- 缓解与回退：护栏（授权/冻结/时间窗）、SLO 阈值与停写/白名单/回滚动作、审计与复现。

- 验收可能提前开始。卖方不交付时，买方在履约期内无权争议或单方取消。争议不能撤销加价授权。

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
- 事件：`OrderCreated/EscrowDeposited/ForfeitPolicySet/Accepted/DisputeRaised/Settled/AmountAdjusted/Forfeited/Cancelled/Balance{Credited(kind=Fee 含在内),Withdrawn}/DonationWithdrawn`。

### 16.3 历史研究（信息性，不计入规范评审）

[博弈说明](game-theory.md)保留旧研究入口。旧版白皮书 §9、§16.3 的 R1–R4 与唯一均衡论证基于旧规则，见 `git show 7b1eb5b:SPEC/zh/whitepaper.md`，不构成新版结论。

### 16.4 追溯

资金、事件、状态和指标映射见[完整规范 §12](spec-full.md)。

### 16.5 目标与条款对照

无仲裁与可信中立见 §1.1–1.2，时间与资金约束见 §2–4，重放与主体见 §5–6，分阶段开放与运行资料见 §7、§10、§13、§15。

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
