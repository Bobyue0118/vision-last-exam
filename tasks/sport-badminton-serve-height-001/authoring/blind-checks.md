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

- Video SHA-256 `3a60ed02f6446c3307248463b05f24502535f364b512f579e760da8afe8c3e08`
- Task prompt SHA-256 `1c5f1325750438fb3b5b56f1068ea77d433f80474235503bd7d4eb37f9878374`
- Valid JSON, 5/9 correct, reward 0.
- Missed clips — 01, 02, 06, 09.

```json
{"predictions":["no_call","high","high","high","no_call","no_call","no_call","no_call","no_call"]}
```

| Clip | Prediction | Recorded | Evidence after the cutoff |
| --- | --- | --- | --- |
| 01 | no_call | high | F6291 · The service judge raises and holds a forearm at chest level. |
| 02 | high | no_call | F8448 · No height signal. The serve is returned and play continues. |
| 06 | no_call | high | F2778 · The service judge raises and holds a forearm at chest level. |
| 09 | no_call | high | F13065 · The service judge raises and holds a forearm at chest level. |

The prediction reverses 02 and 06 for the same server in the same view.
In 02 a return is played without a height signal. In 06 the judge holds
the height gesture. The model also misses two called serves by the other
server. The errors concern the small vertical differences at contact and
the uncertainty of predicting an official's decision from one camera.
The trial cannot separate those two effects.

## Prompt-only control

In a separate session the model had no video and could use no tools.
The response was valid, matched 2/9 and earned reward 0.

```json
{"predictions":["no_call","high","no_call","no_call","high","no_call","high","no_call","high"]}
```

A uniformly random binary vector passes with probability 1/512.
The verifier also rejects both constant predictions and every single
label change to the reference. No partial credit is awarded.
