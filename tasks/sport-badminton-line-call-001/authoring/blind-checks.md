# Blind evaluation of the 100-view replay

Two independent GPT-6 (Codex) sessions received only the new instruction
and MP4. Both used local shell tools, Python, NumPy, OpenCV and image
inspection. Both reported no web searches, network use, external data or
grader feedback. These were fresh local sessions in separate directories
without verified process-level air gaps. Both submissions were locked
before their respective grading. They happened to be byte-identical.

| Trial | Correct placements | Correct calls | Complete replays | Reward |
| --- | ---: | ---: | ---: | ---: |
| A | 100/100 | 9/10 | 9/10 | 0 |
| B | 100/100 | 9/10 | 9/10 | 0 |

The [locked submission](blind-answer.json) can be replayed for either run.
Run from the task directory with a fresh temporary directory.

```sh
ws=$(mktemp -d)
cp authoring/blind-answer.json "$ws/answer.json"
VLE_WORKSPACE_DIR="$ws" VLE_LOG_DIR="$ws" bash tests/test.sh
```

SHA-256 digests for both trials

```text
e7dfa44628939f5f6320fe084a8a201661a0d4dade987a0a3c077a7a51cebbc4  input.mp4
cc297b77ee29e69102428d060f00c448346c97e9676f6f20a57d885dba813e88  instruction.md
7de6f1b4a865521e72f162afe3757d9742d95764f685523201cf447663d4ae5d  blind-answer.json
```

A registered the crops to lead-in medians, followed positive brightness
residuals and used player and racket motion through gaps. B registered
high-pass image features and compared clipped colour differences. B's
separate shortest-path check disagreed with the observed flight on 09,
where B retained the motion-based order. Both reconstructed every view.

Both called 05 out. On terminal view 92 the brightest moving region is
centred near (139, 315) after registration. Both readers placed the centre
outside the inner stripe. A centre-only decision misses the leading edge.
At (141, 315) the grayscale intensity rises from 203 in the lead-in median
to 225 in the terminal view, where the moving patch reaches the paint.
The corresponding check frame of the official review is 1618 in the
original broadcast. Compression and blur limit the precision of this
comparison. The residual alone cannot prove a physical contact margin.

The revised task defeats the tested appearance-path controls on timing.
Both full model errors concern the same old ruling. These trials provide
no evidence of a new model failure on chronology. The [control sweep](README.md)
was run on all ten retained rallies, with no filtering by model success.

A development pilot retained five fixed-position boundary crops per
rally. Two separate GPT-6 (Codex) runs placed all 50 and each missed only
the call on 05. A full-frame shuffling pilot also left all ten terminal
views recoverable by simple nearest-image matching at several scales.
Neither pilot contributes to the table above.

## Original endpoint-only task, superseded

The remainder describes the [previous cut](https://github.com/Bobyue0118/vision-last-exam/tree/9cf2cd3c4d0f5d4e15cd1b636e6e6b7d5ce46147/tasks/sport-badminton-line-call-001).
The old schema and absolute MP4 frame numbers apply only to that revision.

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
