"""Register the partial pattern in camera A without decoding whole tags."""
from itertools import product

import cv2 as cv
import numpy as np


def seeds(target, image):
    # In the visible strips the grid runs roughly down and to the left.
    # Sweep projected square sizes (pixels) and deviations from the two axes.
    low, high = np.percentile(image[image.max(axis=1) > 0], [20, 70]).astype("f")
    observed = np.clip((image.astype("f") - low) / (high - low), 0, 1)
    active = image.max(axis=1) > 0
    observed -= observed[active].mean()
    observed[~active] = 0
    small = cv.resize(cv.GaussianBlur(observed, (17, 17), 3), (56, 60),
                      interpolation=cv.INTER_AREA)

    candidates = []
    for w, h, u, v in product((43, 51, 60, 68), (39, 45, 52, 59), (6, 13, 20, 27, 34), (10, 18)):
        if abs(u - v) > 18:
            continue
        a, b = np.deg2rad([u, v])
        axes = np.float32([[w*np.sin(a), -h*np.cos(b)], [w*np.cos(a), h*np.sin(b)]])
        centre = axes @ [2., 2.5]
        affine = np.column_stack((axes / 256, 64 - centre / 4))
        template = cv.warpAffine(target, affine, (128, 128))
        template = cv.GaussianBlur(template, (5, 5), 1.2).astype("f") / 255
        response = cv.matchTemplate(template, small, cv.TM_CCOEFF_NORMED)
        _, value, _, (x, y) = cv.minMaxLoc(response)
        offset = 4 * (64 - np.array([x, y])) - centre
        initial = np.eye(3, dtype="f")
        initial[:2] = np.column_stack((axes / 64, offset))
        candidates.append((value, initial))
    return sorted(candidates, key=lambda item: -item[0])[:20]


def fit(target, image):
    # ECC compares the reference pattern with only the exposed rows. The grey
    # fill is excluded by the mask. All strips share one projective transform.
    active = image.max(axis=1) > 0
    mask = np.broadcast_to(active[:, None], image.shape).copy().astype("uint8")
    lo, hi = np.percentile(image[active], [15, 65]).astype("f")
    scaled = np.uint8(np.clip((image.astype("f") - lo) / (hi - lo), 0, 1) * 255)
    scaled[~active] = 127
    for _, transform in seeds(target, image):
        try:
            for blur in (13, 7, 3):
                corr, transform = cv.findTransformECC(
                    target, scaled, transform, cv.MOTION_HOMOGRAPHY,
                    (cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS, 35, 1e-5), mask, blur)
        except cv.error:  # a coarse hypothesis can fail to converge
            continue
        if corr > .93:
            return transform, corr
    raise ValueError("No high-correlation alignment")


def observe_strips(folder, board):
    grid = board.getChessboardCorners()
    target = 255 - board.generateImage((256, 320))  # 64 pixels per 54 mm square
    views, scores = [], []
    for file in sorted(folder.glob("A*.png")):
        sensor = cv.imread(str(file), 0)
        image = sensor[176:416, 600:824]
        transform, score = fit(target, image)
        scores.append(score)
        transform[:2] += np.array([[600.], [176.]]) * transform[2]
        # Virtual grid locations summarize the fit, including occluded points.
        xy = cv.perspectiveTransform(grid[None, :, :2]*64/54 - .5, transform)[0]
        views.append((grid.copy(), xy))
    return views, scores
