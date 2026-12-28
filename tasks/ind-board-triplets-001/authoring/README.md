# Audit of the three queues

## Source and separation

Use [Caliscope at 10d6a558](https://github.com/mprib/caliscope/tree/10d6a55864d56066101fe2bad273da81240c23cf/tests/sessions/charuco_calibration), specifically the extrinsic recordings in the charuco_calibration session. A, B and C correspond to cameras 0, 2 and 3. Each file has 111 frames. The first decoded frame is entry 26 in each camera's log, so extraction checks this offset for every record. The three timestamps in each retained group span at most 22.42 ms at a nominal 166.67 ms period.

In the moving-board interval, 33 eligible cycles were selected for visibility and geometric separation. Seed 628105 assigns 18 to all cameras and five distinct additional cycles to each camera. It also randomizes the queues independently. sync.json records the upstream sync index to local image number per camera. The three-way intersection gives the exact answer independently of the pose estimator. The board pitch and dictionary come from charuco.toml.

All three source views include a person. The authoring step retains grayscale sensor pixels in 16-pixel blocks intersecting the printed grid and blacks out the surroundings. Source lens estimates guide masking only. No timestamps, poses, lens files or marker detections enter the image. The preparation script uses the BSD-licensed files credited in NOTICE.

## Reproduction

Run from this task directory with an empty destination. Extraction was tested with OpenCV 4.11, NumPy 1.26.4 and Python 3.10 with tomli. Python 3.11 has tomllib built in.

```sh
python authoring/extract.py /path/to/caliscope /tmp/board-rebuild
diff -qr /tmp/board-rebuild/assets environment/assets
cmp /tmp/board-rebuild/gt.json tests/gt.json
python authoring/recover.py environment/assets > /tmp/board-prediction.json
VLE_PRED_FILE=/tmp/board-prediction.json VLE_LOG_DIR=/tmp/board-log bash tests/test.sh
```

The recovery program reads only the input PNGs. Inverting the images and fitting each camera separately gives calibration RMS errors of 0.188, 0.217 and 0.309 px. The fit fixes the third radial coefficient to avoid poorly constrained higher-order distortion. It evaluates 529 candidate rigid transforms for each of A–B and B–C. Five dummy slots on each side allow the minimum-cost assignment to discard unmatched frames. The two solutions retain precisely the same 18 B observations.

At each fitted transform, forbid one selected edge at a time and solve the full assignment again. Every distinct real matching excludes at least one such edge. The smallest increase in summed 3D grid RMS is 6.807 mm for A–B and 2.426 mm for B–C. These gaps establish uniqueness at those fitted transforms. Refitting each transform with one pair omitted also returns the same complete assignment in 18/18 cases for each link. This is an empirical stability check, not a proof over all possible camera calibrations. OpenCV 4.11 and 4.13 both recover all 18 triples. Direct A–C matching is less stable, so the intermediate camera matters.

## Independent trials

Two fresh GPT-6 (Codex) sessions used the identical final instruction. Web searches and network calls were prohibited and both reported none. The local execution sandbox had restricted networking, with no dedicated air-gap certification. No solutions, source logs or grader were provided. The image trial used OpenCV, NumPy and SciPy with a separate implementation based on marker vertices, stereo reprojection and joint assignment. It matched 18/18, reward 1. The text-only control sampled legal assignments with seed 42 and matched 0/18, reward 0. See trials.json for outputs. The model also solved an earlier pilot that supplied lens parameters. These results demonstrate feasibility, not general model failure.

An earlier ALE calibration exercise worked with exported coordinate tables from different sessions. This task uses new real images from another recording, no coordinate tables, a new sampling protocol and an exact set comparison against acquisition cycles.
