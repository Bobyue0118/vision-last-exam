#!/usr/bin/env python3
"""Offline deterministic binary verifier for phys-fizeau-wavefront-001."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _no_dup_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _reject_constant(token: str) -> object:
    raise ValueError(f"non-finite JSON constant: {token}")


def parse_finite_float(val: object) -> float | None:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    try:
        f = float(val)
    except (OverflowError, ValueError):
        return None
    return f if math.isfinite(f) else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_mirrors: dict[str, dict] = gt["mirrors"]
    valid_aberrations = set(gt["valid_aberrations"])
    pv_tol = float(gt["tolerances"]["pv_nm_abs"])
    xy_tol = float(gt["tolerances"]["defect_xy_px"])

    report: dict[str, object] = {
        "task": "vle/phys-fizeau-wavefront-001",
        "valid_format": False,
        "mirrors_passed": 0,
        "total_mirrors": len(gt_mirrors),
        "per_mirror": {},
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not args.pred.is_file():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            raw = args.pred.read_text(encoding="utf-8")
            pred = json.loads(raw, object_pairs_hook=_no_dup_pairs, parse_constant=_reject_constant)
        except Exception as exc:
            pred = None
            report["error"] = f"invalid JSON: {exc}"

        if pred is not None:
            if not isinstance(pred, dict) or set(pred.keys()) != {"mirrors"}:
                report["error"] = "top-level JSON must be an object with exact key 'mirrors'"
            elif not isinstance(pred["mirrors"], dict):
                report["error"] = "'mirrors' must be a JSON object"
            else:
                pmap = pred["mirrors"]
                # Check whitespace-stripped key collisions and exact key-set match
                stripped_keys = [k.strip() for k in pmap.keys()]
                if len(set(stripped_keys)) != len(stripped_keys):
                    report["error"] = "mirror keys collide after whitespace stripping"
                elif set(pmap.keys()) != set(gt_mirrors.keys()):
                    report["error"] = (
                        f"expected exact mirror keys {sorted(gt_mirrors.keys())}, "
                        f"got {sorted(pmap.keys())}"
                    )
                else:
                    per_mirror: dict[str, dict] = {}
                    all_valid = True
                    passed_count = 0
                    for mid, g in gt_mirrors.items():
                        item = pmap[mid]
                        if not isinstance(item, dict) or set(item.keys()) != {"aberration", "pv_nm", "defect_xy"}:
                            all_valid = False
                            report["error"] = f"{mid}: must be an object with exact keys aberration, pv_nm, defect_xy"
                            break
                        ab = item["aberration"]
                        pv = item["pv_nm"]
                        xy = item["defect_xy"]
                        if not isinstance(ab, str) or ab not in valid_aberrations:
                            all_valid = False
                            report["error"] = f"{mid}: invalid aberration {ab!r}"
                            break
                        pv_f = parse_finite_float(pv)
                        if pv_f is None:
                            all_valid = False
                            report["error"] = f"{mid}: pv_nm must be a finite number"
                            break
                        if not isinstance(xy, list) or len(xy) != 2:
                            all_valid = False
                            report["error"] = f"{mid}: defect_xy must be a [x, y] pair of finite numbers"
                            break
                        x_f = parse_finite_float(xy[0])
                        y_f = parse_finite_float(xy[1])
                        if x_f is None or y_f is None:
                            all_valid = False
                            report["error"] = f"{mid}: defect_xy must be a [x, y] pair of finite numbers"
                            break

                        # Numerically robust inclusive comparison without pre-threshold rounding
                        eps = 1e-9
                        ab_ok = (ab == g["aberration"])
                        pv_err = abs(pv_f - float(g["pv_nm"]))
                        pv_ok = (pv_err <= pv_tol + eps)
                        dx = x_f - float(g["defect_xy"][0])
                        dy = y_f - float(g["defect_xy"][1])
                        xy_err = math.hypot(dx, dy)
                        xy_ok = (xy_err <= xy_tol + eps)
                        m_ok = ab_ok and pv_ok and xy_ok
                        if m_ok:
                            passed_count += 1
                        per_mirror[mid] = {
                            "aberration_ok": ab_ok,
                            "pv_abs_err_nm": round(pv_err, 4),
                            "pv_ok": pv_ok,
                            "defect_err_px": round(xy_err, 4),
                            "defect_ok": xy_ok,
                            "passed": m_ok,
                        }

                    if all_valid:
                        report["valid_format"] = True
                        report["per_mirror"] = per_mirror
                        report["mirrors_passed"] = passed_count
                        report["passed"] = (passed_count == len(gt_mirrors))
                        report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
