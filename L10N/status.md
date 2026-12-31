# 翻译同步状态

## #6 术语同步（本机 #25，2026-12-15）

[中文规范副题](../SPEC/zh/spec-full.md)、[README](../README.md)、[英文白皮书](../SPEC/en/whitepaper.md)、[EIP 草案](../EIP-DRAFT/eip-nesp.md)和[中文讨论稿](../SPEC/zh/research/NESP_Magicians_Discussion.md)将 Trustless（无需信任）限定为订单结算不依赖第三方裁量。明确治理暂停、建单 feeValidator 与可提款捐赠池的边界。旧讨论稿保留在 7b1eb5b 的历史树。未改变协议名、权限、历史变更卡、博弈论通称或 CLAUDE.MD。

## #25 到期优先方案 B（2026-12-15）

- 中文源为 [完整规范](../SPEC/zh/spec-full.md)与[唯一权限表](../SPEC/commons/permissions-25.md)。相对 #24 第二版，更新中英文白皮书 §3、§4、§6.2、§7.1、§8.4，以及[共用状态图](../SPEC/commons/state-25.md)、示例与 ERC 草案。
- 新版取消核额、争议期卖方退出、降零归入取消、零额三终局和统一费率上限均已明确。保留旧 ABI 与零地址费率例外作为历史。原有错误编码、提款核验、治理、身份解析与指标差异未随本次调整。
- 本记录说明文档变更范围，不构成运行、证明或发布验收。

## #24 第二版（2026-12-14）

- 中文完整规范 §5、§7 与中英文白皮书 §2.8、§4.2–4.3、§12.1 已区分可选策略拒绝和 ERC-20 实收差异、ETH 调用成功和 ERC-20 合约余额差。保留原有义务及错误编码、ETH 合约内余额差核验两项差异，未声明实现完全符合。

- 中文源为 `SPEC/zh/spec-full.md` 与 `SPEC/zh/whitepaper.md`，基线 `7b1eb5b` 加本地工作树，尚未发布。
- 已同步 `SPEC/en/whitepaper.md` 的阶段权限、时限、金额、收款权、费率、退款、索引、版本隔离及旧指标边界。EIP 草案与中英文最小示例同步。旧 TypedData 只用于历史核对。
- #8 至 #20 变更卡按历史版本保留。中文完整规范、博弈说明、NESPAY 扩展和研究资料没有新增完整英文译本。此记录不代表整仓翻译或运行验收通过。

## 旧版同步记录（仅反映相应提交）

- zh source commit: main@6e9bc40（2025‑10‑23）
- en equivalence: false（白皮书未同步，需对齐以下章节改动）
  - 受影响章节：§2.6（feeRecipient/feeBps + 全局验证器）、§4.1（BPS 取整与守恒引用 §2.3）、§5.1（EIP‑712 Domain/消息字段命名）、§6.1（API 与 payload 锚点、setFeeValidator）、§6.2（事件最小集与 via 说明）、§6.3（主体解析与审计：4337 MUST/2771/签名 MAY）、§12.1（验证器约束 MUST/SHOULD）
  - 动作：更新 `SPEC/en/whitepaper.md` 以保持语义等价；完成后将本项改为 true 并记录对应 commit。
- nespay-spec: 已更新 `SPEC/zh/nespay-spec.md`（P1/P2 修正）；`SPEC/en` 暂无对应文件，后续需新增并对齐（待办）
- issue #4（代下单 `createOrderFor/createAndDepositFor`，2026‑12‑06，分支 feat/create-order-for）：
  - zh 已更新：白皮书 §2.6 HOW、§6.1、§6.2、§6.3、§7.1 计数规则、§12.2、§16.2；`spec-full.md` 资产/零值约定与 §7 API/事件；`game-theory.md` 参考最小集。
  - en 已同步上述 #4 条目（§6.1、§6.2、§6.3、§7.1、§12.2、§16.2）；en 白皮书没有 §2.6 HOW 步骤，故无对应项。
  - 上面列出的既有 en 差异不受本项影响，`en equivalence` 仍为 false。
- issue #4 §2 ERC‑1271 与 PR #2 合约修复（2026‑12‑06，同一分支）：
  - zh 已更新：白皮书 §3.2 SIA3（`ErrOrderNotFound`）、§5.1（签名校验：ERC‑1271/ECDSA）、§5.2、§5.3（充值入口 `nonReentrant`）、§6.1（`depositEscrow`、`settleWithSigs` 争议到期、`withdrawForfeit` 余额差）、§12.2；`spec-full.md` SIA3、§5、§7。
  - en 已同步白皮书上述条目（§3.2、§5.1、§5.2、§5.3、§6.1、§12.2）。en §6.1 的治理提款仍是旧名 `withdrawForfeitPool`，属于上面列出的既有差异，未在本项处理。
  - PR #2 的 evmbench 文档 `SPEC/zh/research/evmbench-mapping-mvp.md`（中文）随 PR #2 合并进入本分支（2026‑12‑08）；`SPEC/en` 对应镜像待同步（pending）。
- 时间窗溢出修复（2026‑12‑08，同一分支）：
  - zh 已更新：白皮书 §2.6 有界性、`spec-full.md` §2.1 有界性（截止时间按精确整数和计算，不得因存储位宽溢出、回滚或截断）。
  - en 已同步白皮书 §2.6 Finiteness。`spec-full.md` 没有 en 对应文件。
- issue #8 罚没去向选择与捐赠池（2026‑12‑08，分支 feat/donation-pool）：
  - zh 已更新：白皮书 Step 6、§2.6（`forfeitPolicy`）、§3.3 G.E13、§3.4、§4.3 INV.8、§5.3、§6.1（建单入口参数、`withdrawDonation`、`getOrder` 按 ABI 顺序列出、余额读接口）、§6.2（`ForfeitPolicySet`、`Forfeited`、`DonationWithdrawn`）、§7.1 GOV.4 与 MET.FP1–FP4、§8.2 CHG‑2026‑12‑08、§12、§16；`spec-full.md` 对应条目。
  - en 已同步白皮书上述条目（16ccb38）。en 原有的旧名 `withdrawForfeitPool`/`governanceProof` 设计随本项一并改为 `withdrawDonation`，上面“既有差异”中的这一条已消除。
- issue #9 两步制、移除代下单入口（2026‑12‑08，同一分支）：
  - zh 已更新：白皮书 §2.6 HOW 与罚没去向、§5.1、§5.3、§6.1（删除 `createOrderFor/createAndDepositFor`）、§6.2（删除 `OrderCreatedFor`）、§6.3（买方即直接调用钱包）、新增 §6.4（外部登记方只读核对）、§7.1 计数规则、§8.2 CHG‑2026‑12‑08b、§12.2、§16.2；`spec-full.md` 资产、零值约定、罚没去向与 §7 API/事件；`game-theory.md` 参考最小集与事件。
  - en 已同步白皮书上述条目（§6.4 与 CHG‑2026‑12‑08b 为新增英文段落）。`spec-full.md`、`game-theory.md` 没有 en 对应文件。
  - 上方 issue #4 条目记录的是已退役的代下单入口，保留为历史。
- issue #11 罚没去向默认捐赠、接单前可改（2026‑12‑09，分支 feat/policy-setter）：
  - zh 已更新：白皮书 Step 6、§2.6（默认、修改、冻结、交易顺序边界与零值约定）、§2.6 HOW、§3.2 SIA4、§3.3 G.E1、§6.1（建单入口去掉参数、新增 `setForfeitPolicy`、`acceptOrder` 与 `getOrder` 读取语义）、§6.2 `ForfeitPolicySet`、§6.3 主体守卫入口、§6.4 不变字段与可变设置、§7.1 MET.FP1 与计数规则、§8.2 CHG‑2026‑12‑09、§12.1、§12.2、§16.1；`spec-full.md` Step 6、零值约定、罚没去向、SIA4、G.E1 与 §7 API/事件（97b6146）。
  - en 已同步白皮书上述条目（2c2d722），英文版没有 HOW 小节与主体守卫入口清单，SIA4 与主体约束写在 §3.2、§3.3。EIP 草案的术语条目同步。`spec-full.md`、`game-theory.md` 没有 en 对应文件；`game-theory.md` 只列事件名，无需修改。

- issue #20 先托管后选承包方（2026-12-10，feat/assign-contractor）：zh 白皮书的待选语义/SIA5/API/事件/外部只读口径/签名与资金信号/新部署验收已先更新，spec-full与game-theory相应补充；en白皮书及EIP草案已同步。现有仓库没有en spec-full/game-theory文件，不宣称补齐整篇历史翻译或整体en equivalence。

## TEST #29 · 本机差量

[中文候选](../SPEC/zh/issue29.md) · [English](../SPEC/en/issue29.md) · [状态图](../SPEC/commons/state-29.md)。仅新增独立候选，选择期和时长上限是未确认为正式原则的实现假设。#25 既有译文及历史验收不作改写。

## TEST v36 · 2026-12-31

[Chinese source](../SPEC/zh/issue36.md) and [English mirror](../SPEC/en/issue36.md) cover the same permissions, cutoffs and delivery outcomes. The [transition table](../SPEC/commons/state-36.md) and [checks](../TESTS/issue36/README.md) apply only to v36.
