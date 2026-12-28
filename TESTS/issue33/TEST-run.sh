#!/bin/bash
# TEST isolated correctness and model checks only.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
mkdir -p cache/issue33
r="$(mktemp -d "$PWD/cache/issue33/TEST-XXXXXXXX")"
echo "$r"
trap 'printf "%s\n" "$?" >"$r/exit"' EXIT
solc="$(command -v solc-0.8.24)"
py="${Z3PY:-python3}"
forge --version >"$r/toolchain"
"$solc" --version >>"$r/toolchain"
solc-0.8.31 --version >>"$r/toolchain"
z3 --version >>"$r/toolchain"
m=TESTS/issue33/matrix
python3 -IB "$m/TESTMatrix33.py" | tee "$r/matrix.txt"
python3 -IB "$m/TESTControls33.py" >"$r/controls.txt" 2>&1
forge fmt --check CONTRACTS/issue33/*.sol TESTS/issue33/*.sol "$m"/*.sol >"$r/format.txt"
forge build --offline --use "$solc" --out "$r/target" --cache-path "$r/target-cache" CONTRACTS/issue33/TESTNESP33.sol CONTRACTS/issue29/TESTFixedFeeValidator.sol CONTRACTS/mocks/MockERC20.sol >"$r/build.txt" 2>&1
forge test --offline --use "$solc" --out "$r/out" --cache-path "$r/cache" --fuzz-runs 1024 --fuzz-seed 0x33 >"$r/forge.txt" 2>&1
forge coverage --offline --use "$solc" --out "$r/covered" --cache-path "$r/coverage-cache" --match-path 'TESTS/issue33/**/*.t.sol' --report summary --report lcov --report-file "$r/coverage.lcov" >"$r/coverage.txt" 2>&1
"$py" -IB TESTS/issue33/proof/TESTProof33.py >"$r/proof.txt" 2>&1
proof="$(head -1 "$r/proof.txt")"
(
  cd "$proof"
  if command -v sha256sum >/dev/null; then
    sha256sum -c SHA256SUMS
  else
    shasum -a 256 -c SHA256SUMS
  fi
) >"$r/proof-verified.txt"
python3 -IB - "$r" "$proof" <<'PY'
import sys,re,json,hashlib
from pathlib import Path
d,p=map(Path,sys.argv[1:])
expected={'TESTNESP33':'c66aaff7ea9b238aa599b7d86f245c461fb5b02329d9333dc87b40481eb36cad','TESTFixedFeeValidator':'66c80e2dce8372b37b87005ed5009ea7db44cbfb254e9f97867525aee2668963'}
for name,h in expected.items():
    def artifact(root):return json.loads((d/root/(name+'.sol')/(name+'.json')).read_bytes())
    a,b=artifact('target'),artifact('out')
    for k in ('bytecode','deployedBytecode'):assert a[k]['object']==b[k]['object']
    assert a['abi']==b['abi'] and hashlib.sha256(bytes.fromhex(a['deployedBytecode']['object'][2:])).hexdigest()==h
s={}
for n,minimum in [('forge',410),('coverage',73)]:
    log=(d/(n+'.txt')).read_text()
    assert 'Missing dependencies' not in log and '[FAIL' not in log
    total,=re.findall(r'Ran \d+ test suites .*?: (\d+) tests passed, 0 failed, 0 skipped',log)
    assert int(total)>=minimum
    current=sum(int(cnt) for cnt in re.findall(r'Ran (\d+) tests? for TESTS/issue33/',log))
    assert current>=73 and 'invariant_TESTSixOrdersTwoDenominationsAndNative() (runs: 256, calls: 3840, reverts: 0)' in log
    s[n]=dict(total=int(total),issue33=current)
    if n=='coverage':
        for name in ('TESTNESP33','TESTRules33'):
            row,=[r for r in log.splitlines() if 'CONTRACTS/issue33/'+name+'.sol ' in r]
            assert row.count('100.00%')==4,row
            s[name]=row
report=json.loads((p/'summary.json').read_bytes())
assert report['failed']==report['unknown']==[] and report['queries']==118 and len(report['native']['safe'])==12
s['proof']=report
(d/'TEST-summary.json').write_text(json.dumps(s,indent=2)+'\n')
print(json.dumps(s))
PY
