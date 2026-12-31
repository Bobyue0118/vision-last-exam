"""Generic competing matches using marginal maxima and alternating assignment."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.optimize import linear_sum_assignment

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
import recover as rec

folder = task / "environment/assets"
files = [sorted(folder.glob(c + "*.png")) for c in "HV"]
gt = json.loads((task / "authoring/layouts.json").read_text())["leaves"]
truth = [{row[0] for row in group} for group in gt.values()]


def transform(kind, level, tiles=6):
    def prepare(g, vertical):
        if kind == "clahe":
            g = cv2.createCLAHE(clipLimit=level, tileGridSize=(tiles, tiles)).apply(g)
        elif kind == "ela":
            jpeg = cv2.imencode(".jpg", g, [cv2.IMWRITE_JPEG_QUALITY, level])[1]
            g = cv2.absdiff(g, cv2.imdecode(jpeg, 0))
        elif kind == "highpass":
            g = g.astype(np.float32)
            g -= rec.blur(g, level)
        elif kind == "binary":
            g = (g < level).astype(np.float32)
        x = cv2.resize(
            g.astype(np.float32), None, fx=1 / 3, fy=1 / 3, interpolation=cv2.INTER_AREA
        )
        x -= x.mean()
        axis = int(vertical)
        means = (
            np.convolve(x.sum(axis=axis), np.ones(28, np.float32), mode="valid") / 28
        )
        energy = (
            np.convolve((x * x).sum(axis=axis), np.ones(28, np.float32), mode="valid")
            - means**2
        )
        f = rfft2(x, s=(432, 288))
        return f.conj() if vertical else f, means, 1 / np.sqrt(np.maximum(energy, 1e-5))

    return prepare


def direct(a, b):
    f, mx, ix = a
    g, my, iy = b
    c = irfft2(f * g)
    z = np.concatenate((c[:1, : len(ix)], c[-len(iy) + 1 :, : len(ix)][::-1]))
    z -= my[:, None] * mx[None, :]
    z *= ix[None, :]
    z *= iy[:, None]
    return np.clip(z, -1, 1)


def assign(score, k):
    columns = linear_sum_assignment(-score.max(axis=-1).repeat(k, axis=0))[1].reshape(
        -1, k
    )
    turns = score.argmax(axis=-1)[np.arange(16)[:, None], columns]
    return columns, turns


def report(method, level, tiles, anchors, step, answer):
    groups = [{r[0] for r in items} for items in answer.values()]
    overlap = np.array([[len(a & b) for b in truth] for a in groups])
    matched = linear_sum_assignment(-overlap)
    grouped = overlap[matched].sum()
    slots = complete = leaves = 0
    for name, items in gt.items():
        local = 0
        for i, (a, b) in enumerate(zip(items, answer.get(name, []))):
            if a[:2] != b[:2]:
                continue
            slots += 1
            tol = 0 if i == 4 or a[0] == name else 42
            local += int(max(abs(b[2] - a[2]), abs(b[3] - a[3])) <= tol)
        complete += local
        leaves += int(local == 8)
    print(
        method,
        level,
        tiles,
        anchors,
        step,
        grouped,
        slots,
        complete,
        leaves,
        int(leaves == 16),
        sep=",",
        flush=True,
    )


def initial_anchors(score):
    # Seed groups with rows sharing their highest-ranked back matches.
    w = np.maximum(
        score.max(axis=2) - np.median(score.max(axis=2), axis=1, keepdims=True), 0
    )
    w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-8)
    sim = w @ w.T
    np.fill_diagonal(sim, -1.0)
    return rec.groups(sim[:, :, None, None])


def iterate(method, level, tiles, p, privileged):
    score, x, y = p[:, :, :, 0, :].transpose(3, 0, 1, 2)
    if privileged:
        seeds = np.array([int(key[1:]) - 1 for key in gt])
    else:
        seeds = initial_anchors(score)
    rest = np.setdiff1d(np.arange(64), seeds)
    v, vs = assign(score[seeds], 4)
    states = np.arange(4)
    for step in range(11):
        hm = np.stack(
            [
                sum(score[rest, j][:, states ^ o] for j, o in zip(v[i], vs[i]))
                for i in range(16)
            ]
        )
        h, hs = assign(hm, 3)
        h = np.column_stack([seeds, rest[h]])
        hs = np.column_stack([np.zeros(16, int), hs])
        if step in (0, 1, 2, 5, 10):
            q = (h[:, :, None], v[:, None, :], hs[:, :, None] ^ vs[:, None, :])
            u = np.where(hs[:, :, None] & 1, 780 - x[q], x[q])
            z = np.where(hs[:, :, None] & 2, 1212 - y[q], y[q])
            # Each crop offset is estimated by the median of independent differences.
            xh = np.median(u[:, :1, :] - u, axis=2)
            yh = np.median(z - z[:, :1, :], axis=2)
            xv = np.median(u - u[:, :, :1], axis=1)
            yv = np.median(z - z[:, :, :1], axis=1)
            answer = rec.assemble((h, hs, xh, yh), (v, vs, xv, yv))
            report(
                method,
                level,
                tiles,
                "given" if privileged else "estimated",
                step,
                answer,
            )
        vm = np.stack(
            [
                sum(score[j][:, states ^ o] for j, o in zip(h[i], hs[i]))
                for i in range(16)
            ]
        )
        v, vs = assign(vm, 4)


def nonvisual():
    for kind in ("prompt-order", "size-asc", "size-desc"):

        def file_order(seq, kind=kind):
            if kind == "prompt-order":
                return np.arange(64).reshape(16, 4)
            return np.argsort([f.stat().st_size for f in seq])[
                :: (-1 if kind.endswith("desc") else 1)
            ].reshape(16, 4)

        zero = np.zeros((16, 4), int)
        axis = np.full_like(zero, np.arange(4) * 180)
        fake = rec.assemble(
            (file_order(files[0]), zero, zero, axis),
            (file_order(files[1]), zero, -axis, zero),
        )
        report(kind, "-", "-", "none", 0, fake)


if __name__ == "__main__":
    print(
        "method,level,tiles,anchors,refinements,best_group_memberships_of_128,exact_slots_with_flip_of_128,complete_of_128,complete_leaves,layout_only_pass"
    )
    nonvisual()
    settings = [("clahe", k, 6) for k in (4, 7, 9, 12, 16, 20, 30, 50)]
    settings += [("clahe", 20, k) for k in (3, 4, 5, 8, 10, 12, 14, 16)]
    settings += [
        ("gray", 0, 6),
        ("ela", 75, 6),
        ("ela", 95, 6),
        ("highpass", 4, 6),
        ("binary", 145, 6),
        ("ghost", 32, 6),
    ]
    for kind, k, tiles in settings:
        if kind == "ghost":
            p = rec.compute(*rec.load(folder), k=1)
        else:
            prep = transform(kind, k, tiles)
            rows = [prep(cv2.imread(str(f), 0), False) for f in files[0]]
            cols = [
                [prep(g[:: 1 - (o & 2), :: 2 * (o & 1) - 1], True) for o in range(4)]
                for g in [cv2.imread(str(f), 0) for f in files[1]]
            ]
            p = rec.compute(rows, cols, calc=direct, k=1)
        for privileged in [False, True]:
            iterate(kind, k, tiles, p, privileged)
