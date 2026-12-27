"""Audit the four All England serves using only the court and shuttle.

Run with Python, NumPy and SciPy. Annotations refer to the complete broadcast,
including flight hidden from the task input. Coordinates are in 852 x 480 pixels.
In metres, x is screen-right, z is towards the camera from the net and h is up.
The reported range is a sensitivity check on a monocular fit. It does not bound
every possible trajectory or establish predictability from the truncated clip.
"""

from bisect import bisect_right
from itertools import product

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

# Floor-line depths, image rows and half-widths in the fixed end views.
DEPTH = np.array([-6.70, -5.94, -1.98, 0, 1.98, 5.94, 6.70])
# Each view also gives centre u at the net, centre drift (px/m), and tape row.
VIEWS = {
    2023: (
        [263, 270, 312.5, 338, 366.5, 437, 453.5],
        [156.5, 159, 178, 190, 202, 233.5, 241],
        422.8,
        0,
        245,
    ),
    2024: (
        [266.5, 273.5, 314.5, 339, 367.5, 436, 451.5],
        [157.5, 161, 179.5, 191, 204, 236, 243],
        423.5,
        0.15,
        245.5,
    ),
}

TARGETS = {"low": (1.98, [0.30, 0.70], [1, 5, 2]), "flick": (5.94, [0.50], [3, 4])}


# Source year, first repeated image, and (zero-based frame, u, v) samples.
# The 30 fps files duplicate one image every six frames from 25 fps footage.
# Skip repeats and ambiguous samples. The last point precedes the return.
SERVES = {
    6: (
        2023,
        779,
        [
            (774, 435.5, 246),
            (777, 440, 237),
            (778, 441, 232),
            (780, 442, 230),
            (781, 443, 231),
            (782, 444, 233),
            (783, 446, 235),
            (784, 447, 237),
            (786, 449, 240),
            (787, 450, 243),
            (788, 452, 249),
            (789, 453, 254),
            (790, 454, 261),
            (792, 454, 269),
        ],
    ),
    10: (
        2023,
        1539,
        [
            (1533, 443, 245),
            (1534, 439, 230),
            (1536, 434, 201),
            (1537, 433, 192),
            (1538, 430, 183),
            (1540, 428, 176),
            (1541, 426, 172),
            (1542, 425, 168),
            (1543, 423, 166),
            (1544, 422, 164),
            (1546, 420, 164),
            (1547, 419, 164),
            (1548, 418, 166),
            (1549, 416, 168),
            (1550, 414, 171),
            (1552, 412, 176),
            (1553, 410, 181),
            (1554, 409, 187),
            (1555, 407, 194),
            (1556, 405, 202),
            (1558, 403, 210),
        ],
    ),
    11: (
        2024,
        18493,
        [
            (18488, 431, 248),
            (18490, 435, 210),
            (18491, 436, 200),
            (18492, 439, 192),
            (18494, 441, 184),
            (18497, 444, 170),
            (18498, 446, 168),
            (18500, 447, 167),
            (18501, 448, 167),
            (18502, 450, 167),
            (18503, 450, 168),
            (18504, 451, 173),
            (18506, 452, 176),
            (18507, 453, 180),
            (18508, 454, 188),
            (18509, 455, 194),
            (18510, 455, 201),
            (18512, 456, 210),
            (18513, 457, 219),
            (18514, 457, 230),
        ],
    ),
    13: (
        2024,
        17497,
        [
            (17493, 434, 247),
            (17495, 437, 236),
            (17496, 439, 229),
            (17498, 440, 228),
            (17499, 441, 228),
            (17500, 442, 229),
            (17501, 443, 230),
            (17502, 445, 232),
            (17504, 446, 235),
            (17505, 448, 239),
            (17506, 449, 244),
            (17507, 450, 249),
            (17508, 452, 255),
        ],
    ),
}


def calibrate(year):
    rows, widths, centre, drift, tape = VIEWS[year]

    def residual(params):
        v0, slope, width, b = params
        scale = 1 / (1 - b * DEPTH)
        return np.r_[v0 + slope * DEPTH * scale - rows, width * scale - widths]

    fit = least_squares(residual, [338, 13, 190, 0.032])
    if not fit.success or np.max(np.abs(fit.fun)) > 1:
        raise ValueError("Court fit exceeds one pixel")
    v0, slope, width, b = fit.x
    # Estimate pitch from the floor slope, the 1.55 m posts and a principal
    # point at the middle image row. The net is near this row in both views.
    c = b * (slope - (v0 - 240) * b) / ((v0 - tape) / 1.55)
    vertical = (v0 - tape) * (1 - c * 1.55) / 1.55

    def project(x, z, h):
        den = 1 - b * z - c * h
        return np.vstack(
            (centre + drift * z + width * x / 3.05 / den, v0 + (slope * z - vertical * h) / den)
        )

    return project, tape


def fit(project, time, pixels, drag, height, shift):
    # Vary the delay between the estimated release and the first moving sample.
    times = time.copy()
    times[1:] += shift

    def acceleration(_, state):
        velocity = state[3:]
        change = -drag * np.linalg.norm(velocity) * velocity
        change[2] -= 9.81
        return np.concatenate([velocity, change])

    def trajectory(params):
        x0, z0, vx, vz, vh = params
        path = solve_ivp(
            acceleration,
            (0, times[-1]),
            [x0, z0, height, vx, vz, vh],
            t_eval=times,
            rtol=1e-6,
            atol=1e-6,
        )
        if not path.success:
            raise ValueError(path.message)
        return path.y[:3]

    def residual(params):
        x, z, h = trajectory(params)
        # Soft constraints give a one-pixel penalty per cm of violation.
        # The serve clears the net and the last tracked sample is in the near half.
        net_height = float(np.interp(0, z, h))
        limits = [min(0.0, net_height - 1.524), min(0, z[-1]), max(0, z[-1] - 6.70)]
        return np.r_[(project(x, z, h) - pixels).ravel(), 100 * np.array(limits)]

    result = least_squares(
        residual,
        [0.2, -2.7, 0.6, 10, 5],
        bounds=([-1, -6.70, -10, 2, 1], [1, -1, 10, 60, 30]),
    )
    if not result.success:
        raise ValueError(result.message)
    x, z, h = trajectory(result.x)
    rms = np.sqrt(np.mean((project(x, z, h) - pixels) ** 2))
    if rms > 2.5 or np.interp(0, z, h) < 1.51 or not 0 < z[-1] < 6.71:
        raise ValueError("Check the full-flight annotations or fit assumptions")
    return x, z, h, rms


def audit(year, repeat, samples):
    project, tape = calibrate(year)
    frames, u, v = np.array(samples).T
    repeats = np.maximum(0, 1 + (frames - repeat) // 6)
    times = (frames - frames[0] - repeats) / 25
    pixels = np.vstack((u, v))
    # Two clear flight groups in these fixed views. Peaks are 15-18 or 78-81 px
    # above the tape. This check is specific to the two broadcasts.
    rise = tape - min(v)
    if 25 < rise < 65:
        raise ValueError("Ambiguous flight group")
    delivery = "low" if rise <= 25 else "flick"
    line, edges, labels = TARGETS[delivery]

    # Quadratic drag (1/m), release height (m), release-time offset (s).
    # Evaluate the nominal fit, then the eight corners of the parameter box.
    cases = [(0.22, 1.10, 0), *product((0.16, 0.28), (1.00, 1.15), (-0.020, 0.020))]
    values: list[float] = []
    for case in cases:
        x, z, h, rms = fit(project, times, pixels, *case)
        # Drag preserves horizontal bearing. Propagate independent endpoint
        # reading errors of +/-2 pixels and a common centre error of +/-1 pixel
        # along that bearing while holding the fitted depths fixed.
        t = (line - z[0]) / (z[-1] - z[0])
        signed = (1 - t) * x[0] + t * x[-1]
        px_per_metre = (project(x + 1, z, h) - project(x, z, h))[0]
        if not values:
            nominal = abs(signed) / 3.05
            nominal_rms = rms
        values.append(abs(signed) / 3.05)
        for d0, d1, dc in product((-2, 2), (-2, 2), (-1, 1)):
            delta = (1 - t) * (d0 - dc) / px_per_metre[0] + t * (d1 - dc) / px_per_metre[-1]
            values.append(abs(signed + delta) / 3.05)
    zones = {labels[bisect_right(edges, value)] for value in values}
    if len(zones) != 1:
        raise ValueError("Perturbations cross a target boundary")
    return nominal, min(values), max(values), zones.pop(), nominal_rms


if __name__ == "__main__":
    print("clip fraction min max zone rms_px")
    for clip, data in SERVES.items():
        value, low, high, zone, rms = audit(*data)
        print(f"{clip:02} {value:.3f} {low:.3f} {high:.3f} {zone} {rms:.2f}")
