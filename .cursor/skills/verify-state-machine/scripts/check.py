#!/usr/bin/env python3
"""Check NESP state-machine properties against CONTRACTS/core/NESPCore.sol.

Runs the Foundry harness, then TLC on model/StateMachine.tla with constants
extracted from the source. Exit 0 is verdict=pass. Exit 1 is a property
failure. Exit 2 is a modeling or tooling error.
"""

from __future__ import annotations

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
    _, cancel = find_decl(src, "function", "cancelOrder")
    _, deposit = find_decl(src, "function", "_depositEscrow")
    _, settle = find_decl(src, "function", "_settle")
    _, forfeit = find_decl(src, "function", "timeoutForfeit")
    anchors = (
        assignment_count(src, "startTime") == 1
        and assignment_count(src, "readyAt") == 1
        and assignment_count(src, "disputeStart") == 1
    )
    return {
        "AcceptChecksInitialized": "OrderState.Initialized" in accept and "ErrInvalidState" in accept,
        "CancelClearsEscrow": "OrderState.Cancelled" in cancel and "order.escrow = 0" in cancel,
        "DepositBlocksTerminal": all(word in deposit for word in ("Settled", "Forfeited", "Cancelled", "Disputing"))
        and "ErrFrozen" in deposit,
        "SettleClearsEscrow": "order.escrow = 0" in settle,
        "ForfeitClearsEscrow": "OrderState.Forfeited" in forfeit and "order.escrow = 0" in forfeit,
        "AnchorsSingleAssignment": anchors,
    }


def main() -> None:
    try:
        flags = flags_from_source()
        results = SKILL / "results"
        results.mkdir(parents=True, exist_ok=True)
        forge_code, forge_text = run_forge(SKILL)
        (results / "forge.txt").write_text(forge_text)
        sys.stdout.write(forge_text)
        cfg = results / "StateMachine.cfg"
        write_cfg(
            cfg,
            flags,
            "Spec",
            ["TerminalFrozen", "TerminalEscrow", "AnchorsOnce", "KnownState"],
        )
        tlc_code, tlc_text = run_tlc(SKILL, MODEL, "StateMachine.tla", cfg, "tlc.txt")
        tlc = tlc_verdict(tlc_code, tlc_text)
        print(f"forge_exit={forge_code}")
        print(f"tlc={tlc}")
        if forge_code == 0 and tlc == "pass":
            print("verdict=pass")
            return
        print(
            "verdict=fail property. Read results/tlc.txt with the pstack /statechart skill "
            "when TLC is the failing half. Forge failures are traces in results/forge.txt. "
            "Do not edit the invariants to hide a counterexample.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
