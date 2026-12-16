#!/usr/bin/env python3
"""Check who may call each NESPCore entry, on the real bytecode."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from nesp_source import load_core  # noqa: E402
from skill_runner import CheckFailure, run_forge  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]


def main() -> None:
    try:
        src = load_core(ROOT)
        print(f"source_has_pause={'TRUE' if 'function pause' in src or 'function schedulePause' in src else 'FALSE'}")
        print(f"source_has_pending_governance={'TRUE' if 'pendingGovernance' in src else 'FALSE'}")
        results = SKILL / "results" / "issue25"
        results.mkdir(parents=True, exist_ok=True)
        code, text = run_forge(SKILL)
        (results / "forge.txt").write_text(text)
        sys.stdout.write(text)
        print(f"forge_exit={code}")
        if code == 0:
            print("verdict=pass")
            return
        print("verdict=fail property. Counterexample is results/issue25/forge.txt.", file=sys.stderr)
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
