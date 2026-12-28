"""Recover the acquisition groups from the 69 images alone."""
import json
import sys
from itertools import combinations, product
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
from scipy.sparse import csc_matrix
from scipy.spatial.distance import cdist

from strips import observe_strips


PAIRS = list(combinations(range(3), 2))
BOARD = cv.aruco.CharucoBoard((4, 5), 54., 40.5,
                             cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_1000))
GRID = BOARD.getChessboardCorners()


def observe(folder, label):
    params = cv.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv.aruco.CORNER_REFINE_SUBPIX
    params.cornerRefinementWinSize = 4
    params.relativeCornerRefinmentWinSize = .55
    detector = cv.aruco.ArucoDetector(BOARD.getDictionary(), params)
    markers = np.array(BOARD.getObjPoints())
    views = []
    for file in sorted(folder.glob(label + "*.png")):
        gray = cv.imread(str(file), 0)
        corners, ids, _ = detector.detectMarkers(255 - gray)
        # A partial target often has too few adjacent decoded tags for direct
        # ChArUco interpolation. Seed the visible intersections from a homography.
        ids = ids.ravel()
        keep = ids < len(markers)
        xyz = markers[ids[keep]].reshape(-1, 3)
        uv = np.array(corners)[keep].reshape(-1, 2)
        h, _ = cv.findHomography(xyz[:, :2], uv)
        pred = cv.perspectiveTransform(GRID[None, :, :2], h)[0]
        x, y, w, height = cv.boundingRect(gray)
        inside = ((pred > [x + 6, y + 6]) & (pred < [x + w - 6, y + height - 6])).all(axis=1)
        xy = cv.cornerSubPix(gray, pred[inside].copy(), (4, 4), (-1, -1), (3, 50, 1e-4))
        good = np.linalg.norm(xy - pred[inside], axis=1) < 3
        assert good.sum() >= 6, file
        views.append((GRID[inside][good], xy[good]))
    return views


def reconstruct(views, strips=False):
    # Allow an effective principal point for the fitted homographies in A.
    # Keep it centred for the directly measured corners in B and C.
    flags = (cv.CALIB_FIX_ASPECT_RATIO |
             cv.CALIB_ZERO_TANGENT_DIST | cv.CALIB_FIX_K2 | cv.CALIB_FIX_K3)
    if not strips:
        flags |= cv.CALIB_FIX_PRINCIPAL_POINT
    rms, _, _, rv, tv = cv.calibrateCamera(*zip(*views), (1280, 720), None, None, flags=flags)
    print(f"Calibration RMS {rms:.3f} px", file=sys.stderr)
    return np.array([GRID @ cv.Rodrigues(r)[0].T + t.T for r, t in zip(rv, tv)])


def align(x, y):
    x, y = x.reshape(-1, 3), y.reshape(-1, 3)
    u, _, v = np.linalg.svd((x - x.mean(0)).T @ (y - y.mean(0)))
    r = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v
    return r, y.mean(0) - x.mean(0) @ r


def errors(a, b, transform):
    r, t = transform
    return cdist((a @ r + t).reshape(len(a), -1), b.reshape(len(b), -1)) / np.sqrt(a.shape[1])


def assignment(cost):
    # Every camera pair shares 12 complete and 4 partial cycles.
    padded = np.zeros((30, 30))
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
            return cost
    raise ValueError("Registration did not converge")


def partition(costs, check_gap=False):
    # Enumerate all 23^3 triples and 3 * 23^2 pairs. Each edge contributes
    # once. The counts fix the total number of edges at 48.
    rows = np.array([r for r in product(range(24), repeat=3) if r.count(0) <= 1])
    weights = np.zeros(len(rows))
    for (p, q), cost in zip(PAIRS, costs):
        used = (rows[:, p] > 0) & (rows[:, q] > 0)
        weights[used] += cost[rows[used, p] - 1, rows[used, q] - 1]
    columns = [col == i for col in rows.T for i in range(1, 24)]
    limits = [LinearConstraint(csc_matrix(columns, dtype=float), 0, 1),
              LinearConstraint((rows == 0).T.astype(float), 4, 4),
              LinearConstraint(np.ones(len(rows)), 24, 24)]

    def solve():
        result = milp(weights, integrality=1, bounds=Bounds(0, 1), constraints=limits,
                      options={"mip_rel_gap": 0})
        if not result.success:
            raise ValueError(result.message)
        return result.x > .5, result.fun

    chosen, best = solve()
    if check_gap:
        limits.append(LinearConstraint(chosen.astype(float), 0, 23))
        other, second = solve()
        print(f"Best {best:.3f}, runner-up {second:.3f}, gap {second - best:.3f} mm",
              file=sys.stderr)
        print("Different rows", rows[chosen & ~other], "vs", rows[other & ~chosen],
              file=sys.stderr)
    return rows[chosen]


def measure(folder):
    a, scores = observe_strips(folder, BOARD)
    print(f"Strip correlation {min(scores):.4f} to {max(scores):.4f}", file=sys.stderr)
    return [a, observe(folder, "B"), observe(folder, "C")]


def recover(views, check_gap=False):
    clouds = [reconstruct(queue, strips=(i == 0)) for i, queue in enumerate(views)]
    costs = [register(clouds[i], clouds[j]) for i, j in PAIRS]
    return partition(costs, check_gap)


if __name__ == "__main__":
    cv.setNumThreads(1)
    views = measure(Path(sys.argv[1]))
    print(json.dumps({"groups": recover(views, check_gap=True).tolist()}))
