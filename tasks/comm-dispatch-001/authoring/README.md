# What did the dispatcher say?

## Solvability Reason

Align the two silent readings by their lip motion and initial and final
closures to get one minimum-cost assignment under the worked observations.
In B, use the first closure, tooth display and subsequent lip shapes
to constrain the actions, colors and digits, then apply both sets of
dispatch totals to leave eight candidates for those fields. Comparing
the early constriction and largest dark opening across repetitions of
the same digit gives a unique minimum-dispersion candidate, including
the contrast between B05 frames 34–41 and B02 frames 40–51. Read the
last gesture from closure, spreading and rounding, then combine with
the two surviving logs.

## What changed and what was tested

The [current trials](pilot/README.md) use the submitted prompt. An
earlier prompt on this exact movie and answer gave actions, prepositions
and digits for A and colors and letters for B. Two offline GPT-6 trials
via Codex with code execution each got 20/20 commands on that version.
A separate text-only trial and one taking a single still per screen
at local frame 42 each got 0/20 complete commands on that version.
Those controls do not count as full-input failures.

We kept all clips and their order. The new logs retain just the
preposition in A and the letter in B. Counts grouped by digit help
resolve visually ambiguous words without disclosing their rows.
Even perfect cross-take pairing leaves 80 words to infer. In a
[36-setting check](matching.py), unannotated dynamic time warping
paired all 20 clips in six settings. Pairing alone does not solve
the task. We disclose how the [reference](../solution/read.py)
uses visual observations recorded with Codex and access to the source,
including a correction to an ending after checking the answer. It is a worked
solution. The solver gets no annotations, timing, examples or audio.

## How to check the gestures

Use the [frame sheet](witness.jpg) for all 20 B readings and the
movie for intermediate and profile views. Frames start at zero
within each screen. Add 84 times (screen number − 1) for the movie
frame. The same number in A and B need not refer to the same command.

The first three columns of [readings.csv](../solution/readings.csv)
and [totals.csv](../solution/totals.csv) copy the public evidence.
Other columns encode reviewed observations, with frame indices as
witnesses. Blank closure fields indicate no closure observed.
The source timing records informed the choice of gesture windows.
These are task-specific judgments about this speaker. Their reliability
is separate from the numerical uniqueness checks below.

### 1. Align across takes

Use every second frame of both views. Reduce each panel to 60 by 40,
average its color channels, remove its temporal mean and pool column
pairs. Compare every A with every B by dynamic time warping with
Euclidean costs. Divide each view's costs by its median, add and
minimize over a one-to-one matching. This configuration gets 16/20.

Look for an initial seal in bin or place and a late seal in please.
Requiring agreement on late closures gives 18/20. Adding initial
closures resolves the remaining swap. B04 holds its lips together
through frame 4 while B11 already shows teeth at the start. Compare
to A13 and A08 respectively. Closure constraints alone still allow
348,364,800 matchings.

Forbidding each chosen edge in turn gives 32.800 for the closest
alternative against 32.782 for the optimum. The difference is small.
The alternative exchanges A02 and A20. B02 starts with the held
teeth of set followed by opening, B19 with lay and a pronounced
purse for white. Compare to A02 and A20 in the first 18 frames.
Both views separately give the same matching with those closures.

### 2. Reconstruct actions, colors and digits

1. Check a bilabial seal and a sustained narrow tooth display for
   the s sound of set or place. With a seal, the latter separates
   place from bin. Without a seal it separates set from lay.
   See B01, B03, B02 and B07 in that order. These two manual
   judgments directly determine the first word.
2. A second bilabial closure points to blue, a pronounced purse
   opening into a broad vowel to white. Retain both red and green
   for the other readings. Compare B08 at 20 with B10 at 18,
   checking the approach and release in each case.
3. Keep several possibilities for each digit. For rounding at the
   start or end consider zero, one, two or four. For a conspicuous
   narrowing at the lower lip consistent with f or v consider four,
   five or seven. For the remaining spread or tooth displays consider
   three, six, eight or nine. Four can fit either of the first two
   groups. The assignments to these broad groups are manual.
4. Enumerate triples consistent with these readings. Each chosen
   triple consumes one action and one color in the selected digit's
   row. Enforce every count. Eight completions remain, differing by
   the following three swaps.

| B readings | Alternatives |
| --- | --- |
| 02, 05 | set red with digit 0 or 1 |
| 07, 09 | lay green with 8 or lay red with 6 |
| 18, 20 | bin blue with 8 or 9 |

5. For each B digit use the frontal region x 540–736, y 115–250
   in movie pixels. From the marked digit start up to but excluding
   entry into the last word, count pixels below gray level 60.
   Take the minimum over the first four frames and maximum over
   the window. B05 has a sharp early purse (617) like B16 (843),
   whereas B02 stays more open (2,263) like B14 (1,935).
   B07 and B18 show a large dark gap at the peak (4,041 and
   4,620) compared with B09 and B20 (2,331 and 2,520).
6. For each candidate sum the squared distances of these two
   measurements to the respective within-digit means. The unique
   minimum is 2,922,278 versus 4,636,638 next, to the nearest unit.
   The measurement was developed while inspecting the ambiguous rows
   with labels available, including checks at gray levels 45, 60 and
   75. [Repeating](gaps.py) at nine cutoffs from 40 through 80 in
   steps of five, shifting all digit windows by −2 through +2 frames,
   recovers all 20 triples in all 45 settings. This result depends on
   the supplied manual gesture readings and timing windows. It does
   not establish that those judgments are automatic or infallible.

### 3. Read the omitted ending

1. Mark the transition into the ending, its vowel and its release in
   each B reading. The source timing tracks informed the choice of
   these regions. Inspect B01 for two openings, B02 for a seal and
   spread, B04 for an opening followed by rounding and B13 for
   sustained rounding. Assign each B to the nearest of these four
   visual examples using the three mean-centered frontal images.
   This gets **19/20 including the examples**. Moving each of the
   three phase columns by −1, 0 or +1 frames across all rows gives
   17/20 or 18/20 in eight settings, 19/20 in seventeen and 20/20 in
   two. The original timings were retained.
2. After inspecting the error, we checked the final glide on **all
   five** provisional now readings. B04, B10, B11 and B15 have an
   opening that turns into a small rounded gap. In B07 at frames
   50–59 the teeth remain visible late into the second opening and
   the lips relax without the same glide. Check A04 around 36–47
   against A08 around 41–52. We read B07 as again. The rounding
   column records this targeted visual check. This correction is
   informed by the known answer. It is separate from the blind tests.
3. Combine the surviving logs with the selected action, color and digit and append the recovered ending.
   Accept only exact commands. No sub-frame quantity is scored.

## Controls and prior work

See the [measurements](controls.txt). First, middle, last and mean
images pair at most 3/20, temporal variation reaches 8/20 and a
duration proxy gets 0/20. The stronger matching check spans front,
profile and both, strides 2 and 4, the first 60 or all 84 frames,
and square pooling at 2, 4 or 5 pixels per side. Its median is 16.5/20.
These are correspondence tests only. In particular, frontal images
reduced to 12 by 8 at stride 2 were sufficient to pair all clips.

Even if given the letters in A order, the dispatch totals alone
allow 703,964,701,440,000 digit permutations, from 20 factorial
divided by the product of the ten within-digit factorials. Given
a digit permutation, the corresponding multinomial counts give
72 action and 432 color arrangements. Uniform independent guessing
of just the unlogged endings has probability 1/4^20. The recording
order is shuffled but memorizing the original corpus could still help.

The seven frozen comm-lipread tasks ask for direct transcription of
continuous speech, for example [this
address](https://github.com/vision-last-exam/vision-last-exam/blob/main/tasks/comm-lipread-address-en-001/instruction.md).
Here an isolated reading has neither a complete transcript nor a
known partner. Resolving overlap across the two logs and detecting a
word absent from both are separate requirements. The counts also couple the actions, colors and digits across the entire list.

## Source and reproduction

The [Lombard GRID corpus](https://doi.org/10.5281/zenodo.3736465)
has synchronized front and profile cameras and separate readings in
plain and Lombard conditions. See the [study](https://eprints.whiterose.ac.uk/131924/)
and [credit and changes](../NOTICE). We used speaker s10, the first
speaker in the archive listing, and the first 20 plain prompts in
metadata order plus their Lombard counterparts. The two groups of ten
plain commands are INDEX 1 and INDEX 2 within BLOCK 1 in s10.json.
All 40 are marked CORRECT in the corpus. We checked the labels and mouth coverage
before fixing the input. No readings were removed after testing.

The researchers recorded the speaker reading specified English
commands and distinguished incorrect renditions in their records.
The material was checked by listening to all 40 original recordings
with the labels available. There is slight hesitation before I in
A15. The other take and the log support that same letter. No audio
is packaged. The source alignment records are a consistency check
on the metadata and may depend on it.

Use Python 3.10+, NumPy, SciPy, OpenCV and FFmpeg with libx264. Unpack
the source json, front and side archives so SRC contains the directories
json, front and side. Only the s10 files are needed. Keep the alignment
archive packed. From the task root run the following commands.

```sh
python3 -B authoring/verify.py "$SRC" lombardgrid_alignment.zip
python3 -B authoring/build.py "$SRC" /tmp/dispatch-rebuild
python3 -B authoring/baseline.py environment/assets/input.mp4 authoring/sources.json
python3 -B authoring/sensitivity.py
python3 -B authoring/matching.py
python3 -B authoring/gaps.py
python3 -B authoring/views.py
```

[verify.py](verify.py) checks the raw video hashes in [sources.json](sources.json)
but does not use its ordering or either shuffle seed. It identifies each
clip from image comparisons to all candidate recordings, separately for
the two camera views. The initial raw RGB comparison was unreliable on
the pale profile backdrop. With mean-centered grayscale frames, the
largest true residual was below 0.44 levels and the smallest runner-up
above 1.46. It decodes the six words from the corresponding phone tracks
and checks the table and the key. Both views agree on all 40 matches.
The [render](build.py) keeps every decoded frame, crops the lower face,
rescales and plays at 24 fps with end holds. Source camera clocks differ
slightly. Encoding may vary with the software build.
