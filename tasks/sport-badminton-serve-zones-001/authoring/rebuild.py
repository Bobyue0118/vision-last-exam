"""Rebuild from local video-only renditions, decoding in presentation order."""

import csv
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

WIDTH, HEIGHT, HEADER = 448, 280, 40
COUNT, LENGTH, FPS = 20, 20, 30


def render(image, row):
    x, y = int(row["crop_x"]), int(row["crop_y"])
    frame = np.full((HEIGHT + HEADER, WIDTH, 3), (37, 26, 17), np.uint8)
    frame[HEADER:] = image[y : y + HEIGHT, x : x + WIDTH]
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(frame, row["clip"], (14, 28), font, 0.71, (170, 239, 115), 2, cv2.LINE_AA)
    cv2.line(frame, (59, 10), (59, 29), (103, 90, 78))
    cv2.putText(frame, row["discipline"], (78, 27), font, 0.61, (255, 254, 251), 1, cv2.LINE_AA)
    side = "SERVER  " + row["server"].upper()
    cv2.putText(frame, side, (288, 27), font, 0.57, (246, 234, 223), 1, cv2.LINE_AA)
    return frame.tobytes()


def frames(source: Path, rows: list[dict]) -> list[bytes]:
    result: dict[int, bytes] = {}
    for key in sorted({row["source"] for row in rows}):
        targets = {}
        for row in rows:
            if row["source"] != key:
                continue
            start, end = int(row["first"]), int(row["last"])
            if end - start + 1 != LENGTH:
                raise ValueError("Bad clip length")
            for offset in range(LENGTH):
                targets[start + offset] = (row, (int(row["clip"]) - 1) * LENGTH + offset)
        video = cv2.VideoCapture(str(source / (key + ".mp4")))
        try:
            for index in range(max(targets) + 1):
                if not video.grab():
                    raise ValueError(f"Missing {key} frame {index}")
                if index in targets:
                    ok, image = video.retrieve()
                    if not ok or image.shape[:2] != (480, 852):
                        raise ValueError(f"Wrong rendition of {key}")
                    clip, dest = targets[index]
                    result[dest] = render(image, clip)
        finally:
            video.release()
    return [result[i] for i in range(COUNT * LENGTH)]


def main(source: Path, output: Path) -> None:
    with Path(__file__).with_name("clips.csv").open(encoding="utf-8", newline="") as file:
        data = frames(source, list(csv.DictReader(file)))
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
        "8",
        "-threads",
        "2",
        "-g",
        str(LENGTH),
        "-sc_threshold",
        "0",
        "-movflags",
        "+faststart",
        str(output),
    ]
    subprocess.run(cmd, input=b"".join(data), check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
