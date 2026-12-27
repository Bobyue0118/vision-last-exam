Watch the indicated player in each of the ten silent clips in `/workspace/input.mp4`. Is the player setting up a **double-action net feint** or playing a direct return?

Each clip has 30 frames at 30 fps. The header shows the clip number and the player to judge. NEAR means on the camera side of the net and FAR means on the opposite side. Judge the indicated player's last stroke in the clip. Each clip ends as the shuttle leaves the racket. Some sequences are broadcast replays, so use the order of events rather than elapsed time.

- `feint` means the racket is presented for an early net touch, then held back or withdrawn as the shuttle drops. A distinct late tap or flick releases the shuttle after that interruption. Count the check and release as two actions with only one contact.
- `direct` covers the other returns. A continuous reach or swing into contact, a single soft block or a crosscourt stroke with an ordinary follow-through does not qualify. A high starting racket or a wrong-footed opponent alone is insufficient.

Judge the preparation and release, without using the outcome of the rally. You do not need to infer the player's thoughts.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 10 lowercase strings, each `"feint"` or `"direct"`, in clip order starting with clip 01. No extra or duplicate keys are allowed. All 10 decisions must be correct for credit.
