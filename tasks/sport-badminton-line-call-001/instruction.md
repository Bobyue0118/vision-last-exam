Watch the final shot of each rally in `/workspace/input.mp4`. Decide whether the shuttle landed **in** or **out**. Each clip stops at the first landing.

The silent video contains 10 consecutive clips, numbered in playback order. Each lasts 1.80 seconds (54 frames at 30 fps). The header identifies singles or doubles. The last shot in every clip is a rally shot, so the back boundary is the baseline in both formats. Use the inner sideline for singles and the outer sideline for doubles.

Judge **first floor contact**. A shuttle touching the applicable boundary line is `"in"`. A shuttle landing entirely outside is `"out"`. Ignore any later bounce or slide.

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"predictions"`. Its value must be an array of exactly 10 lowercase strings, each `"in"` or `"out"`, in clip order starting with clip 01. No extra or duplicate keys are allowed. All 10 decisions must be correct for credit.
