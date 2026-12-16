"""Allocate and verify one disposable Anvil listener before running any setup."""
import os
import re
import socket
import subprocess
import sys
import time

HOST = "127.0.0.1"


def choose_port(requested=""):
    # The slot is metadata, never a port offset or part of a shell command.
    slot = os.environ.get("NESP_SLOT")
    if slot is not None and not re.fullmatch(r"ci[1-4]", slot):
        raise ValueError("NESP_SLOT must be ci1 through ci4 when set")
    if requested and (not re.fullmatch(r"[1-9][0-9]{0,4}", requested) or int(requested) > 65535):
        raise ValueError("invalid REHEARSE_PORT")
    with socket.socket() as sock:
        sock.bind((HOST, int(requested or 0)))
        return sock.getsockname()[1]


def owns_listener(pid, port):
    if not (pid > 1 and 0 < port <= 65535):
        return False
    if sys.platform == "darwin":
        cmd = ["lsof", "-nP", "-a", "-p", str(pid), f"-iTCP@{HOST}:{port}", "-sTCP:LISTEN", "-Fpn"]
    else:
        cmd = ["ss", "-4ltnpH", f"sport = :{port}"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
    if result.returncode:
        return False
    lines = result.stdout.splitlines()
    if sys.platform == "darwin":
        return f"p{pid}" in lines and f"n{HOST}:{port}" in lines
    for line in lines:
        fields = line.split()
        if len(fields) >= 6 and fields[3] == f"{HOST}:{port}" and f"pid={pid}," in line:
            return True
    return False


def wait_for_node(pid, port, chain_id):
    if chain_id not in (31337, 84532) or pid <= 1 or not 0 < port <= 65535:
        raise ValueError("invalid local node identity")
    rpc = f"http://{HOST}:{port}"
    for _ in range(100):
        os.kill(pid, 0)  # existence check, no signal delivered
        if owns_listener(pid, port):
            p = subprocess.run(["cast", "chain-id", "--rpc-url", rpc], timeout=5, capture_output=True, text=True)
            if p.returncode == 0:
                if p.stdout.strip() != str(chain_id) or not owns_listener(pid, port):
                    raise RuntimeError("local chain ID or listener ownership changed")
                print(f"Verified Anvil pid={pid} rpc={rpc} chain={chain_id}", file=sys.stderr)
                return
        time.sleep(0.1)
    raise RuntimeError(f"Anvil pid={pid} did not own {rpc} on chain {chain_id}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "port":
        print(choose_port(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == "rehearsal":
        wait_for_node(int(sys.argv[2]), int(sys.argv[3]), 84532)
    else:
        sys.exit("expected port [value] or rehearsal PID PORT")
