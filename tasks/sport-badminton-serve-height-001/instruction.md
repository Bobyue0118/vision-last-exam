Predict whether the service judge called each serve **too high** in `/workspace/input.mp4`.

The silent video contains eight numbered doubles serves. Each clip contains 18 consecutive frames at 30 fps, from preparation through the first sampled image of the shuttle leaving the racket. The judge's response and the rest of the rally are withheld.

The service judge checks whether the entire shuttle is below 1.15 m above the court when the racket first strikes it. Predict the decision actually made for each serve. The last frame shows the start of departure. Use the preceding frame as the common sample nearest contact. The shuttle and strings can still overlap in projection.

- `"high"` means the judge signalled a service height fault.
- `"no_call"` means there was no such call and play continued.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 8 lowercase strings, each `"high"` or `"no_call"`, in clip order starting with 01. Extra or duplicate keys are invalid. All eight decisions must be correct for credit.
