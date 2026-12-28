"""Exact set comparison for the three camera queues."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def triples(file):
    data = json.loads(file.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"triples"}:
        raise ValueError("expected only triples")
    rows = data["triples"]
    if not isinstance(rows, list) or len(rows) != 18:
        raise ValueError("expected 18 rows")
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("expected three indices")
        if any(type(i) is not int or not 1 <= i <= 23 for i in row):
            raise ValueError("invalid image index")
    if any(len(set(col)) != len(rows) for col in zip(*rows)):
        raise ValueError("reused exposure")
    return set(map(tuple, rows))


def grade(pred, truth):
    try:
        actual = triples(pred)
    except (ValueError, OSError, RecursionError) as error:
        return {"reward": 0, "error": str(error)}
    return {"reward": int(actual == truth), "correct": len(actual & truth), "total": len(truth)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.pred, triples(args.gt))
    args.reward.write_text(f"{report['reward']}\n")
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
