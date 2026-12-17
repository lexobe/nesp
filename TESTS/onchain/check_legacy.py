#!/usr/bin/env python3
"""Check #20 originals and replay success slices through wallet payout."""
import hashlib
import json
import os
import sys
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BASE = "7b1eb5b4fe81ac5827c3a4df22448c778cc978c2"
ARCHIVE = ROOT / "TESTS/onchain/archive/3c68703"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    if not __debug__:
        sys.exit("Python assertions must be enabled")
    cache = ROOT / "cache"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="legacy-", dir=cache) as temp:
        work = Path(temp)
        archive = git(
            "archive",
            BASE,
            "CONTRACTS",
            "TESTS",
            "script",
            "foundry.toml",
            "remappings.txt",
        )
        subprocess.run(["tar", "-xf", "-", "-C", work], input=archive, check=True)
        (work / "lib").symlink_to(ROOT / "lib", target_is_directory=True)
        sources = (
            "CONTRACTS/core/NESPCore.sol",
            "CONTRACTS/core/Types.sol",
            "CONTRACTS/interfaces/INESPEvents.sol",
        )
        fingerprint = hashlib.sha256(
            b"".join((work / f).read_bytes() for f in sources)
        ).hexdigest()[:16]
        runs = work / "TESTS/onchain/runs"
        assert len(list(runs.glob("*.json"))) == 2
        for original in sorted(runs.glob("*.json")):
            raw = (ARCHIVE / original.name).read_bytes()
            assert raw == original.read_bytes(), original
            record = json.loads(raw)
            assert record["build"]["fingerprint"] == fingerprint
            assert record["count"] == len(record["steps"])
            keep = []
            for step in record["steps"]:
                item = json.loads(step)
                label = item["label"]
                if item["ok"] and not label.startswith(("probe", "w1-mode-")):
                    keep.append(step)
                if label == "w1-wallet-withdraw":
                    break
            else:
                raise ValueError("No legacy wallet payout")
            assert {"d1-settle", "w1-settle", "w1-wallet-withdraw"} <= {
                json.loads(x)["label"] for x in keep
            }
            print(
                original.name,
                hashlib.sha256(raw).hexdigest(),
                len(keep),
                "/",
                record["count"],
                flush=True,
            )
            record.update(
                steps=keep,
                count=len(keep),
                reverts=0,
                txs=sum(json.loads(x)["kind"] != "view" for x in keep),
            )
            # Only the temporary copy changes. Keep replay assertions intact.
            original.write_text(json.dumps(record))
        subprocess.run(
            [
                "forge",
                "test",
                "--offline",
                "--root",
                str(work),
                "-vv",
                "--match-test",
                "^test(_ReplayMatchesChain|_E12_SettleWithSigs_.*|"
                "_E12_Nonce_OnlyProposerConsumed|"
                "_ClientWallet_.*|_ContractorWallet_ActsThroughExecute|"
                "_BothPartiesWallets_.*|"
                "Fuzz_ClientWallet_Conservation)\\(",
            ],
            cwd=work,
            env={**os.environ, "NESP_REPLAY_FILE": ""},
            check=True,
        )


if __name__ == "__main__":
    main()
