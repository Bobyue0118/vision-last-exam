"""Audit the six Dubai strokes from the submitted MP4 alone.

Usage: python3 authoring/measure_contact.py environment/assets/input.mp4
Pass a second path ending in .png to save the enlarged audit sheet.
"""

import sys

import cv2
import numpy as np

# Zero-based frame indices, including the number strip. The last frame
# of a stroke in the other corner provides an empty background at this ROI.
# Each row lists clip, first frame, last frame, left edge and reference.
VIEWS = (
    ("03", 16, 20, 100, 44),
    ("10", 55, 59, 220, 20),
    ("07", 41, 44, 220, 20),
    ("16", 97, 101, 100, 44),
    ("06", 37, 40, 220, 20),
    ("08", 45, 48, 220, 20),
)


def spot(diff, threshold):
    """Find the uppermost bright component with at least four pixels."""
    band = diff[50:102]
    _, _, stats, points = cv2.connectedComponentsWithStats((band > threshold).astype(np.uint8))
    valid = np.flatnonzero(stats[1:, cv2.CC_STAT_AREA] >= 4) + 1
    k = valid[np.argmin(stats[valid, cv2.CC_STAT_TOP])]
    return points[k] + (0, 50)


def span(diff, y, threshold):
    """Foreground columns present in at least three of five scan lines."""
    cols = np.flatnonzero((diff[y - 2 : y + 3] > threshold).sum(axis=0) >= 3)
    return np.median(cols), int(cols[-1] - cols[0] + 1)


def tilt(sx, sy, x, y):
    """Unsigned arm-to-shuttle tilt from vertical, with a two-pixel stress test."""
    dx, dy = abs(sx - x), y - sy
    return np.degrees(np.arctan2([dx, max(0, dx - 4), dx + 4], [dy, dy + 2, dy - 2]))


def main(path, sheet=None):
    cap = cv2.VideoCapture(path)
    try:
        frames = [cap.read()[1] for _ in range(max(v[2] for v in VIEWS) + 1)]
    finally:
        cap.release()
    if any(f is None or f.shape != (242, 384, 3) for f in frames):
        raise ValueError("Expected the revised 384 x 242 input video")
    rows = []
    print("clip frame  spot_xy    belt_x  reach  sweep_min_max  leg_span  arm_x  tilt [range]")
    for label, first, end, x, ref in VIEWS:
        roi = np.s_[:, x : x + 120]
        image, bg = frames[end][roi], frames[ref][roi]
        diff = cv2.absdiff(image, bg).max(axis=2)
        gray = cv2.subtract(
            cv2.cvtColor(image, cv2.COLOR_BGR2GRAY),
            cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY),
        )
        sx, sy = spot(gray, 75)
        bx, _ = span(diff, 162, 50)
        _, width = span(diff, 182, 50)
        ax, _ = span(diff, 122, 50)
        angle, low, high = tilt(sx, sy, ax, 122)
        offsets = [
            abs(spot(gray, light)[0] - span(diff, y, mask)[0])
            for light in (65, 75, 90, 100)
            for mask in (30, 50, 70)
            for y in (158, 160, 162, 164, 166)
        ]
        print(
            f"{label} {end:5d}  {sx+x:5.1f},{sy:4.1f}   {bx+x:5.1f}  "
            f"{abs(sx-bx):5.1f}     {min(offsets):4.1f}–{max(offsets):4.1f}"
            f"      {width:3d}     {ax+x:5.1f}  {angle:4.1f} [{low:4.1f}, {high:4.1f}]"
        )
        if label in ("03", "07"):
            rx, _ = span(diff, 104, 50)
            angle, low, high = tilt(sx, sy, rx, 104)
            print(
                f"   Racket at y=104, x={rx+x:.1f}, "
                f"tilt {angle:.1f} [{low:.1f}, {high:.1f}]"
            )
        if sheet:
            row = []
            for i in range(first, end + 1):
                tile = frames[i][roi].copy()
                cv2.putText(tile, f"{label} F{i}", (4, 23), 0, 0.48, (255, 255, 255))
                row.append(tile)
            marked = row[-1].copy()
            cv2.line(marked, (int(bx), 162), (int(sx), 162), (0, 255, 255))
            cv2.line(marked, (int(sx), int(sy) + 6), (int(sx), 162), (0, 255, 255))
            cv2.circle(marked, (round(sx), round(sy)), 6, (0, 255, 255))
            cv2.line(marked, (round(ax), 122), (round(sx), round(sy)), (255, 190, 50))
            if len(row) == 4:
                row.insert(0, np.zeros_like(marked))
            rows.append(np.hstack(row + [marked]))
    if sheet:
        grid = cv2.resize(np.vstack(rows), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        if not cv2.imwrite(sheet, grid):
            raise OSError(f"Could not write {sheet}")


if __name__ == "__main__":
    main(*sys.argv[1:])
