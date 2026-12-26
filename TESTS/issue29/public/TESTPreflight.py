"""TEST 84532 public endpoints only. Preview never authorizes a transfer."""
import concurrent.futures
import json
from pathlib import Path
from TESTAudit import Reader
from TESTTransport import RPCError, cast, require, number
from TESTFunds import PROVIDERS, MARKET, DEST, PREVIOUS, INITIAL, AMOUNT, account, check_once, fees


def endpoint(url):
    require(url in PROVIDERS, "provider not pinned")
    reader = Reader(url, False)
    def rpc(method, params):
        value, = reader.batch([(method, params)])
        if isinstance(value, dict) and "revert" in value:
            raise RPCError(dict(data=value["revert"]))
        return value
    return rpc


def both(work):
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        return list(pool.map(work, [endpoint(url) for url in PROVIDERS]))


def snapshot(roles):
    heights = both(lambda rpc: number(rpc("eth_getBlockByNumber",["latest",False])["number"]))
    height = min(heights)
    def read(rpc):
        require(number(rpc("eth_chainId",[])) == 84532, "wrong network")
        head = rpc("eth_getBlockByNumber",[hex(height),False])
        require(number(head["number"]) == height, "wrong height")
        accounts = {}
        for label, addr in roles.items():
            balance,nonce = account(rpc, addr)
            require(number(rpc("eth_getBalance",[addr,hex(height)])) == balance and
                    number(rpc("eth_getTransactionCount",[addr,hex(height)])) == nonce, "moving account")
            accounts[label] = dict(balance=balance,nonce=nonce)
        return dict(accounts=accounts,block=height,hash=head["hash"])
    a,b = both(read)
    require(a==b,"snapshot disagreement")
    return a


def verify_readonly(gov):
    def read(rpc):
        require(account(rpc, MARKET)[1] >= 0, "fee recipient")
    both(read)
    quotes=[]
    plan = check_once([endpoint(u) for u in PROVIDERS],gov,None,report=quotes)
    snap = snapshot(dict(deployer=DEST,gov=gov))
    require(snap["accounts"]["deployer"]==dict(balance=PREVIOUS,nonce=15)
            and snap["accounts"]["gov"]==dict(balance=INITIAL,nonce=119), "pre-funding drift")
    return dict(name="TEST Base Sepolia, preflight only",authorized=False,chainId=84532,
                forecastWei=AMOUNT,afterReservesWei=INITIAL-AMOUNT-plan["transfer_fee_cap"]-plan["gov_min_wei"],
                snapshot=snap,quotes=quotes,plan=plan)


def zero_sender(rpc, core, order, height):
    zero="0x"+"00"*20
    terms=f"({zero},0x{42:040x},0,0,0,{zero},0,{zero},0,0,0)"
    from TESTJourney import CREATE
    call=dict(to=core,data=cast("calldata",CREATE,terms))
    control=rpc("eth_call",[dict(call,**{"from":"0x"+format(43,"040x")}),hex(height)])
    require(number(control)==order,"positive control for transient creation")
    try:
        rpc("eth_call",[dict(call,**{"from":zero}),hex(height)])
    except RPCError as exc:
        require(exc.data == cast("sig","Invalid()"), "wrong caller rejection")
        return exc.data
    raise ValueError("zero caller not rejected")


if __name__ == "__main__":
    import sys
    data = json.loads(Path(sys.argv[1]).read_bytes())
    require(data["chainId"] == 84532 and data["recipient"] == MARKET and not data["deployed"], "forecast identity")
    print(json.dumps(verify_readonly(data["roles"]["gov"]),indent=2))
