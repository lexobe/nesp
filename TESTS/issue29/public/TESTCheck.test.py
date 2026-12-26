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
                    "git/commits/" + MERGE: dict(tree=dict(sha=TREE), parents=[dict(sha=HEAD)]),
                    f"pulls/{PR}": dict(merged=True, merge_commit_sha=PIN,
                        head=dict(sha=HEAD, repo=dict(full_name=gate.REPO)),
                        base=dict(ref="main", repo=dict(full_name=gate.REPO)))}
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
                   path=".github/workflows/" + filename, head_repository=dict(full_name=gate.REPO),
                   head_branch="main", pull_requests=[dict(number=PR)])
        self.runs[n] = run
        self.api[q] = dict(workflow_runs=[run])
        items = [dict(name=k, conclusion="success", run_attempt=1, steps=[
                 dict(name=step, conclusion="success") for step in v]) for k, v in steps.items()]
        self.jobs[n] = items
        self.api[f"actions/runs/{n}/jobs?filter=latest&per_page=100"] = dict(jobs=items, total_count=len(items))

    def check(self, corrupt=False):
        for n, assets in self.files.items():
            items = []
            for i, (name, files) in enumerate(assets.items()):
                raw = bundle(files)
                key = n * 100 + i
                items.append(dict(id=key, name=name, expired=False, workflow_run=self.runs[n],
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
        self.runs[3]["pull_requests"] = []
        self.assertRaisesRegex(ValueError, "PR binding", self.check)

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


if __name__ == "__main__":
    unittest.main()
