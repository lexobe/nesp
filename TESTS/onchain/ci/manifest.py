#!/usr/bin/env python3
"""Bytecode manifest of a build, for the CI artifact and the testnet deploy check.

    python3 TESTS/onchain/ci/manifest.py OUT.json [--compare OTHER.json]

Reads out/ after forge build. For each contract the deploy script or the journey creates it records the size and the
sha256 of the decoded creation code and runtime code (deployedBytecode.object as bytes, not as hex text), the immutable
ranges, and the sha256 of the runtime with those ranges zeroed, which is what a deployed contract is compared on: the
deployed runtime differs from the artifact only inside its immutables. --compare exits 1 when any hash differs from another
manifest (a rebuild of the same commit must reproduce the CI build byte for byte).
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
TARGETS = {
    "NESPCore": "NESPCore.sol/NESPCore.json",
    "MockERC20": "MockERC20.sol/MockERC20.json",
    "AlwaysYesValidator": "AlwaysYesValidator.sol/AlwaysYesValidator.json",
    "MockERC1271Wallet": "MockERC1271Wallet.sol/MockERC1271Wallet.json",
}


def decode(hexstr):
    return bytes.fromhex(hexstr[2:] if hexstr.startswith("0x") else hexstr)


def masked(code, refs):
    code = bytearray(code)
    for rs in refs.values():
        for r in rs:
            code[r["start"]:r["start"] + r["length"]] = bytes(r["length"])
    return bytes(code)


def build():
    out = {"commit": os.environ.get("GITHUB_SHA") or subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip(),
           "forge": subprocess.run(["forge", "--version"], capture_output=True, text=True).stdout.splitlines()[0:2],
           "hash": "sha256 of the decoded bytes", "contracts": {}}
    for name, rel in TARGETS.items():
        art = json.loads((REPO / "out" / rel).read_text())
        creation = decode(art["bytecode"]["object"])
        runtime = decode(art["deployedBytecode"]["object"])
        refs = art["deployedBytecode"].get("immutableReferences") or {}
        out["contracts"][name] = {
            "creation_size": len(creation), "creation_sha256": hashlib.sha256(creation).hexdigest(),
            "runtime_size": len(runtime), "runtime_sha256": hashlib.sha256(runtime).hexdigest(),
            "immutables": [{"id": k, "start": r["start"], "length": r["length"]} for k, rs in refs.items() for r in rs],
            "runtime_masked_sha256": hashlib.sha256(masked(runtime, refs)).hexdigest(),
            "compiler": (art.get("metadata") or {}).get("compiler", {}).get("version") if isinstance(art.get("metadata"), dict) else None,
        }
    return out


def main(argv):
    if not argv:
        print(__doc__.strip())
        return 2
    m = build()
    pathlib.Path(argv[0]).write_text(json.dumps(m, indent=2) + "\n")
    print(json.dumps({k: {"runtime_sha256": v["runtime_sha256"], "runtime_size": v["runtime_size"]} for k, v in m["contracts"].items()}, indent=2))
    if "--compare" in argv:
        other = json.loads(pathlib.Path(argv[argv.index("--compare") + 1]).read_text())
        bad = [n for n, c in m["contracts"].items()
               if any(c[k] != other["contracts"].get(n, {}).get(k) for k in ("creation_sha256", "runtime_sha256", "runtime_masked_sha256"))]
        if bad:
            print("bytecode differs from the compared manifest: " + ", ".join(bad), file=sys.stderr)
            return 1
        print("bytecode matches the compared manifest (%s)" % other.get("commit"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
