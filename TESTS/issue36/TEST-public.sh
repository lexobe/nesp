#!/bin/bash
# TEST v36 only. The hosted workflow separately runs every v33 gate.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export GIT_ALLOW_PROTOCOL='' FOUNDRY_OFFLINE=true FOUNDRY_DISABLE_REMOTE_LOOKUPS=1 NO_COLOR=1
mkdir -p cache
r=$(mktemp -d "$PWD/cache/TEST-v36.XXXXXXXX")
echo "$r"
base=TESTS/issue36
forge fmt --check CONTRACTS/issue36/*.sol "$base"/*.sol
solc=$(command -v solc-0.8.24)
py="${Z3PY:-python3}"
forge build --offline --use "$solc" --out "$r/target" --cache-path "$r/build-cache" CONTRACTS/issue36/TESTNESP36.sol CONTRACTS/issue29/TESTFixedFeeValidator.sol >"$r/build.txt" 2>&1 || { tail -60 "$r/build.txt";exit 1; }
python3 -IB "$base/TESTExport36.py" "$r/target" "$r/build"
(cd "$r/build" && if command -v sha256sum >/dev/null; then sha256sum -c TEST-SHA256SUMS; else shasum -a 256 -c TEST-SHA256SUMS; fi)
"$py" -IB "$base/proof/TESTProof36.py" | tee "$r/proof.txt"
gen=$(mktemp -d "$base/TEST-generated.XXXXXXXX")
trap 'mv "$gen" "$r/derived"' EXIT
python3 -IB "$base/TESTReplay36.py" "$gen/replays"
match='TESTS/issue36/**/*.t.sol'
forge test --offline --use "$solc" --out "$r/out" --cache-path "$r/test-cache" --match-path "$match" --fuzz-runs 1024 --fuzz-seed 0x36 | tee "$r/forge.txt"
forge coverage --offline --use "$solc" --out "$r/covered" --cache-path "$r/cov-cache" --match-path "$match" --report summary --report lcov --report-file "$r/coverage.lcov" | tee "$r/coverage.txt"
python3 -IB - "$r" <<'PY'
from pathlib import Path
import sys,json,os,re,subprocess
from hashlib import sha256
assert __debug__
r=Path(sys.argv[1]);base=Path('TESTS/issue36')
m=json.loads((r/'build/TEST-manifest.json').read_bytes())
pins=json.loads((base/'TEST-build-pins.json').read_bytes())
assert m['version']==36 and set(m['contracts'])==set(pins)=={'TESTNESP36','TESTFixedFeeValidator'}
assert m['source']==os.environ.get('GITHUB_SHA',m['source'])
assert m['tree']==subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip()
assert (base/'TESTNESP36.abi.json').read_bytes()==(r/'build/TESTNESP36.abi.json').read_bytes()
for name,ref in pins.items():
    assert set(ref)=={'creation_sha256','runtime_sha256','abi_sha256'}
    assert ref=={k:m['contracts'][name][k] for k in ref}
    print('TEST v36',name,ref)
core=json.loads((r/'out/TESTNESP36.sol/TESTNESP36.json').read_bytes())
for kind,n in [('bytecode','creation'),('deployedBytecode','runtime')]:
    assert sha256(bytes.fromhex(core[kind]['object'][2:])).hexdigest()==pins['TESTNESP36'][n+'_sha256']
stats={}
for check in ['forge','coverage']:
    log=(r/(check+'.txt')).read_text()
    total,=re.findall(r'Ran \d+ test suites .*?: (\d+) tests passed, 0 failed, 0 skipped',log)
    assert int(total)>=73 and '[FAIL' not in log
    assert 'invariant_TESTSixOrdersAndIndependentBurnLegs() (runs: 256, calls: 3840, reverts: 0)' in log
    assert sum(int(x) for x in re.findall(r'Ran (\d+) tests? for TESTS/issue36/TEST-generated\.[^/]+/replays/',log))==51
    stats[check]=int(total)
    if check=='coverage':
        for src in ['issue33/TESTRules33','issue36/TESTNESP36']:
            row,=[line for line in log.splitlines() if 'CONTRACTS/'+src+'.sol ' in line]
            assert row.count('100.00%')==4,row
            stats[src]=row
(r/'TEST-summary.json').write_text(json.dumps(stats,indent=2)+'\n')
print('TEST v36 accepted locally',m['source'],stats)
PY
