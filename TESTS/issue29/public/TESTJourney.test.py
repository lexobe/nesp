"""TEST local, unsigned functional replay. Run python3 -B TESTJourney.test.py.

A clean Forge VM acts on synthetic addresses. Local files carry
calls and results. There is no node, signing, transaction dispatch or FFI.
"""

import json
import os
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from TESTJourney import run, same

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROLES = "gov client contractor newgov outsider feeto market".split()
SOLC = (shutil.which("solc-0.8.24") or
        Path.home() / "Library/Application Support/svm/0.8.24/solc-0.8.24")
FIELDS = ("client contractor tokenAddr state dueSec revSec escrow startTime readyAt disputeStart "
          "disSec feeRecipient feeBps forfeitPolicy bondToken bondRequired bond maxDueSec maxRevSec "
          "choiceSec releaseAt").split()


def isolated(path):
    here = path / HERE.relative_to(ROOT)
    here.mkdir(parents=True)
    shutil.copyfile(HERE / "TESTJourney.t.sol.in", here / "TESTJourney.t.sol")
    for src in ["CONTRACTS/issue29", "lib/forge-std/src", "lib/openzeppelin-contracts/contracts"]:
        shutil.copytree(ROOT / src, path / src)
    for src in ["remappings.txt", "CONTRACTS/interfaces/IFeeValidator.sol", "CONTRACTS/mocks/MockERC20.sol"]:
        (path / src).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / src, path / src)
    (path / "foundry.toml").write_text("""[profile.default]
src = "CONTRACTS"
test = "TESTS"
auto_detect_remappings = false
optimizer = true
optimizer_runs = 200
evm_version = "cancun"
fs_permissions = [{ access = "read", path = "./TESTRequest" }, { access = "write", path = "./TESTReply" }]
""")
    return dict(HOME=str(path), PATH=os.environ["PATH"], FOUNDRY_OFFLINE="true",
                GIT_ALLOW_PROTOCOL="", FOUNDRY_DISABLE_REMOTE_LOOKUPS="1", GIT_CEILING_DIRECTORIES=str(path))


class Local:
    def __init__(self, path, env, request, reply, proc):
        self.path, self.env, self.req, self.reply, self.proc = path, env, request, reply, proc
        self.now = 1_900_000_000
        self.receipts, self.steps, self.waits = {}, {}, []
        self.snapshots, self.closed = {}, {}
        self.buf = b""
        self.address = {r: f"0x{0x2901+i:040x}" for i, r in enumerate(ROLES)}
        for k in ("core", "core2", "token"):
            self.address[k] = self.line()
        self.events = {}
        for contract in ["TESTNESP29", "MockERC20"]:
            abi = json.loads((path / f"out/{contract}.sol/{contract}.json").read_text())["abi"]
            for item in abi:
                if item["type"] == "event":
                    sig = item["name"] + "(" + ",".join(p["type"] for p in item["inputs"]) + ")"
                    self.events[self.cast("keccak", sig)] = item["name"]

    def line(self):
        for _ in range(9000):
            if b"\n" in self.buf:
                out, self.buf = self.buf.split(b"\n", 1)
                return out.decode()
            if data := os.read(self.reply, 65536):
                self.buf += data
            elif self.proc.poll() is not None:
                raise RuntimeError("TEST Forge stopped")
            else:
                time.sleep(0.01)
        raise TimeoutError("TEST local pipe")

    def cast(self, *args):
        return subprocess.check_output(["cast", *args], cwd=self.path, env=self.env, text=True).strip()

    def addr(self, alias):
        return self.address[alias]

    def ref(self, label):
        return self.receipts[label]

    def wait(self, timestamp):
        self.waits.append(timestamp - self.now)
        self.now = max(self.now, timestamp)

    def call(self, kind, label, role, target, sig, args, value):
        if label in self.steps or not label.startswith("TEST-"):
            raise ValueError(label)
        self.steps[label] = kind
        if kind != "view":
            self.now += 12
        params = [str(a).lower() if isinstance(a, bool) else str(a) for a in args]
        data = self.cast("calldata", sig, *params) if sig else "0x"
        packet = [str(self.now), self.addr(role), self.addr(target), str(value), data]
        os.write(self.req, ("\n".join(packet) + "\n").encode())
        status, raw, logs = self.line(), self.line(), []
        for _ in range(int(self.line())):
            emitter, topics, body = self.line(), self.line()[2:], self.line()
            logs.append(dict(address=emitter, data=body,
                             topics=["0x" + topics[i:i+64] for i in range(0, len(topics), 64)]))
        same(label + " " + raw, status, "revert" if kind == "reject" else "ok")
        return raw, logs

    def send(self, label, role, target, sig, args=(), value=0, events=None):
        _, logs = self.call("send", label, role, target, sig, args, value)
        names = [self.events[x["topics"][0]] for x in logs if x["address"].lower() == self.addr(target).lower()]
        same(label + " events", names, events)
        if sig == "schedulePause(bool)":
            same(label + " delay", int(logs[0]["data"][66:130], 16), self.now + 86400)
        if sig == "acceptOrder(uint256,bytes32)":
            i, snapshot = args
            words = f"{84532:064x}{int(self.addr(target), 16):064x}{i:064x}"
            same(label + " hash", snapshot, self.cast("keccak", "0x" + words + self.snapshots[target, i]))
        if "Closed" in names:
            closed = logs[-1]
            i = int(closed["topics"][1], 16)
            same(label + " order", i, args[0])
            if (target, i) in self.closed:
                raise ValueError("TEST repeated close " + label)
            stage, action, actor = (int(closed["data"][n:n+64], 16) for n in (2, 66, 130))
            same(label + " actor", actor, int(self.addr(role), 16))
            self.closed[target, i] = (stage, action)
        self.receipts[label] = {"logs": logs}
        return self.receipts[label]

    def reject(self, label, role, target, sig, args=(), value=0, error="Invalid()"):
        raw, _ = self.call("reject", label, role, target, sig, args, value)
        same(label, raw, self.cast("sig", error))

    def view(self, label, target, sig, args=()):
        return self.call("view", label, "outsider", target, sig, args, 0)[0]

    def order(self, label, target, oid):
        data = self.view(label, target, "getOrder(uint256)", [oid])[2:]
        same(label, len(data), 64 * len(FIELDS))
        self.snapshots[target, oid] = data
        return {k: ("0x" + data[i*64+24:(i+1)*64] if i in (0, 1, 2, 11, 14)
                    else int(data[i*64:(i+1)*64], 16)) for i, k in enumerate(FIELDS)}


class Paused(Exception):
    """Simulate a runner returning at an independent wait boundary."""


class Checkpoint:
    def __init__(self, io):
        self.io, self.cache, self.block = io, {}, True

    def wait(self, at):
        if self.block:
            self.block = False
            self.eta = at
            raise Paused
        same("resume timestamp", at, self.eta)
        self.io.wait(at)

    def __getattr__(self, method):
        target = getattr(self.io, method)
        if method not in {"send", "reject", "view", "order"}:
            return target

        def step(label, *args, **kwargs):
            request = method, args, kwargs
            if label not in self.cache:
                self.cache[label] = request, target(label, *args, **kwargs)
            original, result = self.cache[label]
            same(label + " resume", request, original)
            return result

        return step


def main():
    with tempfile.TemporaryDirectory(dir=HERE, prefix="TESTJourney.") as tmp:
        path = Path(tmp)
        env = isolated(path)
        os.mkfifo(path / "TESTRequest", 0o600)
        (path / "TESTReply").touch(0o600)
        request = os.open(path / "TESTRequest", os.O_RDWR)
        reply = os.open(path / "TESTReply", os.O_RDWR)
        with (path / "forge.log").open("w+") as log:
            proc = subprocess.Popen(["forge", "test", "--offline", "--use", str(SOLC), "-vv"],
                                    cwd=path, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                io = Local(path, env, request, reply, proc)
                for stage in "abc":
                    before = len(io.steps)
                    session = Checkpoint(io)
                    try:
                        run(session, stage)
                    except Paused:
                        run(session, stage)
                    else:
                        raise RuntimeError("TEST missing wait " + stage)
                    print("TEST", stage, Counter(list(io.steps.values())[before:]), flush=True)
                expected = [(6, 11), (4, 13), (4, 12), (6, 17), (6, 17), (8, 18),
                            (4, 14), (6, 19), (5, 15), (5, 15), (4, 12), (8, 11)]
                index = {("core", n): pair for n, pair in enumerate(expected, 1)}
                index.update({("core2", 1): (4, 12), ("core2", 2): (4, 12), ("core2", 3): (6, 17)})
                same("closed order index", io.closed, index)
                print("TEST simulated waits", io.waits, "terminal orders", len(io.closed))
                same("two schedule delays in simulated clock", io.waits[1:], [86400-12, 86400-12])
                os.write(request, b"end\n")
                same("forge exit", proc.wait(timeout=20), 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                os.close(request)
                os.close(reply)
                log.seek(0)
                print(log.read()[-1600:])


if __name__ == "__main__":
    main()
