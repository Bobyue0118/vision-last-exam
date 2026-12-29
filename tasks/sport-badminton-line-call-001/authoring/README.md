# Auditing the replay buffer and first contact

The input uses ten live broadcast cuts. No broadcast replay, review
graphic, outcome text, commentary or subsequent score is included.
Use [clips.csv](clips.csv) for the source, game, score before the point and
a frame-specific check. Numbers are zero-based and both endpoints are included.
Court directions use the broadcast view.

For each numbered lead-in, estimate the painted boundary before the shuttle
arrives. In the recovered sequence follow the leading cork through the last few frames
relative to that edge, using the closing gap to the shadow where visible.
The skirt can extend outside even when the cork clips the line. Use the
inner sideline in singles and the outer sideline in doubles. See [BWF Laws
of Badminton, 1.3 and 13.3.1](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/SECTION%204.1-%20Laws%20of%20Badminton.pdf).

## What changed after review

The earlier cut put every landing at a known final frame. In this version
the ten numbered lead-ins share a single pool of 100 boundary crops, with
their order, rally identifiers and window origins withheld. The task is
to reconstruct a replay log including the ruling. Identifying a landing
alone leaves its preceding observations unassigned. All original rallies
and all original rulings were retained.

The buffer loss and crop offsets are simulated. The camera, subjects and
motions come from the live footage. For each original cut, samples 0–41
are the lead-in. For samples 42–53, retain a candidate when more than 0.2%
of court luma pixels change by more than 15 levels relative to the preceding
sample. Keep the last ten retained candidates. This suppresses near-repeat
exposures before shuffling. Every sequence includes sample 53. No solver
score is used to decide which rallies or exposures to retain.

Seed 34072 draws even offsets inside a fixed court sector, with the near
baseline kept in view. The offsets are independent of the shuttle position
within the sector. The same sector can contain both outcomes. Seed 172031
shuffles the crops. Each entry in [origins.json](origins.json) records
the zero-based cut index, original local frame, x and y of its upper-left
corner. Array entry zero maps to view 1. Each active window is a native
224-pixel square. The output is lossless relative to the archived decoded
YUV420 samples. All 420 lead-in frames and 100 windows, including chroma,
were compared byte for byte. Each buffer frame is an intra frame.

## Recovering the order from the input

Register the crop to each lead-in. An apparent match of court paint alone
can point to another rally on the same court. Align the audience and net
structures as well, and check player posture, motion and the changing
shadow. In particular, 02 and 09 share a near-right area. The defender
enters 02 from the left. In 07 the shuttle drops nearly vertically on the
near left, while 08 traverses it diagonally. In 03 use the descending
trailing leg and racket while the shuttle is difficult to see.

Run `python -B authoring/motion_controls.py` with OpenCV 4.11.0,
NumPy 1.26.4 and SciPy 1.15.3. The control first registers every crop
against each final lead-in image by normalized cross-correlation. A
balanced minimum-cost assignment using those scores recovers 79/100
memberships. At the same locations, using the mean absolute difference
capped at five retrieves all 100 memberships. This is a strong shortcut
for grouping. The key is opened only after prediction.

For each group, intersect the ten registered fields, include the last
lead-in as a fixed start, and minimize the path cost exactly. Use square
resolutions 32, 64, 128 and 224 and cap absolute grayscale differences at
1, 3, 5, 10, 15, 20, 40, 80 and 255. Across these 36 settings, 33 give
98 placements, one gives 94 and two give 88. None gives all 100 even if
the calls are supplied. These are settings of one method on one video.
The original reviewer's code was unavailable for a direct comparison.

**Where the shortest path breaks.** In 09, subtract the lead-in median
after registration. In views 64, 7 and 62 the positive residual near
the descending shuttle peaks at approximately (428, 290), (434, 303)
and (438, 304), in full-frame coordinates. The last two observations
are close in appearance. The unrestricted absolute-difference optimum
puts 62 before 7. This reverses horizontal motion and goes from a compact
spot back to a descending streak. Both blind solvers followed the flight
instead. A tracker that models this cue might also solve it.

## Independent checks

For clips 03–06, the uncut broadcast records an official review. The
`review` column identifies the frame with the final ruling. The other
six rallies are from the [Dubai group match](https://www.bilibili.com/video/BV18p4y1H73D/)
between Saina Nehwal and Tai Tzu Ying. Verify the landing against the
untrimmed continuation and the score progression. Nehwal is listed first
on the scoreboard. The highlights skip some points, so score changes over
multiple rallies alone are insufficient. The end of game two and match
point are also visible in the game results. Both sources include both calls.

The trim ends at the first visible landing. Broadcast samples can repeat,
and the instant of impact can fall between frames. The grader checks view
order and calls, with no physical distance or subframe timing. The marks in clips 05
and 06 are particularly small. Check the moving cork against the stationary
edge across several frames when assessing these cases.

## Reproduction

Place these two 852×480 AVC streams in the same source directory. Check
their SHA-256 digests before applying frame indices to a different encode.

| Stream | CID | Rate | SHA-256 |
| --- | --- | --- | --- |
| [BV15W41187DL.mp4](https://www.bilibili.com/video/BV15W41187DL/) | 28469978 | 30000/1001 | `8406f4f9f26f8826cbfd8d7450814944acf4e92893c35bab3302679c736574ed` |
| [BV18p4y1H73D.mp4](https://www.bilibili.com/video/BV18p4y1H73D/) | 303568229 | 30 | `d919efa1ef73db316b874d9a037523ec6c8c7bbe803d9510ee5d6e9af951cc90` |

The original `authoring/rebuild.py` documents the conversion from those
streams to ten 54-frame live cuts. It removes TV graphics and adds the
number and format above the court. Re-encoding can vary across systems.
To reproduce this revision, use the [archived live cut](https://github.com/Bobyue0118/vision-last-exam/blob/9cf2cd3c4d0f5d4e15cd1b636e6e6b7d5ce46147/tasks/sport-badminton-line-call-001/environment/assets/input.mp4)
as a local file. The repacker checks its digest. The command creates a
new output directory. The container receives only the new MP4.

```sh
python3 authoring/review_buffer.py /path/to/archived.mp4 authoring/clips.csv /tmp/line-replay
cmp /tmp/line-replay/gt.json tests/gt.json
cmp /tmp/line-replay/origins.json authoring/origins.json
cmp /tmp/line-replay/input.mp4 environment/assets/input.mp4
```

The tested encoder was FFmpeg 4.2.2 with libx264. When encoder versions
differ, compare the decoded YUV planes instead of MP4 container bytes.

Run `python3 authoring/test_verifier.py` to check the reference answer,
missing output, swapped observations, source ordering, per-rally call
errors and malformed predictions. See [blind checks](blind-checks.md).
