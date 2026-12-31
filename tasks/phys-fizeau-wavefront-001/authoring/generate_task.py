#!/usr/bin/env python3
"""Generate phys-fizeau-wavefront-001 (v2): 6 spider-obscured mirrors x 5 unknown-step Fizeau interferograms."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
SOLVE_PATH = TASK_DIR / "solution" / "solve.sh"

LAMBDA_NM = 632.8
IMG_SIZE = 512
CX = 256.0
CY = 256.0
R_OUTER = 220.0
R_INNER = 58.0
SPIDER_HALF_W = 8.0
R_EVAL = 200.0


def zernike_mode(name: str, rho: np.ndarray, theta: np.ndarray) -> np.ndarray:
    if name == "defocus_pos":
        return 2.0 * rho**2 - 1.0
    if name == "defocus_neg":
        return -(2.0 * rho**2 - 1.0)
    if name == "astigmatism_0":
        return (rho**2) * np.cos(2.0 * theta)
    if name == "astigmatism_90":
        return -(rho**2) * np.cos(2.0 * theta)
    if name == "coma_x":
        return (3.0 * rho**3 - 2.0 * rho) * np.cos(theta)
    if name == "trefoil_x":
        return (rho**3) * np.cos(3.0 * theta)
    raise ValueError(name)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old in ASSETS_DIR.glob("*.png"):
        old.unlink()
    rng = np.random.default_rng(20261228)

    yy, xx = np.mgrid[0:IMG_SIZE, 0:IMG_SIZE].astype(np.float64)
    dx = xx - CX
    dy = yy - CY
    r_px = np.hypot(dx, dy)
    rho = r_px / R_OUTER
    theta = np.arctan2(dy, dx)

    # Clear Cassegrain aperture: annulus minus 4 opaque spider vanes (splitting mirror into 4 disconnected quadrants!)
    in_annulus = (r_px <= R_OUTER) & (r_px >= R_INNER)
    not_spider = (np.abs(dx) >= SPIDER_HALF_W) & (np.abs(dy) >= SPIDER_HALF_W)
    clear_mask = in_annulus & not_spider
    eval_mask = (r_px <= R_EVAL) & (r_px >= R_INNER + 4.0) & (np.abs(dx) >= SPIDER_HALF_W + 2.0) & (np.abs(dy) >= SPIDER_HALF_W + 2.0)

    # Soft optical baffle edge for realism
    dist_outer = R_OUTER - r_px
    dist_inner = r_px - R_INNER
    dist_vx = np.abs(dx) - SPIDER_HALF_W
    dist_vy = np.abs(dy) - SPIDER_HALF_W
    signed_dist = np.minimum(np.minimum(dist_outer, dist_inner), np.minimum(dist_vx, dist_vy))
    edge = np.clip(signed_dist / 1.5 + 0.5, 0.0, 1.0)

    # 6 mirrors: high carrier tilt (5.5-8.0 fringes across diameter -> aliased across 16px spider vanes!)
    # Pit centers safely inside one clear quadrant (away from spider vanes and inner/outer borders)
    specs = [
        ("mirror_01", "astigmatism_90", 310.0, (6.40, -5.20), (156.4, 342.7), 22.0),
        ("mirror_02", "coma_x",         265.0, (-5.80, 6.90), (358.2, 162.6), 20.0),
        ("mirror_03", "defocus_pos",    285.0, (5.50, 6.25),  (164.8, 158.3), 23.0),
        ("mirror_04", "trefoil_x",      355.0, (-7.10, -4.80),(362.5, 336.8), 21.0),
        ("mirror_05", "defocus_neg",    245.0, (4.90, -7.20), (142.6, 308.9), 22.5),
        ("mirror_06", "astigmatism_0",  325.0, (-6.25, 5.65), (334.3, 148.2), 24.0),
    ]

    # Per-mirror unknown non-uniform piezo phase steps (in degrees):
    # frame0 = 0 deg, frame1 in (25, 85) deg (fixes global sign), frames 2..4 arbitrary distinct steps!
    step_sets_deg = [
        [0.0, 47.0, 138.0, 219.0, 307.0],
        [0.0, 62.0, 164.0, 251.0, 318.0],
        [0.0, 38.0, 117.0, 204.0, 289.0],
        [0.0, 71.0, 149.0, 236.0, 326.0],
        [0.0, 53.0, 128.0, 224.0, 295.0],
        [0.0, 41.0, 152.0, 243.0, 314.0],
    ]

    A_tilt = np.column_stack([np.ones(eval_mask.sum()), dx[eval_mask], dy[eval_mask]])
    gt_mirrors: dict[str, dict] = {}
    oracle_mirrors: dict[str, dict] = {}

    for (mid, ab_name, amp_nm, (tx_fr, ty_fr), (px, py), pit_depth_nm), steps_deg in zip(specs, step_sets_deg):
        # True surface height in nm: high carrier tilt + dominant Zernike + buried 20-24 nm phase-only pit
        h_tilt = (tx_fr * (dx / R_OUTER) + ty_fr * (dy / R_OUTER)) * (LAMBDA_NM / 2.0)
        h_zern = amp_nm * zernike_mode(ab_name, rho, theta)
        sigma_pit = 7.5
        h_pit = -pit_depth_nm * np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2.0 * sigma_pit**2))
        h_total = h_tilt + h_zern + h_pit

        # Exact tilt-removed PV over clear inner evaluation mask
        y_eval = h_total[eval_mask]
        coef, *_ = np.linalg.lstsq(A_tilt, y_eval, rcond=None)
        h_detilt_eval = y_eval - A_tilt @ coef
        pv_nm = float(np.max(h_detilt_eval) - np.min(h_detilt_eval))

        phi = (4.0 * np.pi / LAMBDA_NM) * h_total

        # Non-uniform laser illumination + 4 realistic amplitude-only dust specks (zero phase shift!)
        illum_cx = CX + rng.uniform(-40.0, 40.0)
        illum_cy = CY + rng.uniform(-40.0, 40.0)
        illum = np.exp(-((xx - illum_cx) ** 2 + (yy - illum_cy) ** 2) / (2.0 * 310.0**2))
        dust_att = np.ones((IMG_SIZE, IMG_SIZE), dtype=np.float64)
        for _ in range(4):
            for _try in range(80):
                ang = rng.uniform(0, 2 * np.pi)
                rad = rng.uniform(80.0, 185.0)
                dx_d, dy_d = CX + rad * np.cos(ang), CY + rad * np.sin(ang)
                if abs(dx_d - CX) > 22 and abs(dy_d - CY) > 22 and np.hypot(dx_d - px, dy_d - py) > 45.0:
                    break
            d_sig = rng.uniform(5.5, 9.0)
            d_drop = rng.uniform(0.30, 0.45)
            dust_att *= 1.0 - d_drop * np.exp(-((xx - dx_d) ** 2 + (yy - dy_d) ** 2) / (2.0 * d_sig**2))

        A_bg = (118.0 + 34.0 * illum) * dust_att
        B_mod = (66.0 + 18.0 * illum) * dust_att

        for k, deg in enumerate(steps_deg):
            delta = math.radians(deg)
            noise = rng.normal(0.0, 3.6, size=(IMG_SIZE, IMG_SIZE))
            signal = A_bg + B_mod * np.cos(phi + delta)
            outside = 12.0 + rng.normal(0.0, 1.8, size=(IMG_SIZE, IMG_SIZE))
            img_f = edge * signal + (1.0 - edge) * outside + edge * noise
            img_u8 = np.clip(np.round(img_f), 0, 255).astype(np.uint8)
            out_path = ASSETS_DIR / f"{mid}_frame{k}.png"
            Image.fromarray(img_u8, mode="L").save(out_path, format="PNG", optimize=True)

        gt_mirrors[mid] = {
            "aberration": ab_name,
            "pv_nm": round(pv_nm, 2),
            "defect_xy": [round(px, 2), round(py, 2)],
            "amp_nm": amp_nm,
            "pit_depth_nm": pit_depth_nm,
            "phase_steps_deg": steps_deg,
        }
        oracle_mirrors[mid] = {
            "aberration": ab_name,
            "pv_nm": round(pv_nm, 2),
            "defect_xy": [round(px, 2), round(py, 2)],
        }

    gt_payload = {
        "task": "vle/phys-fizeau-wavefront-001",
        "lambda_nm": LAMBDA_NM,
        "aperture_center_xy": [CX, CY],
        "aperture_outer_radius_px": R_OUTER,
        "aperture_inner_radius_px": R_INNER,
        "spider_half_width_px": SPIDER_HALF_W,
        "eval_radius_px": R_EVAL,
        "tolerances": {
            "pv_nm_abs": 15.0,
            "defect_xy_px": 6.0,
        },
        "valid_aberrations": [
            "defocus_pos",
            "defocus_neg",
            "astigmatism_0",
            "astigmatism_90",
            "coma_x",
            "trefoil_x",
        ],
        "mirrors": gt_mirrors,
    }
    GT_PATH.write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    oracle_json = json.dumps({"mirrors": oracle_mirrors}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$workspace"\n'
        'cat <<\'EOF\' > "$workspace/answer.json"\n'
        f"{oracle_json}\n"
        "EOF\n"
    )
    SOLVE_PATH.write_text(solve_sh, encoding="utf-8", newline="\n")
    SOLVE_PATH.chmod(0o755)
    print(f"Generated 30 v2 spider-obscured unknown-step PNGs in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
