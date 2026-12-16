#!/usr/bin/env python3
"""Check escrow conservation, pull payments, forfeit isolation and extra assets (INV.8 after issue #8)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from skill_runner import CheckFailure, run_forge  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]


def main() -> None:
    try:
        results = SKILL / "results" / "issue25"
        results.mkdir(parents=True, exist_ok=True)
        code, text = run_forge(SKILL)
        (results / "forge.txt").write_text(text)
        sys.stdout.write(text)
        print(f"forge_exit={code}")
        if code == 0:
            print("verdict=pass")
            return
        print(
            "verdict=fail property. The trace is results/issue25/forge.txt. "
            "Do not change CONTRACTS/ or weaken an assertion to hide a trace.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
