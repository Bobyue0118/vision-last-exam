"""Extract review frames from the solver's movie. No source recordings required."""

import csv
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
with (root / "solution/readings.csv").open() as stream:
    rows = list(csv.DictReader(stream))
video = cv.VideoCapture(str(root / "environment/assets/input.mp4"))
w, h, gap = 130, 82, 9
left = 74
sections = [("Action", 4), ("Color", 3), ("Digit", 4), ("Ending", 3)]
full_width = left + sum(n * w + gap for _, n in sections)
ink = (243, 235, 225)


def put(image, text, x, y, scale, color=ink):
    cv.putText(
        image, text, (x, y), cv.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv.LINE_AA
    )


header = np.full((37, full_width, 3), (39, 31, 23), np.uint8)
put(header, "Take", 8, 25, 0.6)
x = left
for name, n in sections:
    put(header, name, x + 6, 25, 0.65, (154, 226, 146))
    x += n * w + gap
canvas = [header]
for marks in rows:
    band = np.full((h + 26, full_width, 3), (38, 31, 24), np.uint8)
    put(band, "B" + marks["screen"], 9, h // 2 + 12, 0.72)
    center = int(marks["color_frame_B"])
    start = int(marks["digit_start_B"])
    times = [
        [0, 4, 8, 12],
        [center - 2, center, center + 2],
        [start, start + 2, start + 4, start + 6],
        [int(marks[key]) for key in ("entry_B", "vowel_B", "release_B")],
    ]
    needed = {i for group in times for i in group}
    panels = {}
    for i in range(84):
        assert video.grab()
        if i in needed:
            ok, frame = video.retrieve()
            assert ok
            panels[i] = cv.resize(
                frame[101:265, 498:758], (w, h), interpolation=cv.INTER_AREA
            )
    x = left
    for group in times:
        for i in group:
            band[:h, x : x + w] = panels[i]
            put(band, str(i), x + 5, h + 17, 0.48)
            x += w
        x += gap
    canvas.append(band)
video.release()
assert cv.imwrite(
    str(root / "authoring/witness.jpg"),
    np.vstack(canvas),
    [cv.IMWRITE_JPEG_QUALITY, 92],
)
