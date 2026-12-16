#!/usr/bin/env python3
"""Execute the actual Actions gate order with fake git/gh and a read-only local RPC.

No production pin is modified. Unknown fake commands fail closed; no signing
tool is available in this fixture.
"""
import argparse
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import testnet_ci
from acceptance_fixture import fixture as acceptance_fixture

A, B, OLD = "a" * 40, "b" * 40, "c" * 40
PREDECESSOR = "bs-202612120356-3c68703"
SCRIPT = pathlib.Path(__file__).with_name("workflow_gate.py")

FAKE_CLI = r'''
import base64,json,os,pathlib,sys
c=json.load(open(os.environ['MOCK_CONFIG']));a=sys.argv[1:];tool=pathlib.Path(sys.argv[0]).name
with open(os.environ['MOCK_TRACE'],'a') as f:f.write(json.dumps([tool]+a)+'\n')
def done(value=''):
 print(value if isinstance(value,str) else json.dumps(value));sys.exit(0)
def manifest(commit):return {'commit':commit,'contracts':{'NESPCore':dict(creation_sha256='1'*64,runtime_sha256=('3' if commit==c['old'] else '4')*64,runtime_masked_sha256='2'*64)}}
if tool=='git':
 if a==['rev-parse','HEAD']:done(c['main'])
 if a==['rev-parse','--is-shallow-repository']:done('false')
 if a==['rev-parse','FETCH_HEAD']:done(c['main'])
 if a[0]=='fetch':done()
 if a[:2]==['merge-base','--is-ancestor']:
  sys.exit(0 if (a[2]==c['old'] and c['old_trusted']) or (a[2]==c['pin'] and c['new_on_main']) else 1)
 if a[:2]==['cat-file','-e']:done()
 if a[0]=='show':done({'issue':25,'predecessor_run':c['predecessor'],'require_predecessor_success':True,'require_predecessor_workflow_success':True})
if tool=='gh':
 if a==['auth','setup-git']:done()
 if a[:2]==['run','list']:
  commit=a[a.index('--commit')+1];v=101 if commit==c['old'] and c['old_ci'] else 201 if commit==c['pin'] and c['new_ci'] else None
  done((str(v) if v else '') if '--jq' in a else ([{'databaseId':v}] if v else []))
 if a[:2]==['run','download']:
  p=pathlib.Path(a[a.index('-D')+1]);p.mkdir(parents=True,exist_ok=True);m=manifest(c['old'] if a[2]=='101' else c['pin'])
  if a[2]=='101' and c['old_manifest_bad']:m['contracts']['NESPCore']['runtime_sha256']='9'*64
  (p/'bytecode-manifest.json').write_text(json.dumps(m));done()
 if a[0]=='api':
  url=a[1]
  key=url.removeprefix('repos/lexobe/nesp/')
  if key in c.get('raw_api',{}):sys.stdout.buffer.write(base64.b64decode(c['raw_api'][key]));sys.exit(0)
  if key in c.get('api',{}):done(c['api'][key])
  if 'matching-refs' in url:done([{'ref':'refs/heads/testnet-state','object':{'sha':'d'*40}}])
  if 'contents/current.json' in url:done({'content':base64.b64encode(pathlib.Path(c['state']).read_bytes()).decode()})
  if '/actions/runs/' in url:
   rid=url.rsplit('/',1)[1]
   if rid=='900':done({'status':'completed','conclusion':'success'})
   commit=c['old'] if rid=='101' else c['pin'];done({'head_sha':commit,'head_branch':'main','event':'push','status':'completed','conclusion':'success'})
sys.stderr.write('unsupported fake command: '+repr([tool]+a));sys.exit(2)
'''


class RPC(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        values = {"eth_chainId": hex(84532), "eth_call": "0x0", "eth_getBlockByNumber": {"timestamp": "0x3e8", "number": "0x1"}}
        assert req["method"] in values, "no transaction methods allowed"
        raw = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": values[req["method"]]}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(raw)

    def log_message(self, *args):
        pass


class WorkflowOrder(unittest.TestCase):
    def test_workflow_executes_this_orchestrator_without_an_earlier_pin_precheck(self):
        workflow = (SCRIPT.parents[3] / '.github/workflows/testnet.yml').read_text()
        gate = workflow.split('\n  gate:', 1)[1].split('\n  deploy:', 1)[0]
        self.assertIn('python3 TESTS/onchain/ci/workflow_gate.py', gate)
        self.assertIn('set -euo pipefail', gate)
        self.assertNotIn('trusted_commit.sh', gate)
        self.assertNotIn('candidate_pin.py', gate)

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RPC)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def execute(self, active=True, pin=A, requested="", new_on_main=True, new_ci=True,
                old_trusted=True, old_ci=True, old_manifest_bad=False, resume_only=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp);bin_dir=root/'bin';bin_dir.mkdir()
            for name in ['git','gh']:
                p=bin_dir/name;p.write_text('#!'+sys.executable+'\n'+FAKE_CLI);p.chmod(0o755)
            manifest={'commit':OLD,'contracts':{'NESPCore':dict(creation_sha256='1'*64,runtime_sha256='3'*64,runtime_masked_sha256='2'*64)}}
            record={'commit':OLD,'ci_run':101,'runtime_sha256':'3'*64,'manifest':manifest,
                    'stage':'part-a' if active else 'done','status':'waiting' if active else 'done',
                    'contracts':{'core':'0x01','core2':'0x02'},'jobs':[{'actions_run':'https://github.com/lexobe/nesp/actions/runs/900'}]}
            api_map,raw_api={},{}
            if not active:
                import base64
                completed,_,api_map,archive=acceptance_fixture(PREDECESSOR,record)
                record=completed['runs'][PREDECESSOR]
                raw_api={'actions/artifacts/777/zip':base64.b64encode(archive).decode()}
            state=root/'original-state.json';state.write_text(json.dumps({'chain_id':84532,'active':PREDECESSOR if active else None,'runs':{PREDECESSOR:record}}));before=state.read_bytes()
            cfg=root/'config.json';cfg.write_text(json.dumps(dict(old=OLD,main=B,pin=pin,predecessor=PREDECESSOR,state=str(state),new_on_main=new_on_main,new_ci=new_ci,old_trusted=old_trusted,old_ci=old_ci,old_manifest_bad=old_manifest_bad,api=api_map,raw_api=raw_api)))
            trace=root/'trace.jsonl'
            env={'PATH':str(bin_dir)+':/usr/bin:/bin','HOME':str(pathlib.Path.home()),'RUNNER_TEMP':str(root/'runner'),
                 'GITHUB_REPOSITORY':'lexobe/nesp','MOCK_CONFIG':str(cfg),'MOCK_TRACE':str(trace),
                 'BASE_SEPOLIA_RPC_URL':'http://127.0.0.1:'+str(self.server.server_port),
                 'TESTNET_CANDIDATE_COMMIT':pin,'REQUESTED_CANDIDATE':requested,'RETRY':'false','FORCE_NEW':'false'}
            env['RESUME_RUN_ID'] = resume_only
            p=subprocess.run([sys.executable,str(SCRIPT)],env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(state.read_bytes(),before,'old state/address/funds records must not change')
            snapshot=root/'runner/gate-state/current.json'
            self.assertEqual(snapshot.read_bytes(),before)
            result=dict(x.split('=',1) for x in p.stdout.splitlines());calls=[json.loads(x) for x in trace.read_text().splitlines()]
            return p.returncode,result,calls

    def test_bad_new_pin_never_blocks_trusted_old_recovery(self):
        for kwargs in ({'new_on_main':False},{'new_ci':False},{'pin':''},{'requested':B}):
            with self.subTest(kwargs=kwargs):
                code,r,calls=self.execute(**kwargs)
                self.assertEqual((code,r['act'],r['code_ref'],r['ci_run']),(0,'true',OLD,'101'))
                read=next(i for i,c in enumerate(calls) if c[:2]==['gh','api'] and 'contents/current.json' in c[2])
                for i,c in enumerate(calls):
                    if c[:3]==['git','merge-base','--is-ancestor']:
                        self.assertGreater(i,read);self.assertEqual(c[3],OLD)
                    if c[:3]==['gh','run','list']:self.assertEqual(c[c.index('--commit')+1],OLD)

    def test_untrusted_or_mismatched_old_source_does_not_sign(self):
        for kwargs in ({'old_trusted':False},{'old_ci':False},{'old_manifest_bad':True}):
            code,r,_=self.execute(**kwargs)
            self.assertEqual((code,r['act'],r['code_ref']),(1,'false',''))
            self.assertIn('recovery:',r['reason'])

    def test_new_deployment_requires_its_own_valid_pin_and_source(self):
        for kwargs in ({'new_on_main':False},{'new_ci':False},{'pin':''},{'requested':B}):
            _,r,_=self.execute(active=False,**kwargs)
            self.assertEqual((r['act'],r['code_ref']),('false',''))
        code,r,calls=self.execute(active=False)
        self.assertEqual((code,r['act'],r['code_ref'],r['commit'],r['ci_run']),(0,'true',A,A,'201'))
        read=next(i for i,c in enumerate(calls) if c[:2]==['gh','api'] and 'contents/current.json' in c[2])
        self.assertTrue(all(i>read for i,c in enumerate(calls) if c[:3]==['git','merge-base','--is-ancestor']))

    def test_runner_rejects_wrong_checkout_before_reading_wallet_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=argparse.Namespace(state=tmp,run_id='new',commit=A,release_pin=A)
            with patch.object(testnet_ci,'sh',return_value=subprocess.CompletedProcess([],0,stdout=B+'\n')), \
                 patch.object(testnet_ci,'read_mnemonic',side_effect=AssertionError('must not load a wallet')):
                with self.assertRaises(SystemExit):testnet_ci.Runner(args)

    def test_stale_resume_only_never_turns_into_new_deployment_or_checks_new_pin(self):
        code,r,calls=self.execute(active=False,new_on_main=False,resume_only=PREDECESSOR)
        self.assertEqual((code,r['act'],r['code_ref']),(0,'false',''))
        self.assertIn('resume-only',r['reason'])
        self.assertFalse(any(c[:3]==['git','merge-base','--is-ancestor'] for c in calls))


if __name__=='__main__':unittest.main()
