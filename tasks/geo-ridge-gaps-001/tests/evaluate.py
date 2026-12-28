"""Five signed horizontal offsets in source pixels."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def grade(pred, expected):
    try:
        doc = json.loads(pred.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if not isinstance(doc, dict) or set(doc) != {"offsets", "site"}:
            raise ValueError("expected site and offsets")
        if type(doc["site"]) is not int or not 1 <= doc["site"] <= 28:
            raise ValueError("invalid site")
        offsets = doc["offsets"]
        if not isinstance(offsets, list) or len(offsets) != len(expected["offsets"]):
            raise ValueError("expected five offsets")
        if not all(type(x) is int for x in offsets):
            raise ValueError("expected integers")
        errors = [abs(x - y) for x, y in zip(offsets, expected["offsets"])]
        correct = doc["site"] == expected["site"]
        return {"reward": int(correct and max(errors) <= 48), "site_correct": correct,
                "offsets_within_tolerance": sum(e <= 48 for e in errors)}
    except (OSError, ValueError, RecursionError) as error:
        return {"reward": 0, "error": str(error)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + key, required=True, type=Path)
    args = parser.parse_args()
    result = grade(args.pred, json.loads(args.gt.read_text()))
    args.reward.write_text(f"{result['reward']}\n")
    args.report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
