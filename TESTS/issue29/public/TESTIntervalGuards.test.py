"""TEST release interval controls. Synthetic GitHub reports and no external requests."""
from unittest.mock import patch
import unittest, json, io, zipfile
import TESTInterval as I

SRC="1"*40
STAGE=dict(source=SRC, run="TEST-interval", stage="b", anchor={}, roles={}, allocation={}, sent={},
           journey=dict(sequence=["x"],rows={"x":1},run="TEST-interval",build={},roles={},contracts={},rehearsal=False))


class TESTControls(unittest.TestCase):
    def setUp(self):
        obj=io.BytesIO()
        package=dict(primaryVerified=True,finalAcceptance=False,rehearsal=False,stage="b",chainId=84532,
                     stageDigest=I.E.digest(STAGE),source=SRC,primaryOrders=12,files={})
        package["files"]={n:I.A.sha(b"TEST") for n in ("TEST-forge.log","TEST-orders.json",
                      "TEST-replay.json","TEST-source-A.json","TEST-source-B.json")}
        record=json.dumps(package).encode()
        with zipfile.ZipFile(obj,"w") as z:
            z.writestr("TEST-freeze/TEST-early.json",record)
            z.writestr("TEST-stage-a.json",json.dumps(STAGE))
            for name in package["files"]:z.writestr("TEST-freeze/"+name,b"TEST")
        self.env=dict(TEST29_FROZEN_RUN="111",GITHUB_RUN_ID="222",TEST29_FROZEN_SHA=I.A.sha(record))
        self.raw=obj.getvalue()
        self.source=dict(id=111,head_sha=SRC,repository_id=1074535560,head_repository_id=1074535560,event="workflow_dispatch",path=".github/workflows/TEST-launch29.yml",
                         head_branch="main",conclusion="success",repository=dict(id=1074535560),
                         head_repository=dict(id=1074535560),run_attempt=1)
        self.jobs=[dict(name=j,conclusion=c,run_attempt=1) for j,c in
                   [("audit","success"),("check","success"),("journey","skipped"),("deploy","skipped")]]
        self.asset=dict(id=333,size_in_bytes=len(self.raw),name="TEST-29-audit",expired=False,workflow_run=self.source,
                        digest="sha256:"+I.A.sha(self.raw))

    def fetch(self,path,binary=False):
        if path=="actions/runs/111":return self.source
        if path.startswith("actions/runs/111/jobs?"):return dict(total_count=4,jobs=self.jobs)
        if path.startswith("actions/runs/111/artifacts?"):return dict(artifacts=[self.asset])
        if path=="actions/artifacts/333/zip" and binary:return self.raw
        self.fail(path)

    def verify(self):
        with patch.object(I.TESTCheck,"get",self.fetch):
            _,a=I.freeze_inputs(self.env,SRC)
            self.assertEqual(a,STAGE)
    def test_good_freeze(self):self.verify()
    def test_wrong_artifact(self):
        self.raw+=b"x"
        with self.assertRaises(ValueError):self.verify()
    def test_wrong_pin(self):
        self.env["TEST29_FROZEN_SHA"]="0"*64
        with self.assertRaises(ValueError):self.verify()
    def test_wrong_job(self):
        self.jobs[2]["conclusion"]="success"
        with self.assertRaises(ValueError):self.verify()
    def test_other_commit(self):
        self.source["head_sha"]="2"*40
        with self.assertRaises(ValueError):self.verify()
    def test_prefix(self):
        z=json.loads(json.dumps(STAGE))
        I.exact_prefix(STAGE,z)
        z["journey"]["rows"]["x"]=2
        with self.assertRaises(ValueError):I.exact_prefix(STAGE,z)
    def test_activity(self):
        self.assertIsNone(I.activity({}))
        payload='{"finalThrough":71,"throughBlock":70,"orders":[13]}'
        env=dict(TEST29_ACTIVITY=payload,TEST29_ACTIVITY_SHA=I.A.sha(payload.encode()))
        self.assertEqual(I.activity(env)["orders"],[13])
        env["TEST29_ACTIVITY"]=""
        with self.assertRaises(ValueError):I.activity(env)
        env["TEST29_ACTIVITY"]=payload+" "
        with self.assertRaises(ValueError):I.activity(env)


if __name__=="__main__":unittest.main()
