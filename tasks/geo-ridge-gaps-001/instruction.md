# Restore the spacing of a mountain panorama

Six non-overlapping 308 × 520 pixel fragments survive from one stitched panorama. The missing strips had unequal widths. Identify the camera site and recover the signed horizontal displacement of each fragment from the reference in the original panorama, in pixels.

The reference is /workspace/ref.png and the other fragments are /workspace/A.png through /workspace/E.png. They are upright, unscaled crops with independent vertical offsets. Increasing panorama column corresponds to increasing grid bearing. The fragment centres lie between 150 and 200 degrees clockwise from grid north. The local scale is approximately 58 pixels per degree on both axes. Expect mild tilt and stitching drift.

The local elevation image /workspace/relief.png is a 16-bit grayscale raster. Each count represents 0.1 metre of elevation. Grid spacing is 25 metres in both directions, columns increase eastward and rows increase southward. More distant ranges can appear beyond the mapped terrain.

The 28 candidate sites in /workspace/sites.json are ordered pairs [column, row] with zero-based raster coordinates. The camera was within 15 metres horizontally of one site. Use a nominal eye height of 1.6 metres above the terrain and allow for terrain sampling error.

Write /workspace/answer.json with exactly two keys. "site" is the 1-based integer position of the site in the list (1 through 28). "offsets" is an array of five JSON integers in A, B, C, D, E order. Each value is the fragment's original left column minus the reference's original left column. Right is positive. Reward is 1 if the site is correct and all five absolute errors are at most 48 pixels each, otherwise 0. Extra or duplicate keys, floats and booleans are invalid.
