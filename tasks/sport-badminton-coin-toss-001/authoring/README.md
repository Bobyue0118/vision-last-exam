# Reproducing the toss decisions

The source for each answer is the later, unobstructed presentation of the same coin in the continuous broadcast. Follow the coin from the opening fingers into the extended hand. No coin is turned over between the last input frame and the independent check frame. The players' eventual choices are unnecessary. The heads and tails names are task conventions.

## Input-only check

From this task directory run `python3 authoring/inspect_faces.py /tmp/toss-input`. Each PNG shows an identical 48 by 30 pixel window of the delivered video at 8x integer enlargement. The script only uses the end frame and crop coordinates. These coordinates, labels and source records are outside the solver container.

Follow the hand up to the last two or three frames and compare the two patches of enamel flanking the emblem. A metallic glint can be almost white on either face. In particular, the centre alone is misleading on 04 and 08, where a warm stripe lies between dark regions. On 06 a pale diagonal mark cuts across a maroon field. On 09 the coin is only a few pixels high, so compare the dark flanks in adjacent frames as the hand opens.

## Reading the smallest patches

The following references use zero-based pixel positions in the distributed MP4. They are visual checks, not a fitted threshold.

- 06, input frame 323. Under the cooler lighting the upper-left field at (410, 309) is wine red, next to the much paler diagonal at (412, 311). Follow that diagonal from the previous frame rather than using the bright rim.
- 08, frames 428–431. As the wrist straightens, a narrow warm mark moves with the disc. The dark field below and to its right remains distinct from the lit centre. On frame 431 compare the bright stripe at (356, 371) with the much darker region at (362, 373) and below at (356, 377). Arena light and colour bleed give even the dark region a warm cast. Reading the colour of a single pixel is unreliable. The view at source frame 3157 reveals the dark enamel and narrow emblem more directly.
- 09, frame 485. On row 230 the patches at x=387 and 391 flank the bright centre at x=389. The two patches are conspicuously darker than both the centre and the adjacent palm. Inspect the preceding frame as well to locate the opening fingers. The lettering itself is too small to transcribe.

### Rechecking clip 08 without the later frame

Use the input alone. Compare the narrow stripe on the moving disc with two neighbouring patches. With OpenCV's 8-bit decode the red minus blue channel differences are as follows. These measures locate the warmer colour within the design. They do not specify an absolute threshold for black or red.

| Frame | Stripe (x, y), R−B | Right field (x, y), R−B | Lower field (x, y), R−B |
| --- | --- | --- | --- |
| 428 | (356, 373), 78 | (362, 375), 50 | (356, 379), 50 |
| 429 | (356, 375), 82 | (362, 377), 55 | (356, 381), 47 |
| 431 | (356, 371), 94 | (362, 373), 55 | (356, 377), 49 |

The strongest warm streak stays in the middle as the disc moves. The dark field continues around its right and lower edges. The combination favours a warm emblem on a dark ground. The narrow stripe can also look like a lit gold emblem at this scale. This is the principal ambiguity to inspect when judging solvability. The later view establishes the label independently of the above comparison.

## Independent check and rebuild

`NOTICE` gives the nine match sources, uploads and content IDs. Use the 852 by 480 AVC video streams without preroll. Place them locally as `<source>.mp4`. Only the prefixes through the indicated check frames are needed. The following commands require Python 3, NumPy, OpenCV and FFmpeg with libx264.

```sh
python3 authoring/inspect_faces.py /tmp/toss-pairs --sources /path/to/streams
python3 authoring/rebuild.py /path/to/streams /tmp/toss-rebuilt.mp4
python3 authoring/test_verifier.py
```

In each pair the right crop comes from a later source frame, enlarged 4x. Inspect the continuous interval from `last` through `check` in that stream to confirm identity. All frame indices and pixel coordinates in `clips.csv` are zero-based, with inclusive endpoints. The origin is the top left. The input range is `start` through `end`, the source range is `first` through `last`, and `fps` describes the source. The columns `x,y` and `check_x,check_y` locate the coin on the last and check frames respectively.

The nine independent matches were shuffled with a system random generator. An initial order with two repeated four-label blocks was discarded before the final trials. The video preserves all 54 samples in each selected interval, in sequence, at a common 25 fps. This plays the 30 fps material at five sixths of its original speed. There is no interpolation, selective colour correction or coin annotation. The top left covers the uploader mark and displays the clip number. Lower thirds are masked during the Fuzhou and Sudirman Cup graphics. Public competition footage is retained to follow the coin past the umpire's face and back to the hand.

Under independent fair guesses, one of 512 vectors scores 1. The verifier records the match count for diagnostics but only an exact vector earns credit.

## Offline trials

Each run used a fresh Codex CLI session with GPT-6.3 Astra xhigh, a read-only sandbox, network access disabled for local analysis and web search disabled. The solver received the unchanged English prompt, with the working directory standing in for `/workspace`, and returned the answer JSON in its final message. The task verifier scored the saved object. The video-only working directory contained just the prompt and MP4. The prompt-only control had no video, and the crop control added nearest-neighbour enlargements of the nine input end frames at the coin locations without any labels or later frames.

All three video runs scored 8/9 (reward 0). Each returned valid JSON and mislabeled 08 as heads. On this China Open coin the dark surround has a warm cast, so the bright stripe can resemble a gold mark on red. Across three frames the stripe stays warmer than the surrounding field as the wrist moves. See the three-frame comparison in `authoring/README.md`.

| Final input | Matched | Reward | Errors |
| --- | --- | --- | --- |
| Video 1 | 8/9 | 0 | 08 |
| Video 2 | 8/9 | 0 | 08 |
| Video 3 | 8/9 | 0 | 08 |
| Prompt only | 5/9 | 0 | 03, 06, 07, 08 |
| With crops | 8/9 | 0 | 08 |

The eight-clip pilots generally gave the model a longer look. The first nine-clip shuffle repeated a four-label block, so we reshuffled before the final runs. The solver missed the 2024 China Open clip in that discarded order. Only trials on the final MP4 count toward the submission criterion. See `trials.json` for all predictions. These small samples do not establish a long-run success rate.
