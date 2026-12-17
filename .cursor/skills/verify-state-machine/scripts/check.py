#!/usr/bin/env python3
"""Check NESP state-machine properties against CONTRACTS/core/NESPCore.sol.

Runs the Foundry harness, then TLC on model/StateMachine.tla with constants
extracted from the source. Exit 0 is verdict=pass. Exit 1 is a property
failure. Exit 2 is a modeling or tooling error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from nesp_source import assignment_count, find_decl, load_core  # noqa: E402
from skill_runner import CheckFailure, run_forge, run_tlc, tlc_verdict, write_cfg  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
MODEL = SKILL / "model"


def flags_from_source() -> dict[str, bool]:
    src = load_core(ROOT)
    _, accept = find_decl(src, "function", "acceptOrder")
    cancel_header, cancel = find_decl(src, "function", "cancelOrder")
    _, refund = find_decl(src, "function", "_cancel")
    _, create = find_decl(src, "function", "_createOrder")
    deposits = {}
    for match in re.finditer(r"\bfunction\s+depositEscrow\s*\(", src):
        header, body = find_decl(src[match.start():], "function", "depositEscrow")
        deposits[header.count(",") + 1] = body
    if set(deposits) != {2, 3}:
        raise CheckFailure(2, "expected two distinct depositEscrow overloads")
    _, raised = find_decl(src, "function", "raiseDispute")
    _, reduce = find_decl(src, "function", "decreaseAmount")
    _, pay = find_decl(src, "function", "settle")
    _, settle = find_decl(src, "function", "_settle")
    _, forfeit = find_decl(src, "function", "timeoutForfeit")
    anchors = (
        assignment_count(src, "startTime") == 1
        and assignment_count(src, "readyAt") == 1
        and assignment_count(src, "disputeStart") == 1
    )
    return {
        "AcceptChecksInitialized": "OrderState.Initialized" in accept and "ErrInvalidState" in accept,
        "CancelClearsEscrow": "OrderState.Cancelled" in refund and "order.escrow = 0" in refund,
        "UnifiedCancellation": "_cancel(orderId, false)" in cancel and "_cancel(orderId, true)" in reduce
        and "_settle(" not in reduce and "BalanceKind.Refund" not in settle
        and "if (amount > 0)" in refund and refund.count("_credit(") == 1
        and 0 <= refund.find("BalanceKind.Refund") < refund.find("emit Cancelled(")
        and "viaDecrease" in refund and "OrderState.Disputing" in cancel,
        "FeeLimit": 0 <= create.find("if (feeBps > 10_000) revert ErrUnauthorized()")
        < create.find("if (feeRecipient != address(0)"),
        "DepositBlocksTerminal": "state != OrderState.Initialized" in deposits[2]
        and "ErrFrozen" in deposits[2] and "_checkAmountWindow(orderId)" in deposits[3],
        "ExplicitGrant": "msg.sender != order.client" in deposits[3]
        and "_granted[orderId] = true" in deposits[3] and "_granted" not in deposits[2]
        and "!_granted[orderId]" in pay,
        "ExpectedAmount": src.count("function cancelOrder(") == 1
        and "uint256 orderId, uint256 expectedE" in cancel_header
        and all("order.escrow != expectedE" in body and "ErrInvalidAmount" in body
                for body in (deposits[3], reduce, cancel))
        and "expectedE != order.escrow" in pay,
        "DropGrant": all("delete _granted[orderId]" in body for body in (refund, reduce, settle, forfeit)),
        "BuyerOnlyReviewDispute": "order.state != OrderState.Reviewing" in raised
        and "msg.sender != order.client" in raised,
        "SettleClearsEscrow": "order.escrow = 0" in settle,
        "ForfeitClearsEscrow": "OrderState.Forfeited" in forfeit and "order.escrow = 0" in forfeit,
        "AnchorsSingleAssignment": anchors,
    }


def main() -> None:
    try:
        if not (SKILL / "tools" / "tla2tools-1.7.4.jar").is_file():
            raise CheckFailure(2, "missing local tools/tla2tools-1.7.4.jar; offline run only")
        flags = flags_from_source()
        results = SKILL / "results" / "issue25"
        results.mkdir(parents=True, exist_ok=True)
        forge_code, forge_text = run_forge(SKILL)
        (results / "forge.txt").write_text(forge_text)
        sys.stdout.write(forge_text)
        cfg = results / "StateMachine.cfg"
        write_cfg(
            cfg,
            flags,
            "Spec",
            ["SourceMatches", "TerminalFrozen", "TerminalEscrow", "AnchorsOnce", "KnownState",
             "Conserved", "GrantedOnlyAfterIncrease", "CancellationRights", "OrderRights", "ExactTerminal"],
        )
        tlc_code, tlc_text = run_tlc(SKILL, MODEL, "StateMachine.tla", cfg, "issue25/tlc.txt")
        tlc = tlc_verdict(tlc_code, tlc_text)
        print(f"forge_exit={forge_code}")
        print(f"tlc={tlc}")
        if forge_code == 0 and tlc == "pass":
            print("verdict=pass")
            return
        print(
            "verdict=fail property. Read results/issue25/tlc.txt with the pstack /statechart skill "
            "when TLC is the failing half. Forge failures are traces in results/issue25/forge.txt. "
            "Do not edit the invariants to hide a counterexample.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
