# Offline checks on the replacement serves

GPT-6.3 Astra, xhigh effort. Each run used a fresh ephemeral Codex CLI
session with web search disabled and a read-only shell sandbox without
network access. Only the task text and, in visual trials, the silent
MP4 were provided. The model could use local tools to inspect frames.
No key, source footage, official response, prior answers or feedback
was provided. The stills run additionally attached the eight penultimate
frames decoded from the same video at native size without annotations.

The harness mapped /workspace to the working directory and saved
the final JSON as answer.json. It ran tests/test.sh unchanged. All
reported responses had valid format. H means high and N means no_call.

## Submitted wording

- Input SHA-256 `33f7b71227ce1fa87148522d2bee6138a9b6cd70875be02cce43e3070d2e0210`
- Prompt SHA-256 `05ac610cfae1abd94836cb16a1eaec8725d2fcbb354db798617efc710ea45d8d`

| Input | Matched | Reward | Missed clips | Predictions in order |
| --- | ---: | ---: | --- | --- |
| Video 1 | 7/8 | 0 | 04 | N, N, N, H, H, H, H, N |
| Video 2 | 7/8 | 0 | 04 | N, N, N, H, H, H, H, N |
| Video 3 | 7/8 | 0 | 01 | H, N, N, N, H, H, H, N |
| Video + stills | 8/8 | 1 | — | N, N, N, N, H, H, H, N |
| Prompt only | 3/8 | 0 | 02, 03, 06, 07, 08 | N, H, H, N, H, N, N, H |

All three returned valid JSON for reward 0. Runs 1 and 2 falsely called 04, and run 3 falsely called 01. Their feather tips are 8 and 12 px below the board lettering. In 05 the tip reaches 13 px above it. The returns and continued play at source F11844 and F16345 confirm the false positives. The errors are consistent with locating the moving feather edge or mapping its projection to a call. The answers alone cannot distinguish those causes.

These are individual trials. The exact-match rule gives zero for any
error. A uniformly random vector has a 1/256 chance of passing.
The verifier rejects both constant answers, each single-label change
and malformed responses.

## Development control on the same video

An earlier wording explicitly told the solver to form two apparent
height groups within each broadcast, use board or seat references
to adjust for zoom, and assign the higher group to the calls. It
provided no counts. The final wording gives the official threshold and a timing reference.
It leaves the choice and interpretation of visual landmarks to the solver.

| Input | Matched | Reward | Missed clips | Predictions in order |
| --- | ---: | ---: | --- | --- |
| Video 1 | 8/8 | 1 | — | N, N, N, N, H, H, H, N |
| Video 2 | 8/8 | 1 | — | N, N, N, N, H, H, H, N |
| Video 3 | 8/8 | 1 | — | N, N, N, N, H, H, H, N |
| Video + stills | 8/8 | 1 | — | N, N, N, N, H, H, H, N |
| Prompt only | 5/8 | 0 | 01, 04, 05 | H, N, N, H, N, H, H, N |

A six-serve pilot also passed all three video trials with that guidance.
Its smaller set did not include the two new close views numbered 03
and 08 here. No Denmark score is used to evaluate this revision.
