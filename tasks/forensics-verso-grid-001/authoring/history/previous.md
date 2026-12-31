# Reassemble the two faces of each leaf

An archive contains narrow strips cut from photographs of both sides of 16 manuscript leaves. All the strips were mixed together. None is marked with a leaf number or a reliable orientation. Reconstruct both faces of every leaf **and the original sequence of leaves in the bound volume**.

## Material

- `/workspace/H001.png` through `H064.png` are horizontal strips from the front photographs (864 × 84 pixels each).
- `/workspace/V001.png` through `V064.png` are vertical strips from the back photographs (84 × 1296 pixels each).
- Every leaf contributes four H and four V strips. Neighboring cuts leave **at least 24 pixels of missing material** on a face. Within one front, the left edges of its strips differ by at most 90 pixels. Within one back, the top edges of its strips differ by at most 156 pixels.
- Each image can be flipped left to right, top to bottom, both ways or neither, independently. Apart from these flips the grayscale crops are unchanged. There are no adjoining cut edges to match. The two photographs of a leaf may differ slightly in scale, tilt and paper curvature. Faint marks can show through the paper.

These leaves form a single consecutive run with no missing pages. The back of one leaf faced the front of the next. Traces from a facing page can be much fainter than marks from the opposite face of the same sheet. A pair of neighboring leaves can have different overall flips in the convention below. Neither end of the sequence is marked.

## Coordinate convention

Do not try to decide which way the writing should read. For each leaf, let its **key** be the smallest numbered H strip in that group. Take that strip **exactly as supplied**. Orient the whole leaf to agree with it. This fixes the common reflections of the two faces. View the back by turning the leaf like a book, reversing left and right. Record the back in that view.

On each face measure the top-left corners of the corrected strips, in pixels, with x increasing to the right and y down. Use the key strip's top-left corner as the front origin. Use the leftmost corrected V strip's top-left corner as the back origin. Other offsets can be negative.

## Submit

Write a single UTF-8 JSON object to `/workspace/answer.json` (at most 1,048,576 bytes). Use exactly two fields.

- `order` is an array of the sixteen group keys from first leaf to last. Direction matters. The back of the first leaf in the list faced the front of the second, and so on.
- `leaves` is an object whose 16 keys are those group keys. For each key give an array of eight records in this order.

1. All four H strips, **including the key strip**, from top to bottom.
2. All four V strips from left to right as viewed on the back.

A record is `["<ID>", <flip>, <x>, <y>]`. Use each file exactly once in the records. For both keys and records use case-sensitive IDs with the leading zeros and no extension. All three numeric fields must be JSON integers. The flip code specifies how to correct the supplied image.

| Code | Action |
|---|---|
| 0 | Leave as supplied |
| 1 | Reverse the columns (left to right) |
| 2 | Reverse the rows (top to bottom) |
| 3 | Reverse both (a half-turn) |

Score 1 only for the exact leaf sequence, grouping, order and flip codes with both origins on every leaf exactly at (0, 0) and **each other coordinate** within 42 pixels of its true offset, inclusive. This is half the narrow strip width. The input spacing bounds describe the actual cuts. They add no further tests on your estimates. All other answers, including duplicate, extra or missing keys, wrong types and malformed JSON, score 0.
