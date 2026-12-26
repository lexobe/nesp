"""TEST release-gate fixtures only. No GitHub calls, keys, transactions or proof claims."""

import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import TESTCheck as gate
from acceptance_fixture import fixture

PIN, HEAD, TREE, MERGE, STATE = (x * 40 for x in "bacde")
PR = 123
BASE="6"*40
BEFORE="2026-12-26T06:00:00Z"
TESTED="2026-12-26T07:00:00Z"
MERGED="2026-12-26T08:00:00Z"
PUSH="2026-12-26T08:01:00Z"
BRANCH="TEST-local"
RID=gate.binding.RID
ENV = dict(GITHUB_SHA=PIN, GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=gate.REPO,
           TEST29_PIN=PIN, TEST29_PR=str(PR))


def bundle(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data if isinstance(data, str) else json.dumps(data))
    return buf.getvalue()


def formal_artifacts():
    plan = gate.prove_native.load()
    files = {}
    for name, path in gate.prove_native.validate(plan).items():
        job = plan["contracts"][name]
        logs, receipts = [], []
        for line, row in job["targets"].items():
            raw, full = next(iter(row["queries"].items()))
            logs.append(f"CHC: Assertion violation check is safe!\n --> {path}:{line}:1:")
            receipts.append(json.dumps(dict(contract=name, line=int(line), raw=raw, full=full,
                supplied=gate.prove_native.args(plan, name, "default"),
                used=gate.prove_native.args(plan, name, job["profile"]), code=0, stderr="", stdout="sat")))
        report = dict(contract=name, commit=MERGE, exit=0, timeout_ms=job["timeout_ms"], at="",
                      counts=f"proved={len(logs)} unproved=0 counterexamples=0 errors=0")
        files["formal-" + name] = {"result.json": report,
            f"out/smtchecker/{name}.log": "\n".join(logs),
            f"out/smtchecker/{name}.jsonl": "\n".join(receipts)}
    files["formal-SpecLocalTimeout"]["out/local-state-controls/result.json"] = {"negative": True}
    return files


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.formal = formal_artifacts()

    def setUp(self):
        # No external command may be used by the fixture, including on failure.
        forbidden = patch.object(gate.subprocess, "check_output", side_effect=AssertionError("not offline"))
        forbidden.start()
        self.addCleanup(forbidden.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(ENV, TEST29_STATE=tmp.name)
        prior = {"commit": gate.OLD_COMMIT, "manifest": {"commit": gate.OLD_COMMIT,
                 "contracts": {"NESPCore": {"runtime_sha256": "f"*64}}}, "runtime_sha256": "f"*64, "issue": "25"}
        self.current, _, self.old_api, archive = fixture(gate.PREVIOUS, prior)
        self.old_api["actions/artifacts/777/zip"] = archive
        (self.root / "current.json").write_text(json.dumps(self.current))
        self.api = {"git/ref/heads/main": {"object": {"sha": PIN}},
                    "git/ref/heads/testnet-state": {"object": {"sha": STATE}},
                    "git/commits/" + MERGE: dict(sha=MERGE,tree=dict(sha=TREE), parents=[dict(sha=BASE),dict(sha=HEAD)]),
                    "git/commits/" + PIN: dict(sha=PIN,tree=dict(sha=TREE), parents=[dict(sha=BASE),dict(sha=HEAD)]),
                    f"git/ref/pull/{PR}/head":dict(ref=f"refs/pull/{PR}/head",object=dict(type="commit",sha=HEAD)),
                    f"pulls/{PR}": dict(number=PR,merged=True,state="closed",created_at=BEFORE,merged_at=MERGED,merge_commit_sha=PIN,
                        head=dict(sha=HEAD,ref=BRANCH,repo=dict(id=RID,full_name=gate.REPO)),
                        base=dict(sha=BASE,ref="main",repo=dict(id=RID,full_name=gate.REPO)))}
        for obj, attr, handler in [(gate, "git", self.git), (gate, "get", self.get),
                (gate.predecessor_acceptance, "api", lambda path, binary=False: self.old_api[path])]:
            mock = patch.object(obj, attr, handler)
            mock.start()
            self.addCleanup(mock.stop)
        for name, folder in gate.TARGETS.items():
            abi = [dict(type="receive", stateMutability="payable")]
            data = dict(abi=abi, bytecode=dict(object="0x6000"), deployedBytecode=dict(object="0x00"),
                        metadata=dict(settings=dict(compilationTarget={f"{folder}/{name}.sol": name}),
                                      compiler=dict(version="0.8.24+commit.e11b9ed9"), output=dict(abi=abi)))
            path = self.root / (name + ".sol")
            path.mkdir()
            (path / (name + ".json")).write_text(json.dumps(data))
        m = gate.manifest(self.root)
        jobs = {gate.CI_BUILD: ["Build", "Unit, fuzz, invariant, deploy-script and recorded on-chain replay tests",
                                "TEST Verify issue 29", "TEST Record issue 29 manifest"],
                gate.CI_LOCAL: ["Journey parts a, b and c on anvil",
                                "Replay the recorded transactions under forge coverage (NESPCore must be 100%)"]}
        self.files = {1: {gate.MANIFEST: {"TEST-manifest.json": m}},
                      2: {gate.MANIFEST: {"TEST-manifest.json": dict(m, commit=MERGE)}},
                      3: copy.deepcopy(self.formal),
                      4: {"testnet-rehearsal": {"state/current.json": dict(chain_id=84532, active=None,
                          runs={"r":dict(stage="done", status="done", commit=MERGE, manifest=dict(commit=MERGE),
                                         replay=dict(core="100.00% " * 4))})}}}
        self.runs, self.jobs = {}, {}
        self.workflow(1, "ci.yml", jobs)
        self.workflow(2, "ci.yml", jobs)
        self.workflow(3, "formal.yml", {"CHC " + k[7:]: ["Prove"] for k in self.formal} | {"summary": ["Table"]})
        self.workflow(4, "testnet-rehearsal.yml",
                      {"rehearse": ["Rehearse gate, deploy, run, timelocks, replay, sweep"]})

    def git(self, path, *args):
        if args[0] == "diff":
            return b""
        if args[0] == "show":
            return json.dumps(self.current).encode()
        return (STATE if Path(path) == self.root else (PIN if args[1] == "HEAD" else TREE)).encode()

    def get(self, path, binary=False):
        return self.api[path]

    def workflow(self, n, filename, steps):
        event, source = ("push", PIN) if n == 1 else ("pull_request", HEAD)
        q = f"actions/workflows/{filename}/runs?event={event}&head_sha={source}&per_page=100"
        run = dict(id=n, head_sha=source, event=event, status="completed", conclusion="success", run_attempt=1,
                   path=".github/workflows/" + filename, head_repository=dict(id=RID,full_name=gate.REPO),
                   repository=dict(id=RID,full_name=gate.REPO),head_branch="main" if n==1 else BRANCH,
                   workflow_id=gate.binding.WORKFLOWS[filename],created_at=PUSH if n==1 else TESTED,
                   pull_requests=[] if n==1 else [dict(number=PR,
                     head=dict(sha=HEAD,ref=BRANCH,repo=dict(id=RID)),
                     base=dict(sha=BASE,ref="main",repo=dict(id=RID)))])
        self.runs[n] = run
        self.api[q] = dict(total_count=1,workflow_runs=[run])
        self.api[f"actions/runs/{n}"]=run
        items = [dict(name=k,id=i+1,status="completed",run_id=n,head_sha=source,head_branch=run["head_branch"],
                 started_at=run["created_at"],completed_at=run["created_at"],conclusion="success",run_attempt=1, steps=[
                 dict(name=step, conclusion="success") for step in v]) for i,(k, v) in enumerate(steps.items())]
        self.jobs[n] = items
        self.api[f"actions/runs/{n}/jobs?filter=latest&per_page=100"] = dict(jobs=items, total_count=len(items))

    def check(self, corrupt=False):
        for n, assets in self.files.items():
            items = []
            for i, (name, files) in enumerate(assets.items()):
                raw = bundle(files)
                key = n * 100 + i
                items.append(dict(id=key, name=name, size_in_bytes=len(raw), expired=False, workflow_run=dict(self.runs[n],repository_id=RID,head_repository_id=RID),
                                  digest="sha256:" + gate.sha(raw)))
                self.api[f"actions/artifacts/{key}/zip"] = raw + (b"!" if corrupt else b"")
            self.api[f"actions/runs/{n}/artifacts?per_page=100"] = dict(artifacts=items, total_count=len(items))
        return gate.verify(self.root, self.env)

    def test_complete(self):
        result = self.check()
        self.assertEqual(result["legacy_proofs"], 307)
        self.assertEqual(len(result["artifacts"]), 34)

    def test_unpinned(self):
        self.env["TEST29_PIN"] = HEAD
        self.assertRaisesRegex(ValueError, "main pin", self.check)

    def test_wrong_tree(self):
        self.api["git/commits/" + MERGE]["tree"]["sha"] = HEAD
        self.assertRaisesRegex(ValueError, "merge tree", self.check)

    def test_wrong_pr(self):
        self.runs[3]["pull_requests"][0]["number"] += 1
        self.assertRaisesRegex(ValueError, "PR binding", self.check)

    def test_closed_pr_without_mutable_links(self):
        for n in (2,3,4):
            self.runs[n]["pull_requests"]=[]
        self.assertEqual(self.check()["legacy_proofs"],307)

    def test_wrong_test_base(self):
        self.api["git/commits/"+MERGE]["parents"][0]["sha"]=HEAD
        self.assertRaisesRegex(ValueError,"merge tree",self.check)

    def test_swapped_main_parents(self):
        self.api["git/commits/"+PIN]["parents"].reverse()
        self.assertRaisesRegex(ValueError,"main parents",self.check)

    def test_missing_relation(self):
        del self.runs[4]["pull_requests"]
        self.assertRaisesRegex(ValueError,"PR binding",self.check)

    def test_pr_ref(self):
        self.api[f"git/ref/pull/{PR}/head"]["object"]["sha"]=MERGE
        self.assertRaisesRegex(ValueError,"PR ref",self.check)

    def test_wrong_rehearsal_revision(self):
        self.files[4]["testnet-rehearsal"]["state/current.json"]["runs"]["r"]["commit"]=HEAD
        self.assertRaisesRegex(ValueError,"legacy rehearsal",self.check)

    def test_wrong_formal_revision(self):
        self.files[3]["formal-SpecRepricing"]["result.json"]["commit"]=HEAD
        self.assertRaisesRegex(ValueError,"proof report",self.check)

    def test_ambiguous_run(self):
        listing=next(v for k,v in self.api.items() if k.startswith("actions/workflows/formal."))
        listing["workflow_runs"].append(dict(self.runs[3],id=33))
        listing["total_count"]=2
        self.assertRaisesRegex(ValueError,"ambiguous",self.check)

    def test_different_run_attempt(self):
        self.jobs[3][0]["run_attempt"] = 2
        self.assertRaisesRegex(ValueError, "formal.yml job", self.check)

    def test_predecessor_comment(self):
        self.old_api["issues/comments/999"]["body"] += "changed"
        self.assertRaisesRegex(ValueError, "attestation changed", self.check)

    def test_dirty_state(self):
        (self.root / "current.json").write_text("{}")
        self.assertRaisesRegex(ValueError, "state file", self.check)

    def test_skipped_job(self):
        self.jobs[2][0]["steps"][-2]["conclusion"] = "skipped"
        self.assertRaisesRegex(ValueError, "ci.yml job", self.check)

    def test_archive_digest(self):
        self.assertRaisesRegex(ValueError, "artifact digest", self.check, True)

    def test_wrong_abi(self):
        self.files[1][gate.MANIFEST]["TEST-manifest.json"]["contracts"]["TESTNESP29"]["abi"] = []
        self.assertRaisesRegex(ValueError, "ABI or tree", self.check)

    def test_changed_probe(self):
        path = self.root / "TESTReadChecks.sol/TESTReadChecks.json"
        art = json.loads(path.read_bytes())
        art["bytecode"]["object"] = "0x6001"
        path.write_text(json.dumps(art))
        self.assertRaisesRegex(ValueError, "ABI or tree", self.check)

    def test_missing_proof(self):
        self.files[3].pop("formal-SpecLedgerCancelOrder")
        self.assertRaisesRegex(ValueError, "formal inventory", self.check)

    def test_bad_receipt(self):
        self.files[3]["formal-SpecRepricing"]["out/smtchecker/SpecRepricing.jsonl"] = ""
        self.assertRaisesRegex(ValueError, "missing receipt", self.check)

    def test_incomplete_rehearsal(self):
        self.files[4]["testnet-rehearsal"]["state/current.json"]["runs"]["r"]["stage"] = "waiting"
        self.assertRaisesRegex(ValueError, "legacy rehearsal", self.check)


class Historical30(unittest.TestCase):
    """Public workflow metadata selected from the original pre- and post-merge GETs."""

    def setUp(self):
        raw=Path(__file__).with_name("TEST-PR30.json").read_bytes()
        self.assertEqual(gate.sha(raw),"247910a799238daa96b93a55da64815d76ae44f8de95d09f40187f58cf418510")
        self.doc=json.loads(raw)
        self.head="ecefd0bc829f879936678b16bc126712d0f471d0"
        self.base="d70448d7bc686694ac792989e4eaa1895b36c264"
        self.pin="2cd08077208238563b93bb58202763ff7ff33e43"
        self.tested="a128213b9d1e145d2cc67c173cfa866e1c631ad7"
        self.tree="66348330083f734f270ea3538cd6340f6558b513"

    def check(self):
        b=gate.binding
        ctx=b.merged_pr(30,self.doc["pull"],dict(ref="refs/pull/30/head",object=dict(type="commit",sha=self.head)),
                        self.doc["actual"],self.pin,self.tree)
        self.assertEqual(ctx["base"],self.base)
        b.tested_commit(ctx,self.doc["tested"],self.tested)
        identities={"ci.yml":(51919104956,2),"formal.yml":(51919104971,32),"testnet-rehearsal.yml":(51919105044,1)}
        self.assertEqual(set(self.doc["workflows"]),set(identities))
        for name,item in self.doc["workflows"].items():
            for when in ("before","after"):
                listed=item["before"] if when=="before" else item["listing"]
                run=b.bound_run(name,"pull_request",self.head,ctx,
                                dict(total_count=1,workflow_runs=[listed]),item[when])
                n=identities[name][1]
                self.assertEqual(identities[name][0],run["id"])
                b.bound_jobs(name,ctx,run,dict(jobs=item["jobs"],total_count=n),{x["name"] for x in item["jobs"]})
                for a in item["assets"]:
                    b.bound_artifact(a,run)

    def test_real_before_after(self):
        for w in self.doc["workflows"].values():
            self.assertEqual([x["number"] for x in w["before"]["pull_requests"]],[30])
            self.assertEqual(w["after"]["pull_requests"],[])
        self.check()

    def test_wrong_parent_and_tree(self):
        for key in ("tested","actual"):
            for field in ("parents","tree"):
                old=copy.deepcopy(self.doc)
                obj=self.doc[key]
                if field=="parents":
                    obj["parents"].reverse()
                else:
                    obj["tree"]["sha"]=self.head
                with self.assertRaises(ValueError):self.check()
                self.doc=old

    def test_conflicts_all_three_workflows(self):
        for key in self.doc["workflows"]:
            for column in ("listing","after"):
                for bad in (None, [dict(number=31)], [dict(number=30),dict(number=31)]):
                    row=self.doc["workflows"][key][column]
                    row["pull_requests"]=bad
                    with self.assertRaises(ValueError):self.check()
                    row["pull_requests"]=[]
            for bad in (dict(head_branch="another"),dict(event="push"),dict(head_sha=self.base),
                        dict(run_attempt=2),dict(id=456),dict(workflow_id=0),dict(created_at="2026-12-30T00:00:00Z"),
                        dict(head_repository=dict(id=1,full_name=gate.REPO))):
                item=self.doc["workflows"][key]
                old=item["after"]
                item["after"]=dict(old,**bad)
                with self.assertRaises(ValueError):self.check()
                item["after"]=old
            for row,bad in [(item["jobs"][0],dict(completed_at="2026-12-30T00:00:00Z")),
                            (item["jobs"][0],dict(head_sha=self.base)),
                            (item["jobs"][0],dict(run_id=0)),
                            (item["assets"][0]["workflow_run"],dict(repository_id=1)),
                            (item["assets"][0]["workflow_run"],dict(id=0))]:
                snapshot=copy.deepcopy(row)
                row.update(bad)
                with self.assertRaises(ValueError):self.check()
                row.update(snapshot)


if __name__ == "__main__":
    unittest.main()
