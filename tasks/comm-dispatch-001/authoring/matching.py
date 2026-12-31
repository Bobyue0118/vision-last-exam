"""Post hoc task audit. Correspondence only. No ending prediction or trial.
36 settings declared below. No solution, timing, source or answer files are
read before predictions are produced. Uses the fixed grid of this movie.
"""

import json
from collections import Counter
from itertools import product
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

here = Path(__file__).resolve().parent
t = here.parent
cap = cv.VideoCapture(str(t / "environment/assets/input.mp4"))
frames = []
for k in range(20 * 84):
    ok, f = cap.read()
    assert ok
    y = cv.cvtColor(f, cv.COLOR_BGR2GRAY)
    frames.append(
        [
            [
                cv.resize(
                    y[top : top + 272, x : x + 408],
                    (60, 40),
                    interpolation=cv.INTER_AREA,
                )
                for top in (48, 328)
            ]
            for x in (8, 424)
        ]
    )
cap.release()
images = np.asarray(frames).reshape(20, 84, 2, 2, 40, 60).transpose(2, 0, 1, 3, 4, 5)


def compare(c):
    _, n, length, q = c.shape
    dist = (
        cdist(c[0].reshape(n * length, q), c[1].reshape(n * length, q))
        .reshape(n, length, n, length)
        .transpose(1, 3, 0, 2)
    )
    s = np.full((length + 1, length + 1, n, n), np.inf)
    s[0, 0] = 0
    for i in range(length):
        for j in range(length):
            s[i + 1, j + 1] = dist[i, j] + np.minimum(
                np.minimum(s[i, j], s[i, j + 1]), s[i + 1, j]
            )
    return s[-1, -1] / np.median(s[-1, -1])


result = []
for stride, end, pool in product([2, 4], [60, 84], [2, 4, 5]):
    mats = []
    for view in (0, 1):
        z = images[:, :, :end:stride, view].astype(float)
        z = (
            z.reshape(2, 20, z.shape[2], 40 // pool, pool, 60 // pool, pool)
            .mean(axis=(4, 6))
            .reshape(2, 20, z.shape[2], -1)
        )
        mats.append(compare(z - z.mean(axis=2, keepdims=True)))
    for m, name in zip([*mats, mats[0] + mats[1]], ["front", "side", "both"]):
        result.append(
            {
                "stride": stride,
                "end": end,
                "pool": pool,
                "view": name,
                "B_in_A_order": (1 + linear_sum_assignment(m)[1]).tolist(),
            }
        )
assert len(result) == 36
# Use the source mapping only for scoring after all predictions are fixed.
records = json.loads((t / "authoring/sources.json").read_text())["readings"]
b = [z[1] for z in records[1::2]]
truth = [1 + b.index(z[1]) for z in records[::2]]
for r in result:
    r["wrong_A"] = [
        i for i, (a, b) in enumerate(zip(r["B_in_A_order"], truth), 1) if a != b
    ]
    r["correct"] = 20 - len(r["wrong_A"])
for name in ("front", "side", "both", "total"):
    parts = [r for r in result if name in (r["view"], "total")]
    print(
        name,
        sorted(Counter(r["correct"] for r in parts).items()),
        "median",
        np.median([r["correct"] for r in parts]),
    )
print("correct order", truth)
print("Perfect matching at stride, frames retained, pooling size, view")
for entry in result:
    if entry["correct"] == 20:
        print(entry["stride"], entry["end"], entry["pool"], entry["view"])
