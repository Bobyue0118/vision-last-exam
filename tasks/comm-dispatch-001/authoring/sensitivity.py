"""Perturb phase picks without changing the worked solution."""

import csv
import json
import sys
from collections import Counter
from itertools import product
from math import factorial, prod
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

t = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(t / "solution"))
from read import align, read_panels

with open(t / "solution/readings.csv") as f:
    rows = list(csv.DictReader(f))
v, _ = read_panels(t / "environment/assets/input.mp4")
s = json.loads((t / "authoring/sources.json").read_text())["readings"]
pairs = np.array(
    [next(i for i, j in enumerate(s[1::2]) if j[1] == x[1]) for x in s[::2]]
)
gt = np.array([x[1][-1] for x in s[1::2]])
cues = np.array(
    [[int(r[k]) for k in ("entry_B", "vowel_B", "release_B")] for r in rows]
)
refs = [k for k, r in enumerate(rows) if r["example_B"]]
labels = np.array([rows[i]["example_B"][0] for i in refs])
c = Counter()
for shift in product([-1, 0, 1], repeat=3):
    x = v[1, np.arange(20)[:, None], cues + np.array(shift), 0].reshape(20, -1)
    out = labels[cdist(x, x[refs]).argmin(axis=1)]
    c[int(sum(out == gt))] += 1
print(
    "27 common one-frame perturbations of entry, vowel and release. Number of matches before correcting inferred now:",
    sorted(c.items()),
)
a = {}
for j, name in enumerate(["front", "side"]):
    seq = v[:, :, ::2, j].reshape(2, 20, 42, 1200, 2).mean(-1)
    dist = align(seq)
    a[name] = dist / np.median(dist)
for name in ["front", "side", "both"]:
    d = a[name].copy() if name != "both" else a["front"] + a["side"]

    def score(d):
        return int(sum(linear_sum_assignment(d)[1] == pairs))

    for b in ["none", "final", "initial"]:
        if b == "final":
            d[
                np.not_equal.outer(
                    [bool(r["end_seal_A"]) for r in rows],
                    [bool(r["end_seal_B"]) for r in rows],
                )
            ] = np.inf
        if b == "initial":
            d[
                np.not_equal.outer(
                    [bool(r["initial_seal_A"]) for r in rows],
                    [bool(r["initial_seal_B"]) for r in rows],
                )
            ] = np.inf
        print(name, b, score(d))
    if name == "both":

        def cost(w):
            u, j = linear_sum_assignment(w)
            return (
                float(w[u, j].sum()),
                [k + 1 for k in range(len(j)) if pairs[k] != j[k]],
            )

        mincost, _ = cost(d)
        alt = []
        for i, j in enumerate(pairs):
            opt = d.copy()
            opt[i, j] = np.inf
            try:
                alt.append(cost(opt))
            except ValueError:
                pass
        print("Second best assignment", min(alt), "vs", mincost)
        print(
            "Constraints alone, surviving perfect matchings",
            prod(
                factorial(n) for n in Counter(tuple(x) for x in np.isfinite(d)).values()
            ),
        )
