# Auditing the double actions

Tai Tzu Ying plays every target stroke. Both classes occur on both ends of
the court. Each 30-frame window ends at the first clear release,
one or two frames after the estimated contact. The contact is an anchor
for trimming only. No timing estimate is requested or scored.

The source compilation identifies the featured strokes in its **Double action
net shot** chapter (about 03:59). The five targets are those demonstrated
strokes. The controls are other strokes by the same player in the original
rallies. Check [clips.csv](clips.csv) against the complete uncut exchanges
around each stroke. The source supplies demonstrations of technique, not
official BWF rulings on intent.

## Evidence in the supplied video

Compare the head of the racket with the hand, the net tape and the dropping
shuttle. A checked racket allows the shuttle to keep dropping before a short,
separate release. The cut retains the change in racket pitch and initial
separation without showing the remainder of the flight. An uninterrupted
lunge that reaches full extension only at the hit is a direct stroke. The
opponent's reaction is irrelevant.

The following intervals use the same zero-based source frame numbers as
the cut list. Subtract the first frame to locate a cue within a clip.

| Clip | First frame | Last frame | Decisive movement |
| --- | --- | --- | --- |
| 01 | 9651 | 9680 | 9664-9671: high presentation over the tape. The racket drops away before the wrist turns and the shuttle separates by 9680. |
| 02 | 7726 | 7755 | 7734-7743: an early forehand presentation. The head dips during 7744-7750 before the second push at 7752-7755. |
| 03 | 9585 | 9614 | 9606-9614: a single lateral reach intercepts the attack. The shuttle has separated by 9614. |
| 04 | 11797 | 11826 | 11814-11826: low backhand reach followed by one continuous diagonal stroke. The shuttle is visible across the hitter by 11826. |
| 05 | 12118 | 12147 | 12136-12147: a forehand tracks down and right into a single low block. The racket remains low at release. |
| 06 | 7290 | 7319 | 7305-7319: continuous downward tracking into one soft forehand block. There is no second racket presentation. |
| 07 | 7431 | 7460 | 7446-7452: early level presentation. The head checks, drops under the shuttle and starts to turn up as the shuttle leaves. |
| 08 | 8793 | 8822 | 8810-8822: one uninterrupted low backhand reach on a long lunge. Full extension occurs only at contact. |
| 09 | 8172 | 8201 | 8187-8194: high forehand reach to the right. The wrist checks, drops and releases with a short tap around 8200. |
| 10 | 8859 | 8888 | 8874-8881: backhand offered early and held as the body advances. The racket changes pitch and taps the shuttle at 8882-8888. |

## Match references

The links identify the matches. All frame numbers refer to the Bilibili
compilation used for the task.

| Clips | Competition | Opponent |
| --- | --- | --- |
| 08, 10 | [2018 All England Open](https://www.youtube.com/watch?v=MGgWp5x4rM8&t=668s) | Busanan Ongbamrungphan |
| 06, 07 | [2018 Indonesia Masters](https://www.youtube.com/watch?v=JTqLN46tpfY) | Saina Nehwal |
| 04, 05 | [2016 All England Open](https://www.youtube.com/watch?v=zFA_aPuLxKg&t=1186s) | Saina Nehwal |
| 01, 03 | [2015 Dubai World Superseries Finals](https://www.youtube.com/watch?v=K_n4YRMI7U4&t=2095s) | Saina Nehwal |
| 02 | [2017 Sudirman Cup](https://www.youtube.com/watch?v=IluLc6o8ay8&t=3125s) | Sung Ji Hyun |
| 09 | [2017 Australian Open](https://www.youtube.com/watch?v=_ppK0-q8llM&t=925s) | Akane Yamaguchi |

For an independent view of clips 01 and 03, the [Dubai highlights at 02:55](https://www.bilibili.com/video/BV18p4y1H73D/?t=175)
show the same exchange with the score visible (game two, Tai leading 11–5).

## Reproduction

Use the video-only AVC stream in NOTICE, CID 224546152, 852×480 at 30 fps,
SHA-256 `a5c0f23754fed7b27a641f6b1bbfd7679f724b57f994ef5cc82cfa6a5cd51b26`.
Check the digest before applying the frame numbers to another encode.

Run `python3 authoring/rebuild.py SOURCE_DIRECTORY rebuilt.mp4` from the
task root with the stream named `BV1pK411T7dz.mp4`. Each clip retains all 30 frames. The crop removes the
title area. A separate header identifies the clip and the intended hitter.
There is no interpolation, resizing or audio. The solver sees only the MP4.

Run `python3 authoring/test_verifier.py` to check the reference answer,
missing output, single errors at every position and malformed predictions.
