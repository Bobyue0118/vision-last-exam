"""Verify the exact task inputs and replay two sealed local attempts."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

base = Path(__file__).resolve().parent
task = base.parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


manifest = base / "inputs.sha256"
seen = set()
for line in manifest.read_text().splitlines():
    checksum, name = line.split("  ", 1)
    f = (task if name == "instruction.md" else task / "environment/assets") / name
    assert sha(f) == checksum, name
    seen.add(name)
assert seen == {"instruction.md"} | {p.name for p in (task / "environment/assets").iterdir()}
for result in json.loads((base / "assessments.json").read_text()):
    attempt = base / (result["run"] + ".json")
    assert sha(attempt) == result["answer_sha256"]
    assert sha(manifest) == result["input_manifest_sha256"]
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp)
        shutil.copyfile(attempt, p / "answer.json")
        subprocess.run(
            ["bash", str(task / "tests/test.sh")],
            env=dict(os.environ, VLE_WORKSPACE_DIR=temp, VLE_LOG_DIR=temp),
            check=True,
        )
        r = int((p / "reward.txt").read_text())
        assert r == json.loads((p / "report.json").read_text())["reward"]
        assert r == result["reward"]
        print(result["model"], r)
