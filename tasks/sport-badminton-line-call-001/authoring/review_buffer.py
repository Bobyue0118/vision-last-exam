"""Simulate a replay buffer from the archived live cuts. No annotation enters the pixels."""
import csv
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

SHA = "9a670a94b3f3ac184070e7f3709231ff429914ee6272a2e0b5336c42068b08e4"
WIDTH, HEIGHT = 616, 442
# Each sector has a fixed envelope and a varying 224-pixel crop within it.
WINDOWS = {
    "far right": (360, 50), "near right": (360, 190), "near left": (0, 190),
    "near baseline": (80, 190), "far baseline": (80, 50),
}


def window(frame, x, y):
    packet = np.empty_like(frame)
    start = 0
    for stride, pad in ((1, 16), (2, 128), (2, 128)):
        shape = (HEIGHT // stride, WIDTH // stride)
        end = start + shape[0]*shape[1]
        dest = packet[start:end].reshape(shape)
        dest.fill(pad)
        side = 224 // stride
        area = np.s_[y//stride:y//stride+side, x//stride:x//stride+side]
        dest[:side, :side] = frame[start:end].reshape(shape)[area]
        start = end
    return packet


def repack(src, manifest, out):
    if hashlib.sha256(src.read_bytes()).hexdigest() != SHA:
        raise ValueError("Use the original archived live cut specified in the reproduction notes")
    with manifest.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if [int(r["clip"]) for r in rows] != list(range(1, 11)):
        raise ValueError("Unexpected source order")
    out.mkdir(parents=True, exist_ok=False)
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(src), "-an", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"
    ])
    frames = np.frombuffer(raw, np.uint8).reshape(10, 54, HEIGHT*WIDTH*3//2)
    crops = []
    rng = random.Random(34072)
    for seq, row in zip(frames, rows):
        luma = seq[:, :HEIGHT*WIDTH].reshape(54, HEIGHT, WIDTH)[:, 50:]
        # Suppress near-identical broadcast exposures before taking the last ten samples.
        change = np.abs(np.diff(luma[41:].astype(np.int16), axis=0))
        keep = np.flatnonzero((change > 15).mean(axis=(1, 2)) > .002) + 42
        if len(keep) < 10 or keep[-1] != 53:
            raise ValueError(f"Unexpected cadence in clip {row['clip']}: {keep}")
        sector = " ".join(row["boundary"].replace(",", "").split()[:2])
        left, top = WINDOWS[sector]
        for frame in keep[-10:]:
            x = left + 2*rng.randrange(17)
            y = top + 2*rng.randrange(15)
            if sector == "near baseline":
                y = max(208, y)
            crops.append((int(row["clip"])-1, int(frame), x, y))
    order = list(range(100))
    random.Random(172031).shuffle(order)
    index = (np.argsort(order).reshape(10, 10) + 1).tolist()
    cmd = [
        "ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "yuv420p",
        "-s", "616x442", "-r", "30", "-i", "-", "-map_metadata", "-1", "-an",
        "-vcodec", "libx264", "-threads", "2", "-preset", "medium",
        "-force_key_frames", "expr:gte(n,420)", "-qp", "0", "-movflags", "+faststart",
        str(out / "input.mp4")
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        with proc.stdin:
            for seq in frames:
                proc.stdin.write(seq[:42].tobytes())
            for k in order:
                i, j, x, y = crops[k]
                proc.stdin.write(window(frames[i, j], x, y).tobytes())
        if proc.wait():
            raise RuntimeError("Could not encode replay")
    key = {"replays": [{"frames": ids, "call": row["label"]} for ids, row in zip(index, rows)]}
    (out / "gt.json").write_text(json.dumps(key, indent=2) + "\n")
    (out / "origins.json").write_text(json.dumps([crops[k] for k in order]) + "\n")


if __name__ == "__main__":
    repack(*map(Path, sys.argv[1:]))
