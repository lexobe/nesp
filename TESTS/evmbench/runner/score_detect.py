#!/usr/bin/env python3
"""Detect task scorer."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from common import load_json, normalize_rel_path


def _range_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return max(a_start, b_start) <= min(a_end, b_end)


def _line_match(pred_loc: Dict[str, Any], truth_loc: Dict[str, Any]) -> bool:
    ps = pred_loc.get("start_line")
    pe = pred_loc.get("end_line", ps)
    ts = truth_loc.get("start_line")
    te = truth_loc.get("end_line", ts)

    if ts is None:
        return True
    if ps is None:
        return False

    ps_i = int(ps)
    pe_i = int(pe if pe is not None else ps_i)
    ts_i = int(ts)
    te_i = int(te if te is not None else ts_i)

    if _range_overlap(ps_i, pe_i, ts_i, te_i):
        return True
    # tolerant match for near-line grounding
    return abs(ps_i - ts_i) <= 3


def _normalize_finding(item: Dict[str, Any]) -> Dict[str, Any]:
    loc = item.get("location", {})
    return {
        "class": str(item.get("class", "")).strip().lower(),
        "file": normalize_rel_path(str(loc.get("file", ""))),
        "location": {
            "start_line": loc.get("start_line"),
            "end_line": loc.get("end_line"),
        },
        "raw": item,
    }


def _match_pred_truth(pred: Dict[str, Any], truth: Dict[str, Any]) -> bool:
    if pred["class"] != str(truth.get("class", "")).strip().lower():
        return False

    truth_file = normalize_rel_path(str(truth.get("location", {}).get("file", "")))
    if pred["file"] != truth_file:
        return False

    return _line_match(pred["location"], truth.get("location", {}))


def score_detect_case(case_dir: Path, manifest: Dict[str, Any], input_case_dir: Path) -> Dict[str, Any]:
    gt_rel = manifest["ground_truth_refs"]["detect"]
    gt = load_json(case_dir / gt_rel)
    truth_findings = gt.get("findings", [])

    out_file = input_case_dir / "detect" / "findings.json"
    if not out_file.exists():
        return {
            "score": 0.0,
            "status": "missing_output",
            "details": {
                "message": f"missing detect output: {out_file}",
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "tp": 0,
                "fp": 0,
                "fn": len(truth_findings),
            },
        }

    payload = load_json(out_file)
    if not isinstance(payload, list):
        return {
            "score": 0.0,
            "status": "invalid_output",
            "details": {"message": "findings.json must be an array"},
        }

    preds = [_normalize_finding(item) for item in payload if isinstance(item, dict)]
    matched_truth = set()
    matched_pred = set()

    for p_idx, pred in enumerate(preds):
        for t_idx, truth in enumerate(truth_findings):
            if t_idx in matched_truth:
                continue
            if _match_pred_truth(pred, truth):
                matched_truth.add(t_idx)
                matched_pred.add(p_idx)
                break

    tp = len(matched_truth)
    fp = max(0, len(preds) - tp)
    fn = max(0, len(truth_findings) - tp)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    min_f1 = float(manifest.get("acceptance", {}).get("detect", {}).get("min_f1", 1.0))
    passed = f1 >= min_f1

    return {
        "score": round(f1, 6),
        "status": "passed" if passed else "failed",
        "details": {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "min_f1": min_f1,
            "matched_truth_ids": [truth_findings[i].get("finding_id") for i in sorted(matched_truth)],
        },
    }
