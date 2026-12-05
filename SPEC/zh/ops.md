# NESP 规范：可观测性、有效性与对照

本文是 NESP 规范的组成部分，由 [白皮书](./whitepaper.md) 统领，与白皮书共同构成唯一规范性来源。
章节编号沿用白皮书第 7、10、11、15 章与附录 §16.2；文中其他章节编号与 R1–R4 均指白皮书，事件定义见 [api.md](./api.md) §6.2。
本文只依据链上事件与公开数据定义指标与判据，不改变合约语义。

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

（ForfeitPool 可观测性，信息性）
- MET.FP1 ForfeitPool 流入量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 聚合 `Σ(Forfeited.amount)`。
- MET.FP2 ForfeitPool 流出量（系统级，非订单维度去重）：窗口内按 `tokenAddr` 聚合 `Σ(ProtocolFeeWithdrawn.amount)`。
- MET.FP3 ForfeitPool 未提余额（outstanding，系统级，非订单维度去重）：`FP3 = FP1 累计 − FP2 累计`，需与链上 `forfeitBalance[tokenAddr]` 对照一致。

#### 计数与去重规则（口径约束）
- 每单仅一次：`OrderCreated/Accepted/ReadyMarked/DisputeRaised/Settled/AmountSettled/Forfeited/Cancelled`。

### 7.2 治理提款回退（信息性）
- 观测：订阅 `ProtocolFeeWithdrawn` 事件并对比 `forfeitBalance[tokenAddr]` 变动，若在预期窗口内无成功提款或出现失败重试，触发告警。
- 触发：当治理提款交易 `revert` 或 Gas 耗尽、或因 `to` 地址不可达导致失败时，进入回退流程。
- 步骤：
  1) 若因 `to` 地址问题：治理模块更换 `to` 地址后重试；
  2) 若因 `amount > forfeitBalance`：重算可用余额后重试；
  3) 按需分批提款以降低失败概率。
- 恢复：提款成功后，核对 `forfeitBalance` 的减少量与事件中 `amount` 一致；更新外部台账/治理参考号以完成闭环。
- `BalanceCredited`：按 `kind ∈ {Payout, Refund, Fee}` 去重——每单每种 kind 至多 1 次（因此每单最多 3 次：一次给卖方 Payout，一次给买方 Refund，一次手续费 Fee；`kind=Fee` 金额为 0 时可不发事件）。
- 可重复事件（订单维度）：
  - `EscrowDeposited`（允许多次充值或第三方赠与）
  - `BalanceWithdrawn`（余额领取可多次提取）
  - `DueExtended`、`ReviewExtended`（窗口仅允许单调延长，重复记录前后值轨迹）
 - 系统级事件（非订单维度）：
   - `ProtocolFeeWithdrawn`（治理提款），不计入订单维度的计数与去重。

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

## 15. 运行与对照的变更卡绑定（CHG 必须项）

- Effective-Params：`{ W, θ, β, τ, f, version, updated_at }`
- Baseline-Data：`{ source, fields_map, window=W, version }`
- SLO-Runbook：`{ thresholds_ref, runbook_uri, rollback_steps, contacts }`

## 附录

### 16.2 指标与事件口径表（简）
- 事件：`OrderCreated/EscrowDeposited/Accepted/DisputeRaised/Settled/AmountSettled/Forfeited/Cancelled/Balance{Credited(kind=Fee 含在内),Withdrawn}/ProtocolFeeWithdrawn`。
