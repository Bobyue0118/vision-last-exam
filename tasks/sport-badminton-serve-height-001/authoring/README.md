# Auditing service height calls

## Source and target

The source is one broadcast edit of the 2022 Denmark Open mixed doubles
round of 16. See [NOTICE](../NOTICE) for the Bilibili source and the BWF
TV match. [clips.csv](clips.csv) numbers decoded frames from zero, including
both endpoints. The game score lists Zheng/Huang first. The frame numbers
refer to the Bilibili edit, not the longer BWF TV recording.

The label records a call made in this match. The BWF
[Instructions to Technical Officials](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/Section%204.1.1%20-%20Instructions%20to%20Technical%20Officials%20%28ITTO%29%20-1.pdf#page=36)
illustrate the service judge's height signal. The relevant limit is the
height of the entire shuttle at first contact, including the feather tips.

Both servers appear with and without a call. Keep the five called
serves with an unobstructed far-end view and four uncalled serves by
the same pair from that end. Exclude the four calls at the near end
where the server's back obscures the strike. Shuffle before numbering.

## Checking the decisions in the full recording

Locate the seated official on the right of the net, in original pixels
x = 671–730 and y = 185–246. Step from the last input frame through
`check`. On a height call the judge lifts the far arm from its resting
position and holds a level forearm across the chest. The other arm remains
low. In the side view the raised hand is foreshortened. Check both
the movement and the held position. In each negative the hand stays down,
a return is played and the exchange continues. A stopped point or an
editor's caption alone cannot establish the reason for a fault.

The input is a fixed crop from (218,75), 416 by 204, with a 36-pixel
number strip. It excludes the judge, score, side display, audio and all
subsequent action. All clips end on the first identifiable outgoing image,
with the contact transition sampled at 30 fps. The source contains some
repeated images. No frames have been interpolated.

## Viewing the launch

In the input, start with a window x = 163–252, y = 99–170. Compare
frames 18n−4 through 18n−1 for one-based clip n. Follow the pale feathers
and the forward stroke separately. Use the top edge immediately before
separation. The cork alone would underestimate the height. Compare with
the net and floor lines after allowing for the server's depth. A front
foot near the short service line and a stance farther back give different
projected heights for the same physical limit.

- Compare 01, 07 and 09. Zheng serves on the same diagonal. Look for the
  first white spot against his red shirt and the change in racket height
  under the holding hand. In 09 the shuttle rises immediately above the
  lower shirt region. In 07 it starts down across the shirt.
- Compare 02, 05 and 06. Huang serves with her partner behind her. Track
  the feathers just above the tape against the lower edge of the shirt.
  In the full recording 06 draws a height signal. The other two continue.
- Compare 03 and 08 on the other diagonal. The shuttle briefly overlaps
  pale court markings. Difference adjacent frames against the static
  lines before comparing the heights. In 04 the overlap with a white
  stripe is also appreciable. Inspect the racket's approach across
  successive frames rather than thresholding one bright patch.

The actual signals provide a unique **recorded** answer for each rally.
The broadcast is a single uncalibrated view. Millimetre margins and the
judge's own sight line cannot be recovered exactly. The task tests
prediction of a recorded decision under that uncertainty. A rule-based
height estimate alone cannot guarantee every call.

## Rebuild

Use the original 852×480 AVC video-only rendition at 30 fps. Its SHA-256 is
`4ae04cdb59e38d3697fb07ef4b182c0f80b727d95224aed20dcb17c49f5a21d8`.
The output video SHA-256 in the build environment is
`3a60ed02f6446c3307248463b05f24502535f364b512f579e760da8afe8c3e08`.
Run from the task root with Python 3.11, OpenCV 4.10.0, NumPy 1.26.4
and FFmpeg 4.4.2 with libx264. The source folder contains
`BV1vBt9zPEad.mp4`.

```sh
python3 authoring/rebuild.py SOURCE_FOLDER rebuilt.mp4
sha256sum rebuilt.mp4 environment/assets/input.mp4
python3 authoring/test_verifier.py
```
