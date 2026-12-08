#!/usr/bin/env python3
"""Check escrow conservation, pull payments, and the accepted M-2 ETH path."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from skill_runner import CheckFailure, run_forge  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]


def main() -> None:
    try:
        results = SKILL / "results"
        results.mkdir(parents=True, exist_ok=True)
        code, text = run_forge(SKILL)
        (results / "forge.txt").write_text(text)
        sys.stdout.write(text)
        print(f"forge_exit={code}")
        if code == 0:
            print("verdict=pass")
            return
        print(
            "verdict=fail property. The trace is results/forge.txt. "
            "test_receive_does_not_create_unaccounted_eth is audit M-2 (accepted, unfixed). "
            "test_withdrawForfeit_matches_token_delta is the SPEC/zh §12.1 balance-delta gap. "
            "Do not change CONTRACTS/ to hide either trace.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
