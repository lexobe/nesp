"""TEST keep separate receipt, read-only, and local-only coverage. No signer."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from TESTPreflight import both, zero_sender
from TESTFunds import PROVIDERS
from TESTTransport import require
from TESTJoint import verify_joint

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TARGETS=["TESTNESP29","TESTRules29","TESTFixedFeeValidator"]


def write(p,data):
    with p.open("x") as f:json.dump(data,f,indent=2)


def coverage(replay,out):
    out=out.resolve()
    cases={"receipts":"^test_TESTPublicReceipts$","zero":"^test_TESTReceiptsAndReads$",
           "zeroOnly":"^test_TESTZeroGuardOnly$",
           "future":"^test_TESTFarFutureTimestampRejectsBeforeLock$",
           "union":"^test_TEST(PublicReceipts|ReceiptsAndReads|ZeroGuardOnly|FarFutureTimestampRejectsBeforeLock)$"}
    rows={}
    sets={}
    with tempfile.TemporaryDirectory() as tmp:
        app=Path(tmp)
        for rel in ["CONTRACTS","lib","TESTS/issue29"]:
            shutil.copytree(ROOT/rel,app/rel,ignore=shutil.ignore_patterns(".git","__pycache__"))
        for name in ["remappings.txt","foundry.toml"]:
            shutil.copyfile(ROOT/name,app/name)
        shutil.copyfile(HERE/"TESTReadChecks.t.sol.in",app/"TESTS/issue29/public/TESTReadChecks.t.sol")
        (app/"out").mkdir()
        shutil.copyfile(replay,app/"out/TEST-replay.json")
        env=dict(PATH=os.environ["PATH"],HOME=tmp,FOUNDRY_OFFLINE="true",GIT_ALLOW_PROTOCOL="",
                 FOUNDRY_DISABLE_REMOTE_LOOKUPS="1",GIT_CEILING_DIRECTORIES=tmp,NESP_REPLAY_FILE="out/TEST-replay.json")
        for name,regex in cases.items():
            log=out/("TEST-"+name+".log")
            lcov=out/("TEST-"+name+".lcov")
            with log.open("x") as f:
                subprocess.run(["forge","coverage","--offline","--use",shutil.which("solc-0.8.24"),
                                "--match-test",regex[:-1]+r"\(\)$","--report","summary","--report","lcov",
                                "--report-file",str(lcov)],stdout=f,stderr=subprocess.STDOUT,
                                cwd=app,env=env,check=True)
            text=log.read_text()
            require(len(re.findall(r"^\[PASS\]",text,re.M))==(4 if name=="union" else 1),"missing proof case")
            rows[name]={}
            for target in TARGETS:
                row,=[x for x in text.splitlines() if f"CONTRACTS/issue29/{target}.sol " in x]
                rows[name][target]=row
            coverage_map={}
            for section in lcov.read_text().split("end_of_record"):
                path=re.search(r"^SF:(CONTRACTS/issue29/.+)$",section,re.M)
                if not path:continue
                for loc,hits in re.findall(r"^BRDA:(\d+,\d+,\d+),([0-9-]+)$",section,re.M):
                    key=path[1]+":"+loc
                    require(key not in coverage_map and (hits=="-" or hits.isdigit()),"duplicate or invalid LCOV key")
                    coverage_map[key]=hits!="-" and int(hits)>0
            require(coverage_map,"empty branch map")
            sets[name]=coverage_map
    keys=set(sets["receipts"])
    require(all(set(values)==keys for values in sets.values()),"different branch maps")
    for key in keys:
        require(sets["union"][key] == any(sets[k][key] for k in ("receipts","zero","future")),"union mismatch")
    require(all(row.count("100.00%")==4 for row in rows["union"].values()),"incomplete supplemental coverage")
    summary=dict(rows=rows,source={n:hashlib.sha256((ROOT/f"CONTRACTS/issue29/{n}.sol").read_bytes()).hexdigest()
                                 for n in TARGETS},branches=sets,missingFromReceipts=sorted(k for k in keys if not sets["receipts"][k]),
                 receiptOnlyPass=all(row.count("100.00%")==4 for row in rows["receipts"].values()))
    summary["joint"]=verify_joint(summary)
    write(out/"TEST-coverage.json",summary)
    return summary


def main():
    st=json.loads((Path(os.environ["TEST29_STATE"])/"TEST29/TEST-run.json").read_bytes())
    require(st["source"]==os.environ["GITHUB_SHA"] and st["stage"]=="audit","incomplete cycle")
    out=ROOT/"cache/TEST-audit29"
    out.mkdir(parents=True,exist_ok=False)
    public=out/"TEST-public-state.json"
    write(public,{k:st[k] for k in ("anchor","final","roles","sent","journey")})
    write(out/"TEST-pre-anchor-transfer.json",st["allocation"])
    audit=out/"TEST-evidence"
    env=dict(os.environ,TEST_RPC_A=PROVIDERS[0],TEST_RPC_B=PROVIDERS[1])
    subprocess.run([sys.executable,"-IB",str(HERE/"TESTAudit.py"),"--state",str(public),
                    "--source",st["source"],"--artifacts","out","--out",str(audit)],check=True,env=env)
    require(json.loads((audit/"TEST-audit.json").read_bytes())["publicPassed"] is True,"no public audit")
    results=both(lambda rpc:zero_sender(rpc,st["journey"]["contracts"]["core"],13,st["final"]["block"]))
    require(results[0]==results[1],"read disagreement")
    write(out/"TEST-zero-eth-call.json",dict(block=st["final"]["block"],selectors=results,transaction=False))
    results=coverage(audit/"TEST-replay.json",out)
    require(results["joint"]["passed"] is True, "joint gate")


if __name__=="__main__":main()
