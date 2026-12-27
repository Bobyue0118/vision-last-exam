# Auditing the five doubles service targets

## What the numbers mean

Both service boxes use the same five numbers. Start on the centre line
and work outward to the doubles sideline. The front order is **1, 5, 2**
and the rear order is **3, 4**. The receiver's location plays no part in
the map or the measurements. The contributor supplied the mirrored
numbering. We defined explicit widths because the diagram gives points
without boundaries. The front split is 30% / 40% / 30% and the rear
split is 50% / 50%. These are benchmark conventions.

## Independent reference from the original recordings

The cropped input ends at the first outgoing image. For the reference,
trace the shuttle in the *uncut* recording up to the change in direction
at the return. Separate low flights from rising, deep serves by tracking
their height and depth. Exclude the return itself from the fitted path.
See [clips.csv](clips.csv) for the cuts, a continuation landmark
(`check_frame`), a shuttle observation (`lane_frame`) and target IDs.
In 04 the shuttle travels deep to the outside and is played back.
All samples are from distinct rallies. Each match contains both depths.

Take the origin at the net centre, with longitudinal coordinate Y
increasing toward the receiving side. X measures the signed lateral
distance from the centre line. Under gravity and drag antiparallel to the
velocity, the ground-plane direction stays constant. Extend the incoming
bearing from two positions or from the fitted velocity to the reference
line Y* = 1.98 m (front) or 5.94 m (rear). Compute

```text
X* = X0 + (Y* - Y0) (X1 - X0) / (Y1 - Y0)
u  = abs(X*) / 3.05
```

Use the outer target for a bearing beyond the sideline. This extrapolation
defines direction and makes no claim about landing or service legality.
The reference scripts use court and net landmarks plus shuttle positions
in the original 852×480 image. Floor homographies applied directly to an
airborne shuttle give biased widths. The scripts account for height or
intersect the viewing ray with vertical planes at assumed depths.

Run from the task directory with NumPy, SciPy and OpenCV.

```sh
python3 authoring/reproduce_india.py
python3 authoring/reproduce_england.py
python3 authoring/reproduce_indonesia.py
python3 authoring/reproduce_malaysia.py
```

The reported ranges show sensitivity to the documented assumptions.
They are neither statistical confidence intervals nor worst-case bounds
on all calibration, wind, motion blur and annotation errors. The
direction estimates are coarser than tracking-system measurements.
Clip 18 is closest to a boundary. Varying the two depths in the
Indonesia camera gives about 0.305–0.372, on the middle side of 0.30.
In the same two-point check, shot 19 stays below 0.22.

As a second check, `reproduce_indonesia.py` fits 12 and 13 incoming
shuttle observations respectively to a trajectory under gravity and
quadratic drag. The drag coefficient per unit mass is fixed at 0.22/m
for this check. Vary the release depth from 1.48 to 2.48 m behind
the net and shift each whole track horizontally by up to two pixels.
The fitted fractions for 18 and 19 span 0.360–0.399 and 0.103–0.296
respectively on this grid. Both methods agree on the side of 0.30.
They use the continuation for auditing. These sensitivity checks do
not establish a general one-frame reconstruction guarantee.

The original 20-serve edit
was kept intact. It has nine 1s, two 3s, eight 4s and one 5. No front
outer serve occurs. A valid answer may use any subset of the five IDs.

Frame numbers are zero-based and inclusive in the specified Bilibili
streams. The last frame is the first sampled outgoing shuttle image. At
30 fps the instant when cork and strings meet can fall between samples.
We retain the last pre-release image, the strike transition and one flight
image. There is no synthetic contact frame, freeze, extra follow-through or
interpolation. Source cadence can include duplicate frames during setup.

## Checking the input alone

For clip number n inspect frames 20n−4 through 20n−1 in input.mp4. The
last two images are particularly useful. Overlay the net tape and fixed
boards to check for camera movement. Locate the held cork, then compare
its first displacement and the blur streak with the final sweep of the
racket. Different views foreshorten the flight by different amounts.
Use the same net, service side and server geometry as a scale reference.

The following windows are in the distributed MP4, including its header.
Coordinates start at the top left and increase rightward and downward.

| View | Clips | x, y window | Release cues |
| --- | --- | --- | --- |
| Malaysia, near side | 07, 08, 09, 12, 14, 15 | 190–352, 105–236 | Compare 09 and 12 with 07 and 08. The yellow racket dips farther under the hand, then drives sharply up. In 12 the shuttle is still close to the hand, but the upward streak and the preceding dip distinguish it from 08. For the other diagonal compare the longer blur in 14 with the compact shuttle and smaller swing in 15. |
| Indonesia, far side | 01, 04, 18, 19 | 130–282, 102–227 | In 01 and 04 the racket head sweeps sharply across the body and the launch rises past the tape in projection. In 18 and 19 the small bright tip moves forward just below it. Difference the last frames to separate the shuttle from the fixed lettering. |
| India, far side | 02, 03, 05, 16, 17, 20 | 141–266, 108–198 | Compare the diagonal streak above the tape to the right of the server in 17 with the compact white spot in 05. In 02 and 20 the bright patch rises above the tape as the racket snaps forward. Compare 03 and 16 where the cork remains close to or below the projected stripe and the racket motion is shorter. |
| All England 2023, far side | 06, 10 | 166–300, 118–193 | In 06 the compact tip emerges against the dark background immediately above the tape. In 10 the racket rotates through a greater angle. The first streak rises against the red shirt, well above the tape. |
| All England 2024, far side | 11, 13 | 165–289, 103–185 | Both serves have the same server and receiver on the same diagonal. In 13 the first outgoing image is a compact white cone just above the net. In 11 the shuttle overlaps the light sleeve in projection. Use the quick rotation from the lowered racket and the upward streak at the sleeve edge. |

These are within-camera comparisons for the chosen strokes. A fixed
two-dimensional displacement threshold would confound camera angle and
the fraction of a frame elapsed since contact. No precise speed, future
landing coordinate or hidden follow-up frame is required for scoring.

## Lateral evidence in input.mp4

Compare the last two frames of 18 and 19. The court is viewed obliquely.
In this view a short path to the T drifts rightward in the image. A short
serve directed farther toward the outside offsets more of that drift.
Align the stationary boards before comparing. For instance, the
90×45 patch at (40,90) in each penultimate image has its strongest
normalized correlation in the same position in the final image.

The following local measurements can be reproduced without the original
recordings. In a 7×7 box centred at the given pixel weight each pixel by
`max(0, min(R,G,B) - 155)`. The resulting weighted centres in the
distributed video are approximate and depend on decoding and blur.

| Clip | Frame and box centre | Weighted centre | Frame and box centre | Weighted centre |
| --- | --- | --- | --- | --- |
| 18 | 358 (237,172) | (237.0,172.2) | 359 (237,168) | (237.5,167.6) |
| 19 | 378 (230,188) | (229.1,186.8) | 379 (234,185) | (234.0,184.1) |

The small sideways change in 18 contrasts with nearly five pixels in 19.
The full paths verify the difference. The weights locate the launch
patch and are not part of the scoring rule. In the head-on views compare
the sideways component relative to the projected centre line. For example
the India flicks break outward, whereas the All England flicks leave
near the centre. In the oblique Malaysian view the apparent sideways
motion includes travel away from the camera. Use the service lines and
the mirrored diagonal to interpret that motion.

### Two short serves from a near-side view

For 07 and 08, inspect frames 138–139 and 158–159. In frame 139,
threshold the minimum of the three colour channels above 175 in the
window x = 227–238, y = 152–164. The bright shuttle patch occupies
28 pixels with centre (231.8,158.5). In frame 159, move the window
down by 20 pixels. The corresponding 24 pixels centre on (231.1,178.5).
The net tape at x = 232 shifts from about y = 121 to y = 144 across
the two serves. Relative to the tape the releases differ much less
than the 20-pixel vertical gap might suggest. On this diagonal much
of the apparent leftward movement is displacement along the court.
The independent full-flight fits put both serves in the inner lane.

## A close comparison of launch height

For 11 and 13, decode to 8-bit grayscale with OpenCV and subtract the
penultimate frame from the last using signed integers. On this camera
the two serves start in nearly the same place. The net tape is near
y = 170. In 11 a thin streak extends up the edge of the white sleeve,
while in 13 a compact cone emerges against the dark area below it.

| Clip | Frame difference | x = 235, y = 145–150 | x = 235–236, y = 164–166 |
| --- | --- | --- | --- |
| 11 | 219 minus 218 | +58 to +78 | −92 to +5 |
| 13 | 259 minus 258 | −4 to +9 | +158 to +220 |

Inspect the pixels in context with the released hand and racket sweep.
The values are a cross-check on visibility in this encoding. They do
not define a transferable speed threshold. The independent full-rally
references are frames 18513 and 17509 of the 2024 All England source.

## Sources and reproduction

Use the original Bilibili video-only streams in NOTICE, all 852×480.
BWF TV links identify the fixtures. Their camera views and frame numbers
can differ from the source clips.

| Event | File | CID | Codec | SHA-256 |
| --- | --- | --- | --- | --- |
| [2024 Malaysia Open XD semifinal](https://www.youtube.com/watch?v=I_GhDYPHPsY) | BV17x4y1r75w.mp4 | 1452212785 | AVC | 8966e51c7046466d757159ee3218bb46ed6c43d51bf9d28bf9831c462824bca4 |
| [2024 Indonesia Open MD final](https://www.youtube.com/watch?v=ziZusea2fIA) | BV12J4m1g7FE.mp4 | 1577208878 | AVC | b675d25c353b47bed00315f3c045716e1f47bc78ab69261efbe0c5c6d6d058b5 |
| [2023 India Open MD round of 32](https://www.youtube.com/watch?v=j9nLqLGpPyg) | BV1sT41117Z4.mp4 | 971358144 | HEVC | c9e00d2eb6ed1e7744d66b88ef4cf52f716230ef975b09d2c9b472e28a53fd19 |
| [2023 All England Open XD final](https://www.youtube.com/watch?v=wVYZLNDZrh8) | BV1JM4y1B7HJ_7.mp4 | 1061355388 | AVC | e986911e6cacd70f32a5ca2037fd0fac16084471f88874230716963413fb34b0 |
| [2024 All England Open XD final](https://www.youtube.com/watch?v=5q8VXH2ikQI) | BV1Aw5n6YEAt.mp4 | 38239997920 | AVC | e0d0d56af544cebd49a4ad187226daf9422ea6c50f06c051ad95a52213fbfc05 |

Run from the task directory with Python 3.11, OpenCV 4.10.0, NumPy 1.26.4
and FFmpeg 4.4.2 with libx264. Verify the source digests before using the
frame numbers. Decode in presentation order rather than seeking by time.

```sh
python3 authoring/rebuild.py SOURCE_DIRECTORY rebuilt.mp4
sha256sum rebuilt.mp4 environment/assets/input.mp4
python3 authoring/test_verifier.py
```

Each camera has a fixed 448×280 crop. The 40-pixel header gives only the
clip number, discipline and server side. All 400 frames are retained at
native spatial scale. Only the silent MP4 enters the solver environment.
