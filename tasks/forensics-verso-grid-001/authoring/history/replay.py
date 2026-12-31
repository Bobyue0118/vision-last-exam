"""Replay the historical outputs with the revised judge."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

h = Path(__file__).resolve().parent
t = h.parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


for row in (h / "inputs.sha256").read_text().splitlines():
    value, name = row.split("  ", 1)
    p = (
        h / "previous.md"
        if name == "instruction.md"
        else t / "environment/assets" / name
    )
    assert sha(p) == value, name

for item in json.loads((h / "comparison.json").read_text()):
    output = h / (item["run"] + ".json")
    assert sha(output) == item["raw_sha256"]
    raw = json.loads(output.read_text())
    a = {"order": raw["order"]}
    with tempfile.TemporaryDirectory() as d:
        attempt = Path(d) / "answer.json"
        attempt.write_text(json.dumps(a))
        result = Path(d) / "reward.txt"
        subprocess.run(
            [
                sys.executable,
                str(t / "tests/evaluate.py"),
                str(attempt),
                str(t / "tests/gt.json"),
                str(result),
                str(Path(d) / "report.json"),
            ],
            check=True,
        )
        assert int(result.read_text()) == item["converted_reward"]
        print(
            item["run"],
            "historical",
            item["old_score"],
            "converted",
            result.read_text().strip(),
        )
