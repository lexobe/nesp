"""TEST supervised Base Sepolia stages. No ad hoc calldata, amounts or signer input."""
import contextlib
import importlib.machinery
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import stat
import time

from TESTTransport import Transport, ROLES, MAX_FEE_WEI, PRIORITY_FEE_WEI, PROBE_GAS, REVERT_GAS, number, require
from TESTFunds import DEST, AMOUNT, MARKET, PROVIDERS, NONCE, account, check_once, verify_receipt, reserve, fees
from TESTPreflight import endpoint, snapshot, both

ROOT = Path(__file__).resolve().parents[3]
OLD = "bs-202612170245-d70448d"
RID = "TEST-bs29-20261226"
ALLOCATION = "TEST-Ravenport-once"
GAS_MAX = 5000000


def git(path,*args):
    return subprocess.check_output(["git","-C",str(path),*args],text=True,stderr=subprocess.DEVNULL).strip()


def bind():
    env=os.environ
    sha=env["GITHUB_SHA"]
    require(re.fullmatch("[0-9a-f]{40}",sha) and sha==env["TEST29_PIN"]==git(ROOT,"rev-parse","HEAD")
            and env["GITHUB_REPOSITORY"]=="lexobe/nesp" and env["GITHUB_REF"]=="refs/heads/main"
            and env["GITHUB_EVENT_NAME"]=="workflow_dispatch" and env["GITHUB_ACTIONS"]=="true"
            and env["GITHUB_WORKFLOW_REF"]=="lexobe/nesp/.github/workflows/TEST-launch29.yml@refs/heads/main"
            and env["GITHUB_JOB"] in ("deploy","journey"),"workflow identity")
    state=Path(env["TEST29_STATE"])
    require(state.resolve()==ROOT/"TEST-state" and not state.is_symlink(),"state checkout")
    require(Path(git(state,"rev-parse","--show-toplevel")).resolve()==state.resolve() and
            git(state,"remote","get-url","--push","--all","origin") in
            ("https://github.com/lexobe/nesp","https://github.com/lexobe/nesp.git"),"state origin")
    config=Path(env["NESPV_TESTNET_ENV"])
    require(config == Path(env["RUNNER_TEMP"])/"nesp-testnet.env" and not config.is_symlink() and
            config.is_file() and stat.S_IMODE(config.stat().st_mode)==0o600 and
            "NESP_TESTNET_MNEMONIC" not in env, "runner isolated input")
    verified=json.loads((Path(env["RUNNER_TEMP"])/"TEST-gate.json").read_bytes())
    require(verified["passed"] is True and verified["source"]==sha and verified["legacy_proofs"]==307
            and git(state,"rev-parse","HEAD")==verified["state"]
            and not git(state,"status","--porcelain"),"gate and checkpoint")
    previous=json.loads((state/"current.json").read_bytes())
    require(previous["active"] is None and previous["chain_id"]==84532,"predecessor is active")
    addresses={key:previous["runs"][OLD]["roles"][key].lower() for key in ROLES}
    require(addresses["gov"]==env["NESPV_EXPECT_GOV"].lower() and DEST not in addresses.values(),"governance identity")
    return sha,state,addresses


class Journal:
    """Only the explicitly public record is checkpointed. Never copy a signer or pending file."""
    def __init__(self,root,source):
        self.root=root
        self.path=root/"TEST29"/"TEST-run.json"
        require(not self.path.parent.is_symlink() and not self.path.is_symlink(),"state path")
        self.path.parent.mkdir(exist_ok=True)
        self.data=json.loads(self.path.read_bytes()) if self.path.exists() else dict(source=source,run=RID,stage="start",sent={})
        require((self.data["source"],self.data["run"])==(source,RID),"different revision or run")
        self.last=time.monotonic()

    def commit(self):
        doc=self.data
        require(set(doc)<=set("source run stage sent journey anchor final allocation plan nonce roles waiting intent".split()),"export fields")
        require(all(set(row)=={"role","to","value","gas","nonce","hash","block"} for row in doc["sent"].values()),"receipt fields")
        data=json.dumps(doc,ensure_ascii=True,separators=(",",":"))
        require(not re.search(r'"(?:mnemonic|pk|raw|private[_-]?key|secret|credentials)"\s*:',data,re.I),"nonpublic field")
        self.path.write_text(data+"\n")
        path=str(self.path.relative_to(self.root))
        git(self.root,"add","--",path)
        files=git(self.root,"diff","--cached","--name-only")
        if not files:return
        require(files==path,"unrelated changes")
        git(self.root,"-c","user.name=github-actions[bot]","-c","user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit","-q","-m","TEST Base Sepolia 29 "+doc["stage"])
        git(self.root,"push","-q","origin","HEAD:refs/heads/testnet-state")
        self.last=time.monotonic()


class Stage(Transport):
    def __init__(self,store,addresses,service):
        self.store,self.service=store,service
        self.readers=[endpoint(url) for url in PROVIDERS]
        self.addresses=addresses
        st=store.data
        super().__init__(dict(addresses,market=MARKET),ROOT/"out",st,RID,source=st["source"])
        require(self.j["build"]["runtimeSHA256"]=="3122751c47ebfaeb3d4bedd0bde25e8968a2763755d28927da8020e447e1a69b","runtime")
        require(service.MAX_FEE_WEI==MAX_FEE_WEI and service.PRIORITY_FEE_WEI==PRIORITY_FEE_WEI
                and list(ROLES)==service.ROLES,"signer policy")
        st["roles"]={r:{"addr":a} for r,a in addresses.items()}
        temp=Path(os.environ["RUNNER_TEMP"])/RID
        (temp/"state").mkdir(mode=0o700,parents=True,exist_ok=False)
        os.environ["NESPV_RUN"]=str(temp)
        self.wallet=dict(dir=temp,network="base-sepolia",rpc=PROVIDERS[0],chain_id="84532",run_id=RID,
                         rehearsal=False,roles={r:dict(index=i,addr=addresses[r]) for i,r in enumerate(ROLES)})
        # Use the existing network-only nespv backend and its signer identity checks.
        service.save(self.wallet)
        self.wallet=service.load()
        service.verify_network_roles(self.wallet)

    def rpc(self,method,params):
        if method=="eth_estimateGas":
            out=self.service.sh(["cast","rpc","--rpc-url",PROVIDERS[0],method,json.dumps(params[0])])
            return json.loads(out.stdout)
        return self.readers[0](method,params)

    def save(self):
        if time.monotonic()-self.store.last>=90:
            self.store.commit()

    def wait(self,timestamp):
        while True:
            head=self.rpc("eth_getBlockByNumber",["latest",False])
            remaining=timestamp-number(head["timestamp"])
            if remaining<=0:return
            require(remaining<=900,"not due, wait for the scheduled wake")
            time.sleep(min(20,remaining))

    def send_checked(self,role,label,to,data,value,gas,nonce):
        require(21000<=gas<=GAS_MAX and value>=0 and re.fullmatch("TEST-[A-Za-z0-9-]+",label),"transaction scope")
        gov=self.addr("gov")
        if to==DEST:
            require(role=="gov" and label==ALLOCATION and value==AMOUNT and nonce==NONCE and data=="0x"
                    and gas==21000 and self.state["stage"]=="start","supplement scope")
        else:
            require(nonce!=NONCE or role!="gov","reserved nonce")
        sender=self.addr(role)
        require(self.service.chain_nonce(self.wallet,sender,"latest")==nonce,"unreconciled transaction")
        self.wallet["nonce_next"]={role:nonce}
        receipt,_=self.service.submit(self.wallet,role,label,to,data,value or None,gas=gas,want_nonce=nonce)
        h=receipt["transactionHash"]
        tx=self.rpc("eth_getTransactionByHash",[h])
        require(tx["from"].lower()==sender and (tx["to"] or "").lower()==(to or "").lower()
                and number(tx["value"])==value and number(tx["chainId"])==84532 and number(tx["nonce"])==nonce
                and tx["input"].lower()==data.lower() and number(tx["gas"])==gas
                and number(tx["maxFeePerGas"])==MAX_FEE_WEI and number(tx["maxPriorityFeePerGas"])==PRIORITY_FEE_WEI
                and receipt["blockHash"]==tx["blockHash"],"receipt changed")
        return receipt

    def supplement(self):
        st=self.state
        require(not st.get("anchor") and not st.get("sent"),"reconcile an earlier attempt")
        gov=self.addr("gov")
        if "intent" in st:
            intent=st["intent"]
            require(intent.get("hash") and intent==dict(hash=intent["hash"],chainId=84532,nonce=NONCE,amount=AMOUNT,to=DEST),
                    "halt for manual reconciliation of unconfirmed intent")
            a,b=both(lambda rpc:verify_receipt(rpc,intent["hash"],gov))
            require(a==b,"incomplete earlier transfer")
            st.update(allocation=a,stage="funded")
            self.store.commit()
            return
        st["plan"]=check_once(self.readers,gov,st.get("allocation"))
        st["intent"]=dict(chainId=84532,nonce=NONCE,amount=AMOUNT,to=DEST)
        self.store.commit()
        require(check_once(self.readers,gov,None)==st["plan"],"quote changed")
        receipt=self.send_checked("gov",ALLOCATION,DEST,"0x",AMOUNT,21000,NONCE)
        st["intent"]["hash"]=receipt["transactionHash"]
        self.store.commit()
        require(number(receipt["status"])==1,"supplement failed")
        time.sleep(8)
        a,b=both(lambda rpc:verify_receipt(rpc,receipt["transactionHash"],gov))
        require(a==b,"supplement disagreement")
        st.update(allocation=a,stage="funded")
        self.store.commit()

    def transaction(self,role,label,to,data,value,expected_ok):
        st=self.state
        require(label!=ALLOCATION and to!=DEST and st.get("anchor"),"pre-snapshot operation")
        if label in st["sent"]:
            row=st["sent"][label]
            require((role,to,value)==(row["role"],row["to"],row["value"]),"recovery conflict")
            tx=self.rpc("eth_getTransactionByHash",[row["hash"]])
            rc=self.rpc("eth_getTransactionReceipt",[row["hash"]])
            require(tx["hash"]==row["hash"]==rc["transactionHash"] and tx["blockHash"]==rc["blockHash"]
                    and number(tx["chainId"])==84532 and number(tx["nonce"])==row["nonce"]
                    and tx["from"].lower()==self.addr(role)==rc["from"].lower()
                    and (tx["to"] or "").lower()==(rc["to"] or "").lower()==(to or "").lower()
                    and number(tx["value"])==value and number(tx["gas"])==row["gas"]
                    and tx["input"].lower()==data.lower() and number(rc["status"])==int(expected_ok),
                    "receipt recovery mismatch")
            return rc
        require(len(st["sent"])<160,"unexpected additional transactions")
        if data=="0x" and (label.startswith("TEST-fund-") or label.startswith("TEST-sweep-")):
            gas=21000
        elif not expected_ok:
            gas=PROBE_GAS if to is None else REVERT_GAS
        else:
            call={"from":self.addr(role),"data":data,"value":hex(value)}
            if to:call["to"]=to
            gas=number(self.rpc("eth_estimateGas",[call]))*13//10+10000
        nonce=st["nonce"][role]
        rc=self.send_checked(role,label,to,data,value,gas,nonce)
        st["nonce"][role]+=1
        st["sent"][label]=dict(role=role,nonce=nonce,hash=rc["transactionHash"],block=number(rc["blockNumber"]),
                               gas=gas,to=to,value=value)
        require(number(rc["status"])==int(expected_ok),"unexpected receipt status")
        return rc

    def deploy(self):
        st=self.state
        if st["stage"]=="start":
            self.supplement()
        if st["stage"]=="funded":
            snap=snapshot(self.addresses)
            require(snap["block"]>st["allocation"]["block"] and snap["accounts"]["gov"]["nonce"]==120,"anchor")
            plan=reserve(both(fees))
            require(snap["accounts"]["gov"]["balance"]>=plan["gov_min_wei"],"deployment reserve")
            st.update(anchor=snap,stage="setup",plan=plan,nonce={k:v["nonce"] for k,v in snap["accounts"].items()})
            self.store.commit()
        require(st["stage"]=="setup","invalid deployment stage")
        self.setup()
        for r,amount in st["plan"]["role_funding_wei"].items():
            value=amount-st["anchor"]["accounts"][r]["balance"]
            if value>0:
                self.transaction("gov","TEST-fund-"+r,self.addr(r),"0x",value,True)
        st["stage"]="a"
        self.store.commit()

    def advance(self,part):
        st=self.state
        require(part==st["stage"] and part in ("a","b","c"),"not the current stage")
        self.run(part)
        if part!="c":
            target="pause" if part=="a" else "resume"
            receipt=self.ref("TEST-"+target+"-schedule")
            eta=number(self.rpc("eth_call",[{"to":self.addr("core2"),"data":"0x"+self.selector()},receipt["blockNumber"]]))
            header=self.rpc("eth_getBlockByNumber",[receipt["blockNumber"],False])
            require(eta==number(header["timestamp"])+86400,"lock duration")
            st.update(waiting=dict(name=target,eta=eta,hash=receipt["transactionHash"]),stage="b" if part=="a" else "c")
        else:
            for role in ROLES[1:]:
                label="TEST-sweep-"+role
                if label in st["sent"]:
                    self.transaction(role,label,self.addr("gov"),"0x",st["sent"][label]["value"],True)
                    continue
                balance,nonce=account(self.rpc,self.addr(role))
                require(nonce==st["nonce"][role],"unexpected role nonce")
                floor=max(10**13,2*st["plan"]["transfer_fee_cap"])
                if balance>floor+10**9:
                    self.transaction(role,label,self.addr("gov"),"0x",balance-floor,True)
            time.sleep(10)
            st.update(final=snapshot(self.addresses),stage="audit")
        self.store.commit()

    @staticmethod
    def selector():
        from TESTTransport import cast
        return cast("sig","pauseEta()")[2:]


def main():
    source,root,addresses=bind()
    store=Journal(root,source)
    job=os.environ["GITHUB_JOB"]
    step=os.environ["TEST29_STEP"]
    require((job=="deploy" and step=="deploy" and store.data["stage"] in ("start","funded","setup")) or
            (job=="journey" and step==store.data["stage"] and step in ("a","b","c")),"unexpected dispatch")
    service=importlib.machinery.SourceFileLoader("nespv",str(ROOT/".claude/skills/verify-nesp/scripts/nespv")).load_module()
    import tempfile
    with tempfile.TemporaryDirectory(prefix="TEST-stage-",dir=os.environ["RUNNER_TEMP"]) as isolated:
        os.environ["RUNNER_TEMP"]=isolated
        stage=Stage(store,addresses,service)
        try:
            if step=="deploy":stage.deploy()
            else:stage.advance(step)
        finally:
            store.commit()


if __name__=="__main__":
    try:
        with open(os.devnull,"w") as sink,contextlib.redirect_stderr(sink),contextlib.redirect_stdout(sink):
            main()
    except BaseException:
        sys.exit("TEST stage stopped. Reconcile the public journal and nonces before resuming.")
