#!/usr/bin/env bash
# TEST local-only replay. Use preinstalled tools and separate, already pinned libraries.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
export GIT_ALLOW_PROTOCOL='' GIT_CEILING_DIRECTORIES="$root" FOUNDRY_OFFLINE=true FOUNDRY_DISABLE_REMOTE_LOOKUPS=1
export FOUNDRY_SOLC="$(command -v solc-0.8.24)"
command -v solc-0.8.31 >/dev/null
forge --version | grep -Fx 'forge Version: 1.10.1'
"$FOUNDRY_SOLC" --version | grep -F '0.8.24+commit.e11b9ed9'
mkdir -p cache/issue29
run=$(mktemp -d "$root/cache/issue29/TEST-run.XXXXXXXX")
echo "$run"
app=$run/source
mkdir -p "$app/TESTS/unit" "$app/TESTS/formal/model25/permissions" "$app/lib" "$run/home"
export HOME="$run/home"
cp -R foundry.toml remappings.txt CONTRACTS "$app/"
cp -R TESTS/issue29 TESTS/BaseTest.t.sol TESTS/helpers "$app/TESTS/"
cp TESTS/formal/model25/permissions/baseline.csv "$app/TESTS/issue29/TEST-25-baseline.csv"
for name in Issue25 RepricingAmounts RepricingMatrix Settlement DisputeExpiry ForfeitPolicy GovernancePause StateMachine WindowOverflow; do
    cp "TESTS/unit/$name.t.sol" "$app/TESTS/unit/"
done
for name in forge-std openzeppelin-contracts; do
    test -d "lib/$name/src" || test -d "lib/$name/contracts"
    cp -R "lib/$name" "$app/lib/"
done
cd "$app"
python3 -IB TESTS/issue29/03-逐格核对.py --write | tee "$run/table.log"
python3 -IB TESTS/issue29/05-独立反推.py | tee "$run/reverse.log"
python3 -IB TESTS/issue29/TESTMatrix29.py
forge build --offline --sizes >"$run/build.log" 2>&1
forge test --offline --match-path 'TESTS/issue29/*.t.sol' --fuzz-runs 1024 --fuzz-seed 0x29 -vv >"$run/flow.log" 2>&1
forge test --offline --match-path 'TESTS/unit/*.t.sol' -vv >"$run/legacy.log" 2>&1
forge coverage --offline --match-path 'TESTS/issue29/*.t.sol' --report summary --report lcov --report-file "$run/coverage.lcov" >"$run/coverage.log" 2>&1
python3 -IB TESTS/issue29/proof/TESTProve29.py >"$run/proof.log" 2>&1
python3 -IB - "$run" <<'PY'
import hashlib, json, re, sys
from pathlib import Path
r=Path(sys.argv[1])
for name,n in [('flow',56),('legacy',108),('coverage',56)]:
    log=(r/(name+'.log')).read_text()
    assert 'Missing dependencies' not in log
    cases=re.findall(r'^\[PASS\] (\w+)\(',log,re.M)
    assert len(cases)>=n and '0 failed, 0 skipped' in log and '[SKIP' not in log,(name,len(cases))
    print(name,len(cases))
    if name=='coverage':
        for file in ['TESTNESP29','TESTRules29','TESTFixedFeeValidator']:
            row,=[s for s in log.splitlines() if 'CONTRACTS/issue29/'+file+'.sol ' in s]
            print(row)
            assert row.count('100.00%')==4
proof,=Path('cache/issue29/proof').iterdir()
rows=[json.loads(s) for s in (proof/'receipts.jsonl').read_text().splitlines()]
assert len(rows)==45 and len({s['name'] for s in rows})==45 and all(s['status']==s['expected'] and s['exit']==0 for s in rows)
assert sum(s['status']=='unsat' for s in rows)==25
print('SMT 25 universal checks + 20 witnesses')
art=json.loads(Path('out/TESTNESP29.sol/TESTNESP29.json').read_bytes())
(r/'TEST-abi.json').write_text(json.dumps(art['abi'],indent=2)+'\n')
for field in ['bytecode','deployedBytecode']:
    body=bytes.fromhex(art[field]['object'].removeprefix('0x'))
    print(field,len(body),hashlib.sha256(body).hexdigest())
    if field=='deployedBytecode':assert len(body)<=24576
print('TEST verified',r)
PY
