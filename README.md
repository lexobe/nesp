# TEST NESP v36 · Reference implementation

See the [v36 rules](SPEC/en/issue36.md), [contract](CONTRACTS/issue36/TESTNESP36.sol), [ABI and verification](TESTS/issue36/README.md) and [v33 history](SPEC/en/issue33.md). Verify the actual chain and version before use. This repository does not specify a live v36 address. The historical deployment script targets a different core.

## Earlier protocol documentation

<!-- 依据 SPEC/zh/spec-full.md @ #25。协议变更请先改中文规范。 -->
# NESP：A2A 无仲裁托管结算协议（No‑Arbitration Escrow Settlement Protocol）

**Trustless（无需信任）** 限于订单结算。既有订单按调用者、授权、金额、阶段和链上时间分配，结算不依赖第三方裁量。治理可经一天时间锁安排暂停或恢复，暂停只拦建单和入金（含加价）。治理配置的 `feeValidator` 只在创建有费订单时校验费参，不能追改旧单。治理可经 `withdrawDonation` 在本币捐赠池余额内提款，不能提取永久锁定款或改判订单。

**#25 本地候选，尚未发布。** 接单前任何人可注资。接单后买方显式加价，卖方即使尚未交付也可在有效期内结清全部新金额。卖方降价立即向买方退差额。只有买方能在验收期内发起争议。

普通取消统一调用 `cancelOrder(id, expectedE)` 核对当前金额，卖方在有效争议期内也可取消。卖方把正额降到零同样进入 Cancelled。原本为零的订单正常结清才计免费完成。两种建单的费率上限均为 10000 bps，含零地址费收方。

[唯一权限表](SPEC/commons/permissions-25.md) · [状态图](SPEC/commons/state-25.md) · [中文完整规范](SPEC/zh/spec-full.md) · [English whitepaper](SPEC/en/whitepaper.md) · [100 → 60 → 80 示例](EXAMPLES/zh/minimal-flow.md)

本仓库包含 NESP 白皮书（中文为唯一语义源）、英文镜像、EIP 草案、Solidity 参考实现与最小示例。English README can be added on request.

要点概览
- 规范（SSOT）：`SPEC/zh/whitepaper.md`（中文入口），`SPEC/zh/spec-full.md`（规范条款）
- 英文镜像：`SPEC/en/whitepaper.md`（保持语义等价）
- EIP 草案：`EIP-DRAFT/eip-nesp.md`（EIP‑1 风格，CC0）
- 参考实现：`CONTRACTS/`（核心合约与接口）
- 测试：`TESTS/`（Foundry 测试，已统一目录名）
- 示例：`EXAMPLES/zh/minimal-flow.md`、`EXAMPLES/en/minimal-flow.md`
- 仅供旧版历史核对的 TypedData：`EXAMPLES/settlement_typed_data.json`

目录结构（当前）
```
nesp/
├─ SPEC/
│  ├─ commons/                 # 权限表与状态图
│  ├─ zh/                      # 中文创作（SSOT）
│  │  ├─ whitepaper.md
│  │  ├─ spec-full.md
│  │  ├─ game-theory.md
│  │  ├─ nespay-spec.md
│  │  └─ research/
│  │     ├─ NESP_协议深度研究报告.md / .pdf
│  │     └─ NESP_Magicians_Discussion.md
│  └─ en/                      # 英文发布（镜像）
│     ├─ whitepaper.md
│     └─ research/NESP_Magicians_Discussion.md
├─ EIP-DRAFT/
│  └─ eip-nesp.md
├─ CONTRACTS/
│  ├─ core/                    # NESPCore 与 Types
│  ├─ interfaces/              # IFeeValidator / INESPEvents
│  └─ mocks/                   # 测试/示例 Mock
├─ TESTS/                      # Foundry 测试（已统一）
│  ├─ BaseTest.t.sol
│  └─ unit/*.t.sol
├─ EXAMPLES/
│  ├─ zh/minimal-flow.md
│  ├─ en/minimal-flow.md
│  └─ settlement_typed_data.json
├─ L10N/                       # 翻译映射/规则/状态
│  ├─ mapping.yml
│  ├─ status.md
│  └─ rules.md
├─ LICENSES/                   # 许可：CC0（文本）、MIT（代码）
│  ├─ CC0.txt
│  └─ MIT.txt
└─ 其它：`SECURITY.md`, `ROADMAP.md`, `.github/workflows/ci.yml`
```

环境与依赖
- 需要安装 Foundry（包含 `forge`/`anvil`/`cast`）。
- 校验安装：`forge --version && anvil --version && cast --version`
- 如命令不可用，请参考 Foundry 安装脚本：`curl -L https://foundry.paradigm.xyz | bash && foundryup`

快速开始
- 预览文档：打开 `SPEC/zh/whitepaper.md` 或 `SPEC/en/whitepaper.md`
- 构建合约：`forge build --offline --sizes`
- 本机状态机回归：`forge test --offline --match-contract RepricingMatrixTest -vv`
- 搜索规范锚点：`rg "E[0-9]+|INV\.[0-9]+|EVT\.|MET\.|GOV\." SPEC/zh`

测试目录已统一
- 原有同时存在 `test/` 与 `TESTS/` 的情况已合并为 `TESTS/`（大写，符合顶层目录命名约定）。
- Foundry 配置已更新为 `test = "TESTS"`，CI 仍可通过 `forge test` 自动发现用例。

贡献与双语流程
- 影响协议语义的改动：先改 `SPEC/zh`，再同步 `SPEC/en`；更新 `EIP-DRAFT/eip-nesp.md`；在 `L10N/status.md` 记录同步状态。
- 变更事件/状态/不变式：同时更新示例与测试覆盖（至少：按剩余额守恒、逐次退款、买方争议、收款权、超时优先级、Pull 提现幂等）。
- 提交信息简洁、命令式；PR 附带受影响的规范锚点（E.x/INV.x/EVT.x）。

许可与安全
- 文本内容（白皮书与 EIP）：CC0；代码：MIT。
- 不要提交任何密钥或敏感信息；当前文档无需环境变量。

参考
- 文件列表：`git ls-tree -r --name-only HEAD`
- CI：见 `.github/workflows/ci.yml`（构建与测试）
