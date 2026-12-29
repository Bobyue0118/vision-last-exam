"""Prepare the input-only, mixed, blinded coin comparison for a fresh reader."""
import csv
import random
import sys
from pathlib import Path

import cv2
import numpy as np

from inspect_faces import HERE, read_frame


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=False)
    with (HERE / "clips.csv").open(encoding="utf-8", newline="") as f:
        locations = {int(r["clip"]): (int(r["end"]), int(r["x"]), int(r["y"]))
                     for r in csv.DictReader(f)}
    anchors = {1: "tails-A", 2: "heads-A", 4: "tails-B", 6: "heads-B"}
    probes = sorted(set(locations) - anchors.keys())
    random.Random(255).shuffle(probes)
    reader_ids = dict(zip(probes, "ABCDE"))
    cap = cv2.VideoCapture(str(HERE.parent / "environment/assets/input.mp4"))
    try:
        for k, name in sorted({**anchors, **reader_ids}.items(), key=lambda kv: kv[1]):
            last, x, y = locations[k]
            patches = [read_frame(cap, i)[y-15:y+15, x-24:x+24] for i in range(last-3, last+1)]
            strip = np.hstack(patches)
            if strip.shape != (30, 192, 3) or not cv2.imwrite(str(folder / (name + ".png")), strip):
                raise ValueError(f"Cannot prepare {name}")
    finally:
        cap.release()
    print("Probe order A through E for scoring only:", probes)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
