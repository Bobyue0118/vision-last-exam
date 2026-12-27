"""Offline check of the four Indonesia Open serves from original frame picks.

Use metres, with the net at Y=0, the camera-side half at Y>0, visible left
at X<0 and height Z>0. The horizontal heading is extended to the relevant
service line. This is a direction estimate, not a measured floor impact.

A single oblique view cannot fix the depth of an airborne point. We bracket
depth relative to the service lines and vary both endpoint depths. This
check uses only the court and shuttle, never a player's position.
The reported sensitivity intervals are not statistical confidence intervals.
"""

from itertools import product

import cv2
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

# Frame 23701, full 852 x 480 source. X,Y,Z (metres), then x,y (pixels).
# Rows are near baseline, long service line, short service line, posts
# (foot and top), far T and two far baseline landmarks.
MARKS = np.array(
    [
        [-3.05, 6.70, 0, 348, 455],
        [-2.59, 6.70, 0, 390, 448],
        [0, 6.70, 0, 611, 412],
        [3.05, 6.70, 0, 825, 378],
        [-3.05, 5.94, 0, 316, 436],
        [-2.59, 5.94, 0, 356, 429],
        [0, 5.94, 0, 567, 397],
        [3.05, 5.94, 0, 775, 364],
        [-3.05, 1.98, 0, 181, 361],
        [-2.59, 1.98, 0, 216, 356],
        [0, 1.98, 0, 398, 335],
        [-3.05, 0, 0, 128, 330],
        [-3.05, 0, 1.55, 126, 223],
        [3.05, 0, 0, 507, 291],
        [3.05, 0, 1.55, 507, 196],
        [0, -1.98, 0, 277, 292],
        [-3.05, -6.70, 0, 13, 266],
        [0, -6.70, 0, 185, 253],
    ]
)

# Each pick is (source frame, x, y, dx, dy). Subtract the approximate
# background shift from fixed signage and court lines relative to 23701.
# For each serve use the held shuttle and a clear pre-return shuttle image.
# Ends are before or at interception. Clip 04 is played back after a turn.
# Each final pair gives a court-based sensitivity bracket (metres).
PICKS = [
    (1, (18478, 322, 221, 20, 4), (18500, 367, 158, 15, 3), 3.35, 5.94),
    (4, (23700, 304, 218, 0, 0), (23729, 357, 226, 3, -1), 3.35, 5.94),
    (18, (21188, 328, 215, 24, -8), (21202, 347, 212, 24, -10), 0.98, 2.98),
    (19, (27457, 321, 230, 12, 13), (27472, 375, 235, 9, 12), 0.98, 2.98),
]


def projection(params):
    f, *rt = params
    lens = np.array([[f, 0, 426], [0, f, 240], [0, 0, 1]])
    rot = cv2.Rodrigues(np.array(rt[:3]))[0]
    return lens @ np.column_stack((rot, rt[3:]))


def residuals(params):
    matrix = projection(params)
    image = MARKS[:, :3] @ matrix[:, :3].T + matrix[:, 3]
    return (image[:, :2] / image[:, 2:] - MARKS[:, 3:]).ravel()


def lateral(matrix, point, depth):
    _, x, y, dx, dy = point
    # Intersect the viewing ray with the vertical plane Y = depth.
    plane = matrix[:, [0, 2, 3]].copy()
    plane[:, 2] += matrix[:, 1] * depth
    xx, _, scale = np.linalg.solve(plane, [x - dx, y - dy, 1])
    return xx / scale


# Independent check of the two low serves. After aligning fixed boards with
# frame 23701, these are (x,y) of the shuttle for successive source images
# starting at 21189 and 27458. Skip offsets 1 and 2, obscured near the tape.
# Only the incoming (pre-return) path is fitted.
SHORT_TRACKS = {
    18: [
        (305, 218),
        (309, 204),
        (311, 201),
        (313, 201),
        (315, 202),
        (315, 204),
        (317, 206),
        (319, 209),
        (320, 211),
        (321, 214),
        (322, 220),
        (323, 222),
    ],
    19: [
        (313, 214),
        (326, 200),
        (329, 198),
        (334, 198),
        (337, 198),
        (340, 199),
        (344, 200),
        (348, 202),
        (351, 205),
        (354, 209),
        (358, 213),
        (362, 218),
        (366, 223),
    ],
}


def check_low(matrix, picks, depth, pixel_shift=0.0):
    """Fit speed and direction with quadratic drag at a fixed release depth."""

    def acceleration(t, state):
        v = state[3:]
        return np.r_[v, -0.22 * np.linalg.norm(v) * v + [0, 0, -9.81]]

    def error(params):
        x, z, vx, vy, vz, phase = params
        times = (np.r_[0, 3 : len(picks) + 2] + phase) / 30
        path = (
            solve_ivp(
                acceleration, (0, times[-1]), [x, depth, z, vx, vy, vz], t_eval=times, rtol=1e-6
            )
            .y[:3]
            .T
        )
        image = path @ matrix[:, :3].T + matrix[:, 3]
        return (image[:, :2] / image[:, 2:] - picks - [pixel_shift, 0]).ravel()

    fit = least_squares(
        error,
        [0.4, 1.10, -3, 10, 4, 0.5],
        loss="soft_l1",
        bounds=([-1, 0.85, -20, 2, 0, 0], [2, 1.15, 10, 25, 20, 1]),
    )
    x, _, vx, vy, _, _ = fit.x
    return abs(x + (1.98 - depth) * vx / vy) / 3.05


def main():
    fit = least_squares(
        residuals, [1380, -0.46, 1.78, 2.04, 1.37, -1.04, -20.3], loss="soft_l1"
    )
    matrix = projection(fit.x)
    print(f"Control RMS per coordinate {np.sqrt(np.mean(fit.fun**2)):.2f} px")
    for clip, start, end, lo, hi in PICKS:
        deep = clip in (1, 4)
        line = 5.94 if deep else 1.98
        # Vary release depth by 0.5 m either side of the far short line.
        # For low serves, vary the last observation by 1 m either side
        # of the near short line. For flicks, sweep from midcourt to the
        # doubles long service line. No receiver landmark is involved.
        fractions = []
        for y0, y1 in product((-2.48, -1.98, -1.48), (lo, (lo + hi) / 2, hi)):
            x0 = lateral(matrix, start, y0)
            x1 = lateral(matrix, end, y1)
            slope = (x1 - x0) / (y1 - y0)
            fractions.append(-(x0 + slope * (line - y0)) / 3.05)
        u = fractions[4]
        band = (3 if u < 0.5 else 4) if deep else (1 if u < 0.3 else 5 if u < 0.7 else 2)
        print(
            f"{clip:02}  u={u:.3f}  range={min(fractions):.3f}..{max(fractions):.3f}  point={band}"
        )

    for clip, picks in SHORT_TRACKS.items():
        estimates = [
            check_low(matrix, picks, depth, shift)
            for depth, shift in product((-2.48, -1.98, -1.48), (-2, 0, 2))
        ]
        print(
            f"{clip:02}  low fit at three depths with horizontal shifts of -2, 0, +2 px: {min(estimates):.3f}..{max(estimates):.3f}"
        )


if __name__ == "__main__":
    main()
