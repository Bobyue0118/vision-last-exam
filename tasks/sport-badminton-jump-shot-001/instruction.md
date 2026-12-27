Classify the rear-court overhead jump in each numbered clip of `/workspace/input.mp4` as a **smash** or an **attacking clear**.

There are 22 silent singles clips of the far-court hitter in playback order. Each starts at takeoff and ends at the frame closest to racket contact, before a separate flight frame. Track the airborne player's trunk, hitting shoulder, forearm and racket face through the strike.

- `"smash"` means a forceful attack on a downward path into the opposite court.
- `"clear"` means an attacking clear, a fast, shallow rising shot over the opponent toward the rear court.

The selection excludes drops, flat drives and high defensive clears. Classify the stroke actually played, regardless of the point winner.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 22 lowercase strings, each `"smash"` or `"clear"`, in clip order starting with 01. Extra or duplicate keys are invalid. All 22 decisions must be correct for credit.
