# Checking the replacement strokes from the input alone

The previous clips 03 and 07 ended with the shuttle still descending
toward a blurred racket. The final exposures did not reliably show how
the swing met the shuttle. Both rallies have been replaced. All frame
numbers below refer to the revised MP4, counting from zero, with the
36-pixel number strip included in the coordinates.

Run from the task root with OpenCV and NumPy. The optional last argument
saves a sheet of the six excerpts from this camera, with a marked copy
of each final frame on the right. The script reads only the solver MP4.

```sh
python3 authoring/measure_contact.py environment/assets/input.mp4 audit.png
```

## What changes through the swing

- **03, frames 16–20.** In 19 the elbow leads with the forearm folded
  back. In 20 the arm has straightened above a narrow base and the
  racket head meets the white spot just to the left of the hips. The
  shoulder turns under a nearly upright racket. Compare the same
  player in **10, frames 55–59**. There the racket continues out to
  the right as the legs split and the contact is well outside the hips.
  The compact overhead acceleration in 03 favours a smash. The extended
  lifting sweep in 10 favours a clear.
- **07, frames 41–44.** Frames 42 and 43 repeat a pose. In 44 the
  racket extends diagonally up and right from the raised arm. The head
  of the racket is visible beside the bright shuttle. The lateral reach
  and opening legs resemble **06, frames 37–40**, also a clear. In
  **16, frames 97–101**, the same player turns through a tighter base,
  with the final streak running down and left. The arm angles for 07
  and 16 overlap under perturbation, so check the reach and leg span
  together with the streak.
- **08 versus 10** controls for player, court side and camera. Both start
  on the right. The racket comes up much closer to the body in 08 and the
  legs stay closer together. Corner alone cannot explain the contrast.

## Measurements

The cyan segment joins the raised arm at image row 122 to the bright
spot at the strike. Tilt is its unsigned angle from image vertical.
The horizontal yellow segment measures how far the spot is from the
middle of the waist band at row 162. Leg span is the outside width of
the lower body at row 182. Distances are in pixels.

| Clip | Frame | Spot (x, y) | Arm tilt | Horizontal reach | Reach range | Leg span |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 03 | 20 | 144.2, 74.6 | 16.2° | 13.3 | 13.2–13.9 | 26 |
| 10 | 59 | 312.2, 81.9 | 34.6° | 36.7 | 35.8–37.6 | 56 |
| 07 | 44 | 312.4, 87.1 | 40.6° | 43.4 | 40.1–44.4 | 39 |
| 16 | 101 | 132.8, 95.8 | 35.5° | 27.2 | 26.3–29.4 | 24 |
| 06 | 40 | 316.6, 98.5 | 52.0° | 55.1 | 48.3–56.1 | 38 |
| 08 | 48 | 307.0, 77.5 | 13.3° | 17.5 | 15.4–21.0 | 28 |

For the two replacements, also follow the racket itself. At row 104
the grip or lower shaft is at x = 150.5 in 03 and 295.0 in 07.
The line from that point to the spot tilts **12.1°** in 03 and
**45.8°** in 07. Moving each x coordinate and the spot's y coordinate
independently by up to two pixels gives 4.2–20.6° and 35.3–55.1°.
This measures the projected direction of the racket toward the shuttle.
The string-bed normal and the three-dimensional launch angle remain
unobserved.

The script subtracts a frame where the player is in the other corner.
It takes the uppermost bright component of at least four pixels in
rows 50–101, then checks the arm and waist against the static background.
Use the unmarked sequence to verify that the component follows the
incoming shuttle into the racket region. In 16 the spot is a streak.
The reach ranges cover 60 combinations of brightness threshold,
foreground threshold and waist row. They describe sensitivity to pixel
selection only. These are paired comparisons in one camera view. They
do not establish a universal cutoff for other players or recover exact
contact time. The later flight is used separately to verify the labels.
