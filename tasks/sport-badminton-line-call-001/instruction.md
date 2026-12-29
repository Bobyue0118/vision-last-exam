# Restore ten badminton line reviews

A replay buffer lost the rally IDs, times and crop origins of its boundary
views. Reconstruct the end of each rally and judge first floor contact.

Use only the silent 616 × 442 video `/workspace/input.mp4` at 30 fps.
Count decoded frames in presentation order from zero.

- Frames 0 through 419 contain ten lead-ins in rally order, 42 frames each.
  The header gives the rally number and whether the match is singles or doubles.
- Frames 420 through 519 hold 100 shuffled boundary views. Number them 1
  through 100, so view 1 is video frame 420. In each frame only the upper
  left 224 × 224 pixels contain the view. The rest is black padding.
- Each rally contributes ten distinct samples from the same broadcast camera
  immediately following its lead-in. The samples come from the last twelve
  source frames through the first visible landing. Repeated exposures are
  suppressed and spacing can vary. Each sample is an upright native-scale
  crop with a changing origin near the relevant sideline or baseline. Several
  rallies share the same court. The shuttle can be occluded or outside a crop
  during the approach. The last sample in each recovered sequence shows the
  landing. No subsequent bounce or result is shown.

All final shots are rally shots. Use the inner sideline for singles, the outer
sideline for doubles and the back boundary in both. A shuttle touching the
applicable line is `"in"`. A landing entirely outside is `"out"`.

Work offline. Write `/workspace/answer.json` as a UTF-8 JSON object with a
single key `"replays"`. Its value must be an array of ten objects in lead-in
order, each with exactly these keys:

- `"frames"` is an array of ten integer view numbers in chronological order.
  Use every number from 1 through 100 exactly once across the ten arrays.
- `"call"` is the lowercase string `"in"` or `"out"`.

Duplicate keys, extra fields, floats and booleans are invalid. Reward is 1
only for all 100 placements and all ten calls correct, otherwise 0.
