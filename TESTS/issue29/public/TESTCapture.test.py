"""TEST local unsigned EVM fork capture. No RPC, live actor, or signer."""
from pathlib import Path
import sys
import json
import hashlib
import copy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import TESTJointDelta as D
from TESTEarly import L, A, J, syntax, cast, number, require, CORE
import TESTDelta

PIN="3bf412887514be90b2127e091e63631442eeeef44fcbb9a6b89a961b9c66603f"


def fixture(artifacts):
    raw=(HERE/"TEST-capture.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==PIN,"frozen fork capture")
    j=json.loads(raw)
    require(j["localFork"] is True and j["productionAuthorized"] is False and j["chainId"]==84532
            and j["orderId"]==13 and j["anchor"]==76673936, "fixture scope")
    core,proxy=j["core"],j["proxy"]
    pre,post=j["pre"],j["post"]
    buyer,seller=pre["order"][:2]
    require(pre["codeHashes"]==post["codeHashes"] and pre["codeHashes"]["core"]==
            "0x4a9bfcb88a5df8f07b7dfe09a09211652461fb48dfa4bfdb57ab40940af7d4e2", "core pin")
    art=json.loads((Path(artifacts)/"TESTNESP29.sol/TESTNESP29.json").read_bytes())
    require(cast("keccak",art["deployedBytecode"]["object"])==pre["codeHashes"]["core"],"compiled core")
    cfg=D.profile()
    cfg["roles"].update(seller=seller,buyer=buyer,recipient=pre["order"][11])
    cfg["registry"]=j["registry"]
    cfg["agentIds"]=dict(buyer=j["buyerId"],seller=j["sellerId"])
    cfg["routeForecast"].update(nesp=core,proxy=proxy,implementation=j["implementation"],delegate=j["delegate"])
    roles={k:L.addr(n) for n,k in enumerate(("gov","core2","validator","token","client","contractor","outsider","newgov","feeto"),100)}
    roles.update(core=core,market=cfg["roles"]["recipient"])
    run=SimpleNamespace(art={CORE:art},addr=roles.__getitem__)
    book=L.Ledger(number(core),number(roles["gov"]))
    # This fixture contains one independent order after twelve earlier IDs.
    book.state["nextOrderId"]=13
    ext=TESTDelta.Extension(run,book,cfg["roles"].values(),cfg["token"])
    heights=[]
    for k in ("create","register","assign","accept"):
        tx,rc=j[k]["tx"],j[k]["receipt"]
        h=number(tx["blockNumber"])
        heights.append(h)
        require(number(tx["chainId"])==84532 and number(rc["status"])==1
                and tx["hash"]==rc["transactionHash"] and tx["blockHash"]==rc["blockHash"]
                and number(tx["transactionIndex"])==number(rc["transactionIndex"])==0,"fork transaction")
        if k in ("create","assign"):
            ext.observe(tx,rc,dict(number=tx["blockNumber"],hash=tx["blockHash"],
                                   transactions=[tx["hash"]],timestamp=rc["blockTimestamp"]))
        elif k=="register":
            require(tx["to"].lower()==proxy and tx["from"].lower()==buyer,"registration parties")
            D.buyer_registration(tx,rc,core,cfg,13)
    require(heights==sorted(set(heights)) and heights[-2]<=76673974 and heights[-1]==76673975,"fixture sequence")
    require(ext.book.orders[13].snapshot()==L.words(pre["orderRaw"])==list(map(number,pre["order"])),"real pre-order")
    require(number(pre["termsHash"])==ext.book.digest(13)==number(j["inner"])!=number(j["outer"]),"two domains")
    return j,cfg,ext


class History:
    def __init__(self,j):
        self.j=j

    def batch(self,calls):
        j=self.j
        answers=[]
        for method,args in calls:
            n=number(args[1] if method=="eth_call" else args[0])
            require(n in (76673974,76673975),"unexpected historical read")
            item=j["pre" if n==76673974 else "post"]
            if method=="eth_getBlockByNumber":
                answers.append(item["block"])
                continue
            require(method=="eth_call","unrecognized read")
            lookup={(j["core"],cast("calldata","getOrder(uint256)",13)):"orderRaw",
                    (j["core"],cast("calldata","termsHash(uint256)",13)):"termsHash",
                    (j["proxy"],cast("calldata","registration(address,uint256)",j["core"],13)):"registration"}
            for role in ["buyer","seller"]:
                lookup[j["registry"],cast("calldata","ownerOf(uint256)",j[role+"Id"])]=role+"Owner"
            answers.append(item[lookup[args[0]["to"],args[0]["data"]]])
        return answers


def reject(fn,reason):
    try:fn()
    except ValueError as exc:
        require(reason in str(exc),"unexpected refusal: "+str(exc))
        print("TEST rejected",reason)
        return
    raise AssertionError("bad capture accepted")


def verify(artifacts):
    j,cfg,ext=fixture(artifacts)
    core=j["core"]
    tx,rc=j["accept"]["tx"],j["accept"]["receipt"]
    block=j["post"]["block"]
    require(block["transactions"]==[tx["hash"]] and j["pre"]["block"]["hash"]==block["parentHash"],
            "isolated block")
    for when in ("pre","post"):
        require(number(j[when]["implementationSlot"])==number(j["implementation"])
                and j[when]["sellerCode"]=="0xef0100"+j["delegate"][2:],"historical fork route")
    listing,_=D.buyer_registration(j["register"]["tx"],j["register"]["receipt"],core,cfg,13)
    fact=D.historical(History(j),cfg,core,13,tx,block,listing,j["anchor"])
    require(D.decode_helper(tx["input"],cfg)[1]==number(j["outer"]),"captured outer expected")
    ext.decoder=D.decoder(cfg,{tx["hash"]:fact})
    call,=ext.decoder(tx,rc,block,ext)
    require(call["data"]==cast("calldata",J.ACCEPT,13,j["inner"]),"inner call reconstruction")
    bad=dict(tx,input=tx["input"][:74]+j["inner"][2:]+tx["input"][138:])
    reject(lambda:ext.decoder(bad,rc,block,ext),"helper expected mismatch")
    def false_inner():
        clone=copy.deepcopy(ext)
        clone.decoder=lambda *args:[dict(call,data=cast("calldata",J.ACCEPT,13,j["outer"]))]
        clone.observe(tx,rc,block)
    reject(false_inner,"accept")
    ext.observe(tx,rc,block)
    require(ext.book.orders[13].snapshot()==L.words(j["post"]["orderRaw"])==list(map(number,j["post"]["order"]))
            and ext.book.digest(13)==number(j["post"]["termsHash"]),"real post-order")
    print("TEST verified unsigned fork",PIN,"outer",j["outer"],"inner",j["inner"])


if __name__=="__main__":
    verify(sys.argv[1])
