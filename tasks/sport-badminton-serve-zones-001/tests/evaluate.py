"""Score the 20 service targets in video order. No partial credit."""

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


def grade(path: Path, expected: list[int]) -> dict:
    total = 20
    report: dict[str, object] = {
        "valid_format": False,
        "total": total,
        "continuous_score": 0.0,
        "reward": 0,
    }
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if not isinstance(data, dict) or set(data) != {"zones"}:
            raise ValueError("expected a single zones field")
        numbers = data["zones"]
        if not isinstance(numbers, list) or len(numbers) != total:
            raise ValueError(f"expected exactly {total} target IDs")
        if any(type(i) is not int or not 1 <= i <= 5 for i in numbers):
            raise ValueError("expected integer target IDs from 1 through 5")
    except (OSError, ValueError, RecursionError) as error:
        report["error"] = str(error)
        return report

    correct = [a == b for a, b in zip(numbers, expected, strict=True)]
    report.update(
        valid_format=True,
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
    expected = json.loads(args.gt.read_text(encoding="utf-8"))["zones"]
    report = grade(args.pred, expected)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
