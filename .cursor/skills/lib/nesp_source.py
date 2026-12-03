"""Extract function headers and bodies from CONTRACTS/core/NESPCore.sol.

The verification skills use this so a TLA+ constant or a guard list comes from
the current source. A comment cannot satisfy a check: comments are stripped
before the search.
"""

from __future__ import annotations

import re
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(message)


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
                fail("modeling error: unterminated block comment in NESPCore.sol")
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
        fail("modeling error: expected '{' while extracting a body")
    depth = 0
    for i in range(open_at, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[open_at + 1 : i]
    fail("modeling error: unmatched brace in NESPCore.sol")
    return ""


def find_decl(src: str, kind: str, name: str) -> tuple[str, str]:
    match = re.search(rf"\b{kind}\s+{re.escape(name)}\b", src)
    if not match:
        fail(f"modeling error: {kind} {name} is not in CONTRACTS/core/NESPCore.sol")
    paren = src.find("(", match.end())
    if paren < 0 and kind == "function":
        fail(f"modeling error: {name} has no parameter list")
    start = paren if paren >= 0 else match.end()
    depth = 0
    body_at = None
    for i in range(start, len(src)):
        ch = src[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "{" and depth == 0:
            body_at = i
            break
    if body_at is None:
        fail(f"modeling error: {name} has no body")
    header = src[match.start() : body_at]
    body = extract_braced(src, body_at)
    return header, body


def load_core(root: Path) -> str:
    path = root / "CONTRACTS" / "core" / "NESPCore.sol"
    if not path.is_file():
        fail(f"modeling error: missing {path}")
    return strip_comments(path.read_text())


def header_has(header: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", header) is not None


def guarded(header: str) -> bool:
    return header_has(header, "nonReentrant")


def assignment_count(src: str, field: str) -> int:
    # A comparison (`==`) is not a write. The second `=` must not be part of `==`.
    return len(re.findall(rf"order\.{re.escape(field)}\s*=(?!=)", src))
