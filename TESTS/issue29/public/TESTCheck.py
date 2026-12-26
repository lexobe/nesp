"""TEST read-only release gate. No wallet, broadcast, dispatch, or permission grant.

--manifest emits build identities locally. The default mode needs the merged
source and state checkouts, a clean complete Forge build, and read-only GitHub
access. The 307 pinned obligations and original rehearsal concern legacy #25.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "TESTS/onchain/ci"), str(ROOT / "TESTS/formal")]
import TESTBinding as binding
import TESTGet
import predecessor_acceptance
import prove_native

REPO = "lexobe/nesp"
PREVIOUS = "bs-202612170245-d70448d"
OLD_COMMIT = "d70448d7bc686694ac792989e4eaa1895b36c264"
TARGETS = {"TESTNESP29": "CONTRACTS/issue29", "TESTFixedFeeValidator": "CONTRACTS/issue29",
           "MockERC20": "CONTRACTS/mocks", "TESTReadChecks": "TESTS/issue29/public"}
CI_BUILD = "Build, tests, bytecode manifest"
CI_LOCAL = "Local chain journey and replay coverage"
MANIFEST = "TEST-issue29-manifest"


def require(ok, reason):
    if not ok:
        raise ValueError("TEST refused: " + reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def commit(value):
    require(re.fullmatch("[0-9a-f]{40}", value or "") and int(value, 16), "invalid commit")
    return value


def git(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", root, *args], timeout=30)


def get(path, binary=False):
    raw = TESTGet.fetch(path, binary)
    return raw if binary else json.loads(raw)


def abi_entries(items):
    # Forge and solc metadata order top-level entries differently and omit
    # different empty I/O lists. Preserve parameter order and all nonempty fields.
    return sorted(json.dumps({k: v for k, v in row.items() if not (k in ("inputs", "outputs") and v == [])},
                             sort_keys=True) for row in items)


def manifest(artifacts):
    source = commit(git(ROOT, "rev-parse", "HEAD").decode().strip())
    tree = commit(git(ROOT, "rev-parse", "HEAD^{tree}").decode().strip())
    data = {}
    for name, folder in TARGETS.items():
        raw = (Path(artifacts) / (name + ".sol") / (name + ".json")).read_bytes()
        art = json.loads(raw)
        abi = art["abi"]
        meta = art["metadata"]
        path = f"{folder}/{name}.sol"
        require(meta["settings"]["compilationTarget"] == {path: name}, name + " compilation target")
        require(meta["compiler"]["version"] == "0.8.24+commit.e11b9ed9", name + " compiler")
        require(abi and abi_entries(abi) == abi_entries(meta["output"]["abi"]), name + " ABI and metadata")
        creation = bytes.fromhex(art["bytecode"]["object"].removeprefix("0x"))
        runtime = bytes.fromhex(art["deployedBytecode"]["object"].removeprefix("0x"))
        require(creation and 0 < len(runtime) <= 24576, name + " bytecode sizes")
        data[name] = dict(path=path, artifact_sha256=sha(raw), creation_sha256=sha(creation),
                          runtime_sha256=sha(runtime), creation_size=len(creation), runtime_size=len(runtime),
                          abi_sha256=sha(json.dumps(abi, sort_keys=True, separators=(",", ":")).encode()),
                          abi=abi, immutables=art["deployedBytecode"].get("immutableReferences", {}))
    return dict(commit=source, tree=tree, contracts=data)


class Log(str):
    def read_text(self):
        return str(self)


def read_zip(asset, run):
    binding.bound_artifact(asset,run)
    require(asset["expired"] is False,"expired archive")
    ident=asset["id"]
    size=asset["size_in_bytes"]
    require(type(ident) is int and ident>0 and type(size) is int and 0<size<=100_000_000, "archive metadata")
    if 262144 < size <= TESTGet.SEGMENT*TESTGet.MAX_PARTS:
        raw=TESTGet.ranged(ident,size)
    else:
        raw=get(f"actions/artifacts/{ident}/zip", True)
    require(len(raw)==size and asset["digest"]=="sha256:"+sha(raw), "artifact digest mismatch")
    return raw


def archive(asset, run, member):
    raw=read_zip(asset,run)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = [x for x in z.infolist() if not x.is_dir()]
        require(len(files) == len(set(x.filename for x in files)) and
                sum(x.file_size for x in files) <= 300_000_000, "artifact inventory")
        require(z.testzip() is None, "invalid artifact CRC")
        # Never extract paths from a remote archive into the working tree.
        selected = [x for x in files if x.filename == member or
                    (member == "state/current.json" and x.filename.endswith("/" + member))]
        require(len(selected) == 1, "missing or ambiguous " + member)
        value = json.loads(z.read(selected[0]))
        if member == "TEST-manifest.json":
            require(len(files) == 1, "extra manifest files")
        if member == "result.json":
            name = asset["name"].removeprefix("formal-")
            for suffix in (".log", ".jsonl"):
                path = "out/smtchecker/" + name + suffix
                value[suffix] = Log(z.read(path).decode())
        return value


def successful(job, step):
    return any(x["name"] == step and x["conclusion"] == "success" for x in job["steps"])


def workflow(filename, event, source, context, required):
    query = f"actions/workflows/{filename}/runs?event={event}&head_sha={source}&per_page=100"
    listing=get(query)
    require(len(listing["workflow_runs"])==1, filename+" ambiguous run identity")
    ident=int(listing["workflow_runs"][0]["id"])
    run=binding.bound_run(filename,event,source,context,listing,get(f"actions/runs/{ident}"))
    base = f"actions/runs/{int(run['id'])}"
    jobs = get(base + "/jobs?filter=latest&per_page=100")
    binding.bound_jobs(filename,context,run,jobs,required)
    by_name = {j["name"]: j for j in jobs["jobs"]}
    require(len(by_name) == jobs["total_count"] == len(jobs["jobs"]) and set(required) <= by_name.keys(),
            filename + " job inventory")
    for name, steps in required.items():
        job = by_name[name]
        require(job["conclusion"] == "success" and job["run_attempt"] == run["run_attempt"]
                and all(successful(job, step) for step in steps), filename + " job " + name)
    raw = get(base + "/artifacts?per_page=100")
    assets = {x["name"]: x for x in raw["artifacts"]}
    require(len(assets) == raw["total_count"] == len(raw["artifacts"]), filename + " artifact inventory")
    for asset in assets.values():
        binding.bound_artifact(asset,run)
    return run, assets


def predecessor(state):
    revision = commit(git(state, "rev-parse", "HEAD").decode().strip())
    require(get("git/ref/heads/testnet-state")["object"]["sha"] == revision, "state checkout is stale")
    stored = git(state, "show", "HEAD:current.json")
    require(stored == (Path(state) / "current.json").read_bytes(), "state file differs from HEAD")
    current = json.loads(stored)
    old = current["runs"][PREVIOUS]
    require(current["active"] is None and current["chain_id"] == 84532 and str(old["issue"]) == "25"
            and old["commit"] == old["manifest"]["commit"] == OLD_COMMIT
            and old["runtime_sha256"] == old["manifest"]["contracts"]["NESPCore"]["runtime_sha256"],
            "active legacy work or wrong #25 identity")
    # Only the registered, comment-bound predecessor can pass. Do not infer
    # human authorship from a delegated AI review or from successful jobs.
    accepted = predecessor_acceptance.verify(current, PREVIOUS)
    require(accepted["deployment_commit"] == OLD_COMMIT and accepted["final_block"] == old["final"]["block"]
            and accepted["deployment_ci_run"] == int(old["ci_run"]), "#25 audit binding")
    return revision, accepted


def verify(artifacts, env=None):
    env = os.environ if env is None else env
    require(env["GITHUB_REPOSITORY"] == REPO and env["GITHUB_REF"] == "refs/heads/main", "main only")
    pin = commit(env["TEST29_PIN"])
    pr = int(env["TEST29_PR"])
    require(pr > 0 and pin == env["GITHUB_SHA"] == get("git/ref/heads/main")["object"]["sha"], "main pin")
    built = manifest(artifacts)
    require(built["commit"] == pin and not git(ROOT, "diff", "--no-ext-diff", "--name-only", "HEAD",
            "--", "CONTRACTS", "TESTS", ".github", "foundry.toml", "remappings.txt"), "checkout changed")
    pull = get(f"pulls/{pr}")
    require(pull["merged"] is True and pull["merge_commit_sha"] == pin and pull["base"]["ref"] == "main"
            and pull["head"]["repo"]["full_name"] == pull["base"]["repo"]["full_name"] == REPO,
            "not the merged same-repository PR")
    head = commit(pull["head"]["sha"])
    context=binding.merged_pr(pr,pull,get(f"git/ref/pull/{pr}/head"),get("git/commits/"+pin),pin,built["tree"])
    revision, previous = predecessor(env["TEST29_STATE"])
    checks = {CI_BUILD: ["Build", "Unit, fuzz, invariant, deploy-script and recorded on-chain replay tests",
                         "TEST Verify issue 29", "TEST Record issue 29 manifest"],
              CI_LOCAL: ["Journey parts a, b and c on anvil",
                         "Replay the recorded transactions under forge coverage (NESPCore must be 100%)"]}
    runs, digests = {}, {}

    def artifact(run, assets, key, member):
        asset = assets[key]
        data = archive(asset, run, member)
        digests[str(asset["id"])] = asset["digest"]
        return data

    for event, source in (("push", pin), ("pull_request", head)):
        run, assets = workflow("ci.yml", event, source, context, checks)
        runs[event] = run["id"]
        result = artifact(run, assets, MANIFEST, "TEST-manifest.json")
        tested = commit(result["commit"])
        require(result == dict(built, commit=tested), "build, ABI or tree mismatch")
        if event == "push":
            require(tested == pin, "main build commit")
        else:
            merge = get("git/commits/" + tested)
            binding.tested_commit(context,merge,tested)
            require(merge["tree"]["sha"] == built["tree"] and merge["parents"][-1]["sha"] == head,
                    "reviewed test merge tree")

    plan = prove_native.load()
    specs = prove_native.validate(plan)
    jobs = {"CHC " + name: ["Prove"] for name in specs}
    jobs["summary"] = ["Table"]
    run, assets = workflow("formal.yml", "pull_request", head, context, jobs)
    runs["formal"] = run["id"]
    require(set(assets) == {"formal-" + k for k in specs}, "formal inventory")
    count = 0
    for name, spec in specs.items():
        result = artifact(run, assets, "formal-" + name, "result.json")
        job = plan["contracts"][name]
        size = len(job["targets"])
        require(result["contract"] == name and result["commit"] == tested and result["exit"] == 0
                and result["timeout_ms"] == job["timeout_ms"] and result["at"] == ""
                and result["counts"] == f"proved={size} unproved=0 counterexamples=0 errors=0",
                name + " proof report")
        require(prove_native.audit(plan, spec, name, result[".log"], result[".jsonl"]) == 0, name + " receipts")
        count += size
    require(len(specs) == 31 and count == 307, "formal count")
    run, assets = workflow("testnet-rehearsal.yml", "pull_request", head, context,
                           {"rehearse": ["Rehearse gate, deploy, run, timelocks, replay, sweep"]})
    runs["rehearsal"] = run["id"]
    state = artifact(run, assets, "testnet-rehearsal", "state/current.json")
    require(state["active"] is None and state["chain_id"] == 84532 and len(state["runs"]) == 1, "rehearsal state")
    (record,) = state["runs"].values()
    require(record["stage"] == record["status"] == "done" and record["commit"] == record["manifest"]["commit"] == tested
            and record["replay"]["core"].count("100.00%") == 4, "legacy rehearsal")
    require(get("git/ref/heads/main")["object"]["sha"] == pin
            and get("git/ref/heads/testnet-state")["object"]["sha"] == revision, "refs moved during audit")
    require(len(set(runs.values()))==4,"workflow identity collision")
    return dict(passed=True, binding=context, source=pin, tree=built["tree"], test_merge=tested, pr=pr, head=head,
                state=revision, predecessor=previous, runs=runs, artifacts=digests,
                legacy_proofs=count, contracts=built["contracts"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=Path("out"))
    parser.add_argument("--manifest", action="store_true")
    opts = parser.parse_args()
    print(json.dumps((manifest if opts.manifest else verify)(opts.artifacts), sort_keys=True))
