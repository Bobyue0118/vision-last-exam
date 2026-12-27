# Rear-court jump strokes

## Where to look

Use the far player's takeoff, shoulder rotation and final racket sweep.
Step through distinct exposures, using the rear court lines and boards
as stationary references. Locate the bright shuttle relative to the
racket head and follow the hitting arm through the last sampled sweep.
Compare strokes from the same player in the same camera. A compact
forward turn can direct the strike down, while an extended lifting
sweep can carry it deep. The projected reach depends on the view and
the incoming shuttle. Do not apply a single angle or distance threshold
across players, or classify a stroke from jump height alone.

- Compare 09 with 11 and 22, all on the right of the same yellow-shirted
  player in the same camera view. Check the angle of the shoulder line
  and how far the upper body turns over the front of the jump.
- Compare 08 and 10. Tai takes off in the right corner in both. In 08
  the trunk comes farther across the hitting side. In 10 the racket
  continues up with the rear leg kicking back.
- Compare 21 with 13 and 04. These are short lateral jumps from the same
  end. In 21 a compact stroke still produces a steep crosscourt attack.
- Compare 01 and 19. Lee jumps from the same left corner in both.
  Check whether the elbow is still lifting the racket up and out, or the
  upper arm is already turning into a forward blow. Lin also plays both
  shots from this corner in 15 and 14.

## Why clips 03 and 07 changed

At commit 2733d7f, frames 24–26 of 03 show nearly the same pose. In 07
the shuttle is still coming down through frames 53–55. Comparisons with
18 and 05 exposed the problem. Neither jump height nor the static shoulder
angle identified the shot reliably at those cuts. We retired both rallies
instead of adding the next airborne sample. The source intervals for
the other 20 rallies, label order and scoring are unchanged.

The replacements come from the same Dubai broadcast as 06, 08, 10 and
16. Check 03 (frames 16–20) against 10 for Tai and 07 (41–44) against
16 for Nehwal. In each new example the shuttle meets the visible racket
head in the final exposure. No subsequent flight image is included.
See [contact measurements](contact.md) for the coordinates, parameter
sweep, same-corner comparison and limits of the inference.

## What the uncut rally establishes

See [NOTICE](../NOTICE) and [clips.csv](clips.csv). Each row identifies
one rally. All frame numbers are zero-based and inclusive. The input
spans `start` through `end` and contains source frames `first` through
`last`. For review only, step the original through `check`. The initial
flight and the trajectory toward the other end define the label. In this
sample the smashes descend rapidly to a defensive reach, dive or finish.
Their verification frames are 0.40–0.48 s after the cut. Attacking clears
rise on a shallow arc and travel into the opposite rear court, forcing
a deep reply 0.88–1.24 s after the cut. Check the trajectory as well
as the receiver's action. A low return on its own could also follow a
drop. High defensive arcs, drives and soft drops were excluded.

All six hitters appear in both classes. The selected rallies are
distinct and were shuffled before numbering. Each excerpt starts at
push-off, including small sideways scissor jumps. The cutoff is the
closest available strike image before a distinct outgoing flight frame.
Some broadcasts have repeated images. Contact can fall between two
exposures, so an exact physical impact time or outgoing angle cannot
be recovered in every case. The classification is a prediction of the
recorded stroke, with the complete flight reserved for verifying it.

## Reproduction

Use the 852×480 AVC video-only streams listed below. Decode sequentially
from frame zero. Each frame is used once with a 384×206 crop per view
and a 36-pixel numbering strip. The All England source is 25 fps. The
other three are 30 fps. All play at 30 fps in the task, so the All England
swings play 1.2 times as fast. Both classes occur equally often in that
view. Compare successive positions within the view. The intervals above
use source time. A fixed 140×48 mask covers the scoreboard at the upper
left in the Denmark view. This preserves the highest impact without
exposing the score. No sound, later flight frames or identifying overlays
are included. The environment receives only the MP4. Keep the solver
offline and disable search.

| Video-only source file | SHA-256 |
| --- | --- |
| `BV18p4y1H73D.mp4` | `d919efa1ef73db316b874d9a037523ec6c8c7bbe803d9510ee5d6e9af951cc90` |
| `BV1ATCkzDEVV.mp4` | `c18af6e2ebf5797df62c49d13499c1c2c48e85a04952c8bd7fbea168b4c88355` |
| `BV1RL411Y7Mn.mp4` | `0ccfe4e6e8bc89c07a1f02f78a7b4f0ed7550dd1139d265423756c1ce5b1d9e7` |
| `BV1sGkQz5Eya.mp4` | `b0f71dedc2f6314c0a2de75ac7ea61760ffae5ece6d9435ef237ea39005e0aca` |

Using Python 3.11, OpenCV 4.10.0, NumPy 1.26.4 and FFmpeg 4.4.2 with
libx264, run from the task root with those files in SOURCE_FOLDER.

```sh
python3 authoring/rebuild.py SOURCE_FOLDER rebuilt.mp4
sha256sum rebuilt.mp4 environment/assets/input.mp4
python3 authoring/test_verifier.py
```

The submitted video SHA-256 is
`c076499bdc8f366b12c3d60dc0b65198891eed772086a591d5cd19baafa7b4ec`.
