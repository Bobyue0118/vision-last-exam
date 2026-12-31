"""Reconstruct crossing fits and rerun competing assignments without using archive data."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
import recover as rec


def value(t, state):
    ids, flips, _, _ = state
    return float(t[np.arange(16)[:, None], ids, flips, 0].sum())


def margins(t, state, solve):
    ids, flips, _, _ = state
    opt = value(t, state)
    result = []
    for i in range(16):
        for j, f in zip(ids[i], flips[i]):
            a = t.copy()
            # Exclude this entire strip/leaf pairing, then only its chosen reflection.
            a[i, j, :, 0] = -np.inf
            reassigned = solve(a)
            change_group = opt - value(t, reassigned)
            a[i, j, :, 0] = t[i, j, :, 0]
            a[i, j, f, 0] = -np.inf
            changed = solve(a)
            change_exact = opt - value(t, changed)
            result.append([int(j + 1), round(change_group, 6), round(change_exact, 6)])
    return sorted(result)


def matches(rows, cols, h, v):
    ids, fs, xs, ys = h
    vs, os, us, ws = v
    out = []
    for i in range(16):
        key = int(ids[i].min() + 1)
        for col, j in enumerate(ids[i]):
            f = fs[i, col]
            scores = []
            for k, b in enumerate(vs[i]):
                m = rec.crossings(rows[j], cols[b][f ^ os[i, k]])
                m = m[:: 1 - (f & 2), :: 1 - 2 * (f & 1)]
                u = int(us[i, k] - xs[i, col])
                w = int(ws[i, k] + ys[i, col])
                d = cv2.dilate(m, np.ones((3, 3), np.uint8))
                s = (
                    float(d[w // 3, u // 3])
                    if 0 <= u <= 780 and 0 <= w <= 1212
                    else None
                )
                scores.append([int(b + 1), u, w, None if s is None else round(s, 5)])
            out.append([key, int(j + 1), scores])
    return sorted(out)


def measure(answer, gt):
    expected = {k: {r[0] for r in a} for k, a in gt.items()}
    assigned = [{r[0] for r in a} for a in answer.values()]
    memberships = sum(max(len(a & b) for b in expected.values()) for a in assigned)
    n = complete = 0
    for k, a in answer.items():
        for i, (r, b) in enumerate(zip(a, gt.get(k, []))):
            if r[:2] == b[:2]:
                n += 1
                tol = 0 if i == 4 or r[0] == k else 42
                complete += int(abs(r[2] - b[2]) <= tol and abs(r[3] - b[3]) <= tol)
    return [memberships, n, complete]


def main():
    rows, cols = rec.load(task / "environment/assets")
    p = rec.compute(rows, cols)
    g = rec.pair_fit(p)
    h0 = rec.fit(g, rec.groups(g))
    v_scores = rec.estimates(p, h0)
    v = rec.assign(v_scores)
    sparse = rec.estimates(p, v, front=False)
    caps = (0.18, 0.19, 0.2, 0.21, 0.22, 0.23, 0.24, 0.25)
    variants = rec.dense(rows, cols, v, sparse, caps=caps)
    d = variants[caps.index(0.2)]
    h = rec.space(d)
    loose = rec.assign(d)

    ans = rec.assemble(h, v)
    alt = rec.assemble(loose, v)
    result = {
        "margins_H": margins(d, h, rec.space),
        "margins_V": margins(v_scores, v, rec.assign),
        "crossings_H": matches(rows, cols, h, v),
    }
    # Preserve alternatives in the coordinate system of the provisional seed.
    differences = []
    for i, seed in enumerate(h0[0][:, 0]):
        if set(h[0][i]) == set(loose[0][i]):
            continue
        for name, state in (("unconstrained", loose), ("constrained", h)):
            for j, f, x, y in zip(*[a[i] for a in state]):
                differences.append(
                    [
                        name,
                        int(seed + 1),
                        int(j + 1),
                        int(f),
                        int(x),
                        int(y),
                        round(float(d[i, j, f, 0]), 5),
                    ]
                )
    result["alternatives_H"] = differences
    gt = json.loads((task / "authoring/layouts.json").read_text())["leaves"]
    result["recovery"] = {
        "provisional_rows": measure(rec.assemble(h0, v), gt),
        "sparse": measure(rec.assemble(rec.assign(sparse), v), gt),
        "dense_without_spacing": measure(alt, gt),
        "final": measure(ans, gt),
    }
    result["cap_sensitivity"] = [
        [cap, *measure(rec.assemble(rec.space(matrix), v), gt)]
        for cap, matrix in zip(caps, variants)
    ]
    result["errors"] = [
        [a[0], a[2] - b[2], a[3] - b[3]]
        for k in gt
        for a, b in zip(ans[k], gt[k])
        if a[:2] == b[:2]
    ]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
