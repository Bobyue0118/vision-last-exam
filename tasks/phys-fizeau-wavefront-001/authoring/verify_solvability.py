#!/usr/bin/env python3
"""Independent blind solver for phys-fizeau-wavefront-001 (v2):
- Recovers unknown non-uniform phase steps via Advanced Iterative Algorithm (AIA)
- Resolves global sign from delta_1 - delta_0 in (20, 90) deg
- Unwraps each of the 4 spider-separated quadrants independently, then coherently stitches
  integer-2*pi piston offsets across the opaque spider vanes via global Zernike continuity!
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"

LAMBDA_NM = 632.8
CX, CY = 256.0, 256.0
R_OUTER = 220.0
R_INNER = 58.0
SPIDER_HW = 8.0
R_EVAL = 200.0


def unwrap_quadrant_bfs(wrapped: np.ndarray, mask: np.ndarray) -> np.ndarray:
    ys, xs = np.where(mask)
    cy_s = int(round(float(np.mean(ys))))
    cx_s = int(round(float(np.mean(xs))))
    # Pick closest valid mask pixel to centroid
    idx = int(np.argmin((ys - cy_s) ** 2 + (xs - cx_s) ** 2))
    sy, sx = int(ys[idx]), int(xs[idx])

    h, w = wrapped.shape
    unw = np.zeros((h, w), dtype=np.float64)
    vis = np.zeros((h, w), dtype=bool)
    vis[sy, sx] = True
    unw[sy, sx] = wrapped[sy, sx]
    q = deque([(sy, sx)])
    while q:
        y, x = q.popleft()
        cur = unw[y, x]
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not vis[ny, nx]:
                diff = (wrapped[ny, nx] - cur + np.pi) % (2.0 * np.pi) - np.pi
                unw[ny, nx] = cur + diff
                vis[ny, nx] = True
                q.append((ny, nx))
    return unw


def aia_recover_wrapped_phase(imgs: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Wang & Han Advanced Iterative Algorithm (AIA) for unknown random phase shifts."""
    K = imgs.shape[0]
    # Subsample clear pixels for fast delta estimation
    I_pix = imgs[:, mask]  # (K, N)
    # Initialize delta via PCA of mean-subtracted interferograms
    X = I_pix - np.mean(I_pix, axis=0, keepdims=True)
    U, S, _ = np.linalg.svd(X, full_matrices=False)
    # First two left singular vectors span [cos(delta), sin(delta)]
    deltas = np.arctan2(U[:, 1], U[:, 0])
    deltas = (deltas - deltas[0]) % (2.0 * np.pi)

    # Alternating least-squares refinement (25 iterations)
    N = I_pix.shape[1]
    sub = slice(None, None, max(1, N // 8000))
    I_sub = I_pix[:, sub]
    for _ in range(30):
        # Step 1: Given deltas, solve pixelwise [A, B cos(phi), -B sin(phi)] for subsampled pixels
        M_d = np.column_stack([np.ones(K), np.cos(deltas), -np.sin(deltas)])  # (K, 3)
        C_pix, *_ = np.linalg.lstsq(M_d, I_sub, rcond=None)  # (3, N_sub)
        phi_sub = np.arctan2(C_pix[2], C_pix[1])
        # Step 2: Given phi_sub, solve framewise [a_k, b_k cos(delta_k), -b_k sin(delta_k)]
        M_p = np.column_stack([np.ones(phi_sub.size), np.cos(phi_sub), -np.sin(phi_sub)])  # (N_sub, 3)
        C_fr, *_ = np.linalg.lstsq(M_p, I_sub.T, rcond=None)  # (3, K)
        deltas = np.arctan2(C_fr[2], C_fr[1])
        deltas = (deltas - deltas[0]) % (2.0 * np.pi)

    # Enforce known sign convention: delta_1 - delta_0 in (20, 90) deg!
    d1_deg = np.degrees(deltas[1])
    if d1_deg > 180.0:
        deltas = (-deltas) % (2.0 * np.pi)

    # Final full-image pixelwise phase extraction
    M_d = np.column_stack([np.ones(K), np.cos(deltas), -np.sin(deltas)])
    C_all, *_ = np.linalg.lstsq(M_d, I_pix, rcond=None)
    wrapped = np.zeros(mask.shape, dtype=np.float64)
    wrapped[mask] = np.arctan2(C_all[2], C_all[1])
    return wrapped, deltas


def solve_mirror(mid: str) -> dict:
    imgs = np.stack([
        np.asarray(Image.open(ASSETS_DIR / f"{mid}_frame{k}.png"), dtype=np.float64)
        for k in range(5)
    ], axis=0)
    # Mild spatial denoising per frame
    imgs_sm = np.stack([gaussian_filter(im, sigma=0.7) for im in imgs], axis=0)

    yy, xx = np.mgrid[0:512, 0:512].astype(np.float64)
    dx, dy = xx - CX, yy - CY
    r_px = np.hypot(dx, dy)
    rho = r_px / R_OUTER
    theta = np.arctan2(dy, dx)

    clear_mask = (r_px <= R_OUTER - 2.0) & (r_px >= R_INNER + 2.0) & (np.abs(dx) >= SPIDER_HW + 2.0) & (np.abs(dy) >= SPIDER_HW + 2.0)
    eval_mask = (r_px <= R_EVAL) & (r_px >= R_INNER + 4.0) & (np.abs(dx) >= SPIDER_HW + 2.0) & (np.abs(dy) >= SPIDER_HW + 2.0)

    wrapped, deltas = aia_recover_wrapped_phase(imgs_sm, clear_mask)

    # Unwrap each of the 4 disconnected quadrants independently
    q_masks = [
        clear_mask & (dx > 0) & (dy > 0),  # Q0
        clear_mask & (dx < 0) & (dy > 0),  # Q1
        clear_mask & (dx < 0) & (dy < 0),  # Q2
        clear_mask & (dx > 0) & (dy < 0),  # Q3
    ]
    unw_full = np.zeros((512, 512), dtype=np.float64)
    for qm in q_masks:
        unw_q = unwrap_quadrant_bfs(wrapped, qm)
        unw_full[qm] = unw_q[qm]

    # Coherently stitch the 4 quadrants' integer-2*pi piston offsets!
    # Fit a single smooth low-order Zernike wavefront + 3 floating quadrant-piston offsets (p1, p2, p3),
    # then round (p1, p2, p3) to exact integer multiples of 2*pi!
    def build_zernike_cols(m: np.ndarray) -> np.ndarray:
        return np.column_stack([
            np.ones(m.sum()),
            dx[m] / R_OUTER,
            dy[m] / R_OUTER,
            2.0 * rho[m] ** 2 - 1.0,
            (rho[m] ** 2) * np.cos(2.0 * theta[m]),
            (rho[m] ** 2) * np.sin(2.0 * theta[m]),
            (3.0 * rho[m] ** 3 - 2.0 * rho[m]) * np.cos(theta[m]),
            (3.0 * rho[m] ** 3 - 2.0 * rho[m]) * np.sin(theta[m]),
            (rho[m] ** 3) * np.cos(3.0 * theta[m]),
            (rho[m] ** 3) * np.sin(3.0 * theta[m]),
        ])

    Z_clear = build_zernike_cols(clear_mask)
    q_indicators = np.column_stack([
        q_masks[1][clear_mask].astype(np.float64),
        q_masks[2][clear_mask].astype(np.float64),
        q_masks[3][clear_mask].astype(np.float64),
    ])
    A_joint = np.hstack([Z_clear, q_indicators])
    c_joint, *_ = np.linalg.lstsq(A_joint, unw_full[clear_mask], rcond=None)
    p_offsets = c_joint[-3:]  # continuous estimates of 2*pi*m_q
    m_ints = np.round(p_offsets / (2.0 * np.pi))
    for qi, m_int in enumerate(m_ints, start=1):
        unw_full[q_masks[qi]] -= m_int * (2.0 * np.pi)

    h_nm = (LAMBDA_NM / (4.0 * np.pi)) * unw_full

    # Normalized convolution smoothing within clear_mask to suppress single-pixel noise without edge bleed
    w_sm = gaussian_filter(clear_mask.astype(np.float64), sigma=1.4)
    h_sm = gaussian_filter(h_nm * clear_mask, sigma=1.4) / np.maximum(w_sm, 1e-12)

    # 1. Tilt-removed PV over eval_mask
    A_tilt = np.column_stack([np.ones(eval_mask.sum()), dx[eval_mask], dy[eval_mask]])
    coef_t, *_ = np.linalg.lstsq(A_tilt, h_sm[eval_mask], rcond=None)
    h_detilt = h_sm[eval_mask] - A_tilt @ coef_t
    pv_nm = float(np.max(h_detilt) - np.min(h_detilt))

    # 2. Dominant signed Zernike aberration
    Z_eval = build_zernike_cols(eval_mask)
    cz, *_ = np.linalg.lstsq(Z_eval, h_nm[eval_mask], rcond=None)
    candidates = {
        "defocus_pos": cz[3],
        "defocus_neg": -cz[3],
        "astigmatism_0": cz[4],
        "astigmatism_90": -cz[4],
        "coma_x": cz[6],
        "trefoil_x": cz[8],
    }
    aberration = max(candidates, key=candidates.get)

    # 3. Subtract fitted smooth Zernike surface and detect buried 20-24 nm phase-only pit
    resid = np.zeros((512, 512), dtype=np.float64)
    resid[clear_mask] = h_nm[clear_mask] - Z_clear @ cz
    resid_filt = gaussian_filter(resid, sigma=5.0)
    search_mask = (r_px <= R_EVAL - 10.0) & (r_px >= R_INNER + 14.0) & (np.abs(dx) >= SPIDER_HW + 14.0) & (np.abs(dy) >= SPIDER_HW + 14.0)
    resid_filt[~search_mask] = 0.0
    py_i, px_i = np.unravel_index(np.argmin(resid_filt), resid_filt.shape)
    win = -resid[py_i - 6 : py_i + 7, px_i - 6 : px_i + 7]
    w_pos = np.clip(win, 0.0, None)
    wy, wx = np.mgrid[py_i - 6 : py_i + 7, px_i - 6 : px_i + 7]
    cx_est = float(np.sum(wx * w_pos) / np.sum(w_pos))
    cy_est = float(np.sum(wy * w_pos) / np.sum(w_pos))

    print(f"  {mid}: recovered deltas_deg={[round(float(d),1) for d in np.degrees(deltas)]}, stitched_2pi={m_ints.tolist()}")
    return {
        "aberration": aberration,
        "pv_nm": round(pv_nm, 2),
        "defect_xy": [round(cx_est, 2), round(cy_est, 2)],
    }


def main() -> None:
    pred = {"mirrors": {f"mirror_{i:02d}": solve_mirror(f"mirror_{i:02d}") for i in range(1, 7)}}
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        pfile = tdir / "answer.json"
        rfile = tdir / "reward.txt"
        repfile = tdir / "report.json"
        pfile.write_text(json.dumps(pred, indent=2), encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                str(TASK_DIR / "tests" / "evaluate.py"),
                "--gt", str(TASK_DIR / "tests" / "gt.json"),
                "--pred", str(pfile),
                "--reward", str(rfile),
                "--report", str(repfile),
            ],
            check=True,
        )
        print("Verifier report:", repfile.read_text())
        assert rfile.read_text().strip() == "1", "Blind solver did NOT pass!"
        print("V2 BLIND SOLVABILITY PROOF PASSED (reward=1)!")


if __name__ == "__main__":
    main()
