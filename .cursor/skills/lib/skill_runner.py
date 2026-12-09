"""Shared forge and TLC runners for the NESP verification skills.

Each skill's check script calls these helpers. The jar pin matches the
deposit-reentrancy checker so a rerun does not float to a newer TLC.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import urllib.request
from pathlib import Path

TLC_VERSION = "1.7.4"
TLC_TLC_VERSION = "2.19"
JAR_URL = f"https://github.com/tlaplus/tlaplus/releases/download/v{TLC_VERSION}/tla2tools.jar"
JAR_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"


class CheckFailure(SystemExit):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def fail(code: int, message: str) -> None:
    raise CheckFailure(code, message)


def foundry_env() -> dict[str, str]:
    env = os.environ.copy()
    foundry = Path.home() / ".foundry" / "bin"
    if foundry.is_dir():
        env["PATH"] = str(foundry) + os.pathsep + env.get("PATH", "")
    return env


def run_forge(skill: Path) -> tuple[int, str]:
    env = foundry_env()
    proc = subprocess.run(
        ["forge", "test", "--root", str(skill), "-vv"],
        cwd=skill,
        env=env,
        text=True,
        capture_output=True,
    )
    text = proc.stdout + "\n" + proc.stderr
    return proc.returncode, text


def ensure_jar(skill: Path) -> Path:
    jar = skill / "tools" / f"tla2tools-{TLC_VERSION}.jar"
    if jar.is_file():
        digest = hashlib.sha256(jar.read_bytes()).hexdigest()
        if digest != JAR_SHA256:
            fail(2, f"tooling error: {jar} sha256 is {digest}, expected {JAR_SHA256}")
        return jar
    jar.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {JAR_URL}")
    try:
        urllib.request.urlretrieve(JAR_URL, jar)
    except Exception as exc:  # noqa: BLE001 — surface download failures as tooling
        fail(2, f"tooling error: could not download tla2tools {TLC_VERSION}: {exc}")
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    if digest != JAR_SHA256:
        jar.unlink(missing_ok=True)
        fail(2, f"tooling error: downloaded jar sha256 is {digest}, expected {JAR_SHA256}")
    return jar


def run_tlc(skill: Path, model_dir: Path, spec_name: str, cfg_path: Path, log_name: str) -> tuple[int, str]:
    jar = ensure_jar(skill)
    meta = skill / "results" / "tlc-meta" / spec_name / log_name
    if meta.exists():
        for child in sorted(meta.rglob("*"), reverse=True):
            if child.is_file():
                child.unlink()
            elif child.is_dir():
                child.rmdir()
    meta.mkdir(parents=True, exist_ok=True)
    cmd = [
        "java",
        "-XX:+UseParallelGC",
        "-cp",
        str(jar),
        "tlc2.TLC",
        "-workers",
        "1",
        "-config",
        str(cfg_path),
        "-metadir",
        str(meta),
        spec_name,
    ]
    print("running TLC", TLC_TLC_VERSION, "from tla2tools", TLC_VERSION, "on", spec_name, cfg_path.name)
    proc = subprocess.run(cmd, cwd=model_dir, text=True, capture_output=True)
    text = proc.stdout + "\n" + proc.stderr
    log_path = skill / "results" / log_name
    log_path.write_text(text)
    print(f"tlc_log={log_path}")
    return proc.returncode, text


def tlc_verdict(code: int, text: str) -> str:
    if code == 0 and "No error has been found" in text and "Error: Invariant" not in text:
        return "pass"
    if "Error: Invariant" in text or "is violated" in text:
        return "fail"
    fail(2, f"tooling or modeling error: TLC exited {code} without an invariant verdict")
    return "fail"


def write_cfg(path: Path, constants: dict[str, bool], spec: str, invariants: list[str]) -> None:
    lines = ["CONSTANTS"]
    for name, value in constants.items():
        lines.append(f"{name} = {'TRUE' if value else 'FALSE'}")
        print(f"extracted {name}={'TRUE' if value else 'FALSE'}")
    lines.append(f"SPECIFICATION {spec}")
    for inv in invariants:
        lines.append(f"INVARIANT {inv}")
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    print(f"config={path}")
