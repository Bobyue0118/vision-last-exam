"""Render the evidence in input.mp4, optionally paired with the later source frames."""

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent


def read_frame(cap, number):
    cap.set(cv2.CAP_PROP_POS_FRAMES, number)
    ok, frame = cap.read()
    if not ok:
        raise ValueError(f"Missing frame {number}")
    return frame


def crop(frame, x, y, scale):
    # Integer replication preserves the original colour values.
    radius = 120 // scale
    w = 192 // scale
    patch = frame[y - radius : y + radius, x - w : x + w]
    if patch.shape[:2] != (2 * radius, 2 * w):
        raise ValueError("Evidence crop outside frame")
    return cv2.resize(patch, (384, 240), interpolation=cv2.INTER_NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--sources", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (HERE / "clips.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    cap = cv2.VideoCapture(str(HERE.parent / "environment/assets/input.mp4"))
    try:
        for row in rows:
            frame = read_frame(cap, int(row["end"]))
            image = crop(frame, int(row["x"]), int(row["y"]), 8)
            if args.sources:
                raw = cv2.VideoCapture(str(args.sources / (row["source"] + ".mp4")))
                try:
                    later = read_frame(raw, int(row["check"]))
                    right = crop(later, int(row["check_x"]), int(row["check_y"]), 4)
                    image = np.hstack((image, right))
                finally:
                    raw.release()
            if not cv2.imwrite(str(args.out / (row["clip"] + ".png")), image):
                raise OSError("Could not write evidence image")
    finally:
        cap.release()


if __name__ == "__main__":
    main()
