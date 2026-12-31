"""Reduced-input and sequence controls. Requires NumPy, SciPy, OpenCV."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def frames(video):
    cap = cv2.VideoCapture(str(video))
    buf = []
    for _ in range(1680):
        ok, f = cap.read()
        assert ok
        buf.append(
            np.array(
                [
                    [
                        cv2.resize(
                            f[y : y + 272, x : x + 408],
                            (60, 40),
                            interpolation=cv2.INTER_AREA,
                        )
                        for y in (48, 328)
                    ]
                    for x in (8, 424)
                ]
            )
        )
    assert not cap.grab()
    cap.release()
    return np.array(buf).reshape(20, 84, 2, 2, 40, 60, 3).transpose(2, 0, 1, 3, 4, 5, 6)


def warp(d):
    # Shortest path cost to each diagonal, with unit horizontal/vertical steps.
    n, m = d.shape
    v = np.full((n + 1, m + 1), np.inf)
    v[0, 0] = 0
    for i in range(n):
        for j in range(m):
            v[i + 1, j + 1] = d[i, j] + min(v[i, j], v[i, j + 1], v[i + 1, j])
    return v[n, m] / (n + m)


def compare(fs):
    diff = np.abs(np.diff(fs.astype("float32"), axis=2)).mean(axis=(4, 5, 6))
    length = np.max(
        np.where(diff > 1, np.arange(2, 85)[None, None, :, None], 1), axis=2
    )
    yield "movement duration", cdist(*length)
    for lab, patch in [("front", fs[:, :, :, 0]), ("profile", fs[:, :, :, 1])]:
        z = patch.mean(axis=-1)
        yield lab + " first", cdist(*z[:, :, 0].reshape(2, 20, -1))
        yield lab + " last", cdist(*z[:, :, -1].reshape(2, 20, -1))
        yield lab + " middle", cdist(*z[:, :, 42].reshape(2, 20, -1))
        yield lab + " bag", cdist(*z.mean(axis=2).reshape(2, 20, -1))
        yield lab + " motion", cdist(*z.std(axis=2).reshape(2, 20, -1))
        x = z.reshape(2, 20, 84, 1200, 2).mean(-1)
        for mode in ("absolute", "demeaned"):
            if mode == "demeaned":
                x = x - x.mean(2, keepdims=True)
            x = x[:, :, ::2]
            d = np.array([[warp(cdist(a, b)) for b in x[1]] for a in x[0]])
            yield lab + " warp " + mode, d
            x = z.reshape(2, 20, 84, 1200, 2).mean(-1)


def main(video, manifest):
    actual = json.loads(Path(manifest).read_text())["readings"]
    a = [r[1] for r in actual[::2]]
    b = [r[1] for r in actual[1::2]]
    print("Only A to B correspondence, no attempt to infer any ending.")
    print("B in A order, one-based.", [b.index(x) + 1 for x in a])
    for k, d in compare(frames(video)):
        order = linear_sum_assignment(d)[1]
        wrong = [i + 1 for i, j in enumerate(order) if a[i] != b[j]]
        print(k, 20 - len(wrong), "/20. Wrong A rows", wrong, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
