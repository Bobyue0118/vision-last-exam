# Three-camera acquisition audit

[Inspect all 69 windows](inspection.jpg) in filename order. The JPEG is a review aid. Use the original PNGs for measurements. All 69 were inspected at native pixel scale. Some crops include fingers, glare or the edge of the backing board. No visible face, source identifier, timestamp, watermark or cycle counter was found. The PNGs contain no EXIF or text. In A compare the interrupted grid and glare in A05 with A07. In B and C inspect the foreshortened B11 and the clipped C15, then the small difference between C03 and C07.

## What was changed

In the initial submission the aperture followed the board. A separate GPT-6 control given only the 16 × 16 block occupancy recovered 17 of 18 complete cycles. Motion continuity and the moving outlines gave away much of the correspondence. The new version has one fixed support pattern per camera. A retains five simultaneous 32-row strips separated by 16 missing rows. B and C each retain a single rectangle. These are benchmark visibility restrictions. All unmasked values come directly from grayscale camera frames.

In [Caliscope at 10d6a558](https://github.com/mprib/caliscope/tree/10d6a55864d56066101fe2bad273da81240c23cf/tests/sessions/charuco_calibration) the three files for A, B, C are cameras 0, 2, 3. Each has 111 frames. Decoded frame zero corresponds to frame_index 26. The extractor checks every frame against its log and derives groups from sync_index. No video from a different session is needed. The earlier ALE exercise used different sessions and numerical corner tables.

The source sync indices in [sync.json](sync.json) yield 12 complete cycles, four cycles for each camera pair, and three singletons per camera. The timestamps span at most 22.42 ms per group and are separated by at least 144.29 ms across different groups. Seed 832513 selects subsets and shuffles the queues independently. During development we replaced one ambiguous C-only distractor (decoded frame 93) with frame 71. This preserved all capture labels. No image was shifted in time.

## Reproduce

Run from the task directory. The source checkout is optional and used only for extraction. Use Python 3.11 with NumPy 1.26.4, SciPy 1.15.3 and OpenCV 4.11 as in the Dockerfile. Use fresh directories. Video decoding can differ across backends. The included PNGs are the benchmark inputs.

```sh
python authoring/extract.py /path/to/caliscope /tmp/board-rebuild
diff -qr /tmp/board-rebuild/assets environment/assets
cmp /tmp/board-rebuild/gt.json tests/gt.json
cmp /tmp/board-rebuild/sync.json authoring/sync.json
python -B solution/recover.py environment/assets > /tmp/board-prediction.json
VLE_PRED_FILE=/tmp/board-prediction.json VLE_LOG_DIR=/tmp/board-log bash tests/test.sh
python -B authoring/audit.py
```

Only the 69 images are copied into the solver workspace. Source paths, scripts, timestamps and labels stay outside the Docker build inputs copied to /workspace. VLE requires `network_mode = "public"` for scheduling and enforces [isolation externally](https://github.com/vision-last-exam/vision-last-exam/blob/main/README.md#L142). The dataset and PR are public. An unrestricted online lookup would invalidate this evaluation. For a local replay the solution was run with a macOS sandbox denying network access and reads of the source checkout and key. It recovered 24/24 before the external grader ran.

## Why the assignment is distinguishable

The reference builds an inverted template from the supplied ChArUco dimensions. On A it searches coarse affine hypotheses and refines one homography per image by masked correlation across the five strips. Its projected grid is a summary of the fit, including virtual points in missing rows. On B and C it uses visible markers to seed and refine at least six actual grid intersections per view. The lens fits are effective models of this sequence. No source intrinsics enter the solver.

Each pair shares 16 cycles. The solver tests 529 initial rigid alignments for each pair of cameras and alternates registration and partial assignment. A binary optimization considers all 12,167 triples and 1,587 two-camera rows. It enforces one use per exposure, 24 selected rows and four missing entries per column. The cost sums 48 pairwise RMS distances in millimetres across the reconstructed grid.

At the fitted transforms, excluding the optimal partition raises the cost from 124.867 to 132.505 mm. The alternative substitutes C07 for C03 alongside A20 and B17. The two C frames are 166.64 ms apart. Their 11 common refined intersections move by 2.79 pixels RMS. The A–C and B–C costs rise from 2.13 and 2.72 mm to 5.80 and 6.69 mm. This is a margin for these fitted transforms, not a claim of uniqueness for all possible lens models.

## Controls and limits

| Check | Result |
| --- | --- |
| 16 × 16 block occupancy | Exactly one distinct pattern in each queue |
| Best cyclic offset and nonzero stride modulo 23, even selected after seeing the labels | At most 5/16 pairs by filename rank or file-size rank |
| Normalized 24 × 24 thumbnail correlation with the same assignment constraints | 0/24 groups |
| Default OpenCV ChArUco detection on contrast-inverted images | No marker IDs in 19/23 A frames |
| Remove each pair in turn from the rigid fit, keeping camera models fixed | All 48 refits return the original pairings |
| Image-only recovery with OpenCV 4.11 and 4.13 | 24/24 groups with both |

A legal random partition matches exactly with probability `(12! × (4!)³ × (3!)³) / (23!)³`, about 8.28 × 10⁻⁵³ under uniform independent shuffles. These controls cover specific shortcuts and do not rule out every alternative method.

With seed 1105, add independent uniform perturbations to the two coordinates of each fitted grid point, then refit camera models and assignments. Twelve of twelve trials at ±0.10 px and twelve of twelve at ±0.20 px recovered every group. At ±0.35 px, nine of twelve did so. The other three recovered 20, 21 and 21 groups. This measures sensitivity after feature extraction, not a bound on sensor noise.

## Model trials

[Recorded predictions and verifier outputs](trials.json) cover three fresh GPT-6 (Codex) image trials and a separate prompt-only control on this revision. Each received the same instruction. Image trials used local Python, OpenCV, SciPy and NumPy. All three recovered 24/24. The first aligned grid edges and matched rigid poses. The second checked matching by epipolar consistency and joint fitting. The prompt-only control sampled a legal grouping and scored 0/24. Participants reported no network or web search. These were local tool-use trials without a certified air gap.

In trial 1 a scratch filename collided with 14 input copies on a case-insensitive filesystem. The copies were restored from the original PNGs and measurements rerun with distinct scratch names. The first two trials' final inputs were byte-checked against the submitted files. Earlier rectangular-window pilots also passed. The evidence establishes image-only recovery and the limitations of the tested shortcuts. It does not demonstrate a frontier-model failure.

## Curation request after pre-screening

The incremental question is whether a standard feature matcher can identify
simultaneous exposures of the **same** target. Run
`python -B authoring/matching_controls.py` from the task root. It gives both
SIFT and ORB the active rectangles and the reference solver's exact group
counts and no-reuse constraints. For each pair of images it counts descriptor
matches passing the two-nearest-neighbour ratio test in both directions,
divides by the total number of queries and minimizes one minus that fraction.
The script reads the key only after computing the partitions.

| Evidence supplied to the assignment | Exact groups out of 24 |
| --- | ---: |
| SIFT, ratios 0.65 / 0.75 / 0.85 | 0 / 0 / 0 |
| ORB, ratios 0.65 / 0.75 / 0.85 | 0 / 0 / 0 |
| Calibrated plate poses and rigid registration | 24 |

These are complete-row matches. A wrong row can still contain a correct pair.
With the 3D fits, separate assignments already recover all 16 links for
each of AB, AC and BC. This limits the claim about global optimization.
The useful distinction is that the same printed features recur at every
time step, whereas the plate pose in a common frame can identify the cycle.

In a fresh follow-up session (`full-3`), the solver received the prompt and
69 PNGs only, byte-checked against revision `a4ea8ed`. It estimated distortion
and plate poses, then used rigid-motion consensus. The same 16 matches per
camera pair survived three rotation weights. The locked answer passed the
unchanged verifier. This is another success for the same model family.

The controls support considering this instance as a positive control for
multi-camera geometric reasoning under missing observations. They do not
establish unsaturation or exclude all classical methods. The previous
singleton substitution and the reasons for it are documented above.
These checks used OpenCV 4.11.0, NumPy 1.26.4 and SciPy 1.15.3.
