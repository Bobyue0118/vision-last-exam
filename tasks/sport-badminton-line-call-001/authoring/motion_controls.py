"""Measure timeline recovery without using the call labels, source indices or crop log."""
import json
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]


def read():
    cap = cv2.VideoCapture(str(ROOT / "environment/assets/input.mp4"))
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    cap.release()
    assert len(frames) == 520
    return np.stack(frames[:420]).reshape(10, 42, 442, 616), np.stack(frames[420:])[:, :224, :224]


def register(anchors, tiles):
    xy = np.empty((100, 10, 2), dtype=int)
    correlation = np.empty((100, 10))
    cost = np.empty_like(correlation)
    for i, tile in enumerate(tiles):
        for j, anchor in enumerate(anchors):
            response = cv2.matchTemplate(anchor, tile, cv2.TM_CCOEFF_NORMED)
            _, correlation[i, j], _, (x, y) = cv2.minMaxLoc(response)
            xy[i, j] = x, y
            delta = cv2.absdiff(anchor[y:y+224, x:x+224], tile)
            cost[i, j] = np.minimum(delta, 5).mean()
    return xy, 1 - correlation, cost


def group(cost):
    # Ten slots per rally with identical costs. Break within-group ties by ID.
    rows, cols = linear_sum_assignment(np.repeat(cost, 10, axis=1))
    return np.sort(rows[np.argsort(cols)].reshape(10, 10), axis=1)


def common(anchor, tiles, origins):
    x0, y0 = origins.max(axis=0)
    x1, y1 = origins.min(axis=0) + 224
    if x1 <= x0 or y1 <= y0:
        raise ValueError("No common field")
    cuts = [tile[y0-y:y1-y, x0-x:x1-x] for tile, (x, y) in zip(tiles, origins)]
    return np.stack([anchor[y0:y1, x0:x1]] + cuts)


def shortest(dist):
    # Minimum-cost open path starting at the last lead-in image, node zero.
    @lru_cache(None)
    def finish(i, remaining):
        if not remaining:
            return 0., ()
        candidates = []
        for j in remaining:
            cost, path = finish(j, remaining - {j})
            candidates.append((dist[i, j] + cost, (j,) + path))
        return min(candidates)

    return np.array(finish(0, frozenset(range(1, len(dist))))[1]) - 1


def controls():
    leads, tiles = read()
    anchors = leads[:, -1]
    xy, raw, robust = register(anchors, tiles)
    groups = group(robust)
    windows = [common(anchors[j], tiles[ids], xy[ids, j]) for j, ids in enumerate(groups)]
    trials = {}
    for size in (32, 64, 128, 224):
        diffs = []
        for seq in windows:
            images = np.stack([cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
                               for im in seq]).astype(np.int16)
            diffs.append(np.abs(images[:, None] - images[None, :]))
        for limit in (1, 3, 5, 10, 15, 20, 40, 80, 255):
            orders = [shortest(np.minimum(d, limit).mean(axis=(2, 3))) for d in diffs]
            trials[size, limit] = np.take_along_axis(groups, np.stack(orders), axis=1) + 1
    return group(raw) + 1, groups + 1, trials


if __name__ == "__main__":
    cv2.setNumThreads(1)
    raw, robust, trials = controls()
    key = json.loads((ROOT / "tests/gt.json").read_text())["replays"]
    truth = np.array([row["frames"] for row in key])
    for name, groups in (("NCC", raw), ("clipped difference", robust)):
        n = sum(len(set(x) & set(y)) for x, y in zip(groups, truth))
        print(name, "membership", n, "/ 100")
    for (size, limit), result in trials.items():
        print(size, limit, "positions", (result == truth).sum(),
              "terminal views", (result[:, -1] == truth[:, -1]).sum(),
              "wrong rows", np.flatnonzero((result != truth).any(1)) + 1)
