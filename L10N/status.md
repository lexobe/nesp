# 翻译同步状态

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
