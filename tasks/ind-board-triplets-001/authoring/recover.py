"""Recover the triplets from the masked PNGs alone. No sync data or lens records."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def observe(assets, label):
    pattern = cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_1000)
    board = cv.aruco.CharucoBoard((4, 5), 54., 40.5, pattern)
    detector = cv.aruco.CharucoDetector(board)
    grid = board.getChessboardCorners()
    obj, image = [], []
    for file in sorted(assets.glob(label + "*.png")):
        corners, ids, _, _ = detector.detectBoard(255 - cv.imread(str(file), 0))
        assert len(ids) >= 6
        obj.append(grid[ids.ravel()])
        image.append(corners.reshape(-1, 2))
    # Avoid fitting high-order radial distortion to the limited field coverage.
    rms, k, d, rv, tv = cv.calibrateCamera(obj, image, (1280, 720), None, None,
                                          flags=cv.CALIB_FIX_K3)
    print(f"{label} calibration RMS {rms:.3f} px", file=sys.stderr)
    return np.array([grid @ cv.Rodrigues(r)[0].T + t.T for r, t in zip(rv, tv)])


def align(x, y):
    x, y = x.reshape(-1, 3), y.reshape(-1, 3)
    u, _, v = np.linalg.svd((x - x.mean(0)).T @ (y - y.mean(0)))
    r = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v
    return r, y.mean(0) - x.mean(0) @ r


def errors(a, b, transform):
    r, t = transform
    return cdist((a @ r + t).reshape(len(a), -1), b.reshape(len(b), -1)) / np.sqrt(a.shape[1])


def assignment(cost):
    # Five singletons on each side. A dummy-to-dummy match is forbidden.
    padded = np.zeros((28, 28))
    padded[:23, :23] = cost
    padded[23:, 23:] = np.inf
    i, j = linear_sum_assignment(padded)
    real = (i < 23) & (j < 23)
    return i[real], j[real]


def register(a, b):
    best = np.inf
    for x in a:
        for y in b:
            cost = errors(a, b, align(x, y))
            i, j = assignment(cost)
            value = cost[i, j].sum()
            if value < best:
                best, pair = value, (i, j)
    for _ in range(10):
        i, j = pair
        cost = errors(a, b, align(a[i], b[j]))
        pair = assignment(cost)
        if np.array_equal(pair, (i, j)):
            break
    return i, j


def check(a, b, i, j):
    cost = errors(a, b, align(a[i], b[j]))
    optimum = cost[i, j].sum()
    gap = np.inf
    support = 0
    for skip in range(len(i)):
        # Every different assignment excludes at least one chosen pair.
        alt = cost.copy()
        alt[i[skip], j[skip]] = np.inf
        gap = min(gap, alt[assignment(alt)].sum() - optimum)
        keep = np.arange(len(i)) != skip
        test = errors(a, b, align(a[i[keep]], b[j[keep]]))
        support += set(zip(*assignment(test))) == set(zip(i, j))
    print(f"Next assignment gap {gap:.3f} mm, leave one out {support}/18", file=sys.stderr)
    assert gap > 0 and support == 18


def recover(folder):
    a, b, c = [observe(folder, s) for s in "ABC"]
    i, j = register(a, b)
    jj, kk = register(b, c)
    assert set(j) == set(jj)
    bc = dict(zip(jj, kk))
    k = np.array([bc[v] for v in j])
    check(a, b, i, j)
    check(b, c, j, k)
    return {"triples": (np.column_stack([i, j, k]) + 1).tolist()}


if __name__ == "__main__":
    print(json.dumps(recover(Path(sys.argv[1]))))
