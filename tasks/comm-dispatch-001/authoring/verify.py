"""Check the score key from original metadata and forced alignment, without shuffle seeds."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LEXICON = [
    {"b ih n": "bin", "l ey": "lay", "p l ey s": "place", "s eh t": "set"},
    {"b l uw": "blue", "g r iy n": "green", "r eh d": "red", "w ay t": "white"},
    {"ae t": "at", "b ay": "by", "ih n": "in", "w ih dh": "with"},
    dict(
        zip(
            [
                "ey",
                "b iy",
                "s iy",
                "d iy",
                "iy",
                "jh iy",
                "ey ch",
                "ay",
                "eh l",
                "eh n",
                "p iy",
                "k y uw",
                "aa",
                "t iy",
                "v iy",
                "eh k s",
                "z eh d",
            ],
            "ABCDEGHILNPQRTVXZ",
        )
    ),
    dict(
        zip(
            [
                "z ia r ow",
                "w ah n",
                "t uw",
                "th r iy",
                "f ao",
                "f ay v",
                "s ih k s",
                "s eh v n",
                "ey t",
                "n ay n",
            ],
            "0123456789",
        )
    ),
    {"ax g eh n": "again", "n aw": "now", "p l iy z": "please", "s uw n": "soon"},
]


def alignment(z, key):
    phones = json.loads(z.read(f"lombardgrid/alignment/{key}.json"))[key]
    result, word = [], []
    for record in phones:
        p = record["phone"]
        if p.startswith("SIL"):
            continue
        word.append(p.split("_")[0])
        if p.endswith(("_E", "_S")):
            result.append(LEXICON[len(result)][" ".join(word)])
            word.clear()
    assert len(result) == 6 and not word
    return result


def reduce_frame(f):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    a = cv2.resize(g, (36, 24), interpolation=cv2.INTER_AREA).astype("float32")
    return a - a.mean()


def read_clip(path, rect):
    cap = cv2.VideoCapture(str(path))
    frames = []
    x, y, w, h = rect
    while True:
        ok, f = cap.read()
        if not ok:
            break
        patch = cv2.resize(
            f[y : y + h, x : x + w], (408, 272), interpolation=cv2.INTER_CUBIC
        )
        frames.append(reduce_frame(patch))
    cap.release()
    assert 0 < len(frames) <= 84
    return np.stack(frames + [frames[-1]] * (84 - len(frames)))


def audit(src, align):
    metadata = json.loads((src / "json/s10.json").read_text())
    selected = [r["UTTERANCE"] for r in metadata if r["COND"] == "p"][:20]
    assert len(set(selected)) == 20
    hashes = json.loads((ROOT / "authoring/sources.json").read_text())["sha256"]
    for name, h in hashes.items():
        assert hashlib.sha256((src / name).read_bytes()).hexdigest() == h
    video = cv2.VideoCapture(str(ROOT / "environment/assets/input.mp4"))
    buf = []
    for _ in range(1680):
        ok, f = video.read()
        assert ok
        buf.append(
            [
                [reduce_frame(f[y : y + 272, x : x + 408]) for y in (48, 328)]
                for x in (8, 424)
            ]
        )
    assert not video.grab()
    video.release()
    panels = np.asarray(buf).reshape(20, 84, 2, 2, 24, 36)
    tables = []
    with ZipFile(align) as z:
        for col, cond in enumerate(("p", "l")):
            decoded = []
            for view, (label, rect) in enumerate(
                [("front", (306, 240, 240, 160)), ("side", (310, 264, 180, 120))]
            ):
                originals = np.stack(
                    [
                        read_clip(src / label / f"s10_{cond}_{c}.mov", rect)
                        for c in selected
                    ]
                )
                dist = np.asarray(
                    [
                        np.mean(np.abs(originals - x), axis=(1, 2, 3))
                        for x in panels[:, :, col, view]
                    ]
                )
                codes = [selected[i] for i in dist.argmin(axis=1)]
                assert set(codes) == set(selected)
                if decoded:
                    assert decoded == codes
                decoded = codes
                best, second = np.sort(dist, axis=1)[:, :2].T
                assert np.all(best < second)
                print(
                    cond,
                    label,
                    "max true residual",
                    max(best),
                    "min runner-up",
                    min(second),
                )
            rows = []
            for code in decoded:
                (record,) = [
                    r for r in metadata if r["UTTERANCE"] == code and r["COND"] == cond
                ]
                assert record["STATUS"] == "CORRECT"
                words = alignment(z, f"s10_{cond}_{code}")
                assert "".join("z" if w == "0" else w[0].lower() for w in words) == code
                rows.append(words)
            tables.append(rows)
    a, b = tables
    assert sorted(a) == sorted(b)
    prompt = (ROOT / "instruction.md").read_text()
    with (ROOT / "solution/readings.csv").open() as stream:
        strips = list(csv.DictReader(stream))
    for i, (p, q, s) in enumerate(zip(a, b, strips, strict=True), 1):
        items = [f"{i:02}", p[2], q[3]]
        assert "| " + " | ".join(items) + " |" in prompt
        assert items == list(s.values())[:3]
    with (ROOT / "solution/totals.csv").open() as f:
        tallies = list(csv.DictReader(f))
    assert len(tallies) == 10
    for d, line in enumerate(tallies):
        group = [record for record in a if record[4] == str(d)]
        assert sorted(group) == sorted(record for record in b if record[4] == str(d))
        assert int(line["digit"]) == d
        for i in (0, 1):
            for name in LEXICON[i].values():
                assert sum(words[i] == name for words in group) == int(line[name])
        assert "| " + " | ".join(line.values()) + " |" in prompt
    assert {"commands": [" ".join(r) for r in a]} == json.loads(
        (ROOT / "tests/gt.json").read_text()
    )
    print(
        "Both cameras agree on 40 readings. All 240 words and both partial logs and dispatch totals verified."
    )


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]))
