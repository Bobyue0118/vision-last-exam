"""Rebuild the video from locally supplied broadcast streams. No network access."""

import csv
import subprocess
import sys
from pathlib import Path

import cv2

WIDTH, HEIGHT, FPS = 852, 480, 25
MASK = (37, 26, 17)


def images(folder: Path, rows):
    for row in rows:
        cap = cv2.VideoCapture(str(folder / (row["source"] + ".mp4")))
        try:
            first = int(row["first"])
            cap.set(cv2.CAP_PROP_POS_FRAMES, first)
            if int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != first:
                raise ValueError(f"Seek failed for clip {row['clip']}")
            for i in range(first, int(row["last"]) + 1):
                ok, frame = cap.read()
                if not ok or frame.shape[:2] != (HEIGHT, WIDTH):
                    raise ValueError(f"Invalid source frame {row['source']} {i}")
                frame[:52, :194] = MASK
                # The Fuzhou head-to-head panel fades before the palm opens.
                if row["source"] == "BV1mvZkBrELs" and i <= 4817:
                    frame[298:] = MASK
                if row["source"] == "BV14RZuBSEDt":
                    frame[302:] = MASK
                cv2.putText(
                    frame,
                    row["clip"],
                    (16, 37),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.92,
                    (170, 240, 120),
                    2,
                    cv2.LINE_AA,
                )
                yield frame
        finally:
            cap.release()


def main(folder: Path, output: Path):
    with Path(__file__).with_name("clips.csv").open(encoding="utf-8", newline="") as src:
        records = list(csv.DictReader(src))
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
        "54",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        with proc.stdin:
            for frame in images(folder, records):
                proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
