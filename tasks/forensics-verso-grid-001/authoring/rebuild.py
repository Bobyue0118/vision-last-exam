"""Offline rebuild from the 32 web JPEGs and saved catalogue HTML listed in README.md."""

import argparse
import csv
import json
import os
import re
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np


def save_csv(filename, rows):
    with filename.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def read_catalogue(root):
    pairs = {}
    html = (root / "mscodex1102.html").read_text(encoding="utf-8")
    for block in html.split('<div class="divthumb">')[1:]:
        f = re.search(r"/web/1423_(\d{4})_web.jpg", block)
        if f is None:
            continue
        seq = int(f[1])
        if not 50 <= seq <= 81:
            continue
        label = re.search(
            r'<span class="label">fol\. (\d+)([rv]) \[=(\d+)([rv])', block
        )
        assert label and label[2] == label[4]
        number, side, modern = int(label[1]), label[2], int(label[3])
        assert number + 4 == modern
        assert side not in pairs.setdefault(number, {})
        pairs[number][side] = seq
    assert sorted(pairs) == list(range(20, 36))
    assert all(set(v) == {"r", "v"} for v in pairs.values())
    return pairs


def build(root, dest):
    cfg = json.loads(Path(__file__).with_name("freeze.json").read_text())
    rng = np.random.default_rng(cfg["seed"])
    pairs = read_catalogue(root)
    order = list(map(int, rng.permutation(sorted(pairs))))
    assert len(order) == cfg["count_all"]
    side = cfg["side"]
    records = []
    backs = []
    tiles = {}

    def page(number, face):
        seq = pairs[number][face]
        filename = f"1423_{seq:04d}_web.jpg"
        data = (root / filename).read_bytes()
        records.append(
            {
                "folio": number,
                "modern": number + 4,
                "face": face,
                "file": filename,
                "sha256": sha256(data).hexdigest(),
            }
        )
        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        assert image.shape == (1800, 1383)
        return image

    def draw(bounds):
        return int(rng.integers(bounds[0], bounds[1] + 1))

    def cuts(bounds):
        lo, hi = bounds
        k = cfg["count_per_face"]
        extra = side + cfg["gap"] - 1
        plain = np.sort(
            rng.choice(hi - lo + 1 - (k - 1) * extra, size=k, replace=False)
        )
        return list(map(int, plain + lo + extra * np.arange(k)))

    rows = []
    for number in order:
        r, v = page(number, "r"), page(number, "v")
        # Preserve the previous cuts and discard earlier anchor and orientation choices.
        old = draw([0, cfg["count_per_face"] - 1])
        xc, w, dx = cfg["recto_span"]
        for j, y in enumerate(cuts(cfg["recto_y_range"])):
            x = xc + draw([-dx, dx])
            if j != old:
                draw([0, 1])
            rows.append((number, "r", x, y, r[y : y + side, x : x + w].copy()))
        yc, h, dy = cfg["verso_span"]
        for x in cuts(cfg["verso_x_range"]):
            y = yc + draw([-dy, dy])
            draw([0, 1])
            backs.append((number, "v", x, y, v[y : y + h, x : x + side].copy()))
    rng = np.random.default_rng(cfg["mount_seed"])
    for prefix, seq in [("H", rows), ("V", backs)]:
        rng.shuffle(seq)
        for j, (n, face, x, y, img) in enumerate(seq):
            tiles[f"{prefix}{j + 1:03d}"] = (n, face, x, y, draw([0, 3]), img)

    answer = {}
    for number in order:
        front, back = [
            [k for k, v in tiles.items() if v[0] == number and v[1] == face]
            for face in ["r", "v"]
        ]
        anchor = min(front)
        f = tiles[anchor][4]
        sx, sy = 1 - 2 * (f & 1), 1 - (f & 2)
        front.sort(key=lambda k: sy * tiles[k][3])
        back.sort(key=lambda k: sx * tiles[k][2])

        def layout(items, origin, f=f, sx=sx, sy=sy):
            x0, y0 = tiles[origin][2:4]
            return [
                [
                    key,
                    tiles[key][4] ^ f,
                    sx * (tiles[key][2] - x0),
                    sy * (tiles[key][3] - y0),
                ]
                for key in items
            ]

        answer[anchor] = layout(front, anchor) + layout(back, back[0])
    answer = {
        "leaves": dict(sorted(answer.items())),
        "order": sorted(answer, key=lambda key: tiles[key][0]),
    }
    out = dest / "environment" / "assets"
    out.mkdir(parents=True, exist_ok=True)
    info = []
    for key, (n, face, x, y, turn, img) in sorted(tiles.items()):
        img = img[:: 1 - (turn & 2), :: 1 - 2 * (turn & 1)]
        file = out / (key + ".png")
        assert cv2.imwrite(str(file), img, [cv2.IMWRITE_PNG_COMPRESSION, 6])
        assert np.array_equal(img, cv2.imread(str(file), cv2.IMREAD_GRAYSCALE))
        os.utime(file, (946684800, 946684800))
        info.append(
            {
                "id": key,
                "folio": n,
                "face": face,
                "x": x,
                "y": y,
                "w": img.shape[1],
                "h": img.shape[0],
                "flip": turn,
                "pixel_sha256": sha256(img.tobytes()).hexdigest(),
            }
        )
    (dest / "authoring").mkdir(exist_ok=True)
    (dest / "tests").mkdir(exist_ok=True)
    (dest / "authoring" / "layouts.json").write_text(json.dumps(answer, indent=2) + "\n")
    (dest / "tests" / "gt.json").write_text(json.dumps({"order": answer["order"]}, indent=2) + "\n")
    save_csv(
        dest / "authoring" / "records.csv", sorted(records, key=lambda r: r["file"])
    )
    save_csv(dest / "authoring" / "boxes.csv", info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    build(args.archive, args.dest)
