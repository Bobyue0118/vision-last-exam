# Reassemble the calibration exposures

Three fixed cameras observed the same moving rigid plate at 6 Hz. Their image queues were shuffled independently. Recover the 18 capture groups present in all three queues. Each other image comes from a capture present in just one queue.

Each camera has 23 grayscale images in /workspace/, named A01.png through A23.png, B01.png through B23.png and C01.png through C23.png. The images retain their original 1280 × 720 pixel coordinates. Black masks hide the surroundings. A capture group consists of frames assigned to the same acquisition cycle, with small timing differences between cameras.

The plate is an inverted ChArUco board with 4 by 5 squares, 54 mm pitch, 40.5 mm markers and the OpenCV DICT_4X4_1000 dictionary with default IDs. Each camera has a fixed lens. Neither intrinsics nor relative poses are supplied.

Write /workspace/answer.json as a single JSON object with the sole key "triples". Its value must be an array of exactly 18 arrays of three integers [<A index>, <B index>, <C index>]. Use the 1-based filename numbers from 1 to 23. Each number can occur at most once within each camera column. Row order is irrelevant. Omit all unpaired images. Duplicate keys, extra fields, floats and booleans are invalid. Reward is 1 only for the exact set of all 18 triples, otherwise 0.
