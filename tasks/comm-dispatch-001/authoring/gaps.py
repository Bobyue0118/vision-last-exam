"""Check conditional uniqueness and perturb digit observations. Offline only."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from read import costs, digit_features, restore

with (root / "solution/readings.csv").open() as f:
    rows = list(csv.DictReader(f))
possibilities = list(restore(rows))
print("Distinct completions before comparing digit shapes", len(set(possibilities)))
for i, options in enumerate(zip(*possibilities), 1):
    if len(set(options)) > 1:
        print(f"B{i:02d}", sorted(set(options)))

levels = [40, 45, 50, 55, 60, 65, 70, 75, 80]
shifts = range(-2, 3)
capture = cv2.VideoCapture(str(root / "environment/assets/input.mp4"))
dark = []
for _ in range(1680):
    ok, frame = capture.read()
    assert ok
    gray = cv2.cvtColor(frame[115:251, 540:737], cv2.COLOR_BGR2GRAY)
    hist = np.bincount(gray.ravel(), minlength=256).cumsum()
    dark.append(hist[np.asarray(levels) - 1])
capture.release()
all_traces = np.asarray(dark).reshape(20, 84, -1)
predictions = {}
for j, level in enumerate(levels):
    for offset in shifts:
        feats = digit_features(rows, all_traces[:, :, j], offset)
        scores = costs(possibilities, feats)
        assert np.sum(scores == scores.min()) == 1
        predictions[level, offset] = possibilities[scores.argmin()]
        if (level, offset) == (60, 0):
            print("Sorted dispersions", np.sort(scores).round(0))
            for i, measure in enumerate(feats, 1):
                print(f"B{i:02d}", *measure)

# Score after prediction using the source code for each B recording.
readings = json.loads((root / "authoring/sources.json").read_text())["readings"][1::2]
targets = [
    (code[0], code[1], "0" if code[4] == "z" else code[4]) for _, code, *_ in readings
]
counts = Counter()
for level in levels:
    hits = []
    for shift in shifts:
        guess = predictions[level, shift]
        correct = sum(
            (verb[0], color[0], n) == target
            for (verb, color, n), target in zip(guess, targets, strict=True)
        )
        hits.append(correct)
        counts[correct] += 1
    print("Cutoff", level, "hits for shifts", *shifts, "=", *hits)
print("Correct action/color/digit triples over 45 settings", sorted(counts.items()))
