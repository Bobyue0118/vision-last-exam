"""Exact set comparison for the three camera queues."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def groups(file):
    data = json.loads(file.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"groups"}:
        raise ValueError("expected only groups")
    rows = data["groups"]
    if not isinstance(rows, list) or len(rows) != 24:
        raise ValueError("expected 24 rows")
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("expected three indices")
        if any(type(i) is not int or not 0 <= i <= 23 for i in row):
            raise ValueError("invalid image index")
        if row.count(0) > 1:
            raise ValueError("a cycle needs at least two cameras")
    for column in zip(*rows):
        if column.count(0) != 4:
            raise ValueError("expected four missing views per camera")
        if len(set(column)) != 21:  # 20 different image numbers plus zero
            raise ValueError("reused exposure")
    return set(map(tuple, rows))


def grade(pred, truth):
    try:
        actual = groups(pred)
    except (ValueError, OSError, RecursionError) as error:
        return {"reward": 0, "error": str(error)}
    return {"reward": int(actual == truth), "correct": len(actual & truth), "total": len(truth)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.pred, groups(args.gt))
    args.reward.write_text(f"{report['reward']}\n")
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
