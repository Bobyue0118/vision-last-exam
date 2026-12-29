"""Recheck the marked patches on the delivered clip. No source video or key."""
import cv2
import numpy as np

from inspect_faces import HERE, read_frame

# (global frame, central mark, off-centre field, direction toward nearby palm)
# Locations were chosen by the author after seeing the clips. They are not
# a detector. The field sites in 08 are the ones from the original audit.
POINTS = [
    (53, (464, 340), (458, 342), -1),
    (107, (399, 357), (406, 358), 1),
    (215, (456, 422), (447, 422), -1),
    (323, (412, 311), (410, 309), -1),
    (428, (356, 373), (362, 375), 1),
    (429, (356, 375), (362, 377), 1),
    (431, (356, 371), (362, 373), 1),
]


def measure(image, mark, field, direction):
    rb = image[:, :, 2].astype(np.int16) - image[:, :, 0]

    def sample(point, dx=0, dy=0):
        x, y = point[0] + dx, point[1] + dy
        return int(np.median(rb[y-1:y+2, x-1:x+2]))

    palm = (field[0] + 9*direction, field[1])
    contrasts = [sample(mark, dx, dy) - sample(field, dx, dy)
                 for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    return sample(mark), sample(field), sample(palm), min(contrasts), max(contrasts)


if __name__ == "__main__":
    video = cv2.VideoCapture(str(HERE.parent / "environment/assets/input.mp4"))
    try:
        print("frame mark field palm min_delta max_delta")
        for index, *points in POINTS:
            print(index, *measure(read_frame(video, index), *points))
        # A repeated crop is one observation even if the counter advances.
        crops = [read_frame(video, i)[359:389, 329:377] for i in (429, 430)]
        print("429 and 430 have identical coin windows:", np.array_equal(*crops))
    finally:
        video.release()
