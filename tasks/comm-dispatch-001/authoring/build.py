"""Rebuild the two independent readings from unpacked Lombard GRID directories."""

import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

RULES = [
    {"b": "bin", "p": "place", "s": "set", "l": "lay"},
    {"r": "red", "b": "blue", "g": "green", "w": "white"},
    {"a": "at", "b": "by", "i": "in", "w": "with"},
    {},
    {"z": "0"},
    {"a": "again", "n": "now", "p": "please", "s": "soon"},
]
RECT = {"front": (306, 240, 240, 160), "side": (310, 264, 180, 120)}


def words(code):
    return [guide.get(c, c.upper()) for c, guide in zip(code, RULES)]


def order(folder):
    rows = json.loads((folder / "json/s10.json").read_text())
    codes = [r["UTTERANCE"] for r in rows if r["COND"] == "p"][:20]
    names = [r for r in rows if r["UTTERANCE"] in codes]
    assert len(names) == 40 and all(r["STATUS"] == "CORRECT" for r in names)
    assert len({(r["COND"], r["UTTERANCE"]) for r in names}) == 40
    sets = []
    for n in (236119004654000385, 134020896335216634):
        deck = list(codes)
        random.Random(n).shuffle(deck)
        sets.append(deck)
    return sets


def movie(source, name, view, hashes):
    path = source / view / (name + ".mov")
    hashes[path.relative_to(source).as_posix()] = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()
    cap = cv2.VideoCapture(str(path))
    x, y, w, h = RECT[view]
    images = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        patch = frame[y : y + h, x : x + w]
        assert patch.shape[:2] == (h, w)
        images.append(cv2.resize(patch, (408, 272), interpolation=cv2.INTER_CUBIC))
    assert 40 < len(images) <= 84
    cap.release()
    return images


def render(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    decks = order(source)
    hashes = {}
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "840x608",
        "-r",
        "24",
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "14",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest / "input.mp4"),
    ]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE)
    records = []
    for i, (a, b) in enumerate(zip(*decks), 1):
        canvas = np.full((608, 840, 3), (33, 26, 18), np.uint8)
        clips = []
        for j, (label, kind, code) in enumerate((("A", "p", a), ("B", "l", b))):
            x = 8 + 416 * j
            frames = [
                movie(source, "s10_" + kind + "_" + code, v, hashes) for v in RECT
            ]
            ink = [(195, 226, 113), (119, 185, 251)][j]
            cv2.putText(
                canvas,
                f"{label}{i:02}",
                (x + 12, 34),
                cv2.FONT_HERSHEY_DUPLEX,
                0.86,
                ink,
                2,
                cv2.LINE_AA,
            )
            cv2.line(canvas, (x + 90, 24), (x + 398, 24), ink, 2, cv2.LINE_AA)
            clips.append(frames)
            records.append([f"{label}{i:02}", code, *map(len, frames)])
        for t in range(84):
            for j, frames in enumerate(clips):
                x = 8 + 416 * j
                for y, seq in zip((48, 328), frames):
                    canvas[y : y + 272, x : x + 408] = seq[min(t, len(seq) - 1)]
            proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0
    (dest / "sources.json").write_text(
        json.dumps({"readings": records, "sha256": hashes}, indent=2) + "\n"
    )
    (dest / "gt.json").write_text(
        json.dumps({"commands": [" ".join(words(x)) for x in decks[0]]}, indent=2)
        + "\n"
    )
    with (dest / "records.md").open("w") as f:
        for i, (a, b) in enumerate(zip(*decks), 1):
            print(f"| {i:02} | {words(a)[2]} | {words(b)[3]} |", file=f)
        for digit in "0123456789":
            group = [words(c) for c in decks[0] if words(c)[4] == digit]
            counts = [
                str(sum(row[j] == word for row in group))
                for j in (0, 1)
                for word in sorted(RULES[j].values())
            ]
            print("| " + " | ".join([digit, *counts]) + " |", file=f)


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
