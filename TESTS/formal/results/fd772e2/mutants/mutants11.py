#!/usr/bin/env python3
import json, os, pathlib, subprocess, sys, time, hashlib
W = pathlib.Path(os.environ.get("MUTW", "/tmp/claude-1000/s/130166842906/scratchpad/mutw11"))
OUT = pathlib.Path("/tmp/claude-1000/s/130166842906/scratchpad/final11/mutants")
CORE = W / "CONTRACTS/core/NESPCore.sol"
GEN = [W / "TESTS/formal/generated/NESPCoreModel.sol", W / "TESTS/formal/generated/NESPCoreEscrowModel.sol"]
ENV = dict(os.environ, PATH="/home/lexobe/.foundry/bin:/home/lexobe/.local/bin:/usr/local/bin:/usr/bin:/bin", HOME="/home/lexobe",
           FOUNDRY_DISABLE_REMOTE_LOOKUPS="1", JAVA_HOME="/home/lexobe/.cache/nesp-verify/tools/jdk/jdk-21.0.13.1+2-jre")
ENV["PATH"] = ENV["JAVA_HOME"] + "/bin:" + ENV["PATH"]
SOLC = "/home/lexobe/.local/share/svm/0.8.31/solc-0.8.31"
mutants = json.load(open("/tmp/claude-1000/s/130166842906/scratchpad/mutants11.json"))
only = set(sys.argv[1:])
orig = CORE.read_bytes()
gen_orig = [g.read_bytes() for g in GEN]
h = lambda b: hashlib.sha256(b).hexdigest()[:16]
summary = OUT / "summary.txt"
OUT.mkdir(parents=True, exist_ok=True)
def run(cmd, log, timeout=None, env=None):
    t = time.time()
    with open(log, "w") as f:
        r = subprocess.run(cmd, cwd=W, env=env or ENV, stdout=f, stderr=subprocess.STDOUT, shell=isinstance(cmd, str), timeout=timeout)
    return r.returncode, int(time.time() - t)
with open(summary, "a") as S:
    S.write("start %s core %s\n" % (time.strftime("%FT%T"), h(orig)))
    for m in mutants:
        mid, old, new, specs, tmo = m[0], m[1], m[2], m[3], m[4]
        extra = m[5] if len(m) > 5 else ""
        if only and mid not in only:
            continue
        d = OUT / mid
        d.mkdir(parents=True, exist_ok=True)
        src = orig.decode()
        assert src.count(old) == 1, mid
        CORE.write_text(src.replace(old, new))
        import difflib
        (d / "mutation.diff").write_text("".join(difflib.unified_diff(src.splitlines(True), CORE.read_text().splitlines(True), "a/CONTRACTS/core/NESPCore.sol", "b/CONTRACTS/core/NESPCore.sol")))
        try:
            rc, _ = run(["python3", "TESTS/formal/extract_model.py"], d / "extract.txt")
            frc, fs = run("forge test --no-match-path 'TESTS/onchain/*'", d / "forge.txt", timeout=1800)
            fails = [l.split("]", 1)[1].strip() for l in open(d / "forge.txt") if l.startswith("[FAIL")]
            S.write("%s forge exit=%s secs=%s failing=%d %s\n" % (mid, frc, fs, len(fails), "; ".join(fails)[:900]))
            if specs:
                e = dict(ENV, SOLC=SOLC, SMT_TIMEOUT_MS=str(tmo), OUT_DIR=str(d))
                crc, cs = run("ulimit -v 2600000; TESTS/formal/run-smtchecker.sh " + specs, d / "runner.txt", env=e, timeout=6000)
                lines = [l.strip() for l in open(d / "runner.txt") if "proved=" in l]
                S.write("%s chc exit=%s secs=%s %s\n" % (mid, crc, cs, " | ".join(lines)))
            if extra == "poolframe":
                prc, _ = run(["python3", "TESTS/formal/check_pool_frame.py"], d / "pool-frame.txt")
                S.write("%s pool-frame exit=%s %s\n" % (mid, prc, [l.strip() for l in open(d / "pool-frame.txt") if l.startswith("FAIL")]))
            if extra == "reentrancy":
                rrc, _ = run(["python3", ".cursor/skills/verify-reentrancy/scripts/check.py"], d / "cursor-reentrancy.txt")
                S.write("%s cursor-reentrancy exit=%s %s\n" % (mid, rrc, [l.strip() for l in open(d / "cursor-reentrancy.txt") if "FAIL" in l or "verdict" in l or "guard setForfeitPolicy" in l]))
        finally:
            CORE.write_bytes(orig)
            subprocess.run(["python3", "TESTS/formal/extract_model.py"], cwd=W, env=ENV, capture_output=True)
            ok = CORE.read_bytes() == orig and all(g.read_bytes() == b for g, b in zip(GEN, gen_orig))
            S.write("%s restored=%s\n" % (mid, ok))
            S.flush()
            if not ok:
                sys.exit("restore failed after " + mid)
    S.write("end %s\n" % time.strftime("%FT%T"))
