# Auditing first contact

The input consists of ten live broadcast cuts in shuffled order. No replay,
review graphic, outcome text, commentary or subsequent score is included.
Use [clips.csv](clips.csv) for the source, game, score before the point and
a frame-specific check. Numbers are zero-based and both endpoints are included.
Court directions use the broadcast view.

For each 54-frame clip, estimate the painted boundary from the frames before
the shuttle arrives. Follow the leading cork through the last few frames
relative to that edge, using the closing gap to the shadow where visible.
The skirt can extend outside even when the cork clips the line. Use the
inner sideline in singles and the outer sideline in doubles. See [BWF Laws
of Badminton, 1.3 and 13.3.1](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/SECTION%204.1-%20Laws%20of%20Badminton.pdf).

## Independent checks

For clips 03–06, the uncut broadcast records an official review. The
`review` column identifies the frame with the final ruling. The other
six rallies are from the [Dubai group match](https://www.bilibili.com/video/BV18p4y1H73D/)
between Saina Nehwal and Tai Tzu Ying. Verify the landing against the
untrimmed continuation and the score progression. Nehwal is listed first
on the scoreboard. The highlights skip some points, so score changes over
multiple rallies alone are insufficient. The end of game two and match
point are also visible in the game results. Both sources include both calls.

The trim ends at the first visible landing. Frame sampling is about 33 ms
apart, so the instant of impact can fall between frames. No exact time,
pixel coordinate or physical clearance is scored. The marks in clips 05
and 06 are particularly small. Check the moving cork against the stationary
edge across several frames when assessing these cases.

## Reproduction

Place these two 852×480 AVC streams in the same source directory. Check
their SHA-256 digests before applying frame indices to a different encode.

| Stream | CID | Rate | SHA-256 |
| --- | --- | --- | --- |
| [BV15W41187DL.mp4](https://www.bilibili.com/video/BV15W41187DL/) | 28469978 | 30000/1001 | `8406f4f9f26f8826cbfd8d7450814944acf4e92893c35bab3302679c736574ed` |
| [BV18p4y1H73D.mp4](https://www.bilibili.com/video/BV18p4y1H73D/) | 303568229 | 30 | `d919efa1ef73db316b874d9a037523ec6c8c7bbe803d9510ee5d6e9af951cc90` |

Run `python3 authoring/rebuild.py SOURCE_DIRECTORY rebuilt.mp4` from the
task root. A fixed crop removes the TV graphics above the court. Each clip
keeps 54 consecutive frames at native scale. The only addition is the
number and discipline in a header outside the court view. Output is
silent at 30 fps. The solver sees only the MP4.

Run `python3 authoring/test_verifier.py` to check the reference answer,
missing output, single errors at every position and malformed predictions.
