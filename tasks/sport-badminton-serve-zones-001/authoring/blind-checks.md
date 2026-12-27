# Blind evaluation of the five-target map

## Visual trial

GPT-6.3 Astra xhigh matched 19/20 targets. The submission was valid and
earned reward 0. All 20 front versus rear choices were correct. The only
error was clip 07, predicted as 5 instead of 1.

The evaluator ran `gpt-6.3-astra` with `model_reasoning_effort="xhigh"`
in an ephemeral Codex session. Local shell commands ran in a read-only
sandbox with network access disabled. Web search was disabled. The only
task materials supplied were the English prompt and silent video. Frame
sampling and local motion analysis were allowed. The harness mapped
`/workspace` to the run directory, requested the JSON in the final
response, saved it as `answer.json` and ran the submitted `tests/test.sh`.
The model received no continuation, target counts or verifier feedback.

- Video SHA-256 `a9c64dc5cec6cb7c2285c7385521b054844f4dac0155fe59c4fb68e95544c520`
- Trial prompt SHA-256 `536a1c04ec2591ee5ce70c20ea23b1a2192648e953b504aa1ee672ea5d5f34dc`

```json
{"zones":[4,4,1,4,1,1,5,1,4,3,3,4,1,4,1,1,4,5,1,4]}
```

The original prompt described a flick as climbing beyond forward reach
and said the target was independent of footwork or a hypothetical
landing. The submitted prompt describes the high flight relative to the
net and omits that reminder. The video, five-point diagram, lane
thresholds, output schema and scoring are unchanged.

In 07, the near-side serve moves to the left in the image. Motion away
from this oblique camera also projects to the left. Compare the
shuttle and net tape in frames 139 and 159 as described in
[README.md](README.md). The two launches look similar after aligning
the tape. Fitting the original tracks gives 0.051–0.127 in 07 and
0.060–0.140 in 08. Both are well inside the inner lane, whose outer
boundary is 0.30. The model separated the strokes into different lanes.
The error is in the lateral estimate, far from the closest boundary
case in the set.

## Additional wording check

A second visual trial explicitly reminded the solver to disregard
player positions. That sentence was removed from the submitted prompt.
The model, settings, video and bins were unchanged. This trial matched
19/20 (reward 0). It missed the same lateral choice in 07 and no depth
choices. Prompt SHA-256 `ed03577302687e583b04409f64ff3373ccb61c4bff320c0931ecb8cc57142fa1`.

```json
{"zones":[4,4,1,4,1,1,5,1,4,3,3,4,1,4,1,1,4,5,1,4]}
```

## Controls

- The prompt-only control used the submitted instructions. The same
  model at xhigh was asked to guess using no video or tools. It matched
  5/20 and scored 0. Its response was `{"zones":[1,5,1,4,2,3,5,1,2,4,1,3,5,2,4,3,1,5,2,4]}`.
- Two completed binary pilots on the identical MP4 both got 20/20 on
  low versus flick. This motivated asking for lateral direction as well.
  Interrupted prototypes without answers are excluded.
- Clip order was shuffled before annotation of the lateral lanes.
  Uniform independent guesses have probability 5⁻²⁰ of passing. This
  calculation does not assume a balanced distribution of ground truth.
  All five constant predictions and all 80 single-entry changes to the
  oracle receive zero in `authoring/test_verifier.py`.

## Offline evaluation

Run solvers with network egress and web search disabled. Supply only
the task prompt and input video. The repository requires the literal
`network_mode = "public"` for Harbor scheduling. The external evaluation
sandbox must enforce network isolation after image construction.
