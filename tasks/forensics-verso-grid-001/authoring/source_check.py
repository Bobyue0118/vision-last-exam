"""Offline cross-check of every crop against the TEI surface table and original JPEGs."""

import csv
import json
import sys
import xml.etree.ElementTree as ET
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np


def check(directory):
    authoring = Path(__file__).resolve().parent
    xml = ET.parse(directory / "mscodex1102_TEI.xml")
    pages = {}
    for surface in xml.iter("{http://www.tei-c.org/ns/1.0}surface"):
        for graphic in surface.findall("{http://www.tei-c.org/ns/1.0}graphic"):
            if graphic.attrib["url"].startswith("web/"):
                pages[Path(graphic.attrib["url"]).name] = surface.attrib["n"]
    with (authoring / "records.csv").open() as f:
        records = list(csv.DictReader(f))
    with (authoring / "boxes.csv").open() as f:
        boxes = list(csv.DictReader(f))
    seen = set()
    for r in records:
        expected = r["folio"] + r["face"] + " =" + r["modern"] + r["face"]
        assert pages[r["file"]] == expected
        src = directory / r["file"]
        assert sha256(src.read_bytes()).hexdigest() == r["sha256"]
        a = cv2.imread(str(src), 0)
        for b in boxes:
            if b["folio"] != r["folio"] or b["face"] != r["face"]:
                continue
            x, y, w, h = (int(b[key]) for key in ("x", "y", "w", "h"))
            patch = a[y : y + h, x : x + w]
            published = cv2.imread(
                str(authoring.parent / "environment" / "assets" / (b["id"] + ".png")), 0
            )
            flip = int(b["flip"])
            if flip in (1, 3):
                patch = np.fliplr(patch)
            if flip in (2, 3):
                patch = np.flipud(patch)
            assert np.array_equal(patch, published)
            assert sha256(published.tobytes()).hexdigest() == b["pixel_sha256"]
            assert b["id"] not in seen
            seen.add(b["id"])
    assert len(records) == 32 and len(seen) == 128
    labels = {}
    for number in sorted({b["folio"] for b in boxes}):
        same = [b for b in boxes if b["folio"] == number]
        front = [b for b in same if b["face"] == "r"]
        reference = min(front, key=lambda b: b["id"])
        f = int(reference["flip"])
        layout = []
        for face, axis in (("r", "y"), ("v", "x")):
            group = sorted(
                [b for b in same if b["face"] == face], key=lambda b: int(b[axis])
            )
            assert len(group) == 4
            assert all(int(b[axis]) - int(a[axis]) >= 108 for a, b in pairwise(group))
            if (axis == "x" and f in (1, 3)) or (axis == "y" and f in (2, 3)):
                group.reverse()
            origin = reference if face == "r" else group[0]
            for b in group:
                x = int(b["x"]) - int(origin["x"])
                y = int(b["y"]) - int(origin["y"])
                layout.append(
                    [
                        b["id"],
                        f ^ int(b["flip"]),
                        -x if f in (1, 3) else x,
                        -y if f in (2, 3) else y,
                    ]
                )
        labels[reference["id"]] = layout
    assert len(labels) == 16
    numbers = {row["id"]: int(row["folio"]) for row in boxes}
    assert {"leaves": labels, "order": sorted(labels, key=numbers.get)} == json.loads(
        (authoring / "layouts.json").read_text()
    )
    assert {"order": sorted(labels, key=numbers.get)} == json.loads(
        (authoring.parent / "tests/gt.json").read_text()
    )
    print(
        "Verified 32 catalogue faces, 128 arrays, all reflection codes, leaf order and relative offsets."
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
