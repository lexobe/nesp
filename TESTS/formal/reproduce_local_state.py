#!/usr/bin/env python3
"""Reproduce the two local-state queries and concrete negative controls offline.

Use SOLC for the compiler and put z3 4.13.3 on PATH, as in formal.yml.
All mutations are confined to a new scratch directory. Original files are read only.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
NEGATIVE_TIMEOUT = """// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;
import {NESPCoreModel} from "./generated/NESPCoreModel.sol";
import {OrderState,ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
contract SpecNegativeTimeout is NESPCoreModel { function proveNegative() external {
        require(msg.sender == address(3));
        _orders[1].client = address(2);
        _orders[1].contractor = address(1);
        _orders[1].tokenAddr = address(0);
        _orders[1].feeRecipient = address(0);
        _orders[1].feeBps = 0;
        _orders[1].state = OrderState.Reviewing;
        _orders[1].escrow = 1;
        _orders[1].readyAt = 0;
        _orders[1].revSec = 0;
        modelCreditsOutsideParties = 0;
        timeoutSettle(1);
        assert(modelCreditsOutsideParties == 0);
}}
"""
NEGATIVE_FORFEIT = """// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;
import {NESPCoreEscrowModel} from "./generated/NESPCoreEscrowModel.sol";
import {OrderState,ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
contract SpecNegativeForfeit is NESPCoreEscrowModel { function proveNegative() external {
        nextOrderId = 2;
        _order.client = address(2);
        _order.tokenAddr = address(1);
        _order.forfeitPolicy = ForfeitPolicy.Lock;
        _order.state = OrderState.Disputing;
        _order.escrow = 1;
        _order.disputeStart = 0;
        _order.disSec = 0;
        lockedForfeitBalance[address(0)] = 0;
        timeoutForfeit(1);
        assert(lockedForfeitBalance[address(0)] == 0);
}}
"""


def run(solc, base, spec, contract, budget, output):
    command = [solc, "--base-path", str(base), "--model-checker-engine", "chc", "--model-checker-targets", "assert",
               "--model-checker-contracts", spec + ":" + contract, "--model-checker-timeout", str(budget),
               "--model-checker-show-proved-safe", "--model-checker-show-unproved", str(base / spec)]
    started = time.monotonic()
    process = subprocess.run(command, capture_output=True, text=True, timeout=2 * budget / 1000 + 120)
    log = process.stdout + process.stderr
    output.write_text(log)
    result = {"contract": contract, "seconds": round(time.monotonic() - started, 2), "command": command,
              "compiler_exit": process.returncode, "safe": log.count("Assertion violation check is safe"),
              "unknown": log.count("Assertion violation might happen"),
              "counterexamples": log.count("Assertion violation happens here"),
              "errors": len(re.findall(r"^Error|Error during interaction|bad_alloc|Uncaught exception", log, re.M))}
    if process.returncode != 0:
        result["errors"] += 1
    if result["safe"] + result["unknown"] + result["counterexamples"] == 0:
        result["errors"] += 1  # A missing/disabled solver is not a successful query.
    print(json.dumps(result), flush=True)
    return result, log


def verify_positive(contract, log):
    if re.search(r"^Error|Error during interaction|bad_alloc|Uncaught exception", log, re.M) or "Assertion violation happens here" in log:
        return False
    if contract == "SpecLocalTimeout":
        source = ROOT / "TESTS/formal/LocalTimeoutSpec.sol"
        target = next(i for i, line in enumerate(source.read_text().splitlines(), 1)
                      if "assert(modelCreditsOutsideParties == 0)" in line)
        safe_lines = {int(n) for n in re.findall(r"Assertion violation check is safe!\s+--> (?:[^:\n]+/)?LocalTimeoutSpec\.sol:(\d+):", log)}
        return target in safe_lines
    source = ROOT / "TESTS/formal/LocalForfeitSpec.sol"
    required = {i for i, line in enumerate(source.read_text().splitlines(), 1) if line.strip().startswith("assert(")}
    safe_lines = {int(n) for n in re.findall(r"Assertion violation check is safe!\s+--> (?:[^:\n]+/)?LocalForfeitSpec\.sol:(\d+):", log)}
    return len(required) == 9 and required.issubset(safe_lines) and "Assertion violation might happen" not in log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="New directory; refuses to overwrite an existing one")
    parser.add_argument("--negative-only", action="store_true")
    parser.add_argument("--verify-log", help="Require the target positive properties to be proved in an existing log")
    parser.add_argument("--contract", choices=["SpecLocalTimeout", "SpecLocalForfeit"])
    parser.add_argument("--timeout-ms", type=int, default=600000)
    args = parser.parse_args()
    if args.verify_log:
        if not args.contract:
            parser.error("--verify-log needs --contract")
        proved = verify_positive(args.contract, pathlib.Path(args.verify_log).read_text())
        print(json.dumps({"contract": args.contract, "required_properties_proved": proved}))
        return 0 if proved else 1
    if not args.out:
        parser.error("--out is required for reproduction")
    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    solc = os.environ.get("SOLC", "solc")
    if not shutil.which("z3"):
        # Match run-smtchecker.sh: CI installs libz3 and exposes its path via
        # LIBZ3, while the CLI may not be on PATH. The CHC shim uses that library.
        os.environ["PATH"] = str(ROOT / "TESTS/formal/z3shim") + os.pathsep + os.environ.get("PATH", "")
    subprocess.run(["python3", str(ROOT / "TESTS/formal/check_local_state.py")], check=True)
    subprocess.run(["python3", str(ROOT / "TESTS/formal/extract_model.py"), "--check"], cwd=ROOT, check=True)
    results, passed = [], True
    if not args.negative_only:
        for spec, contract in [("LocalTimeoutSpec.sol", "SpecLocalTimeout"), ("LocalForfeitSpec.sol", "SpecLocalForfeit")]:
            result, log = run(solc, ROOT, "TESTS/formal/" + spec, contract, args.timeout_ms, out / (contract + ".txt"))
            passed &= verify_positive(contract, log) and not result["errors"]
            results.append(result)
    for kind, model, contract, control, old, new in [
        ("d8", "NESPCoreModel.sol", "SpecNegativeTimeout", NEGATIVE_TIMEOUT,
         "if (payout > 0) _credit(orderId, _orders[orderId].contractor,", "if (payout > 0) _credit(orderId, msg.sender,"),
        ("p5", "NESPCoreEscrowModel.sol", "SpecNegativeForfeit", NEGATIVE_FORFEIT,
         "lockedForfeitBalance[_order.tokenAddr] += amount;", "lockedForfeitBalance[address(0)] += amount;")
    ]:
        base = out / ("negative-" + kind)
        for rel in ("TESTS/formal/generated/" + model, "CONTRACTS/core/Types.sol", "CONTRACTS/interfaces/INESPEvents.sol"):
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, base / rel)
        path = base / "TESTS/formal/generated" / model
        original = path.read_text()
        if original.count(old) != 1:
            raise RuntimeError("negative control anchor changed")
        path.write_text(original.replace(old, new))
        (base / "TESTS/formal/ConcreteNegativeSpec.sol").write_text(control)
        result, _ = run(solc, base, "TESTS/formal/ConcreteNegativeSpec.sol", contract, args.timeout_ms, out / (contract + ".txt"))
        passed &= result["counterexamples"] == 1 and result["errors"] == 0 and result["unknown"] == 0
        results.append(result)
    (out / "result.json").write_text(json.dumps({"passed": bool(passed), "results": results}, indent=2) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
