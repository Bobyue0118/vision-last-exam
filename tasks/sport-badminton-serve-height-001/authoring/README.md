# Predicting service height calls

## What changed

All nine Denmark clips have been retired. The tiny shuttle in the old
01/07 comparison could shift by more than its apparent height difference
under plausible changes in depth. The replacement uses eight different
rallies from two 2025 BWF men's doubles finals. Each broadcast contains
both outcomes. Chia also appears with both outcomes in one game.

[NOTICE](../NOTICE) identifies the source edits and BWF TV broadcasts.
[clips.csv](clips.csv) uses zero-based inclusive frame indices. The first
score belongs to Kim/Seo in Singapore and Rankireddy/Shetty in Hong Kong.
Use the Bilibili edits for frame numbers. The longer BWF TV recordings
have different time bases.

## Input-only check

Run this from the task root with NumPy and OpenCV. The program reads
only the supplied MP4. It has manually localized windows for the shuttle
and fixed landmarks. It reads neither the source indices nor the key.

```sh
python3 authoring/measure_height.py environment/assets/input.mp4
```

Inspect frames 15, 16 and 17 within each 18-frame clip. Track the white
skirt separately from the fingers and moving strings. The last image
shows the outgoing shuttle. Use the immediately preceding image for
every comparison as specified in the question. With rows increasing
down the screen, subtract the feather row from the reference row.

* **Singapore, 01, 03–06 and 08.** Follow the wordmark across the change in zoom.
  Use the bottom of the last G on the red LI-NING panel to extend the
  baseline horizontally towards the shuttle. Locate the first two
  consecutive rows with a run of three pale pixels at the top of the
  skirt. On 06 the hand overlaps the shuttle, so follow the pale patch
  beside the shirt from F105 to F106. On 04 it sits clear of the lettering.
  Their opposite signs give a same-server comparison. The closer views
  in 01 and 05 show the same split.
* **Hong Kong, 02 and 07.** Read the red backrest top and the bright
  horizontal seam at the seat. Locate the biggest pale patch around
  the shuttle. Its top clears the backrest by 64 of 151 pixels in 02
  and 159 of 156 in 07. Half a backrest above the top falls between
  these groups. In 07 the faint motion trail above the main patch can
  only increase the estimated clearance.

These are retrospective comparisons specific to these views. They
were chosen after inspecting the source recordings. The question
specifies the timing convention. It supplies no landmarks or class counts.
Positive gaps predict a height call here. Negative gaps predict continued
play. The independent recordings below establish which calls took place.

| Clip | Frame | Tip row | Reference row | Gap (px) | Sweep (px) | Prediction |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 01 | 16 | 200 | 188 | −12 | −15 to −11 | no_call |
| 02 | 34 | 178 | 166.5 | −11.5 | −12.5 to −7.5 | no_call |
| 03 | 52 | 220 | 211 | −9 | −18 to −7 | no_call |
| 04 | 70 | 274 | 266 | −8 | −10 to −7 | no_call |
| 05 | 88 | 160 | 173 | +13 | +4 to +16 | high |
| 06 | 106 | 208 | 215 | +7 | +3 to +11 | high |
| 07 | 124 | 115 | 196 | +81 | +77 to +101 | high |
| 08 | 142 | 236 | 227 | −9 | −14 to −9 | no_call |

For a zoom check, divide the nominal Singapore gaps by the pixel height
of the G in the same frame (the script prints this as scale). In clip
order 01, 03, 04, 05, 06, 08 this gives −0.25, −0.56, −0.30, +0.27,
+0.47 and −0.60 letter heights. Compare magnitudes and signs within that
view only. The Hong Kong scale is the backrest height in pixels.

### Uncertainty and limits

For each clip the script crosses five brightness and five color
settings for the shuttle with five reference settings. On 03 the
strictest color limit loses the faint feather patch for four brightness
values. This leaves 105 valid comparisons for 03 and 125 each elsewhere.
None changes sign. The smallest distance from zero is 3 px in 06.
Allowing another pixel in opposite directions on *both* localized
rows would reduce that worst margin to 1 px. The sweep tests feature
localization with fixed regions. It is not a physical confidence interval.

One 30 fps period is 33.3 ms. Moving the sampling point a frame earlier
can change the sign. For instance, in 05 the feather proxy moves from
row 187 at F87 to 160 at F88, while the baseline moves from 171 to 173.
This is why the task states the sampling convention. The final sample
is used to establish departure, never as the contact height. The video
retains source repeats and motion blur. On 03 and 08 the first visible
turn of the cork into flight is the outgoing image. The racket and
shuttle still overlap in projection. Do not wait for an empty pixel gap
between their silhouettes.

The bench and board help compare projections within a broadcast. They
are at different depths from the shuttle. Neither the precise contact
instant nor the service judge's line of sight can be recovered in 3D.
The selected examples matter. This method cannot establish an
absolute 1.15 m boundary or predict an arbitrary official's decision.

## Independent ground truth

The labels come from the full broadcasts. Follow the seated service
judge at screen left in Singapore and screen right in Hong Kong after
the camera cuts back to the wide view. On a height fault the judge holds
a forearm horizontally across the chest. See the BWF
[Instructions to Technical Officials](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/Section%204.1.1%20-%20Instructions%20to%20Technical%20Officials%20%28ITTO%29%20-1.pdf#page=36).
Use the check frame and the surrounding sequence to verify the actual
signal on 05, 06 and 07. On 01–04 and 08 the receiver returns the
serve and play continues without a height signal. A stopped rally or a
score change alone does not identify the fault.

Each segment runs from preparation through the first sampled outgoing
image. No audio, later flight, judge response or replay is included.
All segments use identical broadcast graphic masks and sequential IDs.
Only the MP4 is copied into the solver container.

## Rebuild

Use the original 852×480 AVC video-only renditions at 30 fps. Name each
file in SOURCE_FOLDER after its Bilibili ID with the .mp4 suffix. The
authoring environment used Python 3.11, NumPy 1.26.4, OpenCV 4.10.0 and
FFmpeg 4.4.2 with libx264. SHA-256 values follow.

```text
1cb1c4049a46d62c5dc35d18773622d8636245dea8f4d2c6bde9f6722e73bb93  BV1aygkzUEUZ.mp4
f35c638222a758c475491e675ab94dc630bab6705260b8dd30fd6103f5d04995  BV1LzpFzKE7D.mp4
33f7b71227ce1fa87148522d2bee6138a9b6cd70875be02cce43e3070d2e0210  input.mp4
```

```sh
python3 authoring/rebuild.py SOURCE_FOLDER rebuilt.mp4
cmp rebuilt.mp4 environment/assets/input.mp4
python3 authoring/test_verifier.py
```
