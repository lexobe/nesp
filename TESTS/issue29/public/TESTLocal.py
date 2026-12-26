"""TEST local rehearsal only. No endpoint option, accounts, signing or remote traffic.

python3 -B TESTLocal.py --artifacts <clean-forge-out> --out <fresh-output-directory>
"""

import argparse
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from TESTTransport import (CHAIN, GAS_MARGIN, MAX_FEE_WEI, PRIORITY_FEE_WEI, PROBE_GAS, REVERT_GAS,
                           ROLES, RPCError, Transport, budget_plan, measure, number, require)

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / ".claude/skills/verify-nesp/scripts"))
from loopback import choose_port, owns_listener

HOST = "127.0.0.1"


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n")
    tmp.replace(path)


class Local(Transport):
    def __init__(self, out, artifacts):
        self.out = out
        # Dense, synthetic addresses avoid systematically discounting calldata gas.
        roles = {k: "0x" + "29"*19 + f"{n:02x}" for n, k in enumerate((*ROLES, "market"), 1)}
        super().__init__(roles, artifacts, {}, out.name, rehearsal=True)

    def save(self):
        write(self.out / "TEST-state.json", self.state)

    def rpc(self, method, params):
        require(self.proc.poll() is None, "Anvil stopped")
        if not self.conn.sock:
            require(owns_listener(self.proc.pid, self.port), "foreign listener")
            self.conn.connect()
        require(self.conn.sock.getpeername() == (HOST, self.port), "non-local peer")
        payload = json.dumps(dict(id=1, jsonrpc="2.0", method=method, params=params))
        self.conn.request("POST", "/", payload, {"Content-Type": "application/json"})
        reply = self.conn.getresponse()
        require(reply.status == 200, "Anvil RPC status")
        obj = json.loads(reply.read())
        if "error" in obj:
            raise RPCError(obj["error"])
        return obj["result"]

    def transaction(self, role, label, to, data, value, expected_ok):
        tx = {"from": self.addr(role), "data": data, "value": hex(value),
              "maxFeePerGas": hex(MAX_FEE_WEI), "maxPriorityFeePerGas": hex(PRIORITY_FEE_WEI)}
        if to:
            tx["to"] = to
        limit = (int(number(self.rpc("eth_estimateGas", [tx])) * GAS_MARGIN) + 10000
                 if expected_ok else (PROBE_GAS if to is None else REVERT_GAS))
        tx["gas"] = hex(limit)
        txh = self.rpc("eth_sendTransaction", [tx])
        for _ in range(100):
            receipt = self.rpc("eth_getTransactionReceipt", [txh])
            if receipt:
                require(receipt["transactionHash"] == txh, label + " receipt hash")
                return receipt
            time.sleep(0.1)
        raise TimeoutError(label)

    def wait(self, timestamp):
        now = number(self.rpc("eth_getBlockByNumber", ["latest", False])["timestamp"])
        if timestamp > now:
            self.rpc("evm_setNextBlockTimestamp", [timestamp])
            self.rpc("evm_mine", [])
        self.state.setdefault("waits", []).append(dict(before=now, due=timestamp))
        self.save()

    def rehearse(self):
        self.port = choose_port()
        self.conn = HTTPConnection(HOST, self.port, timeout=15)
        env = dict(HOME=str(self.out), PATH=os.environ["PATH"], GIT_ALLOW_PROTOCOL="",
                   FOUNDRY_OFFLINE="true", FOUNDRY_DISABLE_REMOTE_LOOKUPS="1")
        args = ["anvil", "--quiet", "--host", HOST, "--port", str(self.port),
                "--accounts", "0", "--chain-id", str(CHAIN),
                "--base-fee", "5000000", "--timestamp", "1900000000"]
        self.state["tool"] = subprocess.check_output(["anvil", "--version"], text=True,
                                                       cwd=self.out, env=env).splitlines()[0]
        self.proc = subprocess.Popen(args, cwd=self.out, env=env, stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                require(self.proc.poll() is None, "Anvil startup")
                if owns_listener(self.proc.pid, self.port):
                    break
                time.sleep(0.1)
            self.guard()
            require(self.rpc("eth_accounts", []) == [], "nonempty local accounts")
            print("TEST verified owned loopback", self.proc.pid, self.port, self.state["tool"], flush=True)
            for role in ROLES:
                self.rpc("anvil_impersonateAccount", [self.addr(role)])
                self.rpc("anvil_setBalance", [self.addr(role), hex(10**18)])
            self.setup()
            for part in "abc":
                self.run(part)
                print("TEST completed", part, len(self.j["sequence"]), flush=True)
            replay = self.replay()
            measured = measure(self.state)
            plan = budget_plan(measured, 0)
            write(self.out / "TEST-replay.json", replay)
            write(self.out / "TEST-budget.json", measured)
            write(self.out / "TEST-plan-floor.json", plan)
            print("TEST", {k: replay[k] for k in ("count", "txs", "reverts")})
            print("TEST floor only", json.dumps(plan))
        finally:
            self.conn.close()
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            print("TEST local node stopped", self.proc.pid, self.proc.returncode, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    options = parser.parse_args()
    options.out.mkdir(mode=0o700, exist_ok=False)
    Local(options.out.resolve(), options.artifacts).rehearse()
