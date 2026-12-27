Predict whether the service judge called each serve **too high** in `/workspace/input.mp4`.

The silent video contains 9 numbered doubles serves from the far court. Each segment contains 18 consecutive frames at 30 fps, from preparation through the first sampled image of the shuttle leaving the racket. The judge's response and the rest of the rally are withheld.

At the instant of contact the entire shuttle must be below 1.15 m above the court. Estimate the height of the top of the shuttle at impact. The net tape is about 1.52 m high at centre and 1.55 m at the posts. Allow for perspective and the server's depth in the court.

- `"high"` means the service judge signalled a service height fault.
- `"no_call"` means there was no such call and play continued.

Predict the recorded decision, including on close serves. A high flight after contact does not by itself indicate a service fault.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 9 lowercase strings, each `"high"` or `"no_call"`, in clip order starting with 01. Extra or duplicate keys are invalid. All 9 decisions must be correct for credit.
