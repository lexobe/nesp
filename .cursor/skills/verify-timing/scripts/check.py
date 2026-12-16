#!/usr/bin/env python3
"""Check complementary timeout boundaries on NESPCore.

Foundry drives the real contract at each deadline. TLC checks the same
complement rule on constants extracted from the source. The buyer may still pay after a missed delivery.
Expired review and dispute windows allow only the corresponding timeout.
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
    _, timeout = find_decl(src, "function", "timeoutSettle")
    _, settle = find_decl(src, "function", "settle")
    _, forfeit = find_decl(src, "function", "timeoutForfeit")
    _, deadline = find_decl(src, "function", "_deadline")
    _, window = find_decl(src, "function", "_checkAmountWindow")
    _, due = find_decl(src, "function", "extendDue")
    _, review = find_decl(src, "function", "extendReview")
    _, decrease = find_decl(src, "function", "decreaseAmount")
    increases = [find_decl(src[m.start():], "function", "depositEscrow")[1]
                 for m in re.finditer(r"\bfunction\s+depositEscrow\s*\([^()]*,\s*uint256 expectedE,", src)]
    if len(increases) != 1:
        raise CheckFailure(2, "missing unique three-argument depositEscrow")
    guard = "_checkAmountWindow(orderId)"
    _, authorized = find_decl(src, "function", "contractorCanSettle")
    seller_window = (
        "st == OrderState.Reviewing || st == OrderState.Disputing" in cancel
        and 0 <= cancel.find(guard) < cancel.rfind("msg.sender != order.contractor")
        and "order.escrow != expectedE" in cancel
    )
    return {
        "MarkReadyBeforeDue": "block.timestamp >= order.startTime + order.dueSec" in mark and "ErrExpired" in mark,
        "RaiseOnlyInReview": "order.state != OrderState.Reviewing" in raised,
        "ClientCancelFromDue": "block.timestamp < order.startTime + order.dueSec" in cancel,
        "ClientPaysAfterDue": "if (!buyer || order.state != OrderState.Executing) " + guard in settle,
        "ReviewCancelBeforeDeadline": seller_window,
        "DisputeCancelBeforeDeadline": seller_window,
        "GrantPreserved": all("_granted" not in body for body in (mark, raised, due, review))
        and "_granted[orderId] && block.timestamp < _deadline(orderId)" in authorized,
        "TimeoutFromReview": "block.timestamp < order.readyAt + order.revSec" in timeout,
        "ForfeitFromDispute": "block.timestamp < order.disputeStart + order.disSec" in forfeit,
        "AmountWindows": all(guard in body for body in (raised, settle, decrease, increases[0]))
        and "block.timestamp >= end" in window and "ErrExpired" in window and "_deadline(orderId)" in window
        and all(f"OrderState.{phase}) return order.{anchor} + order.{duration}" in deadline
                for phase, anchor, duration in (("Executing", "startTime", "dueSec"),
                                                ("Reviewing", "readyAt", "revSec"),
                                                ("Disputing", "disputeStart", "disSec"))),
        "ExtendDueGuard": guard in due and "newDueSec <= order.dueSec" in due
        and "msg.sender != order.client" in due and "order.state != OrderState.Executing" in due
        and "order.dueSec = newDueSec" in due and "order.startTime =" not in due,
        "ExtendReviewGuard": guard in review and "newRevSec <= order.revSec" in review
        and "msg.sender != order.contractor" in review
        and "order.state != OrderState.Executing && order.state != OrderState.Reviewing" in review
        and "order.revSec = newRevSec" in review and "order.readyAt =" not in review,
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
        failed = forge_code != 0
        for name, invariant in (
            ("due", "DueComplementary"),
            ("review", "ReviewComplementary"),
            ("dispute", "DisputeComplementary"),
            ("extensions", "ExtensionContinuity"),
        ):
            cfg = results / f"{name}.cfg"
            write_cfg(cfg, flags, "Spec", [invariant])
            code, text = run_tlc(SKILL, MODEL, "Timing.tla", cfg, f"issue25/tlc-{name}.txt")
            verdict = tlc_verdict(code, text)
            print(f"tlc {name}={verdict}")
            if verdict != "pass":
                failed = True
        print(f"forge_exit={forge_code}")
        if not failed:
            print("verdict=pass")
            return
        print(
            "verdict=fail property. Due and review logs are results/issue25/tlc-due.txt and "
            "results/issue25/tlc-review.txt. The dispute-window log is results/issue25/tlc-dispute.txt. "
            "Forge traces are results/issue25/forge.txt. Read each TLC log with the pstack "
            "/statechart skill. Also inspect tlc-extensions.txt for cross-stage traces.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
