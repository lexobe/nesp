#!/usr/bin/env python3
"""Check complementary timeout boundaries on NESPCore.

Foundry drives the real contract at each deadline. TLC checks the same
complement rule on constants extracted from the source. A missing dispute-window
check in settleWithSigs fails DisputeComplementary. Exit 1 keeps that finding.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from nesp_source import find_decl, load_core  # noqa: E402
from skill_runner import CheckFailure, run_forge, run_tlc, tlc_verdict, write_cfg  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
MODEL = SKILL / "model"


def widened(body: str) -> str:
    # bb824c0 adds each deadline in uint256 (uint256(order.readyAt) + uint256(order.revSec)) so
    # it cannot overflow uint48. The comparison is the same, so read the widened form as the plain one.
    return re.sub(r"uint256\(\s*order\.(\w+)\s*\)", r"order.\1", body)


def flags_from_source() -> dict[str, bool]:
    src = widened(load_core(ROOT))
    _, mark = find_decl(src, "function", "markReady")
    _, raised = find_decl(src, "function", "raiseDispute")
    _, cancel = find_decl(src, "function", "cancelOrder")
    _, approve = find_decl(src, "function", "approveReceipt")
    _, timeout = find_decl(src, "function", "timeoutSettle")
    _, settle = find_decl(src, "function", "settleWithSigs")
    _, forfeit = find_decl(src, "function", "timeoutForfeit")
    return {
        "MarkReadyRejectsAtDue": "startTime + order.dueSec" in mark and "ErrExpired" in mark,
        "RaiseExecutingRejectsAtDue": "startTime + order.dueSec" in raised and "ErrExpired" in raised,
        "ClientCancelAllowsAtDue": "block.timestamp < order.startTime + order.dueSec" in cancel,
        "ApproveRejectsAtReview": "readyAt + order.revSec" in approve and "ErrExpired" in approve,
        "RaiseReviewRejectsAtReview": "readyAt + order.revSec" in raised and "ErrExpired" in raised,
        "CancelReviewRejectsAtReview": "readyAt + order.revSec" in cancel and "ErrExpired" in cancel,
        "TimeoutSettleAllowsAtReview": "block.timestamp < order.readyAt + order.revSec" in timeout,
        "SettleRejectsAtDispute": "disputeStart" in settle and "disSec" in settle,
        "ForfeitAllowsAtDispute": "block.timestamp < order.disputeStart + order.disSec" in forfeit,
    }


def main() -> None:
    try:
        flags = flags_from_source()
        results = SKILL / "results"
        results.mkdir(parents=True, exist_ok=True)
        forge_code, forge_text = run_forge(SKILL)
        (results / "forge.txt").write_text(forge_text)
        sys.stdout.write(forge_text)
        failed = forge_code != 0
        for name, invariant in (
            ("due", "DueComplementary"),
            ("review", "ReviewComplementary"),
            ("dispute", "DisputeComplementary"),
        ):
            cfg = results / f"{name}.cfg"
            write_cfg(cfg, flags, "Spec", [invariant])
            code, text = run_tlc(SKILL, MODEL, "Timing.tla", cfg, f"tlc-{name}.txt")
            verdict = tlc_verdict(code, text)
            print(f"tlc {name}={verdict}")
            if verdict != "pass":
                failed = True
        print(f"forge_exit={forge_code}")
        if not failed:
            print("verdict=pass")
            return
        print(
            "verdict=fail property. Due and review logs are results/tlc-due.txt and "
            "results/tlc-review.txt. The dispute-window log is results/tlc-dispute.txt. "
            "Forge traces are results/forge.txt. Read each TLC log with the pstack "
            "/statechart skill. Do not weaken DisputeComplementary.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
