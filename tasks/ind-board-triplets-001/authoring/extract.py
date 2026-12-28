"""Rebuild the de-identified task from a Caliscope checkout into an empty directory."""
import csv
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
try:
    import tomllib
except ImportError:
    import tomli as tomllib


def aperture(frame, matrix, distortion, board, detector):
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    points, ids, _, _ = detector.detectBoard(255 - gray)
    obj = board.getChessboardCorners()[ids.ravel()]
    ok, r, t = cv.solvePnP(obj, points, matrix, distortion)
    assert ok
    outline = np.float64([[6, 6, 0], [210, 6, 0], [210, 264, 0], [6, 264, 0]])
    poly = cv.projectPoints(outline, r, t, matrix, distortion)[0]
    # Coarse 16-pixel privacy blocks. Preserve sensor coordinates and intensities.
    mask = np.zeros_like(gray)
    cv.fillConvexPoly(mask, np.rint(poly).astype(np.int32), 1)
    blocks = mask.reshape(45, 16, 80, 16).max(axis=(1, 3))
    return gray * blocks.repeat(16, axis=0).repeat(16, axis=1)


def build(repo, output):
    session = repo / 'tests/sessions/charuco_calibration'
    videos = session / 'calibration/extrinsic'
    cameras = tomllib.loads((session / 'camera_array.toml').read_text())['cameras']
    with (videos / 'timestamps.csv').open() as f:
        rows = list(csv.DictReader(f))
    board = cv.aruco.CharucoBoard((4, 5), 54., 40.5,
                                 cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_1000))
    detector = cv.aruco.CharucoDetector(board)
    assets = output / 'assets'
    assets.mkdir(parents=True, exist_ok=False)
    usable = [i for i in range(69, 111) if i not in (71, 82, 86, 91, 96, 98, 105, 110, 88)]
    rng = np.random.default_rng(628105)
    order = rng.permutation(usable)
    frames = {}
    for idx, (name, cam) in enumerate(zip('ABC', (0, 2, 3))):
        meta = cameras[str(cam)]
        k, d = np.array(meta['matrix']), np.array(meta['distortions'])
        selected = rng.permutation(np.r_[order[:18], order[18 + 5*idx:23 + 5*idx]])
        records = [r for r in rows if int(r['cam_id']) == cam]
        assert len(records) == 111
        cap = cv.VideoCapture(str(videos / f'cam_{cam}.mp4'))
        frames[name] = {}
        for i, row in enumerate(records):
            ok, image = cap.read()
            assert ok and int(row['frame_index']) == i + 26
            if i in selected:
                number = int(np.flatnonzero(selected == i)[0]) + 1
                frames[name][int(row['sync_index'])] = number
                tile = aperture(image, k, d, board, detector)
                assert cv.imwrite(str(assets / f'{name}{number:02}.png'), tile)
        assert not cap.read()[0]
        cap.release()
    common = set.intersection(*(set(f) for f in frames.values()))
    triples = sorted([frames[c][sync] for c in 'ABC'] for sync in common)
    assert len(triples) == 18
    for dest, data in [(output / 'gt.json', {'triples': triples}),
                       (output / 'sync.json', frames)]:
        dest.write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
