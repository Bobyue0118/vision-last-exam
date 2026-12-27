"""Read penultimate-frame landmarks from the delivered MP4, without using labels.

Run python3 authoring/measure_height.py environment/assets/input.mp4.
All coordinates are zero-based. Rectangles use half-open x and y bounds.
"""

import sys

import cv2
import numpy as np

# Manually localized regions in the decoded video. For the board views,
# track the feather patch beneath the hand and the final G.
# For the bench views, bracket the feather tip, a strip of the backrest
# and the bright cushion seam. The coordinates do not set any decisions.
BOARD = {
    1: ((460, 483, 194, 226), (585, 615, 125, 196)),
    3: ((399, 414, 211, 238), (442, 458, 189, 218)),
    4: ((572, 589, 267, 293), (627, 641, 230, 275)),
    5: ((500, 523, 154, 197), (580, 617, 110, 189)),
    6: ((424, 434, 201, 230), (477, 491, 195, 229)),
    8: ((440, 453, 227, 255), (461, 477, 207, 239)),
}
BENCH = {
    2: ((400, 481, 159, 236), (486, 551), (373, 410)),
    7: ((399, 482, 88, 173), (287, 353), (409, 445)),
}


def feather(image, box, light, tint):
    x0, x1, y0, y1 = box
    crop = image[y0:y1, x0:x1]
    mask = (crop.min(2) >= light) & (crop[:, :, 2] - crop[:, :, 1] <= tint)
    # Three adjacent pale pixels in each of two successive rows.
    rows = (mask[:, :-2] & mask[:, 1:-1] & mask[:, 2:]).any(1)
    groups = np.flatnonzero(rows[:-1] & rows[1:])
    return y0 + int(groups[0]) if groups.size else None


def plume(image, box, light, tint):
    """Top of the largest bright, low-chroma patch inside the window."""
    x0, x1, y0, y1 = box
    roi = image[y0:y1, x0:x1]
    mask = (roi.min(2) > light) & (np.ptp(roi, axis=2) < tint)
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    largest = stats[1:][np.argmax(stats[1:, cv2.CC_STAT_AREA])]
    if largest[cv2.CC_STAT_AREA] < 100:
        raise ValueError("No clear feather patch")
    return y0 + int(largest[cv2.CC_STAT_TOP])


def bench(image, strip, seat, red):
    left, right = strip
    start, stop = seat
    band = image[:, left:right]
    chroma = (band[:, :, 2] - band[:, :, 1]).mean(1)
    edge = 211 + int(np.flatnonzero(chroma[211:300] > red)[0])
    seam = start + int(np.argmax(band[start:stop, :, 1].mean(1)))
    return edge, seam


def glyph_rows(image, box, light):
    x0, x1, y0, y1 = box
    pale = image[y0:y1, x0:x1].min(2) >= light
    return y0 + np.flatnonzero(pale.mean(1) >= 0.25)


def readings(image, clip):
    if clip in BOARD:
        box, glyph = BOARD[clip]
        tips = [
            feather(image, box, light, tint)
            for light in (120, 125, 130, 135, 140)
            for tint in (25, 32, 39, 44, 49)
        ]
        letters = [glyph_rows(image, glyph, light) for light in (95, 110, 120, 130, 140)]
        lines = [float(r[-1]) for r in letters]
        scale = int(letters[2][-1] - letters[2][0] + 1)
    else:
        box, strip, seat = BENCH[clip]
        tips = [
            plume(image, box, light, tint)
            for light in (165, 175, 185, 195, 205)
            for tint in (34, 39, 44, 49, 54)
        ]
        edges = [bench(image, strip, seat, red) for red in (55, 65, 75, 85, 95)]
        lines = [e - (s - e) / 2 for e, s in edges]
        scale = edges[2][1] - edges[2][0]
    # y increases downward. Return the nominal reading and extrema over
    # every combination of the 25 tip and five reference settings.
    detected = [y for y in tips if y is not None]
    if tips[12] is None or len(detected) < 20:
        raise ValueError("Insufficient measurements in clip %02d" % clip)
    return (
        tips[12],
        lines[2],
        min(lines) - max(detected),
        max(lines) - min(detected),
        len(detected) * len(lines),
        scale,
    )


def main(video):
    cap = cv2.VideoCapture(video)
    print("clip frame  tip  reference  gap(px)   min    max  valid  scale  prediction")
    try:
        for i in range(144):
            ok, image = cap.read()
            if not ok or image.shape != (480, 852, 3):
                raise ValueError("Expected 144 frames at 852 x 480")
            if i % 18 != 16:
                continue
            n = i // 18 + 1
            y, ref, lo, hi, count, scale = readings(image.astype(np.int16), n)
            prediction = "high" if lo > 0 else "no_call" if hi < 0 else "uncertain"
            print(
                f"{n:02d}   {i:4d} {y:4d} {ref:9.1f} {ref-y:8.1f} {lo:6.1f} {hi:6.1f} {count:4d} {scale:6d}  {prediction}"
            )
        if cap.read()[0]:
            raise ValueError("Extra input frames")
    finally:
        cap.release()


if __name__ == "__main__":
    main(sys.argv[1])
