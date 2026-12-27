"""Recompute India Open service bearings from the full broadcast measurements.

Run with Python, NumPy and SciPy. Frame numbers are zero-based in the uncropped
852 x 480 source BV1sT41117Z4. All six serves travel toward screen right.
Depth is measured in metres from the net, positive toward the camera.
"""

from bisect import bisect_right
from itertools import product

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

HALF_WIDTH = 3.05
FRONT, REAR = 1.98, 5.94

# Depth, height, observed image row and projected court half-width in pixels.
LANDMARKS = np.array(
    [
        (-6.70, 0, 223, 148.5),
        (-5.94, 0, 229, 151.5),
        (-1.98, 0, 267.5, 174),
        (0, 0, 292, 190.5),
        (0, 1.55, 197, 193),
        (1.98, 0, 323, 207),
        (5.94, 0, 400.5, 253),
        (6.70, 0, 421, 265.5),
    ]
)


# (Source frame, 25 Hz tick, u, v). Repeated 30 fps stream frames share a
# tick, skipped exposures leave a gap. Tick zero is the near-contact proxy.
# The later observations are incoming shuttles in the source continuation.
# Low serves only need two sight lines. Their timestamps are unused.
LOW = {
    3: ((22753, 0, 439, 205), (22767, None, 446, 201)),
    5: ((77949, 0, 440, 205), (77961, None, 448, 210)),
    16: ((80222, 0, 434, 205), (80235, None, 442, 211)),
}
HIGH = {
    2: [
        (14734, 0, 436, 209),
        (14737, 3, 474.7, 161.5),
        (14739, 4, 486.3, 149.0),
        (14742, 7, 517.3, 120.2),
        (14744, 8, 525.2, 113.8),
        (14747, 10, 543.5, 102.8),
        (14750, 13, 566.0, 97.1),
        (14751, 14, 573.0, 97.0),
        (14753, 15, 579.5, 98.4),
        (14755, 17, 591.9, 104.2),
        (14756, 18, 597.8, 108.5),
        (14757, 19, 603.4, 114.9),
        (14758, 20, 608.6, 120.7),
        (14760, 22, 618.4, 136.7),
        (14762, 23, 622.8, 146.5),
        (14763, 24, 627.4, 156.6),
        (14764, 25, 631.4, 167.4),
        (14766, 27, 638.7, 192.6),
    ],
    17: [
        (27473, 0, 432, 208),
        (27476, 3, 463.8, 164.3),
        (27477, 4, 473.1, 152.3),
        (27479, 5, 482.1, 142.9),
        (27480, 6, 488.8, 134.8),
        (27481, 7, 497.1, 127.8),
        (27482, 8, 504.1, 122.9),
        (27483, 9, 510.3, 118.9),
        (27485, 10, 516.4, 115.9),
        (27486, 11, 522.7, 114.6),
        (27487, 12, 528.9, 114.6),
        (27488, 13, 534.2, 114.7),
        (27489, 14, 539.8, 115.6),
        (27491, 15, 545.0, 117.7),
        (27492, 16, 549.8, 121.8),
        (27493, 17, 554.9, 126.6),
        (27494, 18, 559.2, 132.0),
        (27495, 19, 564.3, 139.3),
        (27497, 20, 568.0, 146.8),
        (27498, 21, 572.2, 155.6),
        (27500, 23, 579.5, 174.1),
        (27503, 25, 586.4, 198.1),
    ],
    20: [
        (73865, 0, 436, 208),
        (73867, 2, 455.2, 181.7),
        (73869, 3, 465.0, 171.3),
        (73870, 4, 473.6, 161.6),
        (73871, 5, 483.2, 152.8),
        (73872, 6, 491.4, 145.9),
        (73873, 7, 498.2, 140.2),
        (73874, 8, 506.4, 135.7),
        (73876, 9, 512.9, 132.7),
        (73877, 10, 519.4, 130.5),
        (73878, 11, 525.7, 129.8),
        (73879, 12, 531.4, 130.3),
        (73880, 13, 537.2, 131.5),
        (73882, 14, 542.7, 133.8),
        (73883, 15, 547.9, 137.3),
        (73884, 16, 552.7, 141.4),
        (73885, 17, 557.6, 146.5),
        (73886, 18, 562.4, 153.5),
    ],
}


def residuals(params):
    focal, tilt, distance, offset = params
    c, s = np.cos(tilt), np.sin(tilt)
    depth, height, row, width = LANDMARKS.T
    scale = focal / (distance - c * depth - s * height)
    return np.r_[
        240 + scale * (offset + s * depth - c * height) - row, scale * HALF_WIDTH - width
    ]


def launch_depth(camera, row, height):
    focal, tilt, distance, offset = camera
    c, s = np.cos(tilt), np.sin(tilt)
    slope = (row - 240) / focal
    return (slope * (distance - s * height) - offset + c * height) / (s + c * slope)


def lateral(camera, u, v, depth, center=427):
    # Intersect an image ray with a depth plane, allowing nonzero height.
    focal, tilt, distance, offset = camera
    c, s = np.cos(tilt), np.sin(tilt)
    return (u - center) * (c * distance - s * offset - depth) / (c * focal - s * (v - 240))


def acceleration(t, state, drag):
    vx, vy, vz = state[3:]
    factor = -drag * np.linalg.norm(state[3:])
    return vx, vy, vz, factor * vx, factor * vy, factor * vz - 9.81


def fit_depth(camera, track, height, drag):
    # Fit gravity + quadratic drag to pixel observations. Allow contact anywhere
    # between tick 0 and 1, and adjust the launch proxy by up to 3 px per axis.
    focal, tilt, distance, offset = camera
    c, s = np.cos(tilt), np.sin(tilt)
    ticks = np.array(track)[:, 1]
    target = np.array(track)[:, 2:]

    def project(params):
        u, v, vx, vy, vz, delay = params
        y0 = launch_depth(camera, v, height)
        x0 = lateral(camera, u, v, y0)
        times = np.maximum(0, ticks / 25 - delay)
        path = solve_ivp(
            acceleration,
            (0, times[-1]),
            (x0, y0, height, vx, vy, vz),
            t_eval=times,
            args=(drag,),
            rtol=1e-7,
            atol=1e-7,
        )
        if not path.success:
            raise RuntimeError(path.message)
        x, y, z = path.y[:3]
        scale = focal / (distance - c * y - s * z)
        pixels = np.column_stack([427 + scale * x, 240 + scale * (offset + s * y - c * z)])
        return pixels, y[-1]

    result = least_squares(
        lambda p: (project(p)[0] - target).ravel(),
        np.r_[target[0], 5, 14, 8, 0.02],
        bounds=(np.r_[target[0] - 3, 1, 4, 3, 0], np.r_[target[0] + 3, 12, 40, 20, 0.04]),
    )
    if not result.success:
        raise RuntimeError(result.message)
    return project(result.x)[1]


def zone(line, fraction):
    if line == FRONT:
        return (1, 5, 2)[bisect_right((0.30, 0.70), fraction)]
    return 3 if fraction < 0.50 else 4


def report(camera, clip, track, line):
    _, _, u0, v0 = track[0]
    _, _, u1, v1 = track[-1]
    if line == FRONT:
        # Reference depth halfway from net to short service line. Test the
        # entire receiving half instead of estimating a return location.
        depth, limits = FRONT / 2, (0, 6.70)
    else:
        # Vary launch height (m) and drag coefficient (1/m). Use the median
        # fitted depth for the reference and keep even poor fits in the sweep.
        depths = [
            fit_depth(camera, track, h, b)
            for h, b in product((0.90, 1.05, 1.15), np.linspace(0.12, 0.30, 7))
        ]
        depth, limits = np.median(depths), (min(depths), max(depths))

    def fraction(y1, height, center, du, dv, dx, dy):
        y0 = launch_depth(camera, v0 + dv, height)
        x0 = lateral(camera, u0 + du, v0 + dv, y0, center)
        x1 = lateral(camera, u1 + dx, v1 + dy, y1, center)
        return (x0 + (x1 - x0) * (line - y0) / (y1 - y0)) / HALF_WIDTH

    nominal = fraction(depth, 1.05, 427, 0, 0, 0, 0)
    # Stress both pixel axes and the centerline independently of fitted depth.
    # Values > 1 are retained for direction. These are sensitivity scenarios,
    # not statistical intervals or estimates of where the shuttle landed.
    error = 5 if line == FRONT else 4
    corners = product(
        limits, (0.90, 1.15), (426, 428), (-3, 3), (-3, 3), (-error, error), (-error, error)
    )
    values = [fraction(*args) for args in corners]
    zones = sorted({zone(line, x) for x in (nominal, *values)})
    print(
        f"{clip:02}  {depth:.3f} [{limits[0]:.3f}, {limits[1]:.3f}]  "
        f"{nominal:.3f} [{min(values):.3f}, {max(values):.3f}]  {','.join(map(str,zones))}"
    )


def main():
    fit = least_squares(residuals, [800, 0.2, 12, 0.6])
    if not fit.success:
        raise RuntimeError(fit.message)
    print("id  depth (m) and range   fraction and range     zone")
    for clip in sorted(LOW.keys() | HIGH.keys()):
        if clip in LOW:
            report(fit.x, clip, LOW[clip], FRONT)
        else:
            report(fit.x, clip, HIGH[clip], REAR)


if __name__ == "__main__":
    main()
