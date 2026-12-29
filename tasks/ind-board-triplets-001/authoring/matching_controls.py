"""Run generic keypoint and assignment controls on the published images."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import recover as r

ASSETS = ROOT / "environment/assets"


def describe(detector, camera):
    out = []
    for path in sorted(ASSETS.glob(camera + "*.png")):
        image = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
        x, y, w, h = cv.boundingRect(image)
        _, desc = detector.detectAndCompute(image[y:y+h, x:x+w], None)
        if desc is None or len(desc) < 2:
            raise ValueError(f"Not enough descriptors in {path.name}")
        out.append(desc)
    return out


def ratio_costs(detector, norm):
    # Pool both directions so that camera ordering does not affect the score.
    desc = [describe(detector, camera) for camera in "ABC"]
    matcher = cv.BFMatcher(norm)
    ratios = (.65, .75, .85)
    costs = {ratio: np.zeros((3, 23, 23)) for ratio in ratios}
    for edge, (p, q) in enumerate(r.PAIRS):
        for i, left in enumerate(desc[p]):
            for j, right in enumerate(desc[q]):
                matches = (matcher.knnMatch(left, right, k=2) +
                           matcher.knnMatch(right, left, k=2))
                for ratio in ratios:
                    keep = sum(a.distance < ratio*b.distance for a, b in matches)
                    costs[ratio][edge, i, j] = 1 - keep / len(matches)
    return costs


def predictions():
    for name, detector, norm in [("SIFT", cv.SIFT_create(), cv.NORM_L2),
                                 ("ORB", cv.ORB_create(), cv.NORM_HAMMING)]:
        for ratio, costs in ratio_costs(detector, norm).items():
            yield f"{name} {ratio}", r.partition(costs)

    views = r.measure(ASSETS)
    clouds = [r.reconstruct(v, strips=(i == 0)) for i, v in enumerate(views)]
    costs = [r.register(clouds[p], clouds[q]) for p, q in r.PAIRS]
    # Compare independent pair decisions before enforcing joint consistency.
    for (p, q), cost in zip(r.PAIRS, costs):
        i, j = r.assignment(cost)
        yield "pair " + "ABC"[p] + "ABC"[q], np.column_stack((i+1, j+1))
    yield "3D joint", r.partition(costs)


if __name__ == "__main__":
    cv.setNumThreads(1)
    estimates = list(predictions())
    groups = json.loads((ROOT / "tests/gt.json").read_text())["groups"]
    for name, rows in estimates:
        if name.startswith("pair"):
            p, q = ("ABC".index(c) for c in name[-2:])
            expected = {(row[p], row[q]) for row in groups if row[p] and row[q]}
        else:
            expected = set(map(tuple, groups))
        print(name, len(expected.intersection(map(tuple, rows))), "/", len(expected))
