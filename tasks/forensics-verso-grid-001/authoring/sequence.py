"""Test the ordering rule at four contact radii using recovered layouts."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
import recover as rec


def recover():
    rows, cols = rec.load(task / "environment/assets")
    maps = np.empty((64, 64, 4, 405, 261), np.int16)
    p = rec.compute(rows, cols, maps=maps)
    links = rec.pair_fit(p)
    h0 = rec.fit(links, rec.groups(links))
    v = rec.assign(rec.estimates(p, h0))
    h = rec.space(rec.dense(rows, cols, v, rec.estimates(p, v, front=False))[0])
    leaves = rec.assemble(h, v)
    return [measure(leaves, maps, r) for r in range(4)]


def measure(leaves, maps, radius):
    order, scores = rec.order_leaves(leaves, maps, radius)
    keys = list(leaves) + [None]
    rows, cols = linear_sum_assignment(-scores)
    best = scores[rows, cols].sum()
    edges = []
    for i, j in zip(rows, cols):
        alt = scores.copy()
        alt[i, j] = -np.inf
        r, c = linear_sum_assignment(-alt)
        edges.append(dict(before=keys[j], after=keys[i],
                          score=float(scores[i, j]),
                          loss_if_forbidden=float(best - alt[r, c].sum())))
    return dict(radius=radius, single_path=len(order) == len(leaves),
                gap=min(e["loss_if_forbidden"] for e in edges), edges=edges)


if __name__ == "__main__":
    results = recover()
    truth = json.loads((task / "tests/gt.json").read_text())["order"]
    links = set(zip(truth, truth[1:]))
    for item in results:
        item["correct_links_of_15"] = sum(
            (e["before"], e["after"]) in links for e in item["edges"]
        )
    print(json.dumps(results, indent=2))
