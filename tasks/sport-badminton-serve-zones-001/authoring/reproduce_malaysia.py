"""Fit the Malaysian lateral serving directions from full-rally centroids.

Usage: python3 reproduce_malaysia.py
Dependencies: NumPy, OpenCV and SciPy. Source and image coordinates are
zero-based. Court coordinates are metres, from net centre, +x camera
right, +y toward the receiver, +z up.
"""

import csv
from pathlib import Path

import cv2
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parent
LAST = {7: 18664, 8: 3713, 9: 17162, 12: 16064, 14: 16265, 15: 17068}
DEEP = {9: (350, 208), 12: (367, 222), 14: (360, 210)}


def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as src:
        reader = csv.reader(src)
        next(reader)
        return list(reader)


def intrinsic(f):
    return np.array([[f, 0, 426.0], [0, f, 240.0], [0, 0, 1.0]])


def project(points, vec):
    result, _ = cv2.projectPoints(points, vec[1:4], vec[4:7], intrinsic(vec[0]), np.zeros(5))
    return result.reshape((-1, 2))


def fit_camera(clip):
    pts = np.array(
        [row[1:] for row in rows("malaysia-calibration.csv") if f"{clip:02}" in row[0].split()],
        dtype=float,
    )
    xyz, uv = pts[:, :3].copy(), pts[:, 3:].copy()
    ok, rotation, translation = cv2.solvePnP(xyz, uv, intrinsic(1000), np.zeros(5))
    if not ok:
        raise ValueError("Insufficient camera landmarks")
    initial = np.r_[1000, rotation.ravel(), translation.ravel()]
    return least_squares(lambda v: (project(xyz, v) - uv).ravel(), initial, loss="soft_l1").x


def launch_position(uv, vec, y0):
    rotation = cv2.Rodrigues(vec[1:4])[0]
    camera = -rotation.T @ vec[4:7]
    ray = rotation.T @ np.array([(uv[0] - 426) / vec[0], (uv[1] - 240) / vec[0], 1])
    return camera + ray * (y0 - camera[1]) / ray[1]


def trajectory(params, times):
    def dynamics(_t, state):
        velocity = state[3:6]
        acceleration = -np.linalg.norm(velocity) * params[6] * velocity
        acceleration[2] -= 9.81
        return np.r_[velocity, acceleration]

    result = solve_ivp(
        dynamics, (0, max(times)), params[:6], t_eval=times, rtol=1e-6, atol=1e-8
    )
    return result.y.T[:, :3].copy()


def estimate(clip, y0):
    vec = fit_camera(clip)
    data = np.array(
        [row[1:] for row in rows("malaysia-trajectory.csv") if int(row[0]) == clip],
        dtype=float,
    )
    times = (data[:, 0] - LAST[clip]) / 30
    xyz = launch_position(DEEP.get(clip, data[0, 1:]), vec, y0)
    if clip in DEEP:
        depth = 5.94
        initial = np.r_[xyz, 4 if clip == 14 else -5, 14.0, 6.0, 0.22]
        sigma = np.array([0.35, 0.1, 0.15, 3, 4, 2, 0.03])
        bounds = ([-3, -3, 0.7, -10, 5, 2, 0.11], [3, 0.5, 2, 10, 26, 15, 0.35])
    else:
        depth = 1.98
        initial = np.r_[xyz, 0, 8.0, 3.5, 0.21]
        sigma = np.array([0.25, 0.08, 0.12, 1, 1.3, 0.8, 0.03])
        bounds = ([-3, -3, 0.7, -6, 3, 1, 0.11], [3, 0.5, 2, 6, 15, 7, 0.35])

    def residual(params):
        uv = project(trajectory(params, times), vec)
        return np.r_[((uv - data[:, 1:]) / 1.1).ravel(), (params - initial) / sigma]

    fit = least_squares(residual, initial, loss="soft_l1", bounds=bounds)
    x, y, _, vx, vy, _, _ = fit.x
    return abs(x + (depth - y) * vx / vy) / 3.05


if __name__ == "__main__":
    for clip_id in LAST:
        values = [estimate(clip_id, y) for y in (-1.2, -1.4, -1.6, -1.8)]
        print(f"{clip_id:02}  {min(values):.3f} – {max(values):.3f}")
