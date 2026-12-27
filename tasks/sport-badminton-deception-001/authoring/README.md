# Auditing the double actions

All ten targets are Tai Tzu Ying. The cuts stop at the first clear release.
The time of contact is approximate and never scored. Start with the full
exchanges for provenance, then cover everything except the solver video
to check whether the distinction survives the cut.

## Which stroke is the demonstration?

The source is the edited Shuttle Flash compilation in [NOTICE](../NOTICE).
The chapter title **Double action net shot** is visible at source frame
7180. It identifies a technique, with no individual BWF ruling or annotation
of each stroke. In the five selected chapter sequences, the demonstration
is Tai's final return before play stops. Follow the shuttle through the
opponent's next opportunity to hit it, keeping the same camera shot.
Where there is a replay, match the players, side and order of contacts.
The table gives zero-based frames in the exact encode specified below.

| Clip | Untrimmed sequence or replay | What to check |
| --- | --- | --- |
| 01 | 9539–9764 | After 03, Nehwal plays the shuttle back around 9647. Tai offers the racket above the tape at 9664–9671, lowers it and taps at about 9678. The wide version below confirms the order. |
| 02 | 7667–7827, side replay 7894–7917 | The initial forehand offer folds down at 7906–7909 and flattens again before the shuttle turns up at 7915–7917. |
| 07 | 7245–7533, replay 7549–7566 | The racket starts across the body, drops past the hip, then moves out to meet the shuttle at 7561–7562. The shuttle rises while the racket is low. The larger upswing at 7569–7572 is follow-through and excluded. |
| 09 | 8003–8261, close replay 8303–8334 | The head comes back toward the knee at 8313–8319 and moves forward from below the hand at 8321–8327. The shuttle departs by 8334. |
| 10 | 8420–8980, replay 9025–9192 | Both 08 and 10 are replayed. A low reach at 9053–9054, the opponent's reply at 9087–9089 and the later touch at 9124–9126 identify which is which. The main view shows the broad face turning edge-on before the tap. |

## How the controls were checked

The controls are earlier, answered strokes with a sustained reach. Follow
each through the next return in the source and check the outward hand
motion in the supplied frames separately. An answered shot can itself be
deceptive. Neither the point result nor inclusion in a replay decides the
label. The previous controls in 04–06 allowed a competing reading of a
brief wrist turn as a check. Their replacements keep the same hitter, ends
of court, labels and duration.

| Clip | Source frames to inspect | Evidence for a single action |
| --- | --- | --- |
| 03 | 9585–9614, 9643–9651 | Reach from the ready position across to the right to intercept the attack. Nehwal's next stroke leads to 01. |
| 04 | 8727–8756, 8788–8796 | The low backhand travels left through the lunge. Busanan's overhead sends the next shuttle to Tai in 08. |
| 05 | 3158–3187, 3206–3221 | The forehand and step travel right together to intercept the diagonal attack. Chen Xiaoxin retreats and plays overhead. |
| 06 | 5441–5470, 5497–5503 | The grip passes across the body toward the right sideline as the racket goes down. Chen Yufei reaches it at the net. |
| 08 | 8793–8822, 8851–8857 | Tai reaches low to the left until contact. Busanan's return separates this shot from the checked backhand in 10. |

## Can the cuts distinguish them?

Use [clips.csv](clips.csv) for the source intervals. In the input, frame
`f` of clip `i` is frame `30*(i-1)+f`. Inspect local frames 8–29 at native
resolution. Follow the shaft back to the hand holding it, especially where
the free hand crosses in front in 04 and 10. Look for an early offer,
a check or withdrawal while the shuttle still falls, then a short change
of pitch into one release. Repeated broadcast frames alone show no check.

Measure the lateral reach still needed after presentation. Take the
absolute difference between the mean horizontal hand positions at frames
17–19 and 25–27. Use the same image axes in both bands. These fixed
samples avoid picking an exact exposure for contact. In this selection
the early offers leave much less sideways travel than the continuous
reaches. Compare 06 and 07 on the far side, or 04, 08 and 10 on the
near side. This is a diagnostic for these clips, not a universal
definition of deception or an extra scoring threshold.

[grip.csv](grip.csv) records the center of the fist at the handle as
`x:y` in the 616×442 input, origin at top left. For the source crop use
`(x+118, y+38)`. The first pass used source frames with input overlays
for checking. A separate Codex pass saw only the MP4 and frame indices
and re-marked x without seeing labels or the first marks. The median
absolute difference across 60 points was 1 px, maximum 4 px. Both are
AI-assisted landmark readings, not independent human ground truth.
The reference comes from the recorded sequences above. Neither set of
coordinates nor any model prediction sets the labels.

| Clip | First pass (px) | Repeat (px) | Position stress range (px) |
| --- | ---: | ---: | ---: |
| 01 | 5.0 | 2.3 | 0.0–11.0 |
| 02 | 20.0 | 20.3 | 13.3–27.0 |
| 03 | 89.3 | 87.3 | 81.3–95.3 |
| 04 | 54.3 | 52.0 | 45.7–60.7 |
| 05 | 49.0 | 48.0 | 41.3–55.7 |
| 06 | 40.0 | 39.0 | 33.0–46.0 |
| 07 | 23.3 | 24.7 | 17.3–30.7 |
| 08 | 60.3 | 60.3 | 53.7–67.0 |
| 09 | 10.7 | 11.7 | 4.3–18.0 |
| 10 | 20.7 | 18.7 | 10.7–28.7 |

For each clip, choose either mark at each frame in all 64 combinations.
Allow every x to move independently by another 3 px or the largest
disagreement in that clip, whichever is greater. Each mean can move by
one such radius, so the difference can move by twice that amount.
The largest upper bound for a checked stroke is 30.67 px and the smallest
lower bound for a continuous one is 33 px. Separately, dropping any one
sample from each first-pass band gives a maximum of 27 versus a minimum
of 35.5 px. These are sensitivity tests on ten clips. They do not bound
every observer's error or test the two perturbations simultaneously.

## Match references

The links identify the matches. All frame numbers refer to the Bilibili
compilation used for the task.

| Clips | Competition | Opponent |
| --- | --- | --- |
| 04, 08, 10 | [2018 All England Open](https://www.youtube.com/watch?v=MGgWp5x4rM8&t=668s) | Busanan Ongbamrungphan |
| 07 | [2018 Indonesia Masters](https://www.youtube.com/watch?v=JTqLN46tpfY) | Saina Nehwal |
| 05 | [2018 Japan Open](https://www.youtube.com/watch?v=GcpS_83TKTs) | Chen Xiaoxin |
| 06 | [2018 Indonesia Open](https://www.youtube.com/watch?v=Vs3ZUem_nT0) | Chen Yufei |
| 01, 03 | [2015 Dubai World Superseries Finals](https://www.youtube.com/watch?v=K_n4YRMI7U4&t=2095s) | Saina Nehwal |
| 02 | [2017 Sudirman Cup](https://www.youtube.com/watch?v=IluLc6o8ay8&t=3125s) | Sung Ji Hyun |
| 09 | [2017 Australian Open](https://www.youtube.com/watch?v=_ppK0-q8llM&t=925s) | Akane Yamaguchi |

The [Dubai highlights](https://www.bilibili.com/video/BV18p4y1H73D/?t=175)
show 03 at frames 5307–5316 and 01 at 5365–5382, with Tai leading 11–5
in game two. This is a wider crop of the same camera angle. The 30 fps
encode has SHA-256 `d919efa1ef73db316b874d9a037523ec6c8c7bbe803d9510ee5d6e9af951cc90`.

## Reproduction

Use the video-only AVC stream in NOTICE, CID 224546152, 852×480 at 30 fps,
SHA-256 `a5c0f23754fed7b27a641f6b1bbfd7679f724b57f994ef5cc82cfa6a5cd51b26`.
Check the digest before applying the frame numbers to another encode.

Run `python3 authoring/rebuild.py SOURCE_DIRECTORY rebuilt.mp4` from the
task root with the stream named `BV1pK411T7dz.mp4`. Each clip retains all 30 frames. The crop removes the
title area. A separate header identifies the clip and the intended hitter.
There is no interpolation, resizing or audio. The solver sees only the MP4.

Run `python3 authoring/measure.py` from the task root to verify the input
digest, cut-list labels and measurement bounds. Pass `--sheet /tmp/grips.png`
to draw the six marks and the final frame of each cut with FFmpeg.
Pass `--source SOURCE_DIRECTORY/BV1pK411T7dz.mp4` to compare the 21×21
grayscale patch at each source mark against the corresponding input
within ±6 px on each axis. All 60 patches uniquely minimize the sum of
absolute differences at zero offset. This checks registration across
the re-encode. It cannot validate an anatomical mark on its own.

Run `python3 authoring/test_verifier.py` to check the reference answer,
missing output, single errors at every position and malformed predictions.
