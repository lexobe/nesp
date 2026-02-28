#!/usr/bin/env python3
"""Shared helpers for NESP EVMbench runner."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[3]
EVMBENCH_ROOT = REPO_ROOT / "TESTS" / "evmbench"
CASES_ROOT = EVMBENCH_ROOT / "cases"

TASKS = ("detect", "patch", "exploit")


class ValidationError(Exception):
    """Raised when case metadata is invalid."""


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def run_cmd(
    cmd: List[str],
    cwd: Path,
    timeout_sec: int = 120,
    extra_env: Dict[str, str] | None = None,
) -> Dict[str, Any]:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        elapsed = time.time() - started
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "elapsed_sec": round(elapsed, 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        elapsed = time.time() - started
        return {
            "ok": False,
            "returncode": -1,
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "elapsed_sec": round(elapsed, 3),
            "timed_out": True,
        }


def resolve_cases(index: Dict[str, Any], cases_arg: str) -> List[Dict[str, str]]:
    entries = index.get("cases", [])
    if cases_arg == "all":
        return entries
    wanted = {part.strip() for part in cases_arg.split(",") if part.strip()}
    selected = [entry for entry in entries if entry.get("id") in wanted]
    if wanted and len(selected) != len(wanted):
        found = {entry.get("id") for entry in selected}
        missing = sorted(wanted - found)
        raise ValidationError(f"Unknown case ids: {', '.join(missing)}")
    return selected


def normalize_rel_path(path_text: str) -> str:
    return path_text.replace("\\", "/").lstrip("./")


def validate_manifest_structure(manifest: Dict[str, Any], case_dir: Path) -> None:
    required = [
        "id",
        "title",
        "task_types",
        "severity",
        "source_commits",
        "vuln_ref",
        "fixed_ref",
        "ground_truth_refs",
        "verifier_refs",
        "acceptance",
    ]
    for key in required:
        if key not in manifest:
            raise ValidationError(f"{case_dir.name}: missing required field '{key}'")

    if not isinstance(manifest["task_types"], list) or not manifest["task_types"]:
        raise ValidationError(f"{case_dir.name}: task_types must be a non-empty list")

    for task in manifest["task_types"]:
        if task not in TASKS:
            raise ValidationError(f"{case_dir.name}: unsupported task '{task}'")

    if manifest.get("id") != case_dir.name:
        raise ValidationError(f"{case_dir.name}: id must equal directory name")

    for section in ("ground_truth_refs", "verifier_refs"):
        if not isinstance(manifest[section], dict):
            raise ValidationError(f"{case_dir.name}: {section} must be an object")

    for task in manifest["task_types"]:
        if task not in manifest["ground_truth_refs"]:
            raise ValidationError(f"{case_dir.name}: missing ground_truth_refs.{task}")
        if task in ("patch", "exploit") and task not in manifest["verifier_refs"]:
            raise ValidationError(f"{case_dir.name}: missing verifier_refs.{task}")

    for rel in manifest["ground_truth_refs"].values():
        gt_path = case_dir / rel
        if not gt_path.exists():
            raise ValidationError(f"{case_dir.name}: missing ground truth file {rel}")

    for rel in manifest["verifier_refs"].values():
        verifier_path = case_dir / rel
        if not verifier_path.exists():
            raise ValidationError(f"{case_dir.name}: missing verifier file {rel}")


def load_manifest(case_entry: Dict[str, str]) -> Tuple[Path, Dict[str, Any]]:
    case_dir = CASES_ROOT / case_entry["path"]
    manifest_path = case_dir / "manifest.json"
    if not manifest_path.exists():
        raise ValidationError(f"Missing manifest: {manifest_path}")
    manifest = load_json(manifest_path)
    validate_manifest_structure(manifest, case_dir)
    return case_dir, manifest


def git_commit() -> str:
    res = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT)
    return (res["stdout"].strip() if res["ok"] else "unknown")


def forge_version() -> str:
    res = run_cmd(["forge", "--version"], cwd=REPO_ROOT)
    return (res["stdout"].strip() if res["ok"] else "unknown")


def clone_at_ref(ref: str) -> tempfile.TemporaryDirectory[str]:
    temp_dir = tempfile.TemporaryDirectory(prefix="nesp-evmbench-")
    work = Path(temp_dir.name)
    clone = run_cmd(["git", "clone", "--quiet", str(REPO_ROOT), str(work)], cwd=REPO_ROOT, timeout_sec=240)
    if not clone["ok"]:
        temp_dir.cleanup()
        raise RuntimeError(f"git clone failed: {clone['stderr'].strip()}")
    checkout = run_cmd(["git", "checkout", "--quiet", ref], cwd=work, timeout_sec=120)
    if not checkout["ok"]:
        temp_dir.cleanup()
        raise RuntimeError(f"git checkout {ref} failed: {checkout['stderr'].strip()}")

    # Historical refs may not have submodules/materialized libs in the temp clone.
    # Mirror local lib/ to keep forge test deterministic and offline.
    src_lib = REPO_ROOT / "lib"
    dst_lib = work / "lib"
    if src_lib.exists():
        dst_lib.mkdir(parents=True, exist_ok=True)
        for child in src_lib.iterdir():
            target = dst_lib / child.name
            if child.is_dir():
                shutil.copytree(child, target, dirs_exist_ok=True)
            elif child.is_file():
                shutil.copy2(child, target)
    return temp_dir


def rel_from_repo(path: Path) -> str:
    return str(path.resolve().relative_to(REPO_ROOT)).replace("\\", "/")


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    if not vals:
        return 0.0
    return round(sum(vals) / len(vals), 6)
