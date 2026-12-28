#!/usr/bin/env python3
"""TEST #33. Offline proofs. A run is successful only as a complete, matched batch."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import time
import traceback

import z3

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SUPPORT = ROOT / 'TESTS/issue29/proof'
sys.path[:0] = [str(HERE), str(SUPPORT)]
import TESTModel33 as model
import TESTShell33 as shell

SOLC = shutil.which(os.getenv('SOLC', 'solc-0.8.31'))
Z3 = shutil.which(os.getenv('Z3', 'z3'))
TIMEOUT_MS = 120000
RULES = 'CONTRACTS/issue33/TESTRules33.sol'
CORE = 'CONTRACTS/issue33/TESTNESP33.sol'


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(f, obj):
    f.write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n')


def run(out):
    check(SOLC and Z3 and __debug__, 'Enable assertions and install solc-0.8.31 and Z3 4.13.3')
    version = sp.check_output([Z3, '--version'], text=True).strip()
    check(version.startswith('Z3 version 4.13.3 ') and z3.get_version_string() == '4.13.3', version)
    inputs = [ROOT / RULES, ROOT / CORE, *HERE.glob('TEST*.py'), *HERE.glob('*.sol.in'),
              *[SUPPORT / name for name in ['TESTAst29.py', 'TESTLedgerProof.py', 'TESTBinding29.py', 'TESTProve29.py']]]
    images = {f: f.read_bytes() for f in inputs}
    for f, data in images.items():
        (out / f.name).write_bytes(data)
    compile_cmd = [SOLC, '--combined-json', 'ast', '@openzeppelin/=lib/openzeppelin-contracts/', CORE]
    proc = sp.run(compile_cmd, cwd=ROOT, capture_output=True, timeout=60)
    (out / 'ast.json').write_bytes(proc.stdout)
    (out / 'solc.stderr').write_bytes(proc.stderr)
    proc.check_returncode()
    build = json.loads(proc.stdout)
    check(build['version'].startswith('0.8.31+commit.fd3a2265.'), build['version'])
    units = build['sources']
    src = {k: sha((ROOT / k).read_bytes()) for k in units}
    save(out / 'inputs.json', dict(compiler=build['version'], solc=sha(Path(SOLC).read_bytes()),
         z3=sha(Path(Z3).read_bytes()), cli=version, z3py=z3.get_full_version(), timeoutMs=TIMEOUT_MS,
         inputs={str(f.relative_to(ROOT)): sha(b) for f, b in images.items()}, compiled=src))
    fn = model.parse(units[RULES]['AST'])
    save(out / 'binding.json', shell.verify(units[CORE], images[ROOT / CORE], fn))
    plan = {}
    for name, query, expected in model.cases(fn):
        check(name not in plan and expected in ('sat', 'unsat'), name)
        solver = z3.Solver()
        solver.add(query)
        body = f'(set-option :timeout {TIMEOUT_MS})\n{solver.sexpr()}(check-sat)\n'
        if expected == 'sat':
            body += '(get-model)\n'
        f = out / (name + '.smt2')
        f.write_text(body)
        plan[name] = dict(expected=expected, sha256=sha(f.read_bytes()))
    check(set(plan) == model.EXPECTED, set(plan) ^ model.EXPECTED)
    check(all((entry['expected'] == 'sat') == name.startswith(('live-', 'control-'))
              for name, entry in plan.items()), 'wrong polarity')
    save(out / 'plan.json', plan)
    failed, unknown = [], []
    for name, spec in plan.items():
        raw = (out / (name + '.smt2')).read_bytes()
        check(sha(raw) == spec['sha256'], name)
        start = time.monotonic()
        try:
            r = sp.run([Z3, '-smt2', '-in'], input=raw, capture_output=True, timeout=TIMEOUT_MS/1000+10)
            code, stdout, stderr = r.returncode, r.stdout, r.stderr
        except sp.TimeoutExpired as exc:
            code, stdout, stderr = 'timeout', exc.stdout or b'', exc.stderr or b''
        (out / (name + '.stdout')).write_bytes(stdout)
        (out / (name + '.stderr')).write_bytes(stderr)
        lines = stdout.decode().splitlines()
        status = lines[0] if lines else 'empty'
        if code or stderr or b'(error' in stdout:
            failed.append(name)
        elif status == 'unknown':
            unknown.append(name)
        elif (status != spec['expected'] or (status == 'unsat' and lines != ['unsat'])
              or (status == 'sat' and b'define-fun' not in stdout)):
            failed.append(name)
        item = dict(name=name, **spec, status=status, exit=code, seconds=round(time.monotonic()-start, 4))
        print(name, status, item['seconds'], flush=True)
        with (out / 'results.jsonl').open('a') as log:
            print(json.dumps(item), file=log)
    chc = native(out, failed, unknown)
    check(all(f.read_bytes() == raw for f, raw in images.items())
          and all(sha((ROOT / k).read_bytes()) == v for k,v in src.items()), 'inputs changed')
    report = dict(queries=len(plan), outcomes='see results.jsonl for individual solver statuses',
                  plannedProofs=sum(v['expected']=='unsat' for v in plan.values()),
                  plannedWitnesses=sum(k.startswith('live-') for k in plan),
                  plannedControls=sum(k.startswith('control-') for k in plan),
                  native=chc, failed=failed, unknown=unknown)
    save(out / 'summary.json', report)
    print(report, flush=True)
    return 1 if failed else 3 if unknown else 0


def main():
    out = ROOT / 'cache/proof33' / (time.strftime('%Y%m%d-%H%M%S') + f'-{os.getpid()}')
    out.mkdir(parents=True, exist_ok=False)
    print(out, flush=True)
    rc = 1
    try:
        rc = run(out)
    except Exception:
        (out/'failure.txt').write_text(traceback.format_exc())
        raise
    finally:
        (out/'exit').write_text(f'{rc}\n')
        (out/'SHA256SUMS').write_text(''.join(f'{sha(f.read_bytes())}  {f.name}\n'
            for f in sorted(out.iterdir()) if f.is_file()))
    return rc


def native(out, failed, unknown):
    template = out/'TESTSafety33.sol.in'
    unit = out/'TESTSafety33.sol'
    shutil.copyfile(template,unit)
    sites = [n for n,line in enumerate(template.read_text().splitlines(),1) if line.strip().startswith('assert(')]
    check(len(sites)==12 and template.read_text().count('assert(')==12, 'native assertion inventory')
    rel = str(unit.relative_to(ROOT))
    args = ['--base-path','.', '--model-checker-contracts',rel+':TESTSafety33',
            '--model-checker-engine','chc','--model-checker-solvers','z3',
            '--model-checker-targets','assert','--model-checker-show-proved-safe',
            '--model-checker-show-unproved','--model-checker-show-unsupported',
            '--model-checker-timeout',str(TIMEOUT_MS),rel]
    save(out/'native-plan.json',dict(sites=sites,args=args,sha256=sha(template.read_bytes())))
    env = dict(os.environ,PATH=str(Path(Z3).parent)+os.pathsep+os.environ['PATH'])
    check(Path(shutil.which('z3',path=env['PATH'])).resolve()==Path(Z3).resolve(),'native solver path')
    begin=time.monotonic()
    proc=sp.run([SOLC]+args,cwd=ROOT,env=env,capture_output=True,timeout=TIMEOUT_MS/1000*len(sites)+30)
    (out/'native.stdout').write_bytes(proc.stdout)
    (out/'native.stderr').write_bytes(proc.stderr)
    log=(proc.stdout+proc.stderr).decode()
    pattern=r'CHC: Assertion violation (check is safe!|might happen here\.|happens here\.)[^\n]*\n\s*--> '+re.escape(rel)+r':(\d+):'
    hits=re.findall(pattern,log)
    safe=[int(n) for message,n in hits if 'safe' in message]
    undecided=[int(n) for message,n in hits if 'might' in message]
    violated=[int(n) for message,n in hits if 'happens' in message]
    if (proc.returncode or sorted(safe+undecided+violated)!=sites
        or len(hits)!=log.count('CHC: Assertion violation')
        or re.search('(?mi)^Error|unsupported|Uncaught|bad_alloc|interaction with the solver',log)
        or log.count('Warning:')!=len(undecided)+len(violated)):
        failed.append('native-log')
    failed.extend(f'native:{n}' for n in violated)
    unknown.extend(f'native:{n}' for n in undecided)
    return dict(safe=safe,unknown=undecided,violated=violated,exit=proc.returncode,seconds=round(time.monotonic()-begin,4))


if __name__ == '__main__':
    sys.exit(main())
