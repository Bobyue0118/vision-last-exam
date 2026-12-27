# Blind evaluation

GPT-6.3 Astra at `xhigh` effort ran in an ephemeral Codex CLI session.
Shell commands ran in a read-only sandbox with network access disabled.
Web search was disabled. The prompt also prohibited external sources,
other models and delegation. The solver received the English task and
the silent video, with no source, class counts, uncut rally, answer key
or feedback. It could inspect frames and measure motion with local tools.

The harness mapped /workspace to the working directory and requested
the JSON in the final response. It saved that response as answer.json
and invoked the submitted tests/test.sh unchanged.

- Video SHA-256 `d2a6392a08f4e8ac42749331e02a3823c2d15b43cf70dc812f313fe49ca214c6`
- Task prompt SHA-256 `b437b2b83842b0a7b8faada9bd4cd2294636387d890cc71d4ad34f2c9ad52760`
- Valid JSON, 18/22 correct, reward 0.
- Missed clips — 07, 17, 20, 21.

```json
{"predictions":["clear","clear","smash","clear","smash","clear","smash","smash","clear","clear","smash","smash","clear","smash","clear","smash","smash","clear","smash","clear","clear","smash"]}
```

| Clip | Prediction | Recorded | Evidence after the cutoff |
| --- | --- | --- | --- |
| 07 | smash | clear | F49138 · A vertical takeoff in the right corner resembles the attack at 33327. The shuttle travels high across the net toward the opposite left rear. Lee retreats and jumps to intercept it overhead before it can reach the baseline. |
| 17 | smash | clear | F21145 · Momota jumps laterally on the left. The shuttle continues overhead down the left channel, forcing Ginting from midcourt into the near left rear. |
| 20 | clear | smash | F11517 · A compact jump and steep overhead acceleration send the shuttle directly at Ginting's right side. He splits and reaches down in deep lateral defence within thirteen frames. |
| 21 | clear | smash | F45120 · The far player jumps sideways in the back corner. The shuttle shoots diagonally down to screen left. The near player lunges and stretches his racket to floor level within half a second. |

On the final 22-rally set, the sheet-assisted pass called the sideways
attack in 03 a clear and the vertical jumping clear in 07 a smash. These
were the two added rallies. Both results are consistent with relying
too much on the jump and misreading the final swing. In 03 the footage
shows Ginting lunging low to his right, with the shuttle reaching the
sideline. In 07 the shuttle stays high over the net and Lee retreats
for an airborne overhead interception. Neither continuation was shown.

The post-cut frames in the table refer to the full source recordings.
The distinction depends on the final rotation and racket path before
contact. Both shots can use a short lateral takeoff, so jump size alone
cannot separate the two trajectories. See [README.md](README.md) for
paired comparisons and the timing limits of the 25 and 30 fps sources.

## Checks against alternate presentations

The first 16-rally pilot had three perfect video runs (one on the early
Denmark crop, two with the higher crop). This motivated adding matched
strokes in the same corners and checking a larger set of distinct rallies.

Separate 20-rally pilot results — video 20/20, sheets 20/20.

A separate 22-rally pilot with two extra lateral attacks scored 19/22.

In the sheet-assisted trial the model also received a lossless rendering
of every frame, including the number strip, in order. For each clip put
the first half of the decoded images in the top row (round up), then
the rest below. Use a blank final cell for odd lengths. Save as PNG
at native resolution with no other change. This supplies the same visual
information in a second layout. The video and local tools remain available.

Video and frame sheets — 20/22, reward 0.

```json
{"predictions":["clear","clear","clear","clear","smash","clear","smash","smash","clear","clear","smash","smash","clear","smash","clear","smash","clear","clear","smash","smash","smash","smash"]}
```

## Prompt-only control

In a separate session the model had no video and could use no tools.
The response was valid, matched 12/22 and earned reward 0.

```json
{"predictions":["smash","clear","smash","smash","clear","clear","smash","clear","smash","clear","smash","smash","clear","smash","clear","clear","smash","clear","smash","clear","clear","smash"]}
```

A uniformly random binary vector passes with probability 1/4194304.
The verifier also rejects both constant predictions and every single
label change to the reference. No partial credit is awarded.
