# Blind evaluation of the revised video

Both video runs used the same English instruction and MP4 with GPT-6.3
Astra at `xhigh` in separate read-only Codex CLI sessions. Web search and
network access for solver commands were disabled. The harness mapped
`/workspace` to the working directory and collected the final JSON as
`answer.json`. Local frame extraction was allowed. The solver received
no reference, annotations, source links, match names or other task data.
The second session also read local video-tool instructions. Neither run
called another model. The predictions played no role in assigning labels.

Input SHA-256 — `268f78217667a6003216b2e3b403c59efbca3611c71af7758664a7d00eb5c8f6`

| Input | Valid JSON | Correct | Missed clips | Reward |
| --- | --- | ---: | --- | ---: |
| Video, run 1 | Yes | 9/10 | 10 | 0 |
| Video, run 2 | Yes | 10/10 | None | 1 |
| Prompt only | Yes | 6/10 | 02, 04, 06, 10 | 0 |

In run 1 the model labeled 10 a continuous return. Compare it with 08
from the same rally. In 10 the backhand is already offered in frames
15–22. The body keeps advancing while the hand checks and the racket
changes pitch into the tap at 23–29. In 08 the hand travels out until
contact. The miss was a stroke classification error, with all ten
predictions present. See the [source audit](README.md) for the replay.

The prompt-only run was instructed to guess without tools or video.
It is a diagnostic and does not count as a video failure. All three
outputs were scored with the task verifier. The grading rule requires
an exact sequence, with a 1/1024 chance under independent uniform guesses.
These local trials do not estimate a population success rate.

## Returned JSON in table order

```json
{"predictions":["feint","feint","direct","direct","direct","direct","feint","direct","feint","direct"]}
```

```json
{"predictions":["feint","feint","direct","direct","direct","direct","feint","direct","feint","feint"]}
```

```json
{"predictions":["feint","direct","direct","feint","direct","feint","feint","direct","feint","direct"]}
```
