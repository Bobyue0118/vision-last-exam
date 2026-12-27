# Blind evaluation

One independent run of GPT-6.3 Astra at `xhigh` reasoning effort in Codex CLI.
The read-only solver sandbox had web search disabled and no network access
for commands. Only the English prompt and final MP4 were supplied as task
inputs. The prompt mapped /workspace to the working directory and requested
the JSON in the final message. Local frame extraction and motion analysis
were allowed. No reference, match list or source URL was supplied. The
returned JSON was saved as answer.json and scored by tests/test.sh.

- Video SHA-256 — `9a670a94b3f3ac184070e7f3709231ff429914ee6272a2e0b5336c42068b08e4`
- Format valid, 9/10 correct, reward 0.
- Missed clips — 05.

```json
{"predictions":["out","in","in","out","out","out","in","in","in","out"]}
```

The single mismatch is clip 05, the near left singles sideline. The
prediction puts the shuttle outside. On the final frame the centre of
the bright patch lies on the alley side. Its leading edge reaches the
paint. This is a difficult distinction at broadcast resolution. The
independent official review at source frame 1618 confirms the ruling.

To audit the input, crop x = 106–169, y = 268–333 in frames 264–269 of
the task MP4 (all zero-based, inclusive). The approaching streak narrows.
Compare frame 269 with the background in frames 260–264 to locate the
moving tip beside the static stripe at y = 314–317. The native pixels do
not support estimating a physical clearance in millimetres.

The initial prototype with separate review diagrams was solved 10/10.
This result concerns the final live-only version with six replacement
rallies and a binary question. Both constant predictions score zero.
Independent uniform guesses have a 1/1024 probability of a complete match.
