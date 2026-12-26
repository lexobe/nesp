"""TEST read-only transport diagnosis on each isolated runner. No release or signing authority."""
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import TESTCheck as gate
import TESTFunds as funds
import TESTPreflight as preflight
from TESTAudit import Reader
from TESTTransport import number, require

MAIN = "1067d5bedf42243acd978479c2e91b5715d5dbf2"
PR = dict(pr=31, branch="TEST-binding29", head="2869cff9151db2a0de727cf7036684eeab84fc79",
          base="2cd08077208238563b93bb58202763ff7ff33e43")
MERGE = "3d9338fd07988c493645dbb58710e3974b9accc3"
RUN, ASSET = 51925476595, 17903403439
DIGEST = "84b6a4091bf0706d49ce95229bc5041d4a21c1372e7b509411876db1186de2ef"
SIZE = 530632
BLOCK = 73639771
PREDECESSOR = "e3337b3eba7e9b7854ee6520d52f9b9ddcd190074bffcb7a76162ce62da84294"
ZERO = "0x" + "00" * 20
# Selectors from the pinned public #25 ABI, verified offline with cast sig.
SELECTOR = {"governance()": "0x5aa6e675", "paused()": "0x5c975abb", "pauseEta()": "0x723ef9e3",
            "cancelPause()": "0x08a8e076", "ErrUnauthorized()": "0xcc12cef6"}


def rehearsal():
    """A fresh fetch in this job only. The release gate still fetches its own complete evidence."""
    run = gate.get(f"actions/runs/{RUN}")
    require(run["id"] == RUN and run["event"] == "pull_request" and run["run_attempt"] == 1
            and run["head_sha"] == PR["head"] and run["head_branch"] == PR["branch"]
            and run["workflow_id"] == gate.binding.WORKFLOWS["testnet-rehearsal.yml"]
            and run["path"] == ".github/workflows/testnet-rehearsal.yml"
            and run["status"] == "completed" and run["conclusion"] == "success"
            and all(gate.binding.repository(run[k]) for k in ("repository", "head_repository")),
            "fixed PR rehearsal identity")
    # A merged PR may have an empty relation list. Both commit ids and the exact ZIP remain pinned.
    gate.binding.association(run["pull_requests"], PR)
    asset = gate.get(f"actions/artifacts/{ASSET}")
    gate.binding.bound_artifact(asset, run)
    require(asset["id"] == ASSET and asset["name"] == "testnet-rehearsal"
            and asset["size_in_bytes"] == SIZE and asset["digest"] == "sha256:" + DIGEST,
            "fixed rehearsal archive identity")
    state = gate.archive(asset, run, "state/current.json")
    require(state["chain_id"] == 84532 and state["active"] is None and len(state["runs"]) == 1,
            "rehearsal state")
    (record,) = state["runs"].values()
    require(record["stage"] == record["status"] == "done" and record["commit"] == MERGE
            and record["manifest"]["commit"] == MERGE and record["replay"]["core"].count("100.00%") == 4,
            "incomplete rehearsal")
    return dict(main=MAIN, pr=31, testMerge=MERGE, run=RUN, artifact=ASSET, size=SIZE, sha256=DIGEST)


def predecessor(state):
    """Only public fields of the previously accepted #25 state are needed."""
    require(state["chain_id"] == 84532 and state["active"] is None, "predecessor state")
    old = state["runs"][gate.PREVIOUS]
    require(gate.predecessor_acceptance.digest(old) == PREDECESSOR
            and old["commit"] == gate.OLD_COMMIT and old["stage"] == old["status"] == "done"
            and old["final"]["block"] == BLOCK, "unrecognized historical record")
    gov, core = old["roles"]["gov"].lower(), old["contracts"]["core"].lower()
    require(old["final"]["core"]["governance"].lower() == gov and gov != ZERO
            and old["final"]["core"]["address"].lower() == core and core != ZERO, "historical role")
    return gov, core, old["runtime_sha256"]


def history(url, previous):
    """#25 cancelPause checks governance. This is not a #29 zero-caller guard test."""
    gov, core, runtime = previous
    height = hex(BLOCK)

    def read(signature, sender=None):
        call = dict(to=core, data=SELECTOR[signature])
        if sender is not None:
            call["from"] = sender
        return "eth_call", [call, height]

    reader = Reader(url, False)
    chain, block, code, owner, paused, eta, rejected = reader.batch([
        ("eth_chainId", []), ("eth_getBlockByNumber", [height, False]), ("eth_getCode", [core, height]),
        read("governance()"), read("paused()"), read("pauseEta()"), read("cancelPause()", ZERO)])
    require(number(chain) == 84532 and number(block["number"]) == BLOCK
            and re.fullmatch("0x[0-9a-f]{64}", block["hash"]) and int(block["hash"], 16)
            and code.startswith("0x") and gate.sha(bytes.fromhex(code[2:])) == runtime, "historical code")
    require(number(owner) == int(gov, 16) and number(paused) == number(eta) == 0
            and rejected == {"revert": SELECTOR["ErrUnauthorized()"]}, "historical calls")
    return block["hash"]


def preview(gov):
    result = preflight.verify_readonly(gov)
    require(result["authorized"] is False and result["chainId"] == 84532
            and result["forecastWei"] == funds.AMOUNT and result["afterReservesWei"] >= 0
            and result["plan"] == funds.reserve(result["quotes"]), "balance and fee preflight")
    return dict(sources=2, reservesSufficient=True, block=result["snapshot"]["block"])


def diagnose(env):
    require(env["GITHUB_REPOSITORY"] == gate.REPO and env["GITHUB_REF"] == "refs/heads/main"
            and env["GITHUB_WORKFLOW_REF"] == "lexobe/nesp/.github/workflows/TEST-launch29.yml@refs/heads/main"
            and env["GITHUB_EVENT_NAME"] == "workflow_dispatch" and env["TEST29_STEP"] == "transport"
            and env["GITHUB_JOB"] in ("check", "audit"), "diagnostic scope")
    require(funds.PROVIDERS == ("https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com"),
            "fixed public providers")
    checks = {}

    def attempt(name, operation):
        start = time.monotonic()
        try:
            value = operation()
            checks[name] = dict(ok=True, result=value)
            return value
        except Exception:
            # No exception text, HTTP response, headers, tokens or redirect locations in the artifact.
            checks[name] = dict(ok=False)
        finally:
            checks[name]["milliseconds"] = round(1000 * (time.monotonic() - start))

    attempt("rehearsal", rehearsal)
    state = Path(env["TEST29_STATE"]) / "current.json"
    matched = False
    try:
        previous = predecessor(json.loads(state.read_bytes()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        checks["historicalState"] = dict(ok=False)
    else:
        hashes = [attempt(name, lambda: history(url, previous))
                  for name, url in zip(("historyA", "historyB"), funds.PROVIDERS)]
        attempt("feesAndBalances", lambda: preview(previous[0]))
        matched = hashes[0] is not None and hashes[0] == hashes[1]
    return dict(scope="TEST transport only", job=env["GITHUB_JOB"], chainId=84532, authorized=False,
                historicalBlock=BLOCK, historicalAgreement=matched, checks=checks,
                passed=matched and all(x["ok"] for x in checks.values()))


def main():
    try:
        require(len(sys.argv) == 1, "no overrides")
        report = diagnose(os.environ)
    except Exception:
        report = dict(scope="TEST transport only", authorized=False, passed=False)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
