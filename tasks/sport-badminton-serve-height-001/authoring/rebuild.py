"""Recreate input.mp4 from the specified Bilibili video-only streams."""

import csv
import subprocess
import sys
from pathlib import Path

import cv2

WIDTH, HEIGHT, FPS = 852, 480, 30


def mask(frame, row):
    out = frame.copy()
    # Identical masks for both broadcasts. Hide the broadcast graphics,
    # the small courtside score display and the uploader overlays.
    color = (37, 26, 17)
    out[:82, :206] = color
    out[:88, 660:] = color
    out[92:300, 785:] = color
    out[438:, 580:] = color
    cv2.putText(
        out,
        row["clip"],
        (20, 54),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1,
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
                    frames[index] = mask(frame, row)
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
        f"{WIDTH}x{HEIGHT}",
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
