"""Audit the two fixed frame bands. Optionally draw a sheet from input.mp4."""

import argparse
import csv
import hashlib
import itertools
import json
import statistics
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDEO = HERE.parent / "environment/assets/input.mp4"
FRAMES = (17, 18, 19, 25, 26, 27)
DIGEST = "268f78217667a6003216b2e3b403c59efbca3611c71af7758664a7d00eb5c8f6"


def rows(name):
    with (HERE / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def excursion(early, late):
    return abs(statistics.mean(early) - statistics.mean(late))


def decode(path, indices, crop):
    # FFmpeg emits the selected frames in chronological order, not clip order.
    select = "+".join(f"eq(n,{i})" for i in indices)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-vf",
        f"select='{select}',crop=616:392:{crop},format=gray",
        "-vsync",
        "0",
        "-f",
        "rawvideo",
        "-",
    ]
    data = subprocess.check_output(cmd)
    size = 616 * 392
    if len(data) != size * len(indices):
        raise ValueError("missing reference frames")
    return {f: data[k * size : (k + 1) * size] for k, f in enumerate(sorted(indices))}


def patch(image, x, y):
    # The header has already been removed from both arrays.
    start = (y - 50 - 10) * 616 + x - 10
    return b"".join(image[o : o + 21] for o in range(start, start + 21 * 616, 616))


def check_source(source, clips, groups):
    if hashlib.sha256(source.read_bytes()).hexdigest() != (
        "a5c0f23754fed7b27a641f6b1bbfd7679f724b57f994ef5cc82cfa6a5cd51b26"
    ):
        raise ValueError("use the source encode listed in README.md")
    pairs = [
        (int(row["first"]) + f, i * 30 + f, point)
        for i, (row, group) in enumerate(zip(clips, groups))
        for f, point in zip(FRAMES, group)
    ]
    original = decode(source, [a for a, b, p in pairs], "118:88")
    supplied = decode(VIDEO, [b for a, b, p in pairs], "0:50")
    for a, b, (x, y) in pairs:
        ref = patch(original[a], x, y)

        def error(dx, dy):
            sample = patch(supplied[b], x + dx, y + dy)
            return sum(abs(u - v) for u, v in zip(ref, sample))

        aligned = error(0, 0)
        if any(
            error(dx, dy) <= aligned
            for dx, dy in itertools.product(range(-6, 7), repeat=2)
            if dx or dy
        ):
            raise ValueError(f"check registration at source frame {a}")
    print(f"Unique zero-offset matches: {len(pairs)} / {len(pairs)}")


def draw_sheet(points, output):
    # Keep each row in one fixed coordinate system, including the release.
    filters = []
    left, top = [], []
    for index, group in enumerate(points):
        left.append(round(statistics.mean(p[0] for p in group)) - 104)
        top.append(max(50, round(statistics.mean(p[1] for p in group)) - 82))
        first = index * 30
        for frame, (x, y) in zip(FRAMES, group):
            filters.append(f"drawbox={x-5}:{y-5}:11:11:yellow:1:enable='eq(n,{first+frame})'")

    def per_clip(values):
        return "+".join(f"{v}*eq(trunc(n/30),{i})" for i, v in enumerate(values))

    selected = "+".join(f"eq(mod(n,30),{f})" for f in (*FRAMES, 29))
    filters += [
        f"crop=208:144:'{per_clip(left)}':'{per_clip(top)}':exact=1",
        "pad=208:168:0:24:color=0x10243a",
        r"drawtext=text='%{eif\:trunc(n/30)+1\:d\:2}    f%{eif\:mod(n,30)\:d\:2}'"
        ":x=7:y=4:fontcolor=white:fontsize=15",
        f"select='{selected}'",
        "tile=7x10:padding=2:color=white",
    ]
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-i",
            str(VIDEO),
            "-vf",
            ",".join(filters),
            "-frames:v",
            "1",
            str(output),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, help="new PNG outside the task directory")
    parser.add_argument("--source", type=Path, help="local original AVC video")
    args = parser.parse_args()
    if hashlib.sha256(VIDEO.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("unexpected solver video")
    clips, marks = rows("clips.csv"), rows("grip.csv")
    reference = json.loads((HERE.parent / "tests/gt.json").read_text())["predictions"]
    if len(marks) != 10 or [r["label"] for r in clips] != reference:
        raise ValueError("check the cut list and reference")
    groups = []
    bounds: dict[str, list[tuple[float, float, float, float]]] = {"feint": [], "direct": []}
    disagreements = []
    print("clip   source  repeat    stress range    source omit one per band")
    for i, (clip, mark) in enumerate(zip(clips, marks), 1):
        if clip["clip"] != f"{i:02d}" or clip["clip"] != mark["clip"]:
            raise ValueError("check the clip order")
        group = [tuple(map(int, mark[f"f{f}"].split(":"))) for f in FRAMES]
        groups.append(group)
        xs = [x for x, y in group]
        early, late = xs[:3], xs[3:]
        distance = excursion(early, late)
        repeat = list(map(int, mark["repeat_x"].split()))
        if len(repeat) != len(xs):
            raise ValueError("missing repeat measurement")
        differences = [abs(a - b) for a, b in zip(xs, repeat)]
        disagreements.extend(differences)
        second = excursion(repeat[:3], repeat[3:])
        # Independently choose either mark for every frame. Each band mean
        # can then shift by one further radius in either direction.
        radius = max(3, max(differences))
        mixed = [excursion(z[:3], z[3:]) for z in itertools.product(*zip(xs, repeat))]
        lo, hi = max(0, min(mixed) - 2 * radius), max(mixed) + 2 * radius
        dropped = [
            excursion(a, b)
            for a in itertools.combinations(early, 2)
            for b in itertools.combinations(late, 2)
        ]
        bounds[clip["label"]].append((lo, hi, min(dropped), max(dropped)))
        print(
            f"{i:02d}     {distance:5.1f}   {second:5.1f}    {lo:5.1f}..{hi:5.1f}          "
            f"{min(dropped):5.1f}..{max(dropped):5.1f}"
        )
    print(
        f"Absolute x disagreement: median {statistics.median(disagreements):g}, max {max(disagreements)} px"
    )
    for j, name in ((0, "position"), (2, "omission")):
        upper = max(row[j + 1] for row in bounds["feint"])
        lower = min(row[j] for row in bounds["direct"])
        print(f"{name} gap = {lower - upper:.2f} px")
        if upper >= lower:
            raise ValueError("overlapping classes in this audit")
    if args.source:
        check_source(args.source, clips, groups)
    if args.sheet:
        draw_sheet(groups, args.sheet)


if __name__ == "__main__":
    main()
