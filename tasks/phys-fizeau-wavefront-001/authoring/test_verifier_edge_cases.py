#!/usr/bin/env python3
"""Edge-case tests for phys-fizeau-wavefront-001 verifier (all 4 TASK_DESIGN.md §4.3 gates)."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"


def run_eval(payload: str | None) -> tuple[int, str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        pred = tdir / "answer.json"
        rew = tdir / "reward.txt"
        rep = tdir / "report.json"
        if payload is not None:
            pred.write_text(payload, encoding="utf-8")
        res = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(pred), "--reward", str(rew), "--report", str(rep)],
            capture_output=True,
            text=True,
        )
        return res.returncode, rew.read_text().strip(), json.loads(rep.read_text())


def main() -> None:
    gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
    base = {
        "mirrors": {
            k: {"aberration": v["aberration"], "pv_nm": v["pv_nm"], "defect_xy": list(v["defect_xy"])}
            for k, v in gt["mirrors"].items()
        }
    }

    # 1. Exact GT passes
    rc, rew, _ = run_eval(json.dumps(base))
    assert rc == 0 and rew == "1"

    # 2. Exact inclusive boundary (axis-aligned & oblique 3-4-5 hypot == 6.0) passes; +1e-4 fails
    at_bound = copy.deepcopy(base)
    at_bound["mirrors"]["mirror_01"]["pv_nm"] += 15.0
    at_bound["mirrors"]["mirror_01"]["defect_xy"] = [
        round(base["mirrors"]["mirror_01"]["defect_xy"][0] + 3.6, 6),
        round(base["mirrors"]["mirror_01"]["defect_xy"][1] + 4.8, 6),
    ]
    at_bound["mirrors"]["mirror_02"]["defect_xy"][0] += 6.0
    at_bound["mirrors"]["mirror_03"]["defect_xy"] = [
        round(base["mirrors"]["mirror_03"]["defect_xy"][0] - 4.8, 6),
        round(base["mirrors"]["mirror_03"]["defect_xy"][1] + 3.6, 6),
    ]
    rc, rew, rep = run_eval(json.dumps(at_bound))
    assert rc == 0 and rew == "1" and rep["per_mirror"]["mirror_01"]["defect_ok"], f"inclusive oblique boundary rejected: {rep}"

    over_oblique = copy.deepcopy(at_bound)
    over_oblique["mirrors"]["mirror_01"]["defect_xy"][0] += 1e-4
    rc, rew, rep = run_eval(json.dumps(over_oblique))
    assert rc == 0 and rew == "0" and not rep["per_mirror"]["mirror_01"]["defect_ok"], "over oblique XY boundary accepted!"

    over_bound = copy.deepcopy(base)
    over_bound["mirrors"]["mirror_01"]["pv_nm"] += 15.0001
    rc, rew, _ = run_eval(json.dumps(over_bound))
    assert rc == 0 and rew == "0", "over PV boundary accepted!"

    over_xy = copy.deepcopy(base)
    over_xy["mirrors"]["mirror_02"]["defect_xy"][0] += 6.0001
    rc, rew, _ = run_eval(json.dumps(over_xy))
    assert rc == 0 and rew == "0", "over XY boundary accepted!"

    # 3. Duplicate JSON key rejected
    raw = json.dumps(base)
    dup = '{"mirrors": {}, ' + raw[1:]
    rc, rew, _ = run_eval(dup)
    assert rc == 0 and rew == "0", "duplicate key accepted!"

    # 4. Extra key rejected
    extra = copy.deepcopy(base)
    extra["mirrors"]["mirror_99"] = base["mirrors"]["mirror_01"]
    rc, rew, _ = run_eval(json.dumps(extra))
    assert rc == 0 and rew == "0", "extra mirror key accepted!"

    # 5. Huge integers (310-digit / 400-digit -> float OverflowError) exit 0 with reward 0
    huge_pv = copy.deepcopy(base)
    huge_pv["mirrors"]["mirror_01"]["pv_nm"] = 10 ** 310
    huge_x = copy.deepcopy(base)
    huge_x["mirrors"]["mirror_01"]["defect_xy"][0] = 10 ** 310
    huge_y = copy.deepcopy(base)
    huge_y["mirrors"]["mirror_01"]["defect_xy"][1] = -(10 ** 400)
    for payload in (json.dumps(huge_pv), json.dumps(huge_x), json.dumps(huge_y)):
        rc, rew, rep = run_eval(payload)
        assert rc == 0 and rew == "0" and not rep["valid_format"], f"huge int failed: {rep}"

    # 6. Malformed / NaN / null / missing / bool inputs exit 0 with reward 0
    bad_bool = copy.deepcopy(base)
    bad_bool["mirrors"]["mirror_01"]["pv_nm"] = True
    for payload in (None, "", "{bad", "null", "[]", '{"mirrors": NaN}', json.dumps(bad_bool)):
        rc, rew, _ = run_eval(payload)
        assert rc == 0 and rew == "0", f"malformed payload {payload!r} failed"

    print("All phys-fizeau-wavefront-001 verifier edge-case tests PASSED.")


if __name__ == "__main__":
    main()
