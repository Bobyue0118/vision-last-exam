# Blind evaluation

One independent run of GPT-6.3 Astra at `xhigh` reasoning effort in Codex CLI.
The read-only solver sandbox had web search disabled and no network access
for commands. Only the English prompt and final MP4 were supplied as task
inputs. The prompt mapped /workspace to the working directory and requested
the JSON in the final message. Local frame extraction and motion analysis
were allowed. No reference, match list or source URL was supplied. The
returned JSON was saved as answer.json and scored by tests/test.sh.

- Video SHA-256 — `284f93f926f904b3faf9c0c2a9b3cbe125d0674f7c9b53ab62b0a6df5a1cc207`
- Format valid, 6/10 correct, reward 0.
- Missed clips — 05, 06, 07, 10.

```json
{"predictions":["feint","feint","direct","direct","feint","feint","direct","direct","feint","direct"]}
```

The run marked the two single downward blocks in 05 and 06 as feints and
missed the checks in 07 and 10. These errors concern the timing of the
racket relative to the falling shuttle. All ten entries were present and
valid. See the source-frame intervals in clips.csv to inspect each case.

Both constant predictions score zero. Uniform independent guesses have a
1/1024 chance of matching all ten labels. This is a local blind run,
separate from the official Harbor evaluation.
