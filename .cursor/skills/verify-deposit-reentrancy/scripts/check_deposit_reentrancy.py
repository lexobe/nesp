#!/usr/bin/env python3
"""Regenerate DepositReentrancy TLC constants from NESPCore.sol and model-check them.

Exit 0: both invariants hold for the constants extracted from the current source.
Exit 1: TLC violated DepositAtomic or TerminalEscrow. That is a property failure.
Exit 2: the source no longer has the shape this model describes, or the tool failed
        before a verdict. That is a modeling or tooling error, not a passing check.

Usage, from the repo root:
  python3 .cursor/skills/verify-deposit-reentrancy/scripts/check_deposit_reentrancy.py
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

TLC_VERSION = "1.7.4"
TLC_TLC_VERSION = "2.19"
JAR_URL = f"https://github.com/tlaplus/tlaplus/releases/download/v{TLC_VERSION}/tla2tools.jar"
JAR_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"

ROOT = Path(__file__).resolve().parents[4]
SKILL = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "CONTRACTS" / "core" / "NESPCore.sol"
MODEL = SKILL / "model"
SPEC = MODEL / "DepositReentrancy.tla"
OUT = SKILL / "results"
JAR = SKILL / "tools" / f"tla2tools-{TLC_VERSION}.jar"


def fail(code: int, message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


def strip_comments(src: str) -> str:
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        if src.startswith("//", i):
            nxt = src.find("\n", i)
            if nxt < 0:
                break
            i = nxt
            continue
        if src.startswith("/*", i):
            nxt = src.find("*/", i + 2)
            if nxt < 0:
                fail(2, "modeling error: unterminated block comment in NESPCore.sol")
            i = nxt + 2
            continue
        if src[i] in {'"', "'"}:
            quote = src[i]
            out.append(src[i])
            i += 1
            while i < n:
                out.append(src[i])
                if src[i] == "\\":
                    i += 1
                    if i < n:
                        out.append(src[i])
                    i += 1
                    continue
                if src[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        out.append(src[i])
        i += 1
    return "".join(out)


def extract_braced(src: str, open_at: int) -> str:
    if src[open_at] != "{":
        fail(2, "modeling error: expected '{' while extracting a body")
    depth = 0
    for i in range(open_at, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[open_at + 1 : i]
    fail(2, "modeling error: unmatched brace in NESPCore.sol")
    return ""


def find_decl(src: str, kind: str, name: str) -> tuple[str, str]:
    match = re.search(rf"\b{kind}\s+{re.escape(name)}\b", src)
    if not match:
        fail(2, f"modeling error: {kind} {name} is not in CONTRACTS/core/NESPCore.sol")
    paren = src.find("(", match.end())
    if paren < 0:
        fail(2, f"modeling error: {name} has no parameter list")
    depth = 0
    body_at = None
    for i in range(paren, len(src)):
        ch = src[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "{" and depth == 0:
            body_at = i
            break
    if body_at is None:
        fail(2, f"modeling error: {name} has no body")
    header = src[match.start() : body_at]
    body = extract_braced(src, body_at)
    return header, body


def modifier_locks(body: str) -> bool:
    if body.count("_;") != 1:
        fail(
            2,
            "modeling error: modifier nonReentrant no longer has exactly one _;"
            " placeholder, so the lock is not the one step this model uses",
        )
    pre, post = body.split("_;")
    if "_locked != 1" not in pre or not re.search(r"_locked\s*=\s*2", pre):
        fail(
            2,
            "modeling error: modifier nonReentrant does not acquire _locked = 2"
            " before its body, so this model does not describe it",
        )
    if not re.search(r"_locked\s*=\s*1", post):
        fail(
            2,
            "modeling error: modifier nonReentrant does not release _locked = 1"
            " after its body, so this model does not describe it",
        )
    return True


def keyword_guard(header: str, name: str) -> bool:
    return re.search(r"\bnonReentrant\b", header) is not None


def escrow_write_after_transfer(body: str) -> bool:
    transfer_at = body.find("safeTransferFrom")
    write = re.search(r"order\.escrow\s*\+=\s*amount", body)
    if transfer_at < 0 or write is None:
        fail(
            2,
            "modeling error: _depositEscrow no longer contains both safeTransferFrom"
            " and order.escrow += amount, so the two-step yield is gone",
        )
    return transfer_at < write.start()


def cancel_matches(src: str) -> None:
    header, entry = find_decl(src, "function", "cancelOrder")
    _, body = find_decl(src, "function", "_cancel")
    if ("cancelOrder(uint256orderId,uint256expectedE)" not in "".join(header.split())
            or not "".join(entry.split()).endswith(
                "if(order.escrow!=expectedE)revertErrInvalidAmount();_cancel(orderId,false);"
            )):
        fail(2, "modeling error: expected checked cancellation via _cancel")

    if "OrderState.Cancelled" not in body or not re.search(r"order\.escrow\s*=\s*0", body):
        fail(
            2,
            "modeling error: cancelOrder no longer sets OrderState.Cancelled and"
            " order.escrow = 0 in one external-call-free body",
        )
    if any("safeTransfer" in part or ".call" in part for part in (entry, body)):
        fail(
            2,
            "modeling error: cancelOrder now has an external call, so CallbackCancel"
            " is no longer one indivisible step",
        )


def bool_word(value: bool) -> str:
    return "TRUE" if value else "FALSE"


def ensure_jar() -> None:
    if JAR.is_file():
        digest = hashlib.sha256(JAR.read_bytes()).hexdigest()
        if digest == JAR_SHA256:
            return
        fail(2, f"tooling error: {JAR} sha256 is {digest}, expected {JAR_SHA256}")
    JAR.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {JAR_URL}")
    try:
        urllib.request.urlretrieve(JAR_URL, JAR)
    except Exception as exc:  # noqa: BLE001 — surface the download failure as tooling
        fail(2, f"tooling error: could not download tla2tools {TLC_VERSION}: {exc}")
    digest = hashlib.sha256(JAR.read_bytes()).hexdigest()
    if digest != JAR_SHA256:
        JAR.unlink(missing_ok=True)
        fail(2, f"tooling error: downloaded jar sha256 is {digest}, expected {JAR_SHA256}")


def main() -> None:
    if not SOURCE.is_file():
        fail(2, f"modeling error: missing {SOURCE}")
    if not SPEC.is_file():
        fail(2, f"modeling error: missing {SPEC}")
    src = strip_comments(SOURCE.read_text())
    _, modifier_body = find_decl(src, "modifier", "nonReentrant")
    locks = modifier_locks(modifier_body)
    deposit_header, _ = find_decl(src, "function", "depositEscrow")
    create_header, _ = find_decl(src, "function", "createAndDeposit")
    _, deposit_body = find_decl(src, "function", "_depositEscrow")
    cancel_matches(src)

    flags = {
        "DepositEscrowGuarded": keyword_guard(deposit_header, "depositEscrow") and locks,
        "CreateAndDepositGuarded": keyword_guard(create_header, "createAndDeposit") and locks,
        "CancelGuarded": keyword_guard(find_decl(src, "function", "cancelOrder")[0], "cancelOrder") and locks,
        "EscrowWriteAfterTransfer": escrow_write_after_transfer(deposit_body),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    cfg_path = OUT / "DepositReentrancy.cfg"
    cfg_lines = ["CONSTANTS"]
    for name, value in flags.items():
        cfg_lines.append(f"{name} = {bool_word(value)}")
        print(f"extracted {name}={bool_word(value)}")
    cfg_lines += [
        "SPECIFICATION Spec",
        "INVARIANT DepositAtomic",
        "INVARIANT TerminalEscrow",
        "",
    ]
    cfg_path.write_text("\n".join(cfg_lines))
    print(f"config={cfg_path}")
    print(f"source={SOURCE.relative_to(ROOT)}")

    ensure_jar()
    meta = OUT / "tlc-meta"
    meta.mkdir(parents=True, exist_ok=True)
    cmd = [
        "java",
        "-XX:+UseParallelGC",
        "-cp",
        str(JAR),
        "tlc2.TLC",
        "-workers",
        "1",
        "-config",
        str(cfg_path),
        "-metadir",
        str(meta),
        "DepositReentrancy.tla",
    ]
    print("running TLC", TLC_TLC_VERSION, "from tla2tools", TLC_VERSION)
    proc = subprocess.run(cmd, cwd=MODEL, text=True, capture_output=True)
    log_path = OUT / "tlc.txt"
    log_path.write_text(proc.stdout + "\n" + proc.stderr)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    print(f"tlc_log={log_path}")
    combined = proc.stdout + proc.stderr
    if proc.returncode == 0 and "No error has been found" in combined:
        if "Error: Invariant" in combined:
            fail(2, "tooling error: TLC reported both a pass and an invariant error")
        print("verdict=pass")
        return
    if "Error: Invariant" in combined or "is violated" in combined:
        print(
            "verdict=fail property. Read this TLC log with the pstack /statechart skill."
            " StartDepositEscrow and StartDepositCreateAndDeposit are the entry through"
            " the start of safeTransferFrom. CallbackCancel is cancelOrder from the token."
            " TransferReturn is the escrow write after that call, when the source writes"
            " escrow after the transfer. Do not treat this as a modeling error.",
            file=sys.stderr,
        )
        sys.exit(1)
    fail(2, f"tooling or modeling error: TLC exited {proc.returncode} without an invariant verdict")


if __name__ == "__main__":
    main()
