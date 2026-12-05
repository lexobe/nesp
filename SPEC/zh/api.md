# NESP 规范：API 与事件

本文是 NESP 规范的组成部分，由 [白皮书](./whitepaper.md) 统领，与白皮书共同构成唯一规范性来源。
章节编号沿用白皮书第 6 章与附录 §16.6–§16.7；文中其他章节编号（如 §3.3、§5.1、§12.1、INV.x）均指白皮书。
白皮书的原则、状态机、不变量与签名口径对本文全部适用；本文的接口与事件不得与之冲突。

## 6. API 与事件（最小充分集）
（统一说明）错误命名在本章为“示例化”（如 `ErrXxx`），部署可采用等价错误名，但须保持语义、守卫与回滚路径一致。

（信息性）证据承诺为可选扩展（NESP‑EVC：Evidence Commitments）；可在应用层增加扩展接口与合约实现，内核不强制，且不纳入本规范评审。

### 6.1 函数（最小集）
- `createOrder(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps, clientAgent, contractorAgent, metadata)`：创建订单，固化资产/时间锚点与手续费参数（`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费；当二者均非零时，创建期 MUST 通过“唯一全局验证器”只读校验）。`clientAgent`、`contractorAgent`、`metadata` 为外部引用字段，均可留空，口径见 §6.4。
- `createAndDeposit(tokenAddr, contractor, dueSec, revSec, disSec, feeRecipient, feeBps, clientAgent, contractorAgent, metadata, amount)`（payable） ：创建并立即充值指定金额（ETH：`msg.value == amount`；ERC‑20：`SafeERC20.safeTransferFrom(subject, this, amount)`）。外部引用字段口径同 `createOrder`。
  - Failure（两入口共通）：
    - 当 `feeRecipient != 0 ∧ feeBps > 0` 时，如验证器地址未设置（零地址）或 `validate(...)` 返回 `false`，MUST `revert`（错误命名示例化）。
    - 当 `feeBps > 10_000`，MUST `revert`（建议错误名：`ErrFeeBpsTooHigh`）。
- `depositEscrow(orderId, amount)`（payable）：补充托管额，允许 client 或第三方赠与；入口遵守资产与冻结守卫。触发事件：`EscrowDeposited`。
- `acceptOrder(orderId)`：承接订单，需 `subject == contractor`，并设置 `startTime`。触发事件：`Accepted`。
- `markReady(orderId)`：卖方声明交付就绪，仅 `subject == contractor`，设置 `readyAt` 并启动评审窗口。触发事件：`ReadyMarked`。
- `approveReceipt(orderId)`：买方验证交付并触发结清（`subject == client`）。触发事件：`Settled(actor=Client)` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账；手续费按已固化 `feeRecipient, feeBps` 内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
- `timeoutSettle(orderId)`：在评审超时后由任意主体触发全额结清。触发事件：`Settled(actor=Timeout)` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账；手续费按已固化参数内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
- `raiseDispute(orderId)`：进入争议状态，`subject ∈ {client, contractor}`，记录 `disputeStart`。触发事件：`DisputeRaised`。
- `settleWithSigs(orderId, payload, sig1, sig2)`：争议期内按签名报文结清金额 A（守卫 `A ≤ escrow`）。触发事件：`AmountSettled` 与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（终态为 `Settled`）；手续费按已固化参数内联计算，费用计算遵循 `INV.14` 的 `floor` 规则。
  - 说明：`payload` 为 EIP‑712 TypedData（见 §5.1）；消息体至少包含 `{orderId, tokenAddr, amountToSeller(=A), proposer, acceptor, nonce, deadline}`，Domain 至少包含 `{chainId, verifyingContract}`；签名校验与防重放口径同 §5.1。
- `timeoutForfeit(orderId)`：争议超时由任意主体触发对称没收。触发事件：`Forfeited(orderId, tokenAddr, amount)`。
- `cancelOrder(orderId)`：根据守卫（G.E6/G.E7/G.E11）由 client 或 contractor 取消订单。触发事件：`Cancelled`，与后续 `BalanceCredited（kind=Refund）` 记账。
- `withdraw(tokenAddr)`：提取累计收益或退款（Pull 语义，`nonReentrant`）；成功时触发 `BalanceWithdrawn` 事件。
 - （治理接口）`withdrawForfeit(tokenAddr, to, amount)`：治理提款，将 ForfeitPool 中的罚没资产转出用于协议费用或经社区决议授权的其他用途。
   - Condition：`onlyGovernance`；`amount > 0`；`forfeitBalance[tokenAddr] ≥ amount`。
   - Subject：治理模块地址。
   - Effects：`forfeitBalance[tokenAddr] -= amount`；将资产转给 `to`；ETH 使用 `call{value:amount}`，ERC‑20 使用 `SafeERC20.safeTransfer`。
   - Failure：MUST `revert`（`ErrUnauthorized/ErrAmountZero/ErrInsufficientForfeit` 等）。上述错误命名为示例，实施可采用等价错误名，但语义与守卫必须一致。
- （治理接口）`setFeeValidator(validator)`：设置全局费用验证器地址（仅影响新创建订单）。
  - Condition：`onlyGovernance` 且 `validator != address(0)`。
  - Subject：治理模块地址。
  - Effects：更新全局验证器地址；对已存在订单无影响（仅影响新订单，不回溯）；验证器必须为只读合约（见 §12.1）。调用成功 MUST 触发事件 `FeeValidatorUpdated(prev, next)`。
  - Failure：MUST `revert`（`ErrUnauthorized/ErrZeroAddress` 等）。
- `getOrder(orderId) view`：只读查询并返回 `{client, contractor, tokenAddr, state, escrow, dueSec, revSec, disSec, startTime, readyAt, disputeStart, feeRecipient, feeBps}`。
- `withdrawableOf(tokenAddr, account) view`：读取聚合可提余额（涵盖 Payout/Refund/Fee），便于钱包等组件展示与核对。
- `extendDue(orderId, newDueSec)`：client 单调延长履约窗口。触发事件：`DueExtended`（记录 old/new）。
- `extendReview(orderId, newRevSec)`：contractor 单调延长评审窗口。触发事件：`ReviewExtended`（记录 old/new）。

（验证器错误语义与参考实现见附录 §16.7，信息性）

### 6.2 事件（最小字段）
- `OrderCreated(orderId, client, contractor, tokenAddr, dueSec, revSec, disSec, feeRecipient, feeBps, clientAgent, contractorAgent, metadata)`：订单建立时触发，固化角色、时间参数与手续费参数（`feeRecipient=address(0)` 或 `feeBps=0` 表示不计费）。事件的 `block.timestamp` 视为 `startTime` 候选锚点。`clientAgent`、`contractorAgent`、`metadata` 按调用时传入的原值记录，口径见 §6.4；该事件是这三个字段在链上的唯一记录。
- `EscrowDeposited(orderId, from, amount, newEscrow, via)`：托管额充值成功后触发，记录充值来源与调用通道；未启用受信路径时 `via = address(0)`。
- `Accepted(orderId, escrow)`：承接订单（进入 Executing）时触发，确认当前托管额；`block.timestamp` 可作为 `startTime` 实际值校验。
- `ReadyMarked(orderId, readyAt)`：卖方标记交付就绪时触发（进入 Reviewing），固化 `readyAt` 锚点。
- `DisputeRaised(orderId, by)`：进入争议状态时触发，记录争议发起方。
- `DueExtended(orderId, oldDueSec, newDueSec, actor)`：买方延长履约窗口时触发（单调增加，`actor == client`）。
- `ReviewExtended(orderId, oldRevSec, newRevSec, actor)`：卖方延长评审窗口时触发（单调增加，`actor == contractor`）。
- `Settled(orderId, amountToSeller, escrow, actor)`（`actor ∈ {Client, Timeout}`）：无争议或评审超时结清时触发；其中 `escrow` 指结清时刻的 E（订单变更前的托管额，用于计算 `Refund = escrow − amountToSeller`）；与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（`kind=Fee` 金额为 0 时可不发事件）。
- `AmountSettled(orderId, proposer, acceptor, amountToSeller, nonce)`：双方签名协商金额 A 后触发；与后续 `BalanceCredited（kind=Payout/Refund/Fee）` 记账（终态为 `Settled`）。
 - `AssetUnsupported(orderId, tokenAddr)`（可选）：适配层或预检流程判定资产不受支持且事务成功返回时触发；若主流程以 `ErrAssetUnsupported` 回滚则不发该事件。唯一性：同一 `orderId`/`tokenAddr` 在同一版本配置周期（见 [ops.md](./ops.md) §15）内最多发射一次，重复预检不得重复发射。
- `Forfeited(orderId, tokenAddr, amount)`：争议期超时被没收时触发；记录资产与没收金额（用于分资产对账与统计）。其中 `amount` 指没收时刻订单托管额（订单变更前的 E）。
- `Cancelled(orderId, cancelledBy)`（`cancelledBy ∈ {Client, Contractor}`）：订单被取消时触发；与后续 `BalanceCredited（kind=Refund）` 记账。
 - `BalanceCredited(orderId, to, tokenAddr, amount, kind)`（`kind ∈ {Payout, Refund, Fee}`）：结清/退款/手续费记账到可提余额时触发（`kind=Fee` 的金额为 0 时可不发事件）。
 - `BalanceWithdrawn(to, tokenAddr, amount)`：用户提现成功时触发。
 - `ProtocolFeeWithdrawn(tokenAddr, to, amount, actor)`：治理提款成功时触发；`actor` 为治理调用者。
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

（需主体守卫的入口与签名变体覆盖，信息性）
- 需主体守卫的入口（最小集）：`acceptOrder`（contractor）、`markReady`（contractor）、`approveReceipt`（client）、`raiseDispute`（client/contractor）、`extendDue`（client）、`extendReview`（contractor）、`cancelOrder`（client/contractor）。
- 签名路径：除已提供的 `settleWithSigs` 外，其余入口的签名变体为实现选项（MAY）；实现如提供签名版，MUST 满足 §5.1 的签名域与防重放口径，并记录 `via` 以便审计。

#### 审计建议（信息性）
- 可选工件：
  - 自定义错误签名：`ErrUnauthorized()`（或 `ErrUnauthorized(address caller, address via)`）。
  - 事件主题示例：`EscrowDeposited(uint256 orderId, address from, uint256 amount, uint256 newEscrow, address via)` 的主题 `keccak256` 值，供外部审计核对“未发事件”。

（治理接口调用来源说明，补充，不改变语义）
- 治理接口（如 `withdrawForfeit`）不适用转发/多跳；必须由治理主体地址直接调用（判定口径：`msg.sender == governance`；若治理主体为合约，任何以该合约地址为 `msg.sender` 的内部模块/代理/委托调用均视为直接调用）。

### 6.4 外部引用字段（不透明）
- 目的：让上层（身份层、市场编排层等）把自己的引用和订单一起记录在链上，供任何第三方在链下核对与统计；内核本身不理解这些引用。
- 字段：
  - `clientAgent`、`contractorAgent`：类型 `AgentRef { string agentRegistry; uint256 agentId; bytes auth; }`，分别对应买方与卖方的上层身份。
    - `agentRegistry`：身份注册表标识。指向 ERC‑8004 时 MUST 采用 `{namespace}:{chainId}:{identityRegistry}` 格式（例：`eip155:8453:0x742…`），并与 `agentId` 一起构成完整身份；单独的 `agentId` 不是全局唯一标识。
    - `agentId`：注册表内的身份编号（ERC‑8004 中即 NFT 的 `tokenId`）。
    - `auth`：身份持有者为本订单签发的授权证明，格式由上层规范定义。
    - 留空：`agentRegistry` 为空串表示该槽未填写；此时 `agentId` SHOULD 为 0，`auth` SHOULD 为空。
  - `metadata`：类型 `bytes`，上层业务引用（例如服务编号与服务内容哈希），编码与语义由上层规范定义；可为空。
- 内核义务（MUST）：
  - 不解析、不校验上述字段，包括不检查 `auth` 的有效性、不查询任何身份注册表。
  - 上述字段不得影响任何状态转换、守卫、金额计算、不变量或错误路径；字段内容任意（包括无效或伪造）时，订单行为与字段留空时完全一致。
  - 在 `OrderCreated` 中按原值完整记录上述字段。
- 存储：上述字段不写入订单存储，`getOrder` 的返回不变；链上记录以 `OrderCreated` 事件为准。读取方只需事件即可完成链下核对。
- 核对责任（信息性）：字段是否真实（例如 `auth` 是否确由身份持有者签发、指向的钱包是否与订单当事人一致）由读取方按上层规范在链下核对；内核不对其真实性作任何保证。伪造的字段只会在核对时被判无效，不会改变资金结果。
- 成本（信息性）：字段越长，创建订单的 gas 越高，由调用方承担。

## 附录：参考配置（信息性）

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
- 说明：本附录与白皮书 §2.6、本文 §6.1 的描述相对应，仅提供参考 ABI/治理入口/事件，不构成规范性要求。
- 接口占位：`interface IFeeValidator { function validate(address feeRecipient, uint16 feeBps) external view returns (bool ok); }`
- 语义：当且仅当 `feeRecipient != 0 ∧ feeBps > 0` 时参与创建期只读校验；若部署启用且返回 `false`，创建入口应回滚。`feeBps ≤ 10_000` 的硬上限仍在正文（INV.14 所在章节）。
- 治理入口（示例）：`setFeeValidator(validator)`，更新事件 `FeeValidatorUpdated(prev, next)`；更换仅影响新订单，不改变既有订单。
- 安全：只读、无状态变更；建议将 Gas 上限控制在合理范围（信息性）；错误命名可实现自定，但语义须可审计复现。
