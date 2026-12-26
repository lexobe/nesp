#!/usr/bin/env python3
"""TEST #29. Verify the frozen Solidity vectors, or print them with --emit."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ORACLE = HERE / "05-独立反推.py"
ORACLE_SHA256 = "8b2b71e801dc0a8557739a8edfe339714eaa5c0fc239e6451c6cbdae7a70ffd6"
STAGES = "IXVDLFCWM"
# Sample, stored stage, time, effective phase. Deadline 100, choice interval 10.
SAMPLES = (
    ("I", 0, 99, 0),
    ("X", 1, 99, 1), ("X=", 1, 100, 9), ("Y", 1, 109, 9),
    ("H=", 1, 110, 10), ("H+", 1, 111, 10),
    ("V", 2, 99, 2), ("V=", 2, 100, 11), ("V+", 2, 101, 11),
    ("D", 3, 99, 3), ("D=", 3, 100, 12), ("D+", 3, 101, 12),
    ("W", 7, 99, 7), ("W=", 7, 100, 13), ("W+", 7, 101, 13),
    ("C", 6, 101, 6), ("L", 4, 101, 4), ("F", 5, 101, 5), ("M", 8, 101, 8),
)


def extend(digest, *words):
    """Static Solidity ABI fields, including booleans, occupy one word each."""
    return sha256(digest + b"".join(int(x).to_bytes(32, "big") for x in words)).digest()


def vectors():
    if not __debug__ or sha256(ORACLE.read_bytes()).hexdigest() != ORACLE_SHA256:
        raise SystemExit("Enable assertions and verify the independent oracle revision")
    model = runpy.run_path(str(ORACLE))
    assert [row[0] for row in SAMPLES] == model["PHASES"]
    total = 0
    hits = Counter()
    for sample, stage, now, phase in SAMPLES:
        domain = 0
        digest = bytes(32)
        rows = 0
        for role, actor in enumerate("BSO"):
            inputs = product((0, 1, 2, 100), (0, 1, 2, 20), *([range(2)] * 4))
            for code, (e, q, r, z, s, m) in enumerate(inputs):
                if not model["_possible"](sample, e, q, r, s):
                    continue
                domain |= 1 << code
                rows += 1
                # No current seller means a putative seller has the outsider role.
                caller = 2 if actor == "S" and not s else role
                amounts = {0: 20, 8: 20, 9: max(0, e - 1), 16: 1, 17: q}
                allowed = 0
                for action in range(20):
                    total += 1
                    result = model["infer"](sample, actor, e, q, r, z, s, m, action)
                    if result is None:
                        continue
                    hits[action] += 1
                    allowed |= 1 << action
                    # Only kernel fields. The adapter owns inbound assets and clock writes.
                    end, ep, qp, grant, _, _, refund, payout, fee, release, lost_e, lost_q, _ = result
                    inp = (phase, caller, action, e, q, amounts.get(action, 0), r, z, m, 250)
                    out = (STAGES.index(end), grant, ep, qp, refund, payout, fee, release, lost_e, lost_q)
                    digest = extend(digest, *inp, *out)
                digest = extend(digest, role, code, phase, allowed)
        assert rows == 3 * bin(domain).count("1")
        name = sample.replace("=", "At").replace("+", "After")
        yield f"""    function testTESTMatrix29_{name}() public pure {{
        _check({stage}, {now}, {rows * 20},
            0x{domain:064x},
            0x{digest.hex()});
    }}"""
    assert (total, sum(hits.values()), len(hits)) == (62640, 3428, 20)


if __name__ == "__main__":
    block = "\n\n".join(vectors())
    if sys.argv[1:] == ["--emit"]:
        print(block)
    elif sys.argv[1:]:
        raise SystemExit("Use no arguments to verify, or --emit to print")
    else:
        source = Path(__file__).with_suffix(".t.sol")
        if not source.read_text().endswith(block + "\n}\n"):
            raise SystemExit("TESTMatrix29.t.sol differs from the independent oracle")
        print("TESTMatrix29 vectors match: 19 samples, 20 actions, 62640 cells (3428 allowed, 59212 denied)")
