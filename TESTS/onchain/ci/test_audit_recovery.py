#!/usr/bin/env python3
"""No signing: terminal refusal/restoration and actual queue recovery boundaries."""
import base64
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import predecessor_acceptance
import release_watch
from acceptance_fixture import fixture


class Recovery(unittest.TestCase):
    def test_stopped_wrong_thread_or_wrong_parent_refused_correct_resume_allowed(self):
        q={"hc_binary":"hc-fixture","terminal":"new-terminal","terminal_name":"resumed","coordinator":"coordinator",
           "terminal_workspace":"workspace","terminal_thread":"same-thread"}
        valid={"state":"live","name":"resumed","parent":"coordinator","cwd":"workspace","argv":["resume","same-thread"]}
        for field,bad in [("state","finished"),("parent","unrelated"),("argv",["resume","other-thread"])]:
            with patch.object(subprocess,"check_output",return_value=json.dumps({**valid,field:bad})):
                with self.assertRaisesRegex(RuntimeError,"identity changed"): release_watch.validate_terminal(q,{})
        with patch.object(subprocess,"check_output",return_value=json.dumps(valid)):
            release_watch.validate_terminal(q,{})

    def test_audit_only_yaml_cannot_reach_signing_jobs(self):
        text=pathlib.Path(__file__).resolve().parents[3].joinpath('.github/workflows/testnet.yml').read_text()
        gate=text.split('\n  gate:',1)[1].split('\n  deploy:',1)[0]
        self.assertIn("!(github.event_name == 'workflow_dispatch' &&",gate)
        for name in ('audit_run_id','audit_state_commit','audit_source_workflow'):
            self.assertIn("inputs."+name+" != ''",gate)
        self.assertIn('issues: read',gate)
        self.assertNotIn('issues: write',gate)
        deploy=text.split('\n  deploy:',1)[1].split('\n  report-deploy:',1)[0]
        run=text.split('\n  run:',1)[1].split('\n  report:',1)[0]
        self.assertIn("needs.gate.outputs.act == 'true'",deploy)
        self.assertIn("needs.gate.result == 'success'",run)
        audit=text.split('\n  audit-public:',1)[1]
        self.assertNotIn('environment:',audit)
        self.assertNotIn('secrets.',audit)
        self.assertIn('contents: read',audit)
        self.assertIn('final-public-audit',audit)

    def queue(self, accepted):
        roles={name:'0x'+str(i+1)*40 for i,name in enumerate(['gov','client','contractor','newgov','outsider','feeto'])}
        state,approval,api,raw=fixture(release_watch.PREDECESSOR,{'roles':roles,'runtime_sha256':'c'*64})
        approval['status']='accepted' if accepted else 'pending'
        api['contents/TESTS/onchain/ci/acceptances/'+release_watch.PREDECESSOR+'.json?ref='+'b'*40]={'content':base64.b64encode(json.dumps(approval).encode()).decode()}
        def read(path,binary=False):return raw if binary else api[path]
        def gh(path):
            if '/git/ref/heads/testnet-state' in path:return {'object':{'sha':'d'*40}}
            if '/contents/current.json?' in path:return {'content':base64.b64encode(json.dumps(state).encode()).decode()}
            if '/actions/workflows/testnet.yml/runs?' in path:return {'workflow_runs':[]}
            if path=='repos/lexobe/nesp/actions/runs/1':return {'head_sha':'a'*40,'conclusion':'success','event':'push','head_branch':'main'}
            raise AssertionError('unexpected external query '+path)
        def run(args,**kwargs):
            if args[:3]==['git','diff','--quiet']:return subprocess.CompletedProcess(args,0)
            self.assertEqual(args[:3],['gh','api','repos/lexobe/nesp/actions/variables/TESTNET_CANDIDATE_COMMIT'])
            return subprocess.CompletedProcess(args,0,stdout=json.dumps({'value':'a'*40}),stderr='')
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);q={'status':'queued','candidate_commit':'a'*40,'candidate_runtime_sha256':'b'*64,'ci_run':1,'review_url':'review',
                'worktree':str(root),'events':{k:{'status':'published','url':'https://example.invalid/evidence','wake_attempted':True} for k in ['issue20:blocked:predecessor-acceptance','issue20:blocked:pending-nonce']},'dispatches':{}}
            (root/'queue.json').write_text(json.dumps(q))
            # Accepted predecessor may proceed only as far as fresh read-only preflight.
            def rpc(calls):
                if calls[0][0]=='eth_chainId':return ['0x14a34',{'number':'0x1000','timestamp':'0x1000'}]
                return ['0x0','0x1']*6  # pending transaction blocks before any budget or workflow dispatch
            with patch.object(release_watch,'gh',side_effect=gh),patch.object(subprocess,'run',side_effect=run), \
                 patch.object(predecessor_acceptance,'api',side_effect=read),patch.object(release_watch.Audit,'rpc',side_effect=rpc), \
                 patch.object(subprocess,'check_output',return_value='a'*40+'\n'):
                release_watch.poll(root,lambda *args:None,{})
            after=json.loads((root/'queue.json').read_text())
            self.assertEqual(after['dispatches'],{})
            self.assertEqual(state['runs'][release_watch.PREDECESSOR]['jobs'][-1]['actions_run'],'https://github.com/lexobe/nesp/actions/runs/900')
            return after['last_check']['reason']

    def test_real_queue_requires_precise_acceptance_then_fresh_nonce_preflight(self):
        self.assertEqual(self.queue(False),'predecessor-final-acceptance-required')
        self.assertEqual(self.queue(True),'pending-nonce')


if __name__=='__main__':unittest.main()
