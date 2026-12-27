"""Rebuild input.mp4 from the exact local video streams listed in clips.csv.

Usage: python3 authoring/rebuild.py SOURCE_DIRECTORY OUTPUT.mp4
Requires FFmpeg with libx264, drawtext and the DejaVu Sans Bold font.
"""

import csv
import subprocess
import sys
from pathlib import Path

FPS = 30
FRAMES = 54
FRAME_BYTES = 616 * 442 * 3 // 2
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def decode(source: Path, row: dict) -> bytes:
    first, last = int(row["first"]), int(row["last"])
    if last - first + 1 != FRAMES:
        raise ValueError(f"unexpected frame range {first}..{last}")
    title = f'{row["clip"]}    {row["view"].upper()}'
    filters = (
        f"trim=start_frame={first}:end_frame={last + 1},"
        "crop=616:392:118:88,pad=616:442:0:50:color=0x111923,"
        f"drawtext=fontfile={FONT}:text='{title}':fontsize=21:"
        "fontcolor=white:x=(w-text_w)/2:y=(50-text_h)/2"
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(source / (row["source"] + ".mp4")),
        "-map",
        "0:v:0",
        "-vf",
        filters,
        "-vsync",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-f",
        "rawvideo",
        "-",
    ]
    data = subprocess.check_output(cmd)
    if len(data) != FRAMES * FRAME_BYTES:
        raise ValueError(f'check source dimensions and length for clip {row["clip"]}')
    return data


def main(source: Path, output: Path) -> None:
    with Path(__file__).with_name("clips.csv").open(encoding="utf-8", newline="") as file:
        clips = list(csv.DictReader(file))
    cmd = [
        "ffmpeg",
        "-n",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "yuv420p",
        "-s",
        "616x442",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "11",
        "-g",
        str(FRAMES),
        "-sc_threshold",
        "0",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for row in clips:
            proc.stdin.write(decode(source, row))
    if proc.returncode:
        raise SystemExit(proc.returncode)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
