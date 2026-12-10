#!/usr/bin/env python3
"""Reproduce only the two documented focused queries; no deployment or wallet IO."""
import hashlib
import json
import os
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PAIRS = (("FocusPartyPermissionsSpec.sol", "SpecPartyPermissionsFocused"),
         ("FocusTimeoutConservationSpec.sol", "SpecLedgerTimeoutConservationFocused"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    expected = json.loads((HERE / "source-metadata.json").read_text())["sha256"]
    focus = {"TESTS/formal/" + name for name, _ in PAIRS}
    for name, sha in expected.items():
        if name not in focus:
            assert digest((ROOT / name).read_bytes()) == sha, "original proof input changed: " + name
    created = []
    try:
        for name, _ in PAIRS:
            target = ROOT / "TESTS/formal" / name
            assert not target.exists(), "refusing to overwrite " + str(target)
            data = (HERE / (name + ".txt")).read_bytes()
            assert digest(data) == expected["TESTS/formal/" + name]
            target.write_bytes(data)
            created.append((target, digest(data)))
        env = dict(os.environ, SMT_TIMEOUT_MS="600000", OUT_DIR="out/issue20-focused-reproduction")
        for _, contract in PAIRS:
            subprocess.run(["bash", "TESTS/formal/run-smtchecker.sh", contract], cwd=ROOT, env=env, check=True)
    finally:
        for target, sha in created:
            if target.exists() and digest(target.read_bytes()) == sha:
                target.unlink()


if __name__ == "__main__":
    main()
