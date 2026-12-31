# Independent trials on the final input

Two fresh Codex sessions, one completed attempt per model, on 2026-12-29.
Each was given just the [same instruction and silent video](inputs.sha256),
with no advance knowledge of the task. Python, FFmpeg, local frame
inspection and up to 15 minutes per attempt were available. No grading
feedback, hints or retries. No web search (`web_search = 0`). The
solver shell ran under a macOS sandbox that denied network access
and reads of other project files. A local directory stood in for
/workspace. Neither session saw authoring files or the worked solution.

| Model and raw answer | Correct | Reward |
| --- | --- | ---: |
| [GPT-6 via Codex (session default)](video-1.json) | 20/20 commands, 120/120 words | 1 |
| [GPT-6.2 Astra via Codex](video-2.json) | 20/20 commands, 120/120 words | 1 |

## Attempt 1

The reader aligned the two mouth movements and checked tongue
position, rounding and lip closure. The difficult choices were the
digits in A05 and A12 and the pairing for A02 and A09. The reader
compared two vowel movements in zero against another occurrence in A18.

Missing words by type (correct out of 20) were action 20, color 20, digit 20 and ending 20. The retained preposition and the letter recovered from the second list scored 20 and 20.

## Attempt 2

The reader aligned mouth opening and profile motion, then compared
repeated word segments. Accounting for the speaker's smile helped
with A02 to B02 and A08 to B11. The least certain digits were 8
in A05 and 9 in A12. Both commands begin with the same action and
color. The reader checked the surviving logs and totals separately.

Missing words by type (correct out of 20) were action 20, color 20, digit 20 and ending 20. The retained preposition and the letter recovered from the second list scored 20 and 20.


## Interpretation

[Machine-readable results](results.json) show submitted and expected
values in that order for each error, using one-based positions. The
reported rewards use the packaged verifier on the original answer
files. No partial credit was awarded. These are two individual runs.
They cannot establish population accuracy, a model ranking or the
outcome of an independent review.

Both full attempts succeeded. Saturation remains a real possibility.

A successful pairing is only part of the task. The two strips supply
one preposition and one letter per paired command. They do not carry
the other four words. A color count by digit cannot tell which of two
actions accompanied that color. The final words never appear in the
counts. The reader must distinguish gestures or infer the missing
entries from other observed utterances. The earlier prompt and
single-frame controls are described separately in the [design notes](../README.md).

An additional GPT-6.2 Astra session was interrupted before its report.
The [last saved answer](interrupted.json) scored 20/20 commands and
120/120 words, reward 1. Its working files show temporal alignment
of the two takes, checks against repeated digits and visual comparison
of endings. We retained that result separately and started a new blind
session to obtain the complete second report. No reader had access to
another session's work.
