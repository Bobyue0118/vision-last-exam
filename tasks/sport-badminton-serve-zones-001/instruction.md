Predict the target of each doubles badminton serve in `/workspace/input.mp4`. Use the five numbered targets below.

The silent video contains 20 numbered men's doubles (MD) and mixed doubles (XD) serves. NEAR and FAR identify the server relative to the camera. Each clip has 20 frames at 30 fps, from preparation and swing through the first sampled image of the outgoing shuttle. The rest of the rally is hidden.

### Target map

Use the diagonally opposite service box. The targets mirror across the centre line and across the net. This diagram shows one receiving half, with the net at the bottom.

```text
          doubles long service line
      +---------------+---------------+
      |  4         3  |  3         4  |  rear
      |               |               |
      |  2    5    1  |  1    5    2  |  front
      +---------------+---------------+
             short service line
      ============== NET ==============
```

Use the actual delivery, regardless of who wins the point. A low serve travels just over the net toward the front. A flick rises well above the net toward the rear of the court. There are no flat drives. A flick intercepted overhead or travelling long still counts as rear.

Use the initial horizontal direction of the serve. In a top-down view extend its straight bearing to the short service line for a low serve or the doubles long service line for a flick, even when the serve is intercepted before reaching that line. These lines are 1.98 m and 5.94 m from the net.

Measure sideways from the centre line (0) to the outer doubles sideline (1), a span of 3.05 m. Use the following bins for this task. The front corners each take 30% of that width. The middle target covers the 40% between them.

| Delivery | Inner | Middle | Outer |
| --- | --- | --- | --- |
| Front | 1 for less than 0.30 | 5 for 0.30 to less than 0.70 | 2 for 0.70 or more |
| Rear | 3 for less than 0.50 | — | 4 for 0.50 or more |

Compare the final racket sweep and the first shuttle displacement with the held shuttle, net tape and service lines. Account for how the camera projects the court. Equal image distances need not represent equal court distances. You can compare strokes from the same view.

### Answer

Work offline. Use only this prompt and the supplied video. Do not access the internet, external recordings or other models.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"zones"`. Its value must be an array of exactly 20 integers in clip order from 01 through 20. Each integer must be between 1 and 5 inclusive. Repeated values are allowed. Duplicate keys, extra fields, strings, floats and booleans are invalid. Only an exact match of all 20 entries earns credit.
