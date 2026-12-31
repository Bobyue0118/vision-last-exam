"""Recover two sets of disjoint strips using reciprocal ink shadows across the paper."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.optimize import linear_sum_assignment

cv2.setNumThreads(1)


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def fields(gray, step=3, threshold=32, radius=7):
    """Return residual shadows on paper and a model of transmitted pen strokes."""
    g = gray.astype(np.float32)
    white = np.percentile(g, 84).astype(np.float32)
    d = white - g
    # Exclude both visible ink and the high-contrast edges of that ink.
    mask = cv2.erode(np.float32(d < threshold), np.ones((3, 3), np.uint8))
    surround = blur(d * mask, radius) / (blur(mask, radius) + 1e-4)
    ghost = np.clip(d - surround, -23, 23) * mask
    # Ink on the far side shows through at lower contrast and slightly defocused.
    ink = np.clip((d - 0.75 * threshold) / 65, 0, 1)
    if step > 1:
        ghost, ink = [
            cv2.resize(a, None, fx=1 / step, fy=1 / step, interpolation=cv2.INTER_AREA)
            for a in (ghost, ink)
        ]
    return blur(ghost, 1.35 / step), blur(ink, 1.6 / step) - blur(ink, radius / step)


def prepare(layers, is_vertical, step=3):
    width = 864 // step
    height = 1296 // step
    tile = 84 // step
    transforms = []
    weights = []
    for x in layers:
        a = rfft2(x, s=(height, width), workers=1)
        energy = np.convolve(
            np.sum(x * x, axis=1 if is_vertical else 0),
            np.ones(tile, np.float32),
            mode="valid",
        )
        w = 1 / np.sqrt(np.maximum(energy, np.mean(energy) * 0.2 + 1e-8))
        transforms.append(a.conj() if is_vertical else a)
        weights.append(w)
    return list(zip(transforms, weights))


def crossings(a, b):
    def response(fh, fv):
        i, wx = fh
        j, wy = fv
        # Translation (+x,-y) compares a square at horizontal strip x to a square at vertical strip y.
        z = irfft2(i * j, workers=1)
        t = z[-len(wy) + 1 :, : len(wx)]
        out = np.concatenate((z[:1, : len(wx)], t[::-1]))
        out *= wx[None, :]
        out *= wy[:, None]
        return out

    return 0.5 * (response(a[0], b[1]) + response(a[1], b[0]))


def load(folder):
    front = sorted(folder.glob("H*.png"))
    back = sorted(folder.glob("V*.png"))
    rows = [prepare(fields(cv2.imread(str(f), 0)), False) for f in front]
    cols = []
    # Mirror left to right to put the two ink layers in a common front view.
    for file in back:
        layers = fields(cv2.imread(str(file), 0))
        oriented = []
        for flip in range(4):
            view = [x[:: 1 - (flip & 2), :: 2 * (flip & 1) - 1] for x in layers]
            oriented.append(prepare(view, True))
        cols.append(oriented)
    return rows, cols


def compute(rows, cols, calc=crossings, k=6, maps=None):
    def one(i):
        row = rows[i]
        result = np.empty((len(cols), 4, k, 3), np.float32)
        for j, col in enumerate(cols):
            for o, b in enumerate(col):
                m = calc(row, b)
                if maps is not None:
                    # Quantize only the reusable maps, not the ranking of the peaks.
                    maps[i, j, o] = np.rint(m * 2000).astype(np.int16)
                peaks = cv2.dilate(m, np.ones((9, 9), np.uint8))
                q = np.flatnonzero(peaks == m)
                val = m.ravel()[q]
                # Break ties in scan order and keep the same peaks on all platforms.
                best = np.argsort(-val, kind="stable")[:k]
                y, x = np.unravel_index(q[best], m.shape)
                result[j, o] = np.stack([val[best], x * 3, y * 3], axis=-1)
        return result

    with ThreadPoolExecutor(4) as pool:
        return np.asarray(list(pool.map(one, range(len(rows)))))


FLIPS = np.arange(4)


def pair_fit(p, k=1):
    """Two rows agree when multiple different columns predict the same offset."""
    s, x, y = p[:, :, :, :k].transpose(4, 0, 1, 2, 3)

    def pairs(i, j, o):
        ix = FLIPS ^ o
        u = s[i, ..., None]
        v = s[j][:, ix, None, :]
        scores = np.minimum(u, v).ravel() * 2
        dx = (
            x[i, ..., None]
            - (780 - x[j][:, ix, None, :] if o & 1 else x[j][:, ix, None, :])
        ).ravel()
        dy = (
            (1212 - y[j][:, ix, None, :] if o & 2 else y[j][:, ix, None, :])
            - y[i, ..., None]
        ).ravel()
        valid = (abs(dx) < 120) & (abs(dy) > 90) & (abs(dy) < 1060)
        a, xx, yy = scores[valid], dx[valid], dy[valid]
        matches = np.flatnonzero(valid) // (k * k * 4)
        support = (
            (abs(xx[:, None] - xx) < 9)
            & (abs(yy[:, None] - yy) < 9)
            & (matches[:, None] != matches)
        )
        jj = np.flatnonzero(support.any(axis=1))
        if not len(jj):
            return (0, 0, 0)
        values = np.zeros((len(jj), 64))
        r, c = np.where(support[jj])
        np.maximum.at(values, (r, matches[c]), a[c])
        w = (np.maximum(values - 0.40, 0)).sum(axis=-1) + a[jj] - 0.40
        h = jj[w.argmax()]
        return [w.max(), xx[h], yy[h]]

    out = np.zeros((64, 64, 4, 3))
    for i in range(64):
        for j in range(i + 1, 64):
            for o in range(4):
                w, x0, y0 = pairs(i, j, o)
                out[i, j, o] = [w, x0, y0]
                out[j, i, o] = [w, x0 if o & 1 else -x0, y0 if o & 2 else -y0]
    return out


def groups(c):
    """Pick provisional centers by strength of their three best shared-row links."""
    m = c[..., 0].max(axis=2)
    left = np.ones(64, bool)
    seeds = []
    for _ in range(16):
        w = m.copy()
        w[:, ~left] = -1
        w[~left, :] = -1
        ranking = np.argsort(-w, axis=1, kind="stable")[:, :3]
        i = np.take_along_axis(w, ranking, 1).sum(1).argmax()
        seeds.append(i)
        left[i] = False
        left[ranking[i]] = False
    return np.array(seeds)


def fit(c, seeds):
    rest = np.setdiff1d(np.arange(64), seeds)
    sub = c[np.ix_(seeds, rest)]
    m = sub[..., 0].max(axis=2)
    h = linear_sum_assignment(-m.repeat(3, axis=0))[1].reshape(16, 3)
    f = sub[..., 0].argmax(axis=2)[np.arange(16)[:, None], h]
    ox, oy = sub[np.arange(16)[:, None], h, f, 1:].transpose(2, 0, 1)
    return [np.column_stack([seeds, rest[h]])] + [
        np.column_stack([np.zeros(16, int), v]) for v in [f, ox, oy]
    ]


def estimates(p, state, front=True, k=6, eps=9, cap=0.25, th=0.13):
    """Given a layout on one face, estimate cuts on the other from peak agreement."""
    ids, flips, x0, y0 = state
    out = np.empty((16, 64, 4, 3))
    for i, (pairs, rot, u, v) in enumerate(zip(ids, flips, x0, y0)):
        raw = p if front else p.swapaxes(0, 1)
        # dimensions 4 partners, 4 orientation guesses, 64 files, k peaks
        score, x, y = raw[
            pairs[:, None], :, rot[:, None] ^ FLIPS[None, :], :k
        ].transpose(4, 2, 1, 0, 3)
        f = (rot[:, None] if front else FLIPS[None, :]).T[None, :, :, None]
        x = np.where(f & 1, 780 - x, x)
        y = np.where(f & 2, 1212 - y, y)
        x = x + u[None, None, :, None] if front else u[None, None, :, None] - x
        y = y - v[None, None, :, None]
        score, x, y = [a.reshape(64, 4, 4 * k) for a in [score, x, y]]
        near = (abs(x[..., None] - x[:, :, None, :]) <= eps) & (
            abs(y[..., None] - y[:, :, None, :]) <= eps
        )
        m = (near * score[:, :, None, :]).reshape(64, 4, 4 * k, 4, k).max(axis=-1)
        val = (np.clip(m, th, cap) - th).sum(axis=-1) + 0.02 * score
        choose = val.argmax(axis=-1, keepdims=True)
        out[i] = np.concatenate(
            [np.take_along_axis(a, choose, axis=-1) for a in [val, x, y]], axis=-1
        )
    return out


def assign(out):
    T = out[..., 0]
    j = linear_sum_assignment(-T.max(axis=2).repeat(4, axis=0))[1].reshape(16, 4)
    i = np.arange(16)[:, None]
    f = T.argmax(axis=2)[i, j]
    x, y = out[i, j, f, 1:].transpose(2, 0, 1)
    return j, f, x, y


def dense(rows, cols, vstate, initial, delta=1, caps=(0.20,)):
    """Recheck less certain H strips over all translations and orientations."""
    vs, flips, xx, yy = vstate
    out = np.repeat(initial[None], len(caps), axis=0)
    s = initial[..., 0].max(axis=2)
    rank = np.sort(s, axis=0, kind="stable")
    strong = np.flatnonzero((rank[-1] > 0.44) & (rank[-1] - rank[-2] > 0.12))
    weak = np.setdiff1d(np.arange(64), strong)
    # Keep a bonus for unambiguous assignments made on the sparse grid.
    for j in strong:
        out[:, s[:, j].argmax(), j, :, 0] *= 4

    def one(i):
        for j in weak:
            for f in range(4):
                votes = np.zeros((4, 697, 73), np.float32)
                for k in range(4):
                    m = crossings(rows[j], cols[vs[i, k]][f ^ flips[i, k]])
                    m = m[:: 1 - (f & 2), :: 1 - 2 * (f & 1)]
                    m = cv2.dilate(m, np.ones((delta * 2 + 1, delta * 2 + 1), np.uint8))
                    # dx = vX - peak X and dy = peak Y - vY.
                    x = int(xx[i, k] / 3)
                    y = int(yy[i, k] / 3)
                    x0 = max(0, x - 36)
                    x1 = min(261, x + 37)
                    y0 = max(0, y - 348)
                    y1 = min(405, y + 349)
                    votes[k, y0 + 348 - y : y1 + 348 - y, x0 + 36 - x : x1 + 36 - x] = (
                        m[y0:y1, x0:x1]
                    )
                for ci, cap in enumerate(caps):
                    val = np.minimum(votes, cap).sum(0)
                    y, x = np.unravel_index(val.argmax(), val.shape)
                    out[ci, i, j, f] = val[y, x], (36 - x) * 3, (y - 348) * 3

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, range(16)))
    return out


def space(out, gap=90, span=110):
    """Best-first assignment. Branch on two placements violating cut geometry."""
    from heapq import heappop, heappush

    q = []

    def insert(blocked):
        a = out[..., 0].copy()
        if blocked:
            a[tuple(zip(*blocked))] = -np.inf
        ids = linear_sum_assignment(-a.max(axis=2).repeat(4, axis=0))[1].reshape(16, 4)
        i = np.arange(16)[:, None]
        f = a.argmax(axis=2)[i, ids]
        val = a[i, ids, f].sum()
        x, y = out[i, ids, f, 1:].transpose(2, 0, 1)
        heappush(q, (-val, blocked, [ids, f, x, y]))

    insert(())
    while q:
        _neg, blocked, t = heappop(q)
        h, f, x, y = t
        clash = (np.abs(x[:, :, None] - x[:, None, :]) > span) | (
            np.abs(y[:, :, None] - y[:, None, :]) < gap
        )
        bad = np.argwhere(np.triu(clash, k=1))
        if not len(bad):
            return t
        i, a, b = bad[0]
        for r in [a, b]:
            insert(blocked + ((i, h[i, r], f[i, r]),))


def assemble(h, v):
    answer = {}
    for i in range(16):
        ids, flip, x, y = [a[i] for a in h]
        origin = ids.argmin()
        reference = flip[origin]
        sx = 1 - 2 * (reference & 1)
        sy = 1 - (reference & 2)

        def records(prefix, ids, flip, x, y, origin, order, reference=reference):
            return [
                [
                    f"{prefix}{ids[j] + 1:03d}",
                    int(reference ^ flip[j]),
                    int(x[j] - x[origin]),
                    int(y[j] - y[origin]),
                ]
                for j in order
            ]

        front = records(
            "H", ids, flip, sx * x, sy * y, origin, np.argsort(sy * y, kind="stable")
        )
        key = f"H{ids[origin] + 1:03d}"
        # The mirrored back has a leftward x and our crossing y records
        # the position of the front in the back, so both signs reverse.
        ids, flip, x, y = [a[i] for a in v]
        order = np.argsort(-sx * x, kind="stable")
        back = records("V", ids, flip, -sx * x, -sy * y, order[0], order)
        answer[key] = front + back
    return dict(sorted(answer.items()))


def contact(front, back, maps, radius=2):
    """Fit all sixteen crossings of two different facing leaves together."""
    scores = []
    for turn in range(4):
        sx, sy = 1 - 2 * (turn & 1), 1 - (turn & 2)
        pieces = []
        for hn, hf, hx, hy in front[:4]:
            for vn, vf, vx, vy in back[4:]:
                dx, dy = (hx + sx * vx) // 3, (sy * vy - hy) // 3
                corr = maps[int(hn[1:]) - 1, int(vn[1:]) - 1, hf ^ vf ^ turn]
                pieces.append((dx, dy, corr[:: 1 - (hf & 2), :: 1 - 2 * (hf & 1)]))
        # One common translation of the entire face. Allow a small residual
        # shift at each crossing for paper curvature and positioning error.
        x0 = max(x for x, _, _ in pieces)
        y0 = max(y for _, y, _ in pieces)
        x1 = min(x for x, _, _ in pieces) + 261
        y1 = min(y for _, y, _ in pieces) + 405
        if x1 <= x0 or y1 <= y0:
            continue
        vote = np.zeros((y1 - y0, x1 - x0), np.float32)
        kernel = np.ones((2 * radius + 1,) * 2, np.uint8)
        for x, y, a in pieces:
            crop = a[y0 - y : y1 - y, x0 - x : x1 - x]
            vote += cv2.dilate(crop, kernel) if radius else crop
        scores.append(float((vote.max() - vote.mean()) / (16 * 2000)))
    return max(scores, default=0.0)


def order_leaves(leaves, maps, radius=2):
    keys = list(leaves)
    n = len(keys)
    scores = np.zeros((n + 1, n + 1))
    for i, k in enumerate(keys):
        for j, v in enumerate(keys):
            if i != j:
                scores[i, j] = contact(leaves[k], leaves[v], maps, radius)
    # Each front faces just one preceding back. A dummy leaf connects
    # the two free ends. Verify that the resulting assignment is one path.
    np.fill_diagonal(scores, -1)
    row, col = linear_sum_assignment(-scores)
    successor = np.empty_like(row)
    successor[col] = row
    i = n
    order = []
    for _ in keys:
        i = int(successor[i])
        if i == n:
            break
        order.append(keys[i])
    return order, scores


def run(folder):
    rows, cols = load(folder)
    maps = np.empty((64, 64, 4, 405, 261), np.int16)
    p = compute(rows, cols, maps=maps)
    links = pair_fit(p)
    h0 = fit(links, groups(links))
    v = assign(estimates(p, h0))
    provisional = estimates(p, v, front=False)
    h = space(dense(rows, cols, v, provisional)[0])
    leaves = assemble(h, v)
    order, _ = order_leaves(leaves, maps)
    assert len(order) == len(leaves)
    return {"order": order}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "answer.json").write_text(json.dumps(run(folder), indent=2) + "\n")
