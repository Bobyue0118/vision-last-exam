"""Recreate input.mp4 from the specified Bilibili video-only streams."""

import csv
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT, FPS = 384, 206, 30
HEADER = 36


def crop(frame, row):
    x, y = int(row["crop_x"]), int(row["crop_y"])
    out = np.full((HEIGHT + HEADER, WIDTH, 3), (37, 26, 17), dtype=np.uint8)
    out[HEADER:] = frame[y : y + HEIGHT, x : x + WIDTH]
    if row["source"] == "BV1RL411Y7Mn":
        # Hide the broadcast score without clipping the high contact point.
        out[HEADER : HEADER + 48, :140] = (37, 26, 17)
    cv2.putText(
        out,
        row["clip"],
        (12, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.72,
        (170, 240, 120),
        2,
        cv2.LINE_AA,
    )
    return out.tobytes()


def assemble(folder: Path, records):
    frames: dict[int, bytes] = {}
    for source in sorted({r["source"] for r in records}):
        targets = {}
        for r in records:
            if r["source"] == source:
                for i in range(int(r["first"]), int(r["last"]) + 1):
                    if i in targets:
                        raise ValueError("Overlapping intervals")
                    targets[i] = (r, int(r["start"]) + i - int(r["first"]))
        cap = cv2.VideoCapture(str(folder / (source + ".mp4")))
        try:
            for i in range(max(targets) + 1):
                if not cap.grab():
                    raise ValueError(f"Cannot read frame {i} of {source}")
                if i in targets:
                    row, index = targets[i]
                    ok, frame = cap.retrieve()
                    if not ok or frame.shape[:2] != (480, 852):
                        raise ValueError("Expected 852 x 480 source")
                    frames[index] = crop(frame, row)
        finally:
            cap.release()
    return b"".join(frames[k] for k in range(len(frames)))


def main(folder: Path, output: Path):
    with Path(__file__).with_name("clips.csv").open(encoding="utf-8", newline="") as src:
        frames = assemble(folder, list(csv.DictReader(src)))
    cmd = [
        "ffmpeg",
        "-n",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{WIDTH}x{HEIGHT + HEADER}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "7",
        "-threads",
        "2",
        "-g",
        "1",
        "-movflags",
        "+faststart",
        str(output),
    ]
    subprocess.run(cmd, input=frames, check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
