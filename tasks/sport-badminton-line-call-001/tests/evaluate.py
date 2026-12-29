"""Score exact replay timelines and the associated first-contact decisions."""

import argparse
import json
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def grade(path: Path, expected: list[dict]) -> dict:
    total = len(expected)
    report: dict[str, object] = {
        "valid_format": False,
        "total": total,
        "continuous_score": 0.0,
        "reward": 0,
    }
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if not isinstance(data, dict) or set(data) != {"replays"}:
            raise ValueError("expected a single replays field")
        rows = data["replays"]
        if not isinstance(rows, list) or len(rows) != total:
            raise ValueError(f"expected an array of {total} replays")
        used = set()
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"frames", "call"}:
                raise ValueError("each replay needs frames and call")
            if row["call"] not in ("in", "out"):
                raise ValueError("invalid decision")
            frames = row["frames"]
            if not isinstance(frames, list) or len(frames) != 10:
                raise ValueError("expected ten view numbers")
            for number in frames:
                if type(number) is not int or not 1 <= number <= 100 or number in used:
                    raise ValueError("expected each integer 1 through 100 exactly once")
                used.add(number)
    except (OSError, ValueError, RecursionError) as error:
        report["error"] = str(error)
        return report

    correct = [row == target for row, target in zip(rows, expected)]
    report.update(
        valid_format=True,
        placements=sum(a == b for row, ref in zip(rows, expected)
                       for a, b in zip(row["frames"], ref["frames"])),
        calls=sum(row["call"] == ref["call"] for row, ref in zip(rows, expected)),
        per_clip_correct=correct,
        matched=sum(correct),
        continuous_score=sum(correct) / total,
        reward=int(all(correct)),
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    for option in ("gt", "pred", "reward", "report"):
        parser.add_argument(f"--{option}", required=True, type=Path)
    args = parser.parse_args()
    expected = json.loads(args.gt.read_text(encoding="utf-8"))["replays"]
    report = grade(args.pred, expected)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
