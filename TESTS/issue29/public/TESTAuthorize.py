"""TEST stage checks. No signer, dispatch or permission changes."""
import json
import os
from pathlib import Path
from TESTPreflight import both, verify_readonly
from TESTFunds import MARKET, AMOUNT, DEST, verify_receipt
from TESTTransport import require, number
from TESTCheck import PREVIOUS


def check():
    e=os.environ
    root=Path(e["TEST29_STATE"])
    gate=json.loads((Path(e["RUNNER_TEMP"])/"TEST-gate.json").read_bytes())
    require(gate["passed"] is True and gate["state"]==e["TEST29_CHECKPOINT"] and
            gate["source"]==e["TEST29_PIN"]==e["GITHUB_SHA"],"mismatched approval")
    old=json.loads((root/"current.json").read_bytes())
    require(not old["active"] and old["chain_id"]==84532,"legacy run")
    gov=old["runs"][PREVIOUS]["roles"]["gov"].lower()
    path=root/"TEST29/TEST-run.json"
    step=e["TEST29_STEP"]
    require(not path.is_symlink() and not path.parent.is_symlink(),"state path")
    if not path.exists():
        require(step=="deploy","no active run")
        print(json.dumps(verify_readonly(gov)))
        return
    state=json.loads(path.read_bytes())
    require(state["source"]==gate["source"] and state["journey"]["roles"]["market"]==MARKET,"binding")
    stage=state["stage"]
    if stage=="start":
        require(step=="deploy" and state.get("intent",{}).get("hash"),"manual reconciliation required")
    else:
        require((step=="freeze" and stage=="b") or (step=="deploy" and stage in ("funded","setup")) or (step==stage and stage in ("a","b","c","audit")),
                "unexpected phase")
    intent=state["intent"]
    require(intent["to"]==DEST and intent["amount"]==AMOUNT,"transfer record")
    a,b=both(lambda rpc:verify_receipt(rpc,intent["hash"],gov))
    require(a==b and (stage=="start" or state["allocation"]==a),"allocation mismatch")
    if step in ("b","c"):
        from TESTInterval import freeze_inputs,exact_prefix
        early,stage_a=freeze_inputs(e,gate["source"])
        exact_prefix(stage_a,state)
        require(early["run"]==state["run"] and early["core"]==state["journey"]["contracts"]["core"],
                "freeze bound to another deployment")
        eta=state["waiting"]["eta"]
        require(all(t>=eta for t in both(lambda rpc:number(rpc("eth_getBlockByNumber",["latest",False])["timestamp"]))),
                "governance timelock not due")


if __name__=="__main__":
    check()
