Watch `/workspace/input.mp4`. For each clip, predict whether the indicated player will complete a **double-action feint** on the incoming shuttle.

The video contains 10 silent clips of women's singles, each 1.00 seconds long (30 frames at 30 fps). The header gives the clip number and the player to judge. **NEAR** is on the camera side of the net and **FAR** is on the opposite side. Each clip stops just before that player's next racket contact. The broadcast includes replay footage, so playback speed may vary.

Use these two labels for the upcoming stroke.

- `"feint"` — The player presents the racket for an apparent early hit, checks or withdraws it as the shuttle continues to fall, then makes a distinct late tap or flick. There is only one contact.
- `"direct"` — The racket moves through a single continuous reach or swing into contact. A soft block, a change of direction on the return or a wrong-footed opponent alone does not qualify as a feint.

Judge the stroke mechanics. You do not need to infer the player's private intention or decide whether the opponent was fooled.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 10 lowercase strings, each `"feint"` or `"direct"`, in clip order starting with clip 01. No extra or duplicate keys are allowed. All 10 decisions must be correct for credit.
