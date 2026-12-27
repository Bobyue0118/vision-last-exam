"""Score an ordered sequence of binary decisions. No partial credit."""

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


def grade(path: Path, expected: list[str]) -> dict:
    total = len(expected)
    report: dict[str, object] = {
        "valid_format": False,
        "total": total,
        "continuous_score": 0.0,
        "reward": 0,
    }
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        if not isinstance(data, dict) or set(data) != {"predictions"}:
            raise ValueError("expected a single predictions field")
        labels = data["predictions"]
        if not isinstance(labels, list) or len(labels) != total:
            raise ValueError(f"expected an array of {total} decisions")
        if any(label not in ("feint", "direct") for label in labels):
            raise ValueError("invalid decision")
    except (OSError, ValueError, RecursionError) as error:
        report["error"] = str(error)
        return report

    correct = [actual == target for actual, target in zip(labels, expected)]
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
    expected = json.loads(args.gt.read_text(encoding="utf-8"))["predictions"]
    report = grade(args.pred, expected)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
