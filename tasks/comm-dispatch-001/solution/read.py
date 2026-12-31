"""Worked reading: measured speech trajectories with disclosed visual observations."""

import csv
from itertools import product
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent


def read_panels(movie):
    dark = []
    cap = cv2.VideoCapture(str(movie))
    frames = []
    for _ in range(20 * 84):
        ok, f = cap.read()
        if not ok or f.shape[:2] != (608, 840):
            raise ValueError("Unexpected video")
        gray = cv2.cvtColor(f[115:251, 540:737], cv2.COLOR_BGR2GRAY)
        dark.append(np.count_nonzero(gray < 60))
        frames.append(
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
    cap.release()
    z = np.asarray(frames).reshape(20, 84, 2, 2, 40, 60, 3).mean(-1)
    z = z.transpose(2, 0, 1, 3, 4, 5)
    return z - z.mean(axis=2, keepdims=True), np.array(dark).reshape(20, 84)


def align(seq):
    # Dynamic time warping across all 400 pairs of clips in parallel.
    _, count, length, width = seq.shape
    left, right = seq.reshape(2, count * length, width)
    distances = (
        cdist(left, right).reshape(count, length, count, length).transpose(1, 3, 0, 2)
    )
    paths = np.full((length + 1, length + 1, count, count), np.inf)
    paths[0, 0] = 0
    for i in range(length):
        for j in range(length):
            prev = np.minimum(paths[i, j], np.minimum(paths[i, j + 1], paths[i + 1, j]))
            paths[i + 1, j + 1] = distances[i, j] + prev
    return paths[-1, -1] / (2 * length)


def comparison(z):
    cost = np.zeros((20, 20))
    for k in (0, 1):
        # One sample in two. Pool each pair of neighboring columns.
        seq = z[:, :, ::2, k].reshape(2, 20, 42, 1200, 2).mean(-1)
        d = align(seq)
        if np.median(d) <= 0:
            raise ValueError("No movement")
        cost += d / np.median(d)
    return cost


def assignment(d):
    i, j = linear_sum_assignment(d)
    return j, d[i, j].sum()


def choices(row):
    # Decisions about seals and tooth positions are manual observations.
    sealed = bool(row["initial_seal_B"])
    s_shape = bool(row["s_shape_B"])
    if sealed:
        verb = "place" if s_shape else "bin"
    else:
        verb = "set" if s_shape else "lay"
    colors = {"seal": ["blue"], "purse": ["white"], "broad": ["red", "green"]}
    digits = {"round": "0124", "notch": "457", "teeth": "3689"}
    return list(
        product([verb], colors[row["color_shape_B"]], digits[row["digit_shape_B"]])
    )


def restore(rows):
    with (HERE / "totals.csv").open() as stream:
        budget = {
            r["digit"]: {word: int(n) for word, n in r.items() if word != "digit"}
            for r in csv.DictReader(stream)
        }
    allowed = [choices(row) for row in rows]
    chosen = [None] * len(rows)

    def available(i):
        return [(a, c, n) for a, c, n in allowed[i] if budget[n][a] and budget[n][c]]

    def visit(todo):
        if not todo:
            if not any(x for counts in budget.values() for x in counts.values()):
                yield tuple(chosen)
            return
        i = min(todo, key=lambda j: len(available(j)))
        for a, c, n in available(i):
            chosen[i] = (a, c, n)
            budget[n][a] -= 1
            budget[n][c] -= 1
            yield from visit(todo - {i})
            budget[n][a] += 1
            budget[n][c] += 1

    yield from visit(set(range(len(rows))))


def digit_features(rows, dark, offset=0):
    # Estimated initial constriction and maximum exposed dark area.
    feats = []
    for r, trace in zip(rows, dark):
        start = int(r["digit_start_B"]) + offset
        end = int(r["entry_B"]) + offset
        window = trace[start:end]
        feats.append((window[:4].min(), window.max()))
    return np.asarray(feats)


def costs(possibilities, feats):
    # Compare repeated utterances of the same inferred digit across rows.
    def dispersion(guess):
        nums = np.asarray([t[2] for t in guess])
        total = 0
        for n in np.unique(nums):
            group = feats[nums == n]
            total += np.square(group - group.mean(axis=0)).sum()
        return total

    return np.asarray([dispersion(g) for g in possibilities])


def choose(possibilities, feats):
    scores = costs(possibilities, feats)
    print("Consistent with both tables", len(scores), "sorted costs", np.sort(scores))
    assert np.count_nonzero(scores == scores.min()) == 1
    return possibilities[scores.argmin()]


def main(work):
    with (HERE / "readings.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    z, dark = read_panels(work / "input.mp4")
    d = comparison(z)
    print("Motion alone, B in A order", assignment(d)[0] + 1)
    # The /p/ of please starts with a full seal. The verb bin or place
    # also begins with a bilabial closure, unlike lay or set.
    for a, b in (("end_seal_A", "end_seal_B"), ("initial_seal_A", "initial_seal_B")):
        left = [bool(r[a]) for r in rows]
        right = [bool(r[b]) for r in rows]
        d[np.not_equal.outer(left, right)] = np.inf
        print(b, assignment(d)[0] + 1)
    order, best = assignment(d)
    # Every distinct matching excludes at least one chosen edge.
    alternatives = []
    for i, j in enumerate(order):
        other = d.copy()
        other[i, j] = np.inf
        try:
            alternatives.append(assignment(other)[1])
        except ValueError:
            pass
    margin = min(alternatives) - best
    assert margin > 0
    print("Matched cost and margin", best, margin)

    # Compare the transition, vowel and release to four visually read
    # examples in B. All time marks and gestures are in readings.csv.
    phases = [[int(r[k]) for k in ("entry_B", "vowel_B", "release_B")] for r in rows]
    x = z[1, np.arange(20)[:, None], phases, 0].reshape(20, -1)
    refs = [i for i, r in enumerate(rows) if r["example_B"]]
    nearest = cdist(x, x[refs]).argmin(axis=1)
    endings = [rows[refs[j]]["example_B"] for j in nearest]
    print("Nearest gestures, B order", endings)
    # The vowel alone can confuse now and again. The last glide was
    # checked visually on all provisional 'now' readings, after the pilot.
    for j, word in enumerate(endings):
        if word == "now":
            glide = rows[j]["rounding_B"]
            assert glide in ("yes", "no")
            if glide == "no":
                endings[j] = "again"
    possibilities = list(restore(rows))
    picked = choose(possibilities, digit_features(rows, dark))
    commands = []
    for r, j in zip(rows, order):
        verb, color, number = picked[j]
        words = (verb, color, r["prep_A"], rows[j]["letter_B"], number, endings[j])
        commands.append(" ".join(words))
    (work / "answer.json").write_text(json.dumps({"commands": commands}) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
