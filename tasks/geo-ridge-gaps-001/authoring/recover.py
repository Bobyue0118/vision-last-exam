"""Estimate missing offsets using only the stripped images and the local elevation raster."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, median_filter


def profile(assets, site, bias, step, east=0., north=0.):
    dem = np.asarray(Image.open(assets / "relief.png"), dtype=float) / 10
    col, row = site
    height = dem[row, col] + 1.6 + bias
    bearings = np.arange(145., 205.01, .05)
    ranges = np.arange(200., 18001., step)
    az = np.deg2rad(bearings[:, None])
    u = col + (east + ranges*np.sin(az))/25
    v = row - (north + ranges*np.cos(az))/25
    terrain = map_coordinates(dem, [v, u], order=1)
    slopes = (terrain - height - ranges**2 / 12742000) / ranges
    return bearings, np.rad2deg(np.arctan(slopes.max(axis=1)))


def locate(image, profile, threshold, scale):
    gray = np.asarray(Image.open(image).convert("L"), dtype=float)
    ridge = median_filter((gaussian_filter(gray, 2.) < threshold).argmax(axis=0), 5)
    return fit_trace(ridge, profile, scale)


def fit_trace(ridge, profile, scale):
    x = np.arange(len(ridge)) - (len(ridge) - 1)/2
    angles = np.arange(150., 200.01, .05)
    prediction = -scale * np.interp(angles[:, None] + x / scale, *profile)
    residual = prediction - ridge
    residual -= np.median(residual, axis=1, keepdims=True)
    tilt = (residual @ x) / (x @ x)
    residual -= np.clip(tilt, -.10, .10)[:, None] * x
    error = np.minimum(abs(residual), 35).mean(axis=1)
    best = np.argmin(error)
    alternative = error[abs(angles - angles[best]) > 1.2].min()
    return angles[best], error[best], alternative


def recover(assets, bias=0., step=25., threshold=126., scale=58., east=0., north=0.):
    sites = json.loads((assets / "sites.json").read_text())
    scores = []
    for index, site in enumerate(sites, 1):
        skyline = profile(assets, site, bias, step, east, north)
        views = [locate(assets / f"{key}.png", skyline, threshold, scale)
                 for key in ["ref", "A", "B", "C", "D", "E"]]
        scores.append((sum(v[1] for v in views), index, views))
    scores.sort()
    best, index, views = scores[0]
    print(f"Best {best:.2f} runner-up {scores[1][0]:.2f}", file=sys.stderr)
    print(np.round(views, 2), file=sys.stderr)
    offsets = [(angle-views[0][0])*scale for angle, _, _ in views[1:]]
    return {"site": index, "offsets": np.rint(offsets).astype(int).tolist()}


if __name__ == "__main__":
    print(json.dumps(recover(Path(sys.argv[1]))))
