#!/bin/bash
# TEST public verification only. No RPC calls, runner registration or signing.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export GIT_ALLOW_PROTOCOL='' FOUNDRY_OFFLINE=true FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 NO_COLOR=1
mkdir -p cache
work=$(mktemp -d "$PWD/cache/TEST-public.XXXXXXXX")
bash TESTS/issue33/TEST-run.sh | tee "$work/run.txt"
batch=$(head -1 "$work/run.txt")
test "$(cat "$batch/exit")" = 0
python3 -IB TESTS/issue33/TESTExport33.py "$batch/target" "$work/build"
python3 -IB - "$batch" "$work/build" <<'PY'
from pathlib import Path
from hashlib import sha256
import json, os, subprocess, sys

batch, build = map(Path, sys.argv[1:])
m = json.loads((build / "TEST-manifest.json").read_bytes())
s = json.loads((batch / "TEST-summary.json").read_bytes())
assert m["version"] == 33
assert m["source"] == os.environ.get("GITHUB_SHA", m["source"])
assert m["tree"] == subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()
pins = json.loads(Path("TESTS/issue33/TEST-build-pins.json").read_bytes())
assert set(m["contracts"]) == set(pins) == {"TESTNESP33", "TESTFixedFeeValidator", "MockERC20"}
for name, kinds in pins.items():
    assert set(kinds) == {"creation_sha256","runtime_sha256","abi_sha256"}
    assert kinds == {k: m["contracts"][name][k] for k in kinds}
    print("TEST", name, json.dumps(kinds, sort_keys=True))
assert s["forge"]["total"] >= 410 and s["forge"]["issue33"] >= 73
proof = s["proof"]
assert (proof["plannedProofs"],proof["plannedWitnesses"],proof["plannedControls"]) == (58,47,13)
assert proof["native"]["exit"] == 0 and proof["native"]["unknown"] == proof["native"]["violated"] == []
print("TEST v33 source", m["source"], "tree", m["tree"])
print("TEST manifest SHA256", sha256((build / "TEST-manifest.json").read_bytes()).hexdigest())
print("TEST separate symbolic checks and CHC", json.dumps(proof, sort_keys=True))
PY
cat "$batch/controls.txt"
