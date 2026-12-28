"""TEST local positive run and sensitivity controls using disposable source copies."""
from hashlib import sha256
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
KERNEL = Path("CONTRACTS/issue33/TESTRules33.sol")
SUITE = Path("TESTS/issue33/matrix/TESTMatrix33.t.sol")
CLOCK = "TEST phase mismatch"
OUTPUT = "TEST permission or output mismatch"
CONTROLS = (
    ("equality", "now_ < deadline", "now_ <= deadline", CLOCK, "XAt"),
    ("maker", "i.maker != i.actor", "i.maker == i.actor", OUTPUT, "D"),
    ("compensation", "o.compensation = a == 22 ? i.y : 0;", "o.compensation = 0;", OUTPUT, "V"),
    ("fee", "gross / 10_000", "gross / 20_000", OUTPUT, "edgeX"),
    ("clock-independence", "if (a == 7) return buyer && p == 2;",
     "if (a == 7) return buyer && i.matches && p == 2;", OUTPUT, "V"),
)


def run():
    if not __debug__:
        raise RuntimeError("Assertions required")
    scratch = ROOT / "cache/matrix33"
    scratch.mkdir(parents=True, exist_ok=True)
    suite = (ROOT / SUITE).read_bytes()
    source = (ROOT / KERNEL).read_text()
    tools = [shutil.which(k) for k in ("forge", "solc-0.8.24")]
    if not all(tools):
        raise SystemExit("Put forge and solc-0.8.24 on PATH")
    print("TEST kernel SHA256", sha256(source.encode()).hexdigest())
    for name, before, after, message, witness in (("baseline", "", "", "", ""), *CONTROLS):
        with tempfile.TemporaryDirectory(prefix="TEST-", dir=scratch) as tmp:
            path = Path(tmp)
            if before:
                assert source.count(before) == 1, name
            (path / KERNEL).parent.mkdir(parents=True)
            (path / KERNEL).write_text(source.replace(before, after) if before else source)
            (path / SUITE).parent.mkdir(parents=True)
            (path / SUITE).write_bytes(suite)
            (path / "foundry.toml").write_text(
                '[profile.default]\nsrc="CONTRACTS"\ntest="TESTS"\nlibs=[]\nevm_version="cancun"\n'
                "optimizer=true\noptimizer_runs=200\nvia_ir=false\n")
            env = dict(HOME=tmp, PATH=os.environ["PATH"], GIT_CEILING_DIRECTORIES=str(scratch), NO_COLOR="1")
            cmd = [tools[0], "test", "--root", tmp, "--offline", "--use", tools[1], "--color", "never"]
            result = subprocess.run(cmd, cwd=path, env=env, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=120)
            lines = result.stdout.splitlines()
            failed = [s for s in lines if "[FAIL" in s and message in s and "testTESTMatrix33_" + witness + "()" in s]
            positive = result.returncode == 0 and "21 passed; 0 failed; 0 skipped" in result.stdout
            negative = result.returncode != 0 and bool(failed)
            if not (negative if before else positive):
                raise RuntimeError((name, result.returncode, result.stdout))
            print("TEST", name, "exit", result.returncode, failed[0] if before else "21/21")
    assert source == (ROOT / KERNEL).read_text() and suite == (ROOT / SUITE).read_bytes()


if __name__ == "__main__":
    run()
