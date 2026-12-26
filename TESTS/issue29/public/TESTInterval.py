"""TEST bind the public primary freeze, all appended activity and the full governance audit."""
import io
import json
import os
import re
import zipfile
import concurrent.futures
from pathlib import Path
from TESTEarly import A,require,number,cast
import TESTEarly as E
import TESTJointDelta as D
import TESTPreflight
import TESTFunds
import TESTCheck

def exact_reads(run,final,cut):
    # Replay every original read. Only primary global balances, pools, credits
    # and the next order counter move to their exact pre-external checkpoint.
    historical,now=hex(cut),final
    core=run.addr("core")
    globals_={cast("sig",sig) for sig in ("withdrawableOf(address,address)","nextOrderId()",
                "lockedForfeitBalance(address)","donationBalance(address)")}
    token_request=cast("calldata","balanceOf(address)",core)
    base=A.calls_for_state(run,now)
    staged=[]
    for label,(method,params),want in base:
        if method=="eth_getBalance":
            primary=params[0]==core
        else:
            require(method=="eth_call","unexpected audit query")
            call=params[0]
            primary=(call["to"]==core and call["data"][:10] in globals_) or (
                call["to"]==run.addr("token") and call["data"]==token_request)
        if primary:
            params=[*params[:-1],historical]
        staged.append((label,(method,params),want))
    require(len(staged)==len(base) and sum(p[-1]==historical for _,(_,p),_ in staged)==21,
            "unexpected global query count")
    return staged


def exact_prefix(a,z):
    j,f=a["journey"],z["journey"]
    require(f["sequence"][:len(j["sequence"])]==j["sequence"]
            and all(f["rows"][k]==v for k,v in j["rows"].items()),"stage a prefix changed")
    for key in ("run","roles","contracts","build","rehearsal"):
        require(j[key]==f[key],"run identity "+key)
    for key in ("source","run","anchor","roles","allocation"):
        require(a[key]==z[key],"journal identity "+key)
    require(all(z["sent"][k]==v for k,v in a["sent"].items()),"sent prefix changed")



def freeze_inputs(env, source):
    rid=env["TEST29_FROZEN_RUN"]
    require(re.fullmatch(r"[1-9][0-9]{0,18}",rid) and rid!=env["GITHUB_RUN_ID"],"freeze run reference")
    path=f"actions/runs/{rid}"
    run=TESTCheck.get(path)
    require(str(run["id"])==rid and run["head_sha"]==source and run["event"]=="workflow_dispatch"
            and run["path"].split("@")[0]==".github/workflows/TEST-launch29.yml"
            and run["head_branch"]=="main" and run["conclusion"]=="success"
            and run["repository"]["id"]==run["head_repository"]["id"]==1074535560,"freeze identity")
    jobs=TESTCheck.get(path+"/jobs?filter=latest&per_page=100")
    statuses={x["name"]:x["conclusion"] for x in jobs["jobs"] if x["run_attempt"]==run["run_attempt"]}
    require(jobs["total_count"]==len(jobs["jobs"])==4 and statuses==
            {"check":"success","audit":"success","deploy":"skipped","journey":"skipped"},"not a read-only freeze")
    artifacts=TESTCheck.get(path+"/artifacts?per_page=100")
    asset,=[a for a in artifacts["artifacts"] if a["name"]=="TEST-29-audit"]
    require(not asset["expired"] and str(asset["workflow_run"]["id"])==rid
            and asset["workflow_run"]["head_sha"]==source,"expired or unrelated freeze")
    raw=TESTCheck.read_zip(asset,run)
    require(len(raw)<100_000_000 and asset["digest"]=="sha256:"+A.sha(raw),"freeze ZIP")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(len(archive.namelist())==len(set(archive.namelist()))
                and sum(i.file_size for i in archive.infolist())<150_000_000,"duplicate or excessive files")
        require(archive.testzip() is None,"freeze CRC")
        blob=archive.read("TEST-freeze/TEST-early.json")
        require(A.sha(blob)==env["TEST29_FROZEN_SHA"],"unexpected freeze SHA")
        early=json.loads(blob)
        require(set(early["files"])=={"TEST-forge.log","TEST-orders.json","TEST-replay.json",
                    "TEST-source-A.json","TEST-source-B.json"},"missing freeze evidence")
        for name,want in early["files"].items():
            require(Path(name).name==name and A.sha(archive.read("TEST-freeze/"+name))==want,"freeze file")
        a=json.loads(archive.read("TEST-stage-a.json"))
    require(early["primaryVerified"] is True and early["finalAcceptance"] is False and not early["rehearsal"]
            and early["stageDigest"]==E.digest(a) and early["source"]==source and early["chainId"]==84532
            and early["primaryOrders"]==12 and early["stage"]=="b","invalid stage-a evidence")
    return early,a


def activity(env):
    payload=env.get("TEST29_ACTIVITY","")
    expected=env.get("TEST29_ACTIVITY_SHA","")
    if not payload:
        require(not expected,"missing activity")
        return None
    require(A.sha(payload.encode())==expected,"activity digest")
    report=json.loads(payload)
    require(isinstance(report,dict) and type(report["finalThrough"]) is int
            and report["finalThrough"]>=report["throughBlock"] and report["orders"],"activity range")
    return report


def examine(reader,run,public,a,first,book,secondary,early,z,activity_list,fetch):
    cut=early["frozen"]["height"]
    prefix=E.endpoint(reader,a,first,book,secondary,early["observed"]["height"])
    require(prefix["blocks"][early["observed"]["height"]]["hash"]==early["observed"]["hash"],
            "observation block changed")
    checksum=A.sha((json.dumps(prefix,indent=2,sort_keys=True)+"\n").encode())
    require(checksum==early["files"]["TEST-source-A.json"]==early["files"]["TEST-source-B.json"],
            "frozen prefix changed")
    if activity_list is not None:
        base=A.audit_endpoint(reader,public,run,lambda checked,tag:exact_reads(checked,tag,cut))
        delta=D.reconcile(reader,D.profile(),first,book,activity_list,early["frozen"],z["final"],fetch)
        next_id=delta["primary"]["nextId"]
    else:
        # No business after the freeze requires every original terminal query unchanged.
        base=A.audit_endpoint(reader,public,run)
        delta=D.verify_empty(reader,first.addr("core"),early["frozen"],z["final"],fetch)
        next_id=13
    return prefix,base,delta,next_id


def verify_public(coverage):
    env=os.environ
    source=env["GITHUB_SHA"]
    here=Path(__file__).resolve().parents[3]
    artifacts=here/"out"
    state=json.loads((Path(env["TEST29_STATE"])/"TEST29/TEST-run.json").read_bytes())
    gate=json.loads((Path(env["RUNNER_TEMP"])/"TEST-gate.json").read_bytes())
    require(gate["source"]==state["source"]==source and gate["passed"] is True,"build or gate")
    out=here/"cache/TEST-audit29"
    out.mkdir(parents=True,exist_ok=False)
    providers=TESTFunds.PROVIDERS
    require(len(set(providers))==2,"source count")
    if env["TEST29_STEP"]=="freeze":
        require(state["stage"]=="b" and not any(env.get(k) for k in
                ("TEST29_FROZEN_RUN","TEST29_FROZEN_SHA","TEST29_ACTIVITY","TEST29_ACTIVITY_SHA")),"freeze only")
        os.environ.pop("GH_TOKEN",None)
        a,b=TESTPreflight.both(lambda rpc:TESTFunds.verify_receipt(rpc,state["allocation"]["hash"],state["roles"]["gov"]["addr"]))
        require(a==b==state["allocation"],"supplement evidence")
        A.write(out/"TEST-stage-a.json",state)
        E.execute(state,source,artifacts,gate,out/"TEST-freeze",[A.Reader(u,False) for u in providers],False)
        return
    require(env["TEST29_STEP"]=="audit" and state["stage"]=="audit","unexpected final stage")
    early,a=freeze_inputs(env,source)
    os.environ.pop("GH_TOKEN",None)
    report=activity(env)
    require(state["final"]["block"]>early["stageEnd"]["height"],"missing final stage")
    exact_prefix(a,state)
    first=E.bind(a,source,artifacts,gate,False)
    book,secondary=E.books(first)
    frozen=first.j["rows"][E.CUT]
    require(frozen["step"]["block"]==early["frozen"]["height"]
            and frozen["blockHash"]==early["frozen"]["hash"],"wrong primary checkpoint")
    public={k:state[k] for k in ("anchor","final","roles","sent","journey")}
    A.write(out/"TEST-public-state.json",public)
    A.write(out/"TEST-pre-anchor-transfer.json",state["allocation"])
    full,locks=A.prepare(public,artifacts,source,False)
    replay=A.verify_replay(out,full)
    def work(item):
        name,url=item
        reader=A.Reader(url,False)
        prefix,base,delta,next_id=examine(reader,full,public,a,first,book,secondary,early,state,report,
                                         lambda q:D.get_logs(url,q))
        for label,data in (("prefix",prefix),("journey",base),("delta",delta)):
            A.write(out/f"TEST-{label}-{name}.json",data)
        rpc=TESTPreflight.endpoint(url)
        allocation=TESTFunds.verify_receipt(rpc,state["allocation"]["hash"],full.addr("gov"))
        require(allocation==state["allocation"],"allocation")
        selectors=[dict(block=height,nextOrderId=n,selector=TESTPreflight.zero_sender(rpc,full.addr("core"),n,height))
                   for height,n in ((early["frozen"]["height"],13),(state["final"]["block"],next_id))]
        return dict(prefix=E.digest(prefix),base=E.digest(base),delta=E.digest(delta),allocation=allocation,selectors=selectors)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        left,right=pool.map(work,zip("AB",providers))
    require(left==right,"independent sources disagree")
    results=coverage(out/"TEST-replay.json",out)
    require(results["joint"]["passed"] is True,"joint gate")
    A.write(out/"TEST-audit.json",dict(name="TEST Base Sepolia two-source terminal audit",
            source=source,publicPassed=True,run=state["run"],rehearsal=False,chainId=84532,
            earlySHA=env["TEST29_FROZEN_SHA"],activitySHA=env.get("TEST29_ACTIVITY_SHA",""),
            sources=2,reads=left,locks=locks,replay=replay,joint=results["joint"],
            receiptOnlyPass=results["receiptOnlyPass"],final=state["final"],
            files={p.name:A.sha(p.read_bytes()) for p in out.iterdir() if p.is_file()}))
