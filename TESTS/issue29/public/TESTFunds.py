"""TEST one fixed pre-snapshot allocation. No signing, keys or send methods."""
import json
from pathlib import Path
from TESTTransport import ROLES, MAX_FEE_WEI, budget_plan, number, require

BUDGET = json.loads(Path(__file__).with_name("TEST-budget.json").read_bytes())
NETWORK = 84532
DEST = "0x4e18ca70d976cca40a4cc584a1abf7f124b09660"
MARKET = "0xf21f6bceb600661bf6ef36838fdf0dc293247060"
AMOUNT = 111_460_000_000_000
PREVIOUS = 8_540_678_402_924
INITIAL = 4_429_420_797_265_718
NONCE = 119
EXIT = 500_000_000_000_000
FLOOR = 1_000_000_000_000
ORACLE = "0x420000000000000000000000000000000000000f"
PROVIDERS = ("https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com")


def fees(rpc):
    require(number(rpc("eth_chainId", [])) == NETWORK, "chain")
    def read(method, n):
        return number(rpc("eth_call", [{"to":ORACLE, "data":method + format(n, "064x")}, "latest"]))
    l1 = read("0xf1c7a58b", 24576)
    op = read("0x275aedd2", 5000000)
    base = number(rpc("eth_getBlockByNumber", ["latest", False])["baseFeePerGas"])
    require(0 < l1 and base + 1_000_000 <= MAX_FEE_WEI and op >= 0, "oracle or fee ceiling")
    return dict(l1=l1, operator=op, base=base)


def account(rpc, addr):
    require(rpc("eth_getCode", [addr, "latest"]) == "0x", "contract or delegated account")
    def same(method):
        a,b = [number(rpc(method, [addr, t])) for t in ["latest","pending"]]
        require(a == b, "pending activity")
        return a
    return same("eth_getBalance"), same("eth_getTransactionCount")


def reserve(quotes):
    require(len(quotes) == 2, "two quotes")
    # Conservative per transaction, including longest probe and deployment payloads.
    cap = max(max(q["l1"], FLOOR) + q["operator"] for q in quotes)
    plan = budget_plan(BUDGET, cap)
    cost = 21000 * MAX_FEE_WEI + (cap * 3 + 1)//2
    # Leave an exit reserve for each active role and for governance separately.
    for role, amount in plan["role_funding_wei"].items():
        if amount:
            plan["role_funding_wei"][role] += 10**13 + 2*cost
    plan["gov_min_wei"] = plan["gov_own_wei"] + sum(plan["role_funding_wei"].values()) + EXIT
    plan["transfer_fee_cap"] = cost
    return plan


def check_once(readers, gov, prior, destination=DEST, amount=AMOUNT, report=None):
    require(not prior and destination == DEST and amount == AMOUNT and gov.lower() not in (DEST,MARKET),
            "wrong or repeated supplement")
    quotes = [fees(r) for r in readers]
    plan = reserve(quotes)
    if report is not None:report.extend(quotes)
    for r in readers:
        require(account(r, DEST) == (PREVIOUS, 15), "reconcile beneficiary before any transfer")
        require(account(r, gov) == (INITIAL, NONCE), "reconcile treasury before any transfer")
    require(INITIAL - AMOUNT - plan["transfer_fee_cap"] >= plan["gov_min_wei"], "insufficient reserve")
    return plan


def verify_receipt(rpc, txhash, gov):
    require(number(rpc("eth_chainId", [])) == NETWORK, "network")
    tx = rpc("eth_getTransactionByHash", [txhash])
    rc = rpc("eth_getTransactionReceipt", [txhash])
    block = rpc("eth_getBlockByNumber", [rc["blockNumber"], False])
    require(tx["hash"] == rc["transactionHash"] == txhash and txhash in block["transactions"] and
            tx["blockHash"] == rc["blockHash"] == block["hash"] and tx["blockNumber"] == rc["blockNumber"]
            and number(rc["status"]) == 1 and number(tx["chainId"]) == NETWORK
            and tx["from"].lower() == rc["from"].lower() == gov.lower()
            and tx["to"].lower() == rc["to"].lower() == DEST
            and tx["input"] == "0x" and not rc["logs"] and number(tx["nonce"]) == NONCE
            and number(tx["value"]) == AMOUNT and number(tx["gas"]) == number(rc["gasUsed"]) == 21000
            and number(tx["maxPriorityFeePerGas"]) == 1000000 and number(tx["maxFeePerGas"]) == MAX_FEE_WEI, "supplement transaction")
    before = hex(number(rc["blockNumber"])-1)
    for t, value in ((before,PREVIOUS),(rc["blockNumber"],PREVIOUS+AMOUNT)):
        require(number(rpc("eth_getBalance",[DEST,t])) == value, "beneficiary delta")
    require(number(rpc("eth_getTransactionCount",[gov,rc["blockNumber"]])) == NONCE+1, "sender nonce")
    operator=number(rpc("eth_call",[dict(to=ORACLE,data="0x275aedd2"+format(21000,"064x")),rc["blockNumber"]]))
    require(number(rc.get("operatorFee",operator))==operator,"operator fee")
    charge=21000*number(rc["effectiveGasPrice"])+number(rc["l1Fee"])+operator
    require(number(rpc("eth_getBalance",[gov,before]))==INITIAL and
            number(rpc("eth_getBalance",[gov,rc["blockNumber"]]))==INITIAL-AMOUNT-charge,"deployer balance delta")
    return dict(chargeWei=charge,hash=txhash, block=number(rc["blockNumber"]), blockHash=block["hash"],
                to=DEST, value=AMOUNT, nonce=NONCE, chainId=NETWORK)
