"""Build fixed-window images and the sync-log key in a fresh output directory."""
import csv
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np


# Camera ID and a single half-open sensor window (left, top, right, bottom).
WINDOWS = {"A": (0, 600, 176, 824, 416),
           "B": (2, 577, 468, 751, 638),
           "C": (3, 380, 340, 540, 480)}


def select():
    # Zero-based decoded frames. Keep the three cameras' original cycle numbers.
    pool = [i for i in range(69, 111) if i not in (71, 82, 86, 88, 91, 96, 98, 105, 110)]
    # Replace one ambiguous singleton before shuffling, preserving all other slots.
    pool[pool.index(93)] = 71
    rng = np.random.default_rng(832513)
    cycles = rng.permutation(pool)
    pairs = cycles[12:24].reshape(3, 4)  # rows omit A, B and C, respectively
    singles = cycles[24:].reshape(3, 3)
    for i in range(3):
        keep = np.r_[cycles[:12], pairs[np.arange(3) != i].ravel(), singles[i]]
        yield {int(frame): slot for slot, frame in enumerate(rng.permutation(keep), 1)}


def build(repo, output):
    videos = repo / "tests/sessions/charuco_calibration/calibration/extrinsic"
    with (videos / "timestamps.csv").open() as f:
        rows = list(csv.DictReader(f))
    assets = output / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    groups, times = {}, {}
    for (label, (cam, x, y, right, bottom)), slots in zip(WINDOWS.items(), select()):
        records = [r for r in rows if int(r["cam_id"]) == cam]
        assert len(records) == 111
        cap = cv.VideoCapture(str(videos / f"cam_{cam}.mp4"))
        for i, row in enumerate(records):
            ok, frame = cap.read()
            assert ok and int(row["frame_index"]) == i + 26
            if i not in slots:
                continue
            sync = int(row["sync_index"])
            groups.setdefault(sync, {})[label] = slots[i]
            times.setdefault(sync, []).append(float(row["frame_time"]))
            gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
            image = np.zeros_like(gray)
            image[y:bottom, x:right] = gray[y:bottom, x:right]
            if label == "A":
                # Keep five simultaneous 32-row strips at a 48-row pitch.
                image[(np.arange(len(gray)) - y) % 48 >= 32] = 0
            if not cv.imwrite(str(assets / f"{label}{slots[i]:02}.png"), image):
                raise OSError("Could not write image")
        assert not cap.read()[0]
        cap.release()

    assert sorted(map(len, groups.values())) == [1]*9 + [2]*12 + [3]*12
    within = max(max(ts) - min(ts) for ts in times.values())
    ordered = [times[s] for s in sorted(times)]
    between = min(min(b) - max(a) for a, b in zip(ordered, ordered[1:]))
    print(f"Max within cycle {1000*within:.3f} ms, min between cycles {1000*between:.3f} ms")
    key = sorted([group.get(c, 0) for c in "ABC"] for group in groups.values() if len(group) > 1)
    (output / "gt.json").write_text(json.dumps({"groups": key}) + "\n")
    (output / "sync.json").write_text(json.dumps(groups, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
