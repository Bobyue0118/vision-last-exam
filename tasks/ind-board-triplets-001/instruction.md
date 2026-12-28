# Reassemble incomplete camera records

Three fixed cameras recorded the same moving rigid calibration plate at 6 Hz. Each queue was shuffled independently and some views were withheld. Recover every acquisition cycle represented by at least two cameras. Exposures in one cycle can differ by up to 25 ms.

The 69 grayscale images in /workspace/ are named A01.png through A23.png, B01.png through B23.png and C01.png through C23.png. Each view retains its original 1280 × 720 pixel coordinates. A shows five horizontal strips from the same exposure (32 rows each at a 48-row pitch). B and C each show a single rectangular window. Each camera uses the same aperture for all its frames. Black padding outside these regions carries no scene information. The plate is an inverted ChArUco board with 4 by 5 squares, 54 mm pitch, 40.5 mm markers and the OpenCV DICT_4X4_1000 dictionary with default IDs. Lens parameters and relative camera poses are unknown.

Write /workspace/answer.json as a JSON object with the single key "groups". Its value must be an array of 24 rows in any order. Each row contains three JSON integers [<A index>, <B index>, <C index>]. Use the 1-based filename number (1 through 23) or 0 for a missing camera.

- Exactly 12 rows have all three cameras. Exactly four rows have A and B only, four have A and C only and four have B and C only.
- A positive index can occur at most once per camera column. Omit the three singleton images from each queue.
- Duplicate or extra keys, floats and booleans are invalid. Reward is 1 only for the exact set of all 24 groups, otherwise 0.
