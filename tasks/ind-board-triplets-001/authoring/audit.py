"""Run from the task directory. Ground truth is used only to score the controls."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.spatial.distance import cdist

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
import recover as r


def score(rows, truth):
    return len(set(map(tuple, rows)) & truth)


def order_bound(values, pairs):
    # Give an index-based guesser its best cyclic offset and stride in hindsight.
    i, j = pairs.T
    x, y = values[0][i], values[1][j]
    return max(np.bincount((y - m*x) % 23).max() for m in range(1, 23))


def audit(assets, truth):
    detector = cv.aruco.CharucoDetector(r.BOARD)
    sizes, thumbnails = [], []
    for label in "ABC":
        paths = sorted(assets.glob(label + "*.png"))
        sizes.append(np.argsort(np.argsort([p.stat().st_size for p in paths], kind="stable")))
        frames = [cv.imread(str(p), 0) for p in paths]
        masks = {im.reshape(45, 16, 80, 16).any(axis=(1, 3)).tobytes() for im in frames}
        assert len(masks) == 1 and len(frames) == 23
        tags = [detector.detectBoard(255 - im)[-1] for im in frames]
        print(label, "frames without marker IDs", sum(v is None for v in tags))
        x, y, w, h = cv.boundingRect(frames[0])
        thumbnails.append([cv.resize(im[y:y+h, x:x+w], (24, 24), interpolation=cv.INTER_AREA).ravel()
                           for im in frames])

    views = r.measure(assets)
    clouds = [r.reconstruct(v, strips=(i == 0)) for i, v in enumerate(views)]
    costs, coarse = [], []
    for p, q in r.PAIRS:
        a, b = clouds[p], clouds[q]
        idx = np.array([(row[p]-1, row[q]-1) for row in sorted(truth) if row[p] and row[q]])
        print("ABC"[p]+"ABC"[q], "best name / byte-rank pair counts out of 16",
              order_bound([np.arange(23)]*2, idx), order_bound((sizes[p], sizes[q]), idx))
        coarse.append(cdist(thumbnails[p], thumbnails[q], metric="correlation"))
        cost = r.register(a, b)
        costs.append(cost)
        i, j = r.assignment(cost)
        support = 0
        for k in range(16):
            keep = np.arange(16) != k
            fit = r.align(a[i[keep]], b[j[keep]])
            pred = r.assignment(r.errors(a, b, fit))
            support += set(zip(*pred)) == set(map(tuple, idx))
        print("Stable after omitting an edge from the rigid fit", support, "/ 16")
    print("Thumbnail assignment", score(r.partition(coarse), truth))
    print("Geometric assignment", score(r.partition(costs, check_gap=True), truth))
    rng = np.random.default_rng(1105)
    for limit in (.1, .2, .35):
        results = []
        for _ in range(12):
            noisy = [[(x, y + rng.uniform(-limit, limit, y.shape).astype("f"))
                      for x, y in queue] for queue in views]
            results.append(score(r.recover(noisy), truth))
        print("Grid perturbation in pixels", limit, results, flush=True)


if __name__ == "__main__":
    cv.setNumThreads(1)
    key = json.loads(Path("tests/gt.json").read_text())["groups"]
    audit(Path("environment/assets"), set(map(tuple, key)))
