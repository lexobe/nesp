#!/usr/bin/env python3
"""Offline preflight for the NESP Ubuntu ARM64 runner image. Never installs tools."""
import argparse
import hashlib
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path("/opt/nesp")
BIN = ROOT / "bin"
ENV = ROOT / "venv"
Z3 = ENV / "bin/z3"
LIB = ENV / "lib/python3.12/site-packages/z3/lib/libz3.so"
BUILD = BIN / "solc-0.8.24"
CHC = BIN / "solc-0.8.31"
JAR = ROOT / "tla2tools-1.7.4.jar"
FOUNDRY = ("forge", "cast", "anvil")
# SHA-256 of installed files, not the containing archives. See README for provenance.
PINS = {
    BIN / "forge": "d933c8a7b3f788016924aa1b2b5449d37afb5f3063e7fd1522429ac67e9073db",
    BIN / "cast": "521ab0f082ae644cef8036bfdc93edac23a3100c0ea8a7905c76c55326a40786",
    BIN / "anvil": "b3abd391ce40c1cfef4a7558a5672dc18988e35ad555022fd41c7e95aa379453",
    BIN / "chisel": "53587857eef1e7e68eebde18d2268fe8963f67b61d97fcfacc9368e9b8e2a092",
    BUILD: "fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f",
    CHC: "acf358d82da7db033debb2f4db11e1c9cfcb02b0cb5b5ddbb9635ad817b41bdd",
    Z3: "fa1dd4a8e7e72d40fe86e5dfe40cf110288001086e3a0c63c171293ec9011682",
    LIB: "4da2bb3189b8fa131a6d5a1ee5dac1b1a82792a4ba8a0374b0df4715eb85d82a",
    JAR: "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88",
}
Z3_PY = "52afa7086c051a8ca20392c8de5f1c7c6a4d7aa6983a5a4e9bd03dd3608db154"
MODES = {
    "build": {"foundry", "tlc", "z3"},
    "chain": {"foundry"},
    "formal": {"chc", "z3"},
    "summary": set(),
    "state": {"gh"},
    "testnet": {"foundry", "gh"},
    "sign": {"foundry", "gh"},
}
MODES["all"] = set.union(*MODES.values())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pinned(path):
    require(digest(path) == PINS[path], f"SHA-256 mismatch: {path}")
    if path == JAR:
        return
    with path.open("rb") as f:
        header = f.read(20)
    # ELF64, little endian. Only the build compiler is translated by Rosetta.
    machine = 62 if path == BUILD else 183
    require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == machine,
            f"wrong ELF architecture: {path}")
    require(path == LIB or os.access(path, os.X_OK), f"not executable: {path}")


def version(path, pattern, arg="--version"):
    result = subprocess.run([str(path), arg], check=True, timeout=30, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(re.search(pattern, result.stdout, re.M), f"unexpected version: {path}")
    print(path, result.stdout.splitlines()[0])


def verify(mode):
    parts = MODES[mode]
    require(sys.platform == "linux" and platform.machine() == "aarch64", "requires Linux ARM64")
    release = platform.freedesktop_os_release()
    require((release["ID"], release["VERSION_ID"]) == ("ubuntu", "24.04"), "requires Ubuntu 24.04")
    require(__debug__ and sys.version_info[:2] == (3, 12) and Path(sys.prefix) == ENV,
            "requires the preinstalled Python 3.12 venv with assertions enabled")
    require(not os.getenv("PYTHONOPTIMIZE"), "PYTHONOPTIMIZE must be unset")
    for tool in ("git", "bash", "tar", "sed", "grep"):
        require(shutil.which(tool), f"missing {tool}")
    values = {"PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    if mode in ("chain", "all"):
        require(shutil.which("ss"), "missing ss (iproute2)")
    if "gh" in parts:
        require(shutil.which("gh") == "/usr/bin/gh", "expected /usr/bin/gh on PATH")
        version("/usr/bin/gh", r"^gh version 2\.")
    if "foundry" in parts:
        for name in FOUNDRY:
            override = Path.home() / ".foundry/bin" / name
            if override.exists():
                require(override.samefile(BIN / name), f"unexpected home override: {name}")
        for name in FOUNDRY + (("chisel",) if mode == "all" else ()):
            pinned(BIN / name)
            version(BIN / name, rf"^{name} Version: 1\.10\.1$")
        pinned(BUILD)
        version(BUILD, r"^Version: 0\.8\.24\+commit\.e11b9ed9\b")
        values.update(FOUNDRY_SOLC=str(BUILD), FOUNDRY_OFFLINE="true", FOUNDRY_DISABLE_REMOTE_LOOKUPS="1")
    if "chc" in parts:
        pinned(CHC)
        version(CHC, r"^Version: 0\.8\.31\+commit\.fd3a2265\b")
        values["SOLC"] = str(CHC)
    if "z3" in parts:
        pinned(Z3)
        pinned(LIB)
        package = LIB.parents[1]
        h = hashlib.sha256()
        for py in sorted(package.rglob("*.py")):
            h.update(py.relative_to(package.parent).as_posix().encode() + b"\0" + bytes.fromhex(digest(py)))
        require(h.hexdigest() == Z3_PY, "z3py source mismatch")
        version(Z3, r"^Z3 version 4\.13\.3 - 64 bit$")
        from importlib.metadata import version as installed
        import z3
        require(installed("z3-solver") == "4.13.3.0" and z3.get_version()[:3] == (4, 13, 3)
                and Path(z3.__file__).parent == package, "wrong z3-solver package or native version")
        values["LIBZ3"] = str(LIB)
    if "tlc" in parts:
        version("/usr/bin/java", r'^openjdk version "21[."]', "-version")
        pinned(JAR)
    return values


def checkout(mode):
    # PRs build the synthetic merge. Signing works on exactly the gate-selected
    # source. The adapter itself is taken from the trusted workflow revision.
    def revision(path):
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()

    if mode == "state":  # gate/report explicitly track main, even when it advanced
        return
    expected = os.environ["GITHUB_SHA"]
    if mode == "sign":
        require(revision(".runner-adapter") == expected, "unexpected workflow adapter")
        expected = os.environ["NESP_SELECTED_SOURCE"]
    require(revision(".") == expected, "unexpected checkout")
    if mode == "build":
        require(subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"],
                                        text=True).strip() == "false", "historical replays need full history")


def export(mode, values):
    require((os.environ["RUNNER_OS"], os.environ["RUNNER_ARCH"]) == ("Linux", "ARM64"),
            "unexpected Actions runner")
    checkout(mode)
    # Preserve HOME and all checkout Git settings. The runner supplies a
    # disposable account. Move only the local journey state to its job temp.
    if mode == "chain":
        values["NESPV_ROOT"] = str(Path(os.environ["RUNNER_TEMP"]) / "nesp-verify")
    if mode == "build":
        for skill in ("verify-state-machine", "verify-timing", "verify-reentrancy"):
            dest = Path(".cursor/skills") / skill / "tools" / JAR.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copyfile(JAR, dest)
            require(digest(dest) == PINS[JAR], f"wrong local TLC copy: {dest}")
    with open(os.environ["GITHUB_PATH"], "a") as f:
        print(BIN, ENV / "bin", sep="\n", file=f)
    with open(os.environ["GITHUB_ENV"], "a") as f:
        for name, value in values.items():
            print(f"{name}={value}", file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--actions", action="store_true")
    args = parser.parse_args()
    settings = verify(args.mode)
    if args.actions:
        export(args.mode, settings)
    print("Verified", args.mode, "Ubuntu ARM64 toolchain")
