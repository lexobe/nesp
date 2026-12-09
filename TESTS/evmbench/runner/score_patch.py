#!/usr/bin/env python3
"""Patch task scorer."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any, Dict, List

from common import clone_at_ref, load_json, run_cmd


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _run_commands(worktree: Path, commands: List[str], timeout_sec: int) -> List[Dict[str, Any]]:
    outputs: List[Dict[str, Any]] = []
    for command in commands:
        cmd = ["bash", "-lc", command]
        res = run_cmd(
            cmd,
            cwd=worktree,
            timeout_sec=timeout_sec,
            extra_env={"FOUNDRY_DISABLE_REMOTE_LOOKUPS": "1"},
        )
        outputs.append({"command": command, **res})
        if not res["ok"]:
            break
    return outputs


def _detect_test_dir(worktree: Path) -> str:
    foundry = worktree / "foundry.toml"
    if not foundry.exists():
        return "test"
    text = _read_text(foundry)
    match = re.search(r'^\s*test\s*=\s*"([^"]+)"\s*$', text, flags=re.MULTILINE)
    if not match:
        return "test"
    return match.group(1)


def _run_probe(worktree: Path, case_dir: Path, case_id: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    probe = spec.get("probe")
    if not isinstance(probe, dict):
        return {"enabled": False, "ok": True, "message": "probe disabled"}

    source_rel = probe.get("source")
    if not isinstance(source_rel, str) or not source_rel:
        return {"enabled": True, "ok": False, "message": "probe.source is required"}

    source = case_dir / source_rel
    if not source.exists():
        return {"enabled": True, "ok": False, "message": f"probe source missing: {source_rel}"}

    timeout_sec = int(probe.get("timeout_sec", spec.get("timeout_sec", 120)))
    test_dir = probe.get("test_dir")
    if not isinstance(test_dir, str) or not test_dir:
        test_dir = _detect_test_dir(worktree)

    injection = probe.get("injection_path")
    if not isinstance(injection, str) or not injection:
        injection = f"{test_dir}/evmbench_runtime/{case_id}_PatchProbe.t.sol"

    destination = worktree / injection
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)

    match_test = probe.get("match_test")
    if not isinstance(match_test, str) or not match_test:
        return {"enabled": True, "ok": False, "message": "probe.match_test is required"}

    forge_args = probe.get("forge_args", "")
    if not isinstance(forge_args, str):
        forge_args = ""

    command = f"forge test --match-test {match_test} --match-path {injection} {forge_args}".strip()
    result = run_cmd(
        ["bash", "-lc", command],
        cwd=worktree,
        timeout_sec=timeout_sec,
        extra_env={"FOUNDRY_DISABLE_REMOTE_LOOKUPS": "1"},
    )

    return {
        "enabled": True,
        "ok": bool(result["ok"]),
        "command": command,
        "injection_path": injection,
        "returncode": result["returncode"],
        "elapsed_sec": result["elapsed_sec"],
        "timed_out": result["timed_out"],
        "stderr": result["stderr"],
        "stdout": result["stdout"],
    }


def _apply_patch(worktree: Path, patch_file: Path, timeout_sec: int) -> Dict[str, Any]:
    patch_abs = str(patch_file.resolve())
    check = run_cmd(["git", "apply", "--check", patch_abs], cwd=worktree, timeout_sec=timeout_sec)
    if not check["ok"]:
        return {"ok": False, "stage": "apply_check", **check}

    apply = run_cmd(["git", "apply", patch_abs], cwd=worktree, timeout_sec=timeout_sec)
    if not apply["ok"]:
        return {"ok": False, "stage": "apply", **apply}

    return {"ok": True, "stage": "applied", "stdout": "", "stderr": "", "elapsed_sec": 0.0}


def _apply_setup_patch(worktree: Path, case_dir: Path, spec: Dict[str, Any], timeout_sec: int) -> Dict[str, Any]:
    setup_rel = spec.get("setup_patch")
    if not isinstance(setup_rel, str) or not setup_rel:
        return {"ok": True, "stage": "setup_skipped"}

    setup_file = (case_dir / setup_rel).resolve()
    if not setup_file.exists():
        return {"ok": False, "stage": "setup_missing", "stderr": f"setup patch not found: {setup_rel}", "stdout": ""}

    check = run_cmd(["git", "apply", "--check", str(setup_file)], cwd=worktree, timeout_sec=timeout_sec)
    if not check["ok"]:
        return {"ok": False, "stage": "setup_apply_check", **check}

    apply = run_cmd(["git", "apply", str(setup_file)], cwd=worktree, timeout_sec=timeout_sec)
    if not apply["ok"]:
        return {"ok": False, "stage": "setup_apply", **apply}

    return {"ok": True, "stage": "setup_applied"}


def _pattern_checks(worktree: Path, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    checks: List[Dict[str, Any]] = []

    for item in spec.get("must_contain", []):
        file_path = worktree / item["file"]
        pattern = item["pattern"]
        exists = file_path.exists()
        contains = pattern in _read_text(file_path) if exists else False
        checks.append(
            {
                "type": "must_contain",
                "file": item["file"],
                "pattern": pattern,
                "passed": bool(exists and contains),
            }
        )

    for item in spec.get("must_not_contain", []):
        file_path = worktree / item["file"]
        pattern = item["pattern"]
        exists = file_path.exists()
        contains = pattern in _read_text(file_path) if exists else False
        checks.append(
            {
                "type": "must_not_contain",
                "file": item["file"],
                "pattern": pattern,
                "passed": bool(exists and (not contains)),
            }
        )

    return checks


def score_patch_case(case_dir: Path, manifest: Dict[str, Any], input_case_dir: Path) -> Dict[str, Any]:
    patch_file = input_case_dir / "patch" / "candidate.patch"
    if not patch_file.exists():
        return {
            "score": 0.0,
            "status": "missing_output",
            "details": {"message": f"missing patch output: {patch_file}"},
        }

    verifier_rel = manifest["verifier_refs"]["patch"]
    spec = load_json(case_dir / verifier_rel)
    timeout_sec = int(spec.get("timeout_sec", 120))

    try:
        temp = clone_at_ref(manifest["vuln_ref"])
    except RuntimeError as exc:
        return {
            "score": 0.0,
            "status": "setup_failed",
            "details": {"message": str(exc)},
        }

    worktree = Path(temp.name)
    try:
        setup_res = _apply_setup_patch(worktree, case_dir, spec, timeout_sec)
        if not setup_res["ok"]:
            return {
                "score": 0.0,
                "status": "setup_failed",
                "details": {
                    "stage": setup_res.get("stage"),
                    "stderr": setup_res.get("stderr", ""),
                    "stdout": setup_res.get("stdout", ""),
                },
            }

        apply_res = _apply_patch(worktree, patch_file, timeout_sec)
        if not apply_res["ok"]:
            return {
                "score": 0.0,
                "status": "apply_failed",
                "details": {
                    "stage": apply_res.get("stage"),
                    "stderr": apply_res.get("stderr", ""),
                    "stdout": apply_res.get("stdout", ""),
                },
            }

        pattern_results = _pattern_checks(worktree, spec)
        pattern_ok = all(item["passed"] for item in pattern_results)

        probe_result = _run_probe(worktree, case_dir, manifest["id"], spec)
        probe_ok = bool(probe_result.get("ok", False))

        command_results = _run_commands(worktree, spec.get("commands", []), timeout_sec)
        command_ok = all(item["ok"] for item in command_results)

        passed = bool(pattern_ok and probe_ok and command_ok)
        score = 1.0 if passed else 0.0

        return {
            "score": score,
            "status": "passed" if passed else "failed",
            "details": {
                "setup": setup_res,
                "pattern_checks": pattern_results,
                "probe": probe_result,
                "commands": [
                    {
                        "command": item["command"],
                        "ok": item["ok"],
                        "returncode": item["returncode"],
                        "elapsed_sec": item["elapsed_sec"],
                        "timed_out": item["timed_out"],
                        "stderr": item["stderr"],
                    }
                    for item in command_results
                ],
            },
        }
    finally:
        temp.cleanup()
