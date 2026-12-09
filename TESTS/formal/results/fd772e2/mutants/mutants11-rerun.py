#!/usr/bin/env python3
# CHC-only rerun of mutants whose first run (60 s or 120 s per query, host load 6 to 9, nice 19) gave no
# counterexample. Same mutation text as mutants11.json, applied to a separate scratch copy, restored byte for byte.
import json, os, pathlib, subprocess, sys, time, hashlib, difflib
W = pathlib.Path("/tmp/claude-1000/s/130166842906/scratchpad/mutw11b")
OUT = pathlib.Path("/tmp/claude-1000/s/130166842906/scratchpad/final11/mutants")
CORE = W / "CONTRACTS/core/NESPCore.sol"
GEN = [W / "TESTS/formal/generated/NESPCoreModel.sol", W / "TESTS/formal/generated/NESPCoreEscrowModel.sol"]
ENV = dict(os.environ, PATH="/home/lexobe/.local/bin:/usr/local/bin:/usr/bin:/bin", HOME="/home/lexobe")
SOLC = "/home/lexobe/.local/share/svm/0.8.31/solc-0.8.31"
TMO = sys.argv[1]
ids = sys.argv[2:]
mutants = {m[0]: m for m in json.load(open("/tmp/claude-1000/s/130166842906/scratchpad/mutants11.json"))}
orig = CORE.read_bytes(); gen_orig = [g.read_bytes() for g in GEN]
h = lambda b: hashlib.sha256(b).hexdigest()[:16]
with open(OUT / "summary-rerun.txt", "a") as S:
    S.write("start %s core %s timeout_ms %s\n" % (time.strftime("%FT%T"), h(orig), TMO)); S.flush()
    for mid in ids:
        _, old, new, specs = mutants[mid][:4]
        d = OUT / (mid + "-rerun"); d.mkdir(parents=True, exist_ok=True)
        src = orig.decode(); assert src.count(old) == 1, mid
        CORE.write_text(src.replace(old, new))
        (d / "mutation.diff").write_text("".join(difflib.unified_diff(src.splitlines(True), CORE.read_text().splitlines(True), "a/CONTRACTS/core/NESPCore.sol", "b/CONTRACTS/core/NESPCore.sol")))
        try:
            subprocess.run(["python3", "TESTS/formal/extract_model.py"], cwd=W, env=ENV, stdout=open(d / "extract.txt", "w"), stderr=subprocess.STDOUT)
            t = time.time()
            e = dict(ENV, SOLC=SOLC, SMT_TIMEOUT_MS=TMO, OUT_DIR=str(d))
            r = subprocess.run("ulimit -v 2600000; TESTS/formal/run-smtchecker.sh " + specs, cwd=W, env=e, shell=True, stdout=open(d / "runner.txt", "w"), stderr=subprocess.STDOUT)
            lines = [l.strip() for l in open(d / "runner.txt") if "proved=" in l]
            S.write("%s chc exit=%s secs=%d %s\n" % (mid, r.returncode, int(time.time() - t), " | ".join(lines)))
        finally:
            CORE.write_bytes(orig)
            subprocess.run(["python3", "TESTS/formal/extract_model.py"], cwd=W, env=ENV, capture_output=True)
            ok = CORE.read_bytes() == orig and all(g.read_bytes() == b for g, b in zip(GEN, gen_orig))
            S.write("%s restored=%s\n" % (mid, ok)); S.flush()
            if not ok: sys.exit("restore failed after " + mid)
