Which face of the toss coin is up after each of the nine pre-match badminton tosses in `/workspace/input.mp4`?

For each numbered clip, report the upper face resting on the umpire's palm after the catch. Use these labels for this task:

- `"heads"` means the red background with a light, gold-coloured emblem.
- `"tails"` means the black background with a red emblem.

The metallic rim and lettering can reflect the lights. The background is the area inside the rim around the emblem. Each clip ends during the first presentation of the result, before the longer view. The silent video plays 54 consecutive source frames per clip at 25 fps. There are no intervening frames.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 9 lowercase strings, each `"heads"` or `"tails"`, in clip order from 01 to 09. Extra or duplicate keys are invalid. All nine labels must be correct for credit.
