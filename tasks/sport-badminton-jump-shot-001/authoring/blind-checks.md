# Blind evaluation after replacing 03 and 07

The revised input has 149 frames. Two fresh ephemeral Codex CLI sessions
used GPT-6.3 Astra at `xhigh`, with web search disabled and a read-only
sandbox that blocked shell network access. Local frame analysis was
allowed. No answer, source recording, match list or verifier feedback
was supplied. The harness mapped /workspace to the working directory,
saved each final JSON response as answer.json and scored it with the
same tests/test.sh.

- MP4 SHA-256 `c076499bdc8f366b12c3d60dc0b65198891eed772086a591d5cd19baafa7b4ec`
- Prompt SHA-256 `b437b2b83842b0a7b8faada9bd4cd2294636387d890cc71d4ad34f2c9ad52760`

## Prompt and video

20/22, reward 0. Missed 03, 07.

```json
{"predictions":["clear","clear","clear","clear","smash","clear","smash","smash","clear","clear","smash","smash","clear","smash","clear","smash","clear","clear","smash","smash","smash","smash"]}
```

## Video plus frame sheets

The second session also received one PNG per clip. In playback order
place the first half of the decoded frames (round up) in the upper row
and the rest below. Keep the native pixel size and number strip.
Pad odd lengths with a black cell. Every image comes from the MP4.

22/22, reward 1.

```json
{"predictions":["clear","clear","smash","clear","smash","clear","clear","smash","clear","clear","smash","smash","clear","smash","clear","smash","clear","clear","smash","smash","smash","smash"]}
```

## Interpretation

The video-only run reversed 03 and 07. Both clips contain a repeated pose. Only the final exposure clearly separates Tai’s compact overhead strike from Nehwal’s extended reach. The frame sheets preserve that exposure at full size, and the second run got both right. Both outputs were valid. The two runs alone cannot isolate the effect of presentation.

At 2733d7f the results were 18/22 and 20/22. That video used two different
rallies at 03 and 07. Those scores are historical and do not measure this
revision. Earlier, shorter 16- and 20-clip pilots had perfect runs.

## Prompt-only control

The prompt and ordered answer vector are unchanged. We replayed the
original no-video, no-tool answer against this revision's verifier.

12/22, reward 0. Missed 01, 04, 05, 07, 08, 09, 16, 17, 20, 21.

```json
{"predictions":["smash","clear","smash","smash","clear","clear","smash","clear","smash","clear","smash","smash","clear","smash","clear","clear","smash","clear","smash","clear","clear","smash"]}
```

Uniform independent guesses have a 1 in 4,194,304 chance of matching
all 22 labels. Both constant vectors and each single-label flip score zero.
