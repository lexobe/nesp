#!/usr/bin/env python3
"""Measure what each nespv role spends in a run, for TESTS/onchain/budget.json.

    python3 TESTS/onchain/measure_budget.py RUN_DIR RPC_URL [--write]

RUN_DIR is a nespv run (~/.cache/nesp-verify/<run-id>) whose node still answers at RPC_URL, normally the local rehearsal
(anvil --chain-id 84532) of the full journey a, b and c. Every transaction the run sent through nespv is listed in
state/run.json under "sent" with its role; this reads each transaction and receipt from the node and sums gas used, the
largest gas limit, the count and the ETH value per role. deploy-* steps are the deploy script, fund-* steps are gov
funding the roles (nespv adds those from the plan itself) and sweep-* steps return change at the end, so those three are kept
out of the role totals. --write replaces TESTS/onchain/budget.json; without it the result is printed only.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve()


def rpc(url, method, *params):
    p = subprocess.run(["cast", "rpc", "--rpc-url", url, method] + list(params), capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    run, url = pathlib.Path(argv[0]), argv[1]
    st = json.loads((run / "state" / "run.json").read_text())
    roles = {r: {"gas": 0, "txs": 0, "value": 0, "max_gas_limit": 0} for r in st["roles"]}
    deploy = {"gas": 0, "txs": 0, "max_gas_limit": 0}
    for lab, s in sorted(st.get("sent", {}).items()):
        tx = rpc(url, "eth_getTransactionByHash", s["hash"])
        rc = rpc(url, "eth_getTransactionReceipt", s["hash"])
        gas, limit, value = int(rc["gasUsed"], 16), int(tx["gas"], 16), int(tx["value"], 16)
        if lab.startswith("deploy-"):
            deploy["gas"] += gas
            deploy["txs"] += 1
            deploy["max_gas_limit"] = max(deploy["max_gas_limit"], limit)
        elif lab.startswith(("fund-", "sweep-")):
            continue
        else:
            u = roles[s["role"]]
            u["gas"] += gas
            u["txs"] += 1
            u["value"] += value
            u["max_gas_limit"] = max(u["max_gas_limit"], limit)
    out = {"measured_from": "%s (%s, chain %s, %d transactions)" % (st["run_id"], "local rehearsal" if st.get("rehearsal") else st.get("network"),
                                                                     st.get("chain_id"), len(st.get("sent", {}))),
           "l1_bytes_per_tx": 800, "l1_fee_floor_wei": 10 ** 12, "deploy": deploy, "roles": roles}
    text = json.dumps(out, indent=2) + "\n"
    if "--write" in argv:
        (HERE.parent / "budget.json").write_text(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
