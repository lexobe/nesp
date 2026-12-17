# A2A 无仲裁托管结算协议（NESP）规范

#25 到期优先方案 B · 本地候选，尚未发布。增量基线为#24 第二版，更早的双签版本为 `7b1eb5b`。

**Trustless（无需信任）** 限于订单结算。既有订单按调用者、授权、金额、阶段和链上时间分配，结算不依赖第三方裁量。治理可经一天时间锁安排暂停或恢复，暂停只拦建单和入金（含加价）。治理配置的 `feeValidator` 只在创建有费订单时校验费参，不能追改旧单。治理可经 `withdrawDonation` 在本币捐赠池余额内提款，不能提取永久锁定款或改判订单。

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

合约按调用者、金额、时限和状态判断结清权限。交付声明不证明完成度。双方在链下约定工作内容、保存凭证和协商。协议不裁决质量，不设置仲裁人。

## 2) 模型与记号

买方 B 为 `client`，卖方 S 为当前非零 `contractor`。两者 MUST 不同。主体为直接调用钱包 `msg.sender`，允许合约钱包。任何人包含 B、S 和第三方。
金额以单一订单资产的最小单位计。E 为 `escrow`，即当前剩余托管额。A 为结清毛额，实际分配见 §4。R 为 `contractorCanSettle(orderId)` 返回的当前有效收款权，不改变 `getOrder` 返回元组。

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

### 2.1 创建与期限

- `createOrder` 建立 Initialized 订单，E=0、R=false。允许 S 待选。创建时去向为 Donate。`createAndDeposit` 同时执行买方实付，任一步失败整笔回滚。
- 时长以秒计，部署方须按目标链估算重组时间 T_reorg 并遵守 disSec ≥ 2 × T_reorg（链下约束，内核只替换零值）。创建时 `dueSec/revSec/disSec` 各自传 0 时分别采用 86400、86400、604800，MUST 存储并记录生效值。履约、验收、争议截止分别为 `startTime + dueSec`、`readyAt + revSec`、`disputeStart + disSec`。两个 uint48 数按精确整数求和，不允许截断。
- 以交易执行时的 `block.timestamp` 为准。窗口内为严格小于截止，到期为大于或等于。到期即失去卖方收款权，无需等待超时交易。但状态和资金分配仍需交易改变。Initialized 无时钟。
- R 仅在有效履约、验收或争议期内且最近一次调价为买方明确加价时为真。接单不授予 R。交付、争议和有效延期不授予也不撤销 R。卖方降价、窗口到期和终局均关闭 R。

## 3) 状态机与守卫（规范性，SSOT）

### 3.0 允许的转换（MUST）

[唯一权限真值表](../commons/permissions-25.md)是本节的组成部分。[状态图](../commons/state-25.md)只展示跨状态的边。每笔操作按链上执行时的身份、阶段、期限和实际条款判定。到期已锁定的去向优先，角色重叠不增加订单权限。未列出的操作与主体 MUST 拒绝。金额和记账约束见 §3.1–3.2、§4。

E5（履约直接进入争议）已退役。暂停仅禁止两种创建及所有入金，包括加价。暂停不冻结时间，不阻止其余合法操作或提款。

### 3.1 状态不变动作（MUST）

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

### 3.2 守卫与副作用（MUST）

- G.E1 `acceptOrder(orderId)` 只允许当前非零 S。进入 Executing，记录 startTime。接单以执行时的 E、S 和去向为准，不校验预期值。读取、上层登记或模拟不能保证接单时不变。
- G.E3 `markReady(orderId)` 只允许 S 在履约期内声明交付，进入 Reviewing 并记录 readyAt。即使提前或部分交付也由此起算验收期。
- G.E10 `raiseDispute(orderId)` 只允许 B 在验收期内发起，进入 Disputing 并记录 disputeStart。禁止卖方发起或从履约直接进入争议。此时 E 仍可依 SIA6、SIA7、E14 调整。
- G.E4/E8/E12 `settle(orderId,expectedE)` 只允许 §3.0 所列 B 或具备 R 的 S。按当前 E 全额结清。B 不必等待调价或卖方同意，可在争议期内原额付款。履约到期保留 B 付款权。
- G.E2/E6/E7/E11/E15 `cancelOrder(orderId,expectedE)` 适用于待接单的双方（E2）、履约到期的 B（E6）、履约中的 S（含到期，E7）、验收期内的 S（E11）、争议期内的 S（E15）。核额成功后进入 Cancelled，退还剩余 E。允许 E=0，不要求 R。验收或争议到期只允许相应公共超时。
- G.E9 `timeoutSettle(orderId)` 在验收到期后按剩余 E 全额结清。G.E13 `timeoutForfeit(orderId)` 在争议到期后进入 Forfeited 并按冻结去向罚没剩余 E。
- G.E14 `decreaseAmount(orderId,expectedE,0)` 仅 S 可在活动窗口内对正 E 调用。与 S 取消共用退款及 Cancelled 终态逻辑。待接单或履约到期时即使可以取消也不能降零。
- 每次取消、加价、降价和主动结清均须 `expectedE == 操作前 E`。金额不符整笔回滚，调用者须重新确认。金额恢复到同值按当前身份、期限和权限重判，不设轮次。授权额度与可提余额均不替代新入金。

### 3.3 终态约束（MUST）

每笔剩余托管只分配一次。终态 E=0、R=false，订单禁止继续写入，既有退款与其他余额无论是否提取均不再处分。

原本为零且仍为零的订单可正常接单、交付、争议。此时买方付款或验收到期结清进入 Settled，主动取消进入 Cancelled，争议到期执行罚没进入 Forfeited。这三种零额终局均无资金分录，也不增加任何池余额。

## 4) 结算与不变量（Pull 支付）

- INV.1 普通与超时结清均取操作前 E 为 A。
- INV.2 只在 Settled 时记录成交毛额 A。A=0 为免费完成，A>0 为付费成交，包括手续费取整为零或卖方净额为零的情形。
- INV.3 部分降价只退差额。取消（含降零）只退操作前 E 给 B，正额只记一次 Refund，零额不记账。其他路径不退款。
- INV.4 每次成功降价的差额只入账一次，允许同一订单多笔退款。逐单逐币种恒有
  `累计实际入金 = 当前 E + 累计退款入账 + 累计卖方净入账 + 累计费用入账 + 累计捐赠罚没 + 累计锁定罚没`。
  提款不二次计入分配，收款地址重合时仍按记账类型分别累计。
- INV.5 用户提取本币种全部余额，转账前清零，失败回滚，空余额再次提取回滚。
- INV.6 严格适用 §3.0 权限表的到期列，不得通过调价、取消或延期绕过公共超时终局。
- INV.7 ETH 使用零地址，`msg.value == amount`。ERC-20 要求 `msg.value == 0`，SafeERC20 从调用钱包扣款，核心余额增量必须等于 amount。ERC-20 提款要求核心余额减少额等于提款额。超出恒等对账范围的资产不在支持假设内。
- INV.8 Forfeited：`escrow` 按订单的 `forfeitPolicy` 进入捐赠池（`Donate → donationBalance[tokenAddr]`）或永久锁定（`Lock → lockedForfeitBalance[tokenAddr]`），不增加用户余额；分流在罚没时完成。两者都是合约内逻辑账户，资产留存在合约余额；ETH 与 ERC‑20 采用一致语义。
    - 捐赠池：仅能在满足治理授权（协议运营费用或经社区授权的用途）时，由治理模块经 `withdrawDonation` 转出，单次不超过 `donationBalance[tokenAddr]`。
    - 永久锁定：`lockedForfeitBalance[tokenAddr]` 只增不减；任何入口（含用户提现、捐赠池提款与治理）都不能提取、解锁或重新归类；不得以零地址转账、代币销毁或新增销毁入口实现。
    - 记账不变量：Forfeited 时仅在 E>0 时增加二者之一；捐赠池提款时 `donationBalance` 减少；二者 MUST ≥ 0。
    - 全量资金恒等式（审计）：分 `tokenAddr` 核对“合约资产余额 = Σ 未终态订单 escrow + Σ 用户聚合可提余额 + donationBalance + lockedForfeitBalance + 额外资产”。额外资产指未经创建或充值入口进入合约的资产（直接转账、`receive` 收到的 ETH、强制转入等），单独核对，不计入任何账户，任何入口都不能提取，不视为可提取捐赠。
- INV.9 历史比例结算扩展退役，不提供按比例结清。
- INV.10 状态转换只记账，可提余额按资产和钱包聚合。实际对外付款仅经用户提款或治理捐赠池提款。
- INV.11 三个时间锚点各至多写一次。
- INV.12 只允许 SIA1/SIA2 严格延期，争议期限固定。
- INV.13 只允许 §3 中列出的调价、结清和退出路径，无双签代交或仲裁入口。
- INV.14 两种建单均须在创建时固化 feeRecipient 与 feeBps。对 ETH、ERC-20 和任意费收方（含零地址），费率高于 10000 一律拒绝，不截断。10000 通过上限检查。两项均非零仍须通过全局验证器只读校验，之后更换验证器不影响旧单。仅正额成交逐单计算 `F = floor(A × feeBps / 10000)`，费收方或费率为零则 F=0。卖方净额为 A−F。按精确整数计算，先拆商余可避免溢出。入金、调价、退款、取消、罚没及提款不另收费。

## 5) 失败语义

失败整笔回滚，包含代币划转、状态、余额与日志。以下为各自条件单独失败时的参考实现错误。

|条件|结果|
|---|---|
|不允许的阶段、未到超时时刻、延期未严格增加|ErrInvalidState|
|普通两参入金时已离开 Initialized|ErrFrozen|
|不存在的订单普通入金或改选卖方|ErrOrderNotFound|
|非授权主体、缺少 R（窗口内）、启用费用时验证器未设或拒绝|ErrUnauthorized|
|两种创建入口的 feeBps > 10000，含零费收方|ErrUnauthorized|
|选定卖方为 B|ErrSelfDealing|
|受限暂停中合法建单或入金|ErrPaused|
|加价、降价、直接结清、交付、争议、取消、延期等在对应窗口到期后执行（§3.0 保留路径除外）|ErrExpired|
|expectedE 不匹配（含取消）或降价目标不低于 E|ErrInvalidAmount|
|入金为零、空余额提款、捐赠提款为零|ErrZeroAmount|
|ETH 不足或多付、代币入金夹带 ETH 或实收不符|ETH mismatch / No ETH for ERC20 / Transfer amount mismatch|

入金错误编码差异（§2、INV.7）：可选资产策略返回 false 时按策略条款拒绝。参考实现未配置该钩子。ERC-20 划转成功后，若核心余额增量可计算但不等于 amount，参考实现以 `Error("Transfer amount mismatch")` 整笔回滚。中文白皮书 §2.8、§4.2 指定 `ErrAssetUnsupported`，§5.2 允许等价错误名。拒绝行为一致，但错误编码有差异，不能承诺该自定义错误选择器。

调用钱包须直接操作，合约不解析转发者。费率例外只适用于历史版本，见 §10。

- 重入与交互顺序：提现（含捐赠池治理提款）与充值入口（`depositEscrow/createAndDeposit`）`nonReentrant`，遵循 CEI。
- 时间边界：统一区块时间；`D_due/D_rev` 仅允许延后（单调），`D_dis` 固定且不可延长。
- 残余风险：破坏型对手导致的没收外部性 → 由社会层资质/信誉/稽核约束。

- 另有两项既有差异待复核。参考实现由直接调用的合约钱包行权，未实现旧中文白皮书 §6.3 提到的 ERC-4337 EntryPoint 身份解析。中文白皮书 §6.1 要求 setFeeValidator 非零，参考实现允许治理设为零，信息性附录 §16.7 未明确授权清零。此时新建有费订单无法通过校验。#25 不调整治理权限。

## 6) 经济含义（信息性，不计入规范评审）

例如 100 降至 60，B 提走 40 后，S 可在争议期内核额取消或降零，只再退 60。等到争议截止，任何人只能触发罚没 60。若 B 在期限内实补 20 至 80，S 随即结清，费率 5% 且收费已启用，则累计入金 120，已退 40，卖方净入账 76，费用 4。两笔 19 同样按 5% 分别取整，费用各为 0。

争议超时后，B 损失剩余托管款，S 失去对应收款机会，实际经济损失可以不同。协议不能保证协商成功或自动执行终局。见[博弈说明](game-theory.md)。

## 7) API 与事件契约

- `createOrder(tokenAddr,contractor,dueSec,revSec,disSec,feeRecipient,feeBps)` 返回 orderId，依次记录 OrderCreated、ForfeitPolicySet。
- `createAndDeposit` 在同一参数表末尾增加 amount，payable，依次记录 OrderCreated、EscrowDeposited、ForfeitPolicySet。
- §3.1–3.2 列明全部订单操作。仅两个 depositEscrow 重载及 createAndDeposit 为 payable。orderId 及金额为 uint256，时长与时间锚点为 uint48，费率为 uint16，枚举按 uint8 编码。
- `contractorCanSettle(orderId) view returns (bool)` 返回 R。不存在的订单返回 false。
- `withdraw(tokenAddr)`：提取累计收益或退款（Pull 语义，`nonReentrant`），成功时触发 `BalanceWithdrawn`。
- `withdrawDonation(tokenAddr, to, amount)`：治理模块直接调用，amount > 0，从捐赠池中提取指定资产，`amount ≤ donationBalance[tokenAddr]`（否则 `ErrInsufficientDonation`）；ERC‑20 转出后合约自身余额的减少额 MUST 等于 `amount`，否则整笔回滚；成功时触发 `DonationWithdrawn`。永久锁定款与额外资产不可经本入口或任何其他入口提取。
  - 捐赠提款核验差异（INV.8）：两种资产都要核对捐赠池扣减与实际转出额。参考实现对 ETH 检查 `call{value: amount}` 成功，对 ERC-20 比较合约自身转出前后余额。白皮书 §4.3、§12.1 的两种资产余额差核验要求保留。参考实现未执行合约内 ETH 余额差核验，外部对账不能替代该检查。ETH 调用失败时以 `Error("ETH transfer failed")` 整笔回滚。
- `getOrder(orderId) view`：返回 `Order` 结构，ABI 字段顺序为 `(client, contractor, tokenAddr, state, dueSec, revSec, escrow, startTime, readyAt, disputeStart, disSec, feeRecipient, feeBps, forfeitPolicy)`（`forfeitPolicy` 追加在末尾；`Initialized` 期间为当前值，接单后为冻结值）；不存在的订单返回全零结构，外部只读核对口径见白皮书 §6.4。
- `donationBalance(tokenAddr) view`；`lockedForfeitBalance(tokenAddr) view`：捐赠池余额与永久锁定累计额。
- `withdrawableOf(tokenAddr, account) view`：读取聚合可提余额（涵盖 `Payout/Refund/Fee`）。
- 治理可用 setFeeValidator 更新验证器，用 setGovernance 提名非零继任者，继任者调用 acceptGovernance 接受。治理可 schedulePause 安排暂停或恢复，等待 1 天后任何人可 executePause，执行前治理可 cancelPause。详见 [NESPCore](../../CONTRACTS/core/NESPCore.sol)。

### 7.1 日志重建（MUST）

精确参数与 indexed 字段见 [INESPEvents](../../CONTRACTS/interfaces/INESPEvents.sol)。按链、合约地址、版本及订单分区。在已确认区块中依交易及日志顺序处理核心事件，按链、区块哈希、交易哈希和日志序号去重，重组时撤销旧分支。

- `OrderCreated` 记录初始双方、资产、生效时长与费参。以历次 `ContractorSet`、`ForfeitPolicySet` 更新当时值。以 `Accepted` 前最后一条为冻结值，若未改选则用初始卖方。`Accepted.escrow` 为接单快照。
- `EscrowDeposited(orderId,from,amount,newEscrow,via)` 为唯一入金流水。from 是实际调用钱包，via 恒为零。加价随后发 `AmountAdjusted(orderId,actor,previousAmount,newAmount)`，只核对新旧金额、角色和授权，严禁重复计入。仅部分降价先发 AmountAdjusted，再发退款入账。actor 为调价钱包地址。
- `ReadyMarked`、`DisputeRaised` 记录阶段变化，`DueExtended`、`ReviewExtended` 记录时长变化。使用事件所在区块时间及有效时长判断 R，截止时无独立失权事件。
- `BalanceCredited(orderId,to,tokenAddr,amount,kind)` 为唯一用户入账流水。Payout=0、Refund=1、Fee=2，仅正额发出。逐笔累计，不能按 orderId 或 kind 合并去重。
- `Settled(orderId,amountToSeller,escrow,actor)` 只用于成交，金额均等于结清前 E。SettleActor 只有 Client=0、Timeout=1、Contractor=2。依次记入卖方净额和费用（只记正额）后发 Settled。索引按 A 是否为零区分免费完成与付费成交，不按净额或费用判断。
- `Cancelled(uint256 indexed orderId,address cancelledBy,OrderState previousState,uint256 refund,bool viaDecrease)` 记录调用钱包、操作前阶段、本次退款额（操作前 E）及入口。普通取消 viaDecrease=false，降零为 true。正额先发一次 BalanceCredited(Refund)，再发一次 Cancelled。零额只发 Cancelled。两种入口都不发 AmountAdjusted 或 Settled，refund 仅供核对，不得再次计入退款。
- `Forfeited(orderId,tokenAddr,amount)` 记录剩余 E，按冻结去向分池。零额仍发事件。超时发起地址从交易调用上下文获取，不能将枚举当作地址。
- `BalanceWithdrawn` 按资产和钱包冲减余额。`DonationWithdrawn` 只冲减同币种捐赠池。两者不按订单分摊。

- 治理交接记录见 `GovernanceTransferStarted(prevGovernance,newGovernance)`、`GovernanceTransferred(prevGovernance,newGovernance)`。暂停与恢复记录见 `PauseCancelled(actor)`、`PauseExecuted(paused,actor)`、`PauseScheduled(pauseState,eta,actor)`。

### 7.A 证据承诺（可选扩展，NESP‑EVC）
证据承诺不属于内核规范；接口/事件与实现建议见 NESP‑EVC 扩展文档。
- 映射规则（MUST）：E.x ↔ API/EVT ↔ INV.x ↔ MET.x/GOV.x 一一可追溯。
 - （工程建议）资产支持与适配层细节见平台工程文档。

## 8) 可观测性与 SLO

> 沿用 #24 待复核项。旧 MET.4 协商接受率为 `#AmountSettled / #DisputeRaised`，分子 AmountSettled 已随双签退役。不能以 Settled 或 AmountAdjusted 代填。可按争议后各类终局与未决数提供观察值，未决定新的接受率。GOV.2 保留原定义。零基线、同单经历两阶段以及后续加价导致比值超过 1 时的汇总方式仍需复核。以 MET.4、R1–R4 或成功率为输入的门槛与对照不得据此判定通过。历史 #24 的降零进入 Settled，#25 已归入 Cancelled，跨版本统计须隔离。GOV.3 仍排除取消，含争议期取消。

- 指标（示例）：
  - MET.1 结清延迟 P95、超时触发率；
  - MET.2 提现失败率、重试率；
  - MET.3 资金滞留余额；
  - MET.5 状态转换延迟/吞吐（E1/E3/E10 等非终态转换的时延与速率）；
  - GOV.1 终态分布（成功/没收/取消）；
（EVC 指标见扩展文档 NESP‑OPS/NESP‑EVC）。
- GOV.2 `A/E` 基线分布（以进入 Reviewing 或 Disputing 时的 E 为基线，见 VER）。
- GOV.3 争议时长分布按 DisputeRaised 到 Settled 或 Forfeited 的区块时间差统计。

- GOV.4 捐赠池与永久锁定台账：按 `forfeitPolicy` 分别统计没收累计额；统计捐赠池提现金额，校验 `donationBalance` 不为负；核对 `lockedForfeitBalance` 只增不减；公开捐赠池用途分类（协议运营/社区授权用途）。
- 逐币种累计 MET.FP1（按 Donate/Lock 分列 Forfeited.amount）与 MET.FP2（DonationWithdrawn.amount）。MET.FP3 为累计捐赠减累计提取，应等于 donationBalance。MET.FP4 为累计锁定，应等于 lockedForfeitBalance。

- SLO（示例）：提现成功率 ≥ 99.9%；结清到账 P50 < 1 区块、P95 < 3 区块；资金滞留余额 < 0.1%（周）。
- 熔断/回滚：超阈触发“切换白名单/停写/回滚”剧本（与第10、11章联动）。

## 9) 治理与数据（社会层）
- 口径版本化（VER）：明确窗口（如 7 天）、基线定义（进入 Reviewing/Disputing 时的 E）、字段来源与版本号。
- 隐私与可解释：最小披露、可验证日志；旧订单保留 `nonce/deadline/proposer` 证据链，新订单按 §7.1 保留调价、授权和入账轨迹；提供申诉/审计通道（模板化）。

## 10) 版本化与变更管理
- 语义版本：状态机/INV/API/MET 任一变更 → 次版本以上；破坏性变更 → 主版本。
- 变更卡（CHG）：记录影响面（4→5→7→8 链路）、迁移/回滚步骤、兼容窗口。

- #25 仅提供 `cancelOrder(uint256 orderId,uint256 expectedE)`。核额不符用 `ErrInvalidAmount`，建单超费率用 `ErrUnauthorized`。`createAndDeposit` 失败时建单与入金一起回滚。Cancelled 的 ABI 主题签名改为 `Cancelled(uint256,address,uint8,uint256,bool)`，仅 orderId 被索引。
- 历史 #24（第二版）保留单参 `cancelOrder(uint256)` 和 `Cancelled(uint256,address)` 的原始解释。争议期不能直接取消。降零按 AmountAdjusted → BalanceCredited(Refund) → Settled.FullRefund（actor=3）解码，不计为新版免费完成。更早的 `7b1eb5b` 按双签 ABI 解码。两版旧实现仅在启用费用时检查费率上限，零地址例外不适用于 #25。
- 三个版本的源码、ABI、回放和证明结论分开保留。#24 的 291 个断言位置及未证项仅作历史对照。
- #24 已移除 `approveReceipt`、`settleWithSigs`、旧签名域 DOMAIN_SEPARATOR、SETTLEMENT_TYPEHASH、结算 nonces 读写和 `AmountSettled`，不支持旧签名代交。旧入口无别名。`Settled.actor=2` 在 7b1eb5b 为 Negotiated，在 #24 与 #25 为 Contractor；事件主题相同也不可混用。两参入金保留选择器但收窄至接单前。客户端必须按完整签名区分入金重载，在加价前说明全部新 E 可立即结清。
- 订单键为 (chainId, 合约地址, orderId)。必须按部署与版本绑定 ABI、事件、签名及历史回放。旧订单仅在旧地址结束，不迁移订单、余额、签名或 nonce。旧版样例见 [历史 TypedData](../../EXAMPLES/settlement_typed_data.json)。历史回放见 [3c68703](../../TESTS/onchain/archive/3c68703/)。
- 新版须用独立部署地址。回退仅停止新订单路由，维持各已部署版本原有订单处理、监控、提款和索引。没有合约内回退或解锁途径。旧版以 MET.4 为条件的运营门槛缺少同义数据，须单独复核，不能以新事件代填。

## 11) 渐进路线图（信息性，不计入规范评审，未授予当前版本额外调用权限）
- T0（MVP）：状态机完整、Pull 结算、不变量与基础指标；
- T1：批量提现、事件驱动自动领取、最小代付（4337/2771）；
- T2：非常规代币适配层与白名单策略、跨域回退工具；
- T3：接口标准化与生态协作，保持“最小内置”。

## 12) 追溯矩阵

|转换|接口|事件|不变量|指标|
|---|---|---|---|---|
|E1|acceptOrder|Accepted|INV.11|MET.5|
|E2/E6/E7/E11/E15|cancelOrder|正额先 BalanceCredited，再 Cancelled|INV.3|GOV.1|
|E3|markReady|ReadyMarked|INV.11|MET.5|
|E4/E8/E12|settle|Settled|INV.1/14|MET.1、GOV.1|
|E9|timeoutSettle|Settled|INV.1/6/14|MET.1|
|E10|raiseDispute|DisputeRaised|INV.11|GOV.3|
|E13|timeoutForfeit|Forfeited|INV.6/8|GOV.4|
|E14|decreaseAmount|BalanceCredited、Cancelled|INV.3/4|GOV.1|
|SIA6/SIA7|depositEscrow（三参）、decreaseAmount|见 §3.1|INV.4/7/12|MET.3|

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
- 语义：当且仅当 `feeRecipient != 0 ∧ feeBps > 0` 时参与创建期只读校验；返回 `false`，创建入口应回滚。`feeBps ≤ 10_000` 的硬上限与手续费计算（INV.14）在正文。
- 治理入口（示例）：`setFeeValidator(validator)`，更新事件 `FeeValidatorUpdated(prev, next)`；更换仅影响新订单，不改变既有订单。
- 安全：只读、无状态变更；建议将 Gas 上限控制在合理范围（信息性）；错误命名可实现自定，但语义须可审计复现。
