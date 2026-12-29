"""Ablate the visual trace and station pooling without changing the task."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter

from recover import fit_trace, locate, profile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
KEYS = ("ref", "A", "B", "C", "D", "E")


def metadata_only():
    """Pick the site nearest the centroid and space the strips in filename order."""
    sites = np.asarray(json.loads((ASSETS / "sites.json").read_text()))
    site = np.linalg.norm(sites - sites.mean(axis=0), axis=1).argmin()
    angles = np.linspace(150, 200, len(KEYS))
    return {"site": int(site + 1), "offsets": np.rint((angles[1:] - angles[0]) * 58).astype(int).tolist()}


def strongest_edge(path):
    """Use the largest local downward drop in brightness, regardless of layer."""
    gray = np.asarray(Image.open(path).convert("L"), dtype=float)
    return median_filter((-np.diff(gaussian_filter(gray, 2), axis=0)).argmax(axis=0), 5)


def scores():
    sites = json.loads((ASSETS / "sites.json").read_text())
    runs = {"strongest edge": [], "dark foreground": []}
    for site in sites:
        skyline = profile(ASSETS, site, 0., 25.)
        for method in runs:
            fits = []
            for key in KEYS:
                path = ASSETS / (key + ".png")
                if method == "dark foreground":
                    fits.append(locate(path, skyline, 126., 58.))
                else:
                    fits.append(fit_trace(strongest_edge(path), skyline, 58.))
            runs[method].append(fits)
    return {name: np.asarray(table) for name, table in runs.items()}


def report(table, gt):
    # Use 1-based site numbers in the report. Fit all views even if a subset votes.
    costs = table[:, :, 1]
    print("Sites from single fragments:", (1 + costs.argmin(axis=0)).tolist())
    leave_out = (costs.sum(axis=1)[:, None] - costs).argmin(axis=0)
    print("Sites leaving one fragment out:", (1 + leave_out).tolist())
    site = costs.sum(axis=1).argmin()
    angles = table[site, :, 0]
    offsets = np.rint((angles[1:] - angles[0]) * 58.).astype(int)
    errors = abs(offsets - gt["offsets"])
    print("All six:", int(site + 1), offsets.tolist(), "absolute errors", errors.tolist(),
          "reward", int(site + 1 == gt["site"] and max(errors) <= 48))


if __name__ == "__main__":
    print("No images:", metadata_only())
    results = scores()
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    for name, table in results.items():
        print(name)
        report(table, truth)
