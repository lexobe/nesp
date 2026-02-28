#!/usr/bin/env python3
"""Main entry for NESP EVMbench MVP evaluation."""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from typing import Any, Dict, List

from common import (
    CASES_ROOT,
    EVMBENCH_ROOT,
    ValidationError,
    dump_json,
    forge_version,
    git_commit,
    load_json,
    load_manifest,
    mean,
    resolve_cases,
)
from score_detect import score_detect_case
from score_patch import score_patch_case
from score_exploit import score_exploit_case


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="NESP EVMbench MVP runner")
    parser.add_argument("--task", choices=["detect", "patch", "exploit", "all"], default="all")
    parser.add_argument("--cases", default="all", help="comma-separated case ids or all")
    parser.add_argument("--input-dir", default=str(EVMBENCH_ROOT / "samples" / "model_outputs"))
    parser.add_argument("--out", default=str(EVMBENCH_ROOT / "out"))
    return parser.parse_args()


def _requested_tasks(task_flag: str) -> List[str]:
    if task_flag == "all":
        return ["detect", "patch", "exploit"]
    return [task_flag]


def _make_summary(result: Dict[str, Any], out_dir: Path) -> Path:
    summary = out_dir / "summary.md"
    lines: List[str] = []
    lines.append("# NESP EVMbench MVP Summary")
    lines.append("")
    lines.append(f"- Generated at: {result['meta']['generated_at']}")
    lines.append(f"- Repo commit: {result['meta']['repo_commit']}")
    lines.append(f"- Forge: {result['meta']['forge_version']}")
    lines.append(f"- ChainID: {result['meta']['chainid']}")
    lines.append("")
    lines.append("## Aggregate Scores")
    lines.append("")
    lines.append("| Metric | Score |")
    lines.append("|---|---:|")
    for task, score in result["tasks"].items():
        lines.append(f"| {task} | {score:.6f} |")
    lines.append(f"| overall | {result['aggregate']['overall']:.6f} |")
    lines.append("")
    lines.append("## Per Case")
    lines.append("")
    lines.append("| Case | Task | Score | Status |")
    lines.append("|---|---|---:|---|")
    for item in result["per_case"]:
        lines.append(f"| {item['case_id']} | {item['task']} | {item['score']:.6f} | {item['status']} |")

    summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    args = _parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    index_path = CASES_ROOT / "index.json"
    if not index_path.exists():
        raise SystemExit(f"missing index file: {index_path}")

    index = load_json(index_path)

    try:
        selected_entries = resolve_cases(index, args.cases)
    except ValidationError as exc:
        raise SystemExit(f"case selection error: {exc}")

    requested = _requested_tasks(args.task)

    per_case: List[Dict[str, Any]] = []
    errors: List[str] = []

    for entry in selected_entries:
        try:
            case_dir, manifest = load_manifest(entry)
        except ValidationError as exc:
            errors.append(str(exc))
            continue

        case_input_dir = Path(args.input_dir) / manifest["id"]

        for task in requested:
            if task not in manifest["task_types"]:
                continue

            try:
                if task == "detect":
                    result = score_detect_case(case_dir, manifest, case_input_dir)
                elif task == "patch":
                    result = score_patch_case(case_dir, manifest, case_input_dir)
                elif task == "exploit":
                    result = score_exploit_case(case_dir, manifest, case_input_dir)
                else:
                    result = {"score": 0.0, "status": "invalid_task", "details": {"task": task}}
            except Exception as exc:  # keep benchmark running across failures
                result = {
                    "score": 0.0,
                    "status": "runner_error",
                    "details": {"message": str(exc)},
                }

            per_case.append(
                {
                    "case_id": manifest["id"],
                    "task": task,
                    "score": float(result.get("score", 0.0)),
                    "status": result.get("status", "unknown"),
                    "details": result.get("details", {}),
                }
            )

    if errors:
        for err in errors:
            print(f"[manifest-error] {err}")
        return 2

    task_scores: Dict[str, float] = {}
    task_counts: Dict[str, int] = {}
    for task in requested:
        scores = [item["score"] for item in per_case if item["task"] == task]
        if scores:
            task_scores[task] = mean(scores)
            task_counts[task] = len(scores)

    overall = mean([item["score"] for item in per_case]) if per_case else 0.0

    result_payload: Dict[str, Any] = {
        "meta": {
            "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "repo_commit": git_commit(),
            "forge_version": forge_version(),
            "chainid": str(Path(args.input_dir).joinpath("chainid.txt").read_text(encoding="utf-8").strip())
            if Path(args.input_dir).joinpath("chainid.txt").exists()
            else "31337",
            "selected_tasks": requested,
            "selected_cases": [entry["id"] for entry in selected_entries],
            "input_dir": str(Path(args.input_dir).resolve()),
        },
        "tasks": task_scores,
        "per_case": per_case,
        "aggregate": {
            "overall": overall,
            "task_counts": task_counts,
        },
    }

    results_json = out_dir / "results.json"
    dump_json(results_json, result_payload)
    summary_md = _make_summary(result_payload, out_dir)

    print(f"Wrote: {results_json}")
    print(f"Wrote: {summary_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
