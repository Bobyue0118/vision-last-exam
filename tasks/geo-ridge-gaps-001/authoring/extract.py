"""Regenerate the input and offsets in a new directory from the two public originals."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy.ndimage import map_coordinates, maximum_filter


def elevation(src):
    # Local crop of UTM zone 10N.
    to_geo = Transformer.from_crs(32610, 4269, always_xy=True)
    west, north = src.tag_v2[33922][3:5]
    dx, dy = src.tag_v2[33550][:2]
    x, y = 590000, 5202500
    rows, cols = np.indices((1001, 1201))
    lon, lat = to_geo.transform(x + cols*25, y - rows*25)
    grid = [(north - lat)/dy - .5, (lon - west)/dx - .5]
    dem = map_coordinates(np.asarray(src), grid, order=1, cval=-1)
    assert dem.min() > 0 and dem.max() < 6500
    return np.rint(dem * 10).astype(np.uint16)


def degrees(dms):
    return sum(float(v) / 60**i for i, v in enumerate(dms))


def extract(photo, tile, out):
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    image = Image.open(photo)
    assert image.size == (16382, 3748)
    gps = image.getexif().get_ifd(34853)
    station = Transformer.from_crs(4326, 32610, always_xy=True).transform(
        -degrees(gps[4]), degrees(gps[2]))
    dem = elevation(Image.open(tile))
    peaks = (maximum_filter(dem, size=11) == dem) & (dem > 18000)
    rows, cols = np.where(peaks)
    sites = [[int(u), int(v)] for u, v in zip(cols, rows) if 450 < u < 750 and 122 < v < 302]
    gps_pixel = np.array([(station[0]-590000)/25, (5202500-station[1])/25])
    dist = np.linalg.norm(np.asarray(sites) - gps_pixel, axis=1) * 25
    assert dist.min() < 15 and sorted(dist)[1] > 200
    print(len(sites), sorted(dist)[:2])
    Image.fromarray(dem).save(assets / "relief.png")
    rng = np.random.default_rng(340729)
    centers = [6487, *rng.permutation([5186, 5784, 6139, 6821, 7282]).tolist()]
    rng.shuffle(sites)
    (assets / "sites.json").write_text(json.dumps(sites) + "\n")
    crops = {}
    for name, center in zip(["ref", "A", "B", "C", "D", "E"], centers):
        left, top = center - 154, int(rng.integers(1590, 1680))
        bounds = (left, top, left + 308, top + 520)
        crops[name] = bounds
        Image.fromarray(np.asarray(image.crop(bounds))).save(assets / f"{name}.png")
    gt = {"site": sites.index(list(np.rint(gps_pixel).astype(int))) + 1, "offsets": [v - centers[0] for v in centers[1:]]}
    (out / "gt.json").write_text(json.dumps(gt) + "\n")
    (out / "crops.json").write_text(json.dumps(crops, indent=2) + "\n")


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))
