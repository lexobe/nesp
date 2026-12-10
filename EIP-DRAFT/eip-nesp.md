# ERC: No-Arbitration Escrow Settlement Protocol (NESP)

1. Preamble

- EIP: TBA  
- Title: ERC: No-Arbitration Escrow Settlement Protocol (NESP)  
- Author(s): TBA  
- Status: Draft  
- Type: Standards Track (ERC)  
- Category: ERC  
- Created: 2025-10-09  
- Requires: ERC-20, ERC-712, ERC-1271 (ERC-2771 / ERC-4337 optional)  
- Replaces: None  
- License: CC0-1.0

2. Abstract

This proposal standardises a trust-minimised escrow settlement protocol for agent-to-agent (A2A) transactions. Buyers deposit funds into a smart-contract escrow before delivery. Sellers accept, fulfil, and can request settlement. If both parties agree, the escrow is released in full. If a dispute occurs, the parties negotiate an amount off-chain and co-sign a settlement message; otherwise, the escrow is forfeited symmetrically after a fixed dispute window. The protocol enforces zero protocol fees (gas only), supports third-party gifting/top-ups, and emits auditable events for monitoring and service-level objectives (SLOs).

3. Motivation

Centralised escrow platforms introduce counterparty risk, custodial control, fees, and discretionary adjudication. Decentralised arbitration frameworks add governance complexity and require L1 social consensus. NESP provides a minimal on-chain core: escrow accounting, limited-time dispute resolution, and symmetric forfeiture.

4. Specification

4.1 Terminology & Roles

- Client: buyer funding the escrow.  
- Contractor: seller delivering the agreed work/goods.  
- Resolved Subject: the business-level caller resolved from a transaction (direct `msg.sender`; deployments MAY support `ERC2771` `_msgSender()` or `ERC4337` `userOp.sender`).  
- Escrow (E): total funds deposited for the order, denominated in ETH or an ERC-20 token.  
- Settlement Amount (A): amount released to contractor after settlement (`0 ≤ A ≤ E`).  
- Forfeit policy (`forfeitPolicy`): per order, `Donate` or `Lock`; it only decides where a timed-out dispute's escrow goes. Creation stores `Donate` (the creation entries take no policy argument); while the order is `Initialized`, only `client` may switch it either way with `setForfeitPolicy(orderId, policy)`, which moves no funds; `acceptOrder(orderId)` freezes the value current when it executes and checks no expected value. `ForfeitPolicySet` is emitted at creation and on every successful change.  
- DonationPool: per-asset logical account (`donationBalance`) holding the escrow of forfeited `Donate` orders. Funds stay in the contract and may only be withdrawn by the governance module via `withdrawDonation`, for protocol operations or uses approved by a community mandate.  
- Permanent lock: per-asset total (`lockedForfeitBalance`) of the escrow of forfeited `Lock` orders. It only grows; no entry point, governance included, can withdraw it, and it is not burned.  
- Creation: `createOrder` / `createAndDeposit` are the only creation entries; the order's `client` is `msg.sender`, the calling wallet (EOA or contract wallet). There is no on-behalf creation entry.  
- Pending contractor (#20): creation MAY name address(0) and still fund the order. Only client MAY call setContractor(orderId,newContractor) while Initialized, including replacing or clearing it; selected client is rejected. Only this field changes; ContractorSet records previous/new indexed addresses. acceptOrder requires the nonzero current wallet, then fixes it. No assignment round or new signature is added.
- States: Initialized, Executing, Reviewing, Disputing, Settled, Forfeited, Cancelled.  
- Timers: absolute anchors (startTime, readyAt, disputeStart) and configurable windows (D_due, D_rev, D_dis).

... (Trimmed for brevity; see SPEC/zh/whitepaper.md for normative details. License: LICENSES/CC0.txt)
