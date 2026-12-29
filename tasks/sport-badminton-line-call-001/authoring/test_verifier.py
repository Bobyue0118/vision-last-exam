"""Run with python3 authoring/test_verifier.py from the task root."""

import csv
import json
import os
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())["replays"]


class TestVerifier(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.answer = self.work / "answer.json"
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=temp.name, VLE_LOG_DIR=temp.name)

    def check_reward(self, expected):
        subprocess.run(
            ["bash", ROOT / "tests/test.sh"], env=self.env, check=True, stdout=subprocess.PIPE
        )
        self.assertEqual((self.work / "reward.txt").read_text(), f"{expected}\n")
        report = json.loads((self.work / "report.json").read_text())
        self.assertEqual(report["reward"], expected)
        return report

    def test_oracle_and_nop(self):
        subprocess.run(["bash", ROOT / "solution/solve.sh"], env=self.env, check=True)
        self.assertEqual(self.check_reward(1)["continuous_score"], 1)
        self.answer.unlink()
        self.assertFalse(self.check_reward(0)["valid_format"])

    def test_single_error_in_every_position(self):
        for i, replay in enumerate(GT):
            with self.subTest(clip=i + 1):
                wrong = deepcopy(GT)
                wrong[i]["call"] = "out" if replay["call"] == "in" else "in"
                self.answer.write_text(json.dumps({"replays": wrong}))
                report = self.check_reward(0)
                self.assertEqual(report["matched"], len(GT) - 1)
                self.assertFalse(report["per_clip_correct"][i])
                self.assertEqual(report["placements"], 100)
                self.assertEqual(report["calls"], 9)

    def test_swapped_frames(self):
        for i, j in ((0, 0), (8, 8), (2, 6)):
            replays = deepcopy(GT)
            a, b = replays[i]["frames"], replays[j]["frames"]
            a[8], b[9] = b[9], a[8]
            self.answer.write_text(json.dumps({"replays": replays}))
            report = self.check_reward(0)
            self.assertEqual(report["placements"], 98)
            self.assertEqual(report["calls"], 10)
            self.assertEqual(report["matched"], 9 if i == j else 8)

    def test_source_indices_and_calls(self):
        origins = json.loads((ROOT / "authoring/origins.json").read_text())
        with (ROOT / "authoring/clips.csv").open(encoding="utf-8") as f:
            clips = list(csv.DictReader(f))
        self.assertEqual(len(origins), 100)
        self.assertEqual([r["call"] for r in GT], [row["label"] for row in clips])
        for i, replay in enumerate(GT):
            fields = [origins[k-1] for k in replay["frames"]]
            self.assertEqual({r[0] for r in fields}, {i})
            times = [r[1] for r in fields]
            self.assertEqual(times, sorted(set(times)))
            self.assertGreaterEqual(times[0], 42)
            self.assertEqual(times[-1], 53)

    def test_malformed_or_ambiguous(self):
        seq = json.dumps(GT)
        cases = [
            b"",
            b"{",
            b"\xff",
            b"[]",
            b"null",
            b"{}",
            b'{"replays":[NaN]}',
            b'{"replays":[Infinity]}',
            f'{{"replays":{seq},"replays":{seq}}}'.encode(),
            f'{{"replays":{seq},"extra":0}}'.encode(),
            f'{{"replays":{seq}," replays":{seq}}}'.encode(),
            json.dumps({"replays": GT}).replace('"call":', '"call": null, "call":', 1).encode(),
        ]
        for value in [GT[:-1], GT + GT[:1], None, {}, True, 1, [], "IN", " in", "\ud800"]:
            pred = value if isinstance(value, list) and value else [value] + GT[1:]
            cases.append(json.dumps({"replays": pred}).encode())
        for value in [True, False, 0, 101, 2.0, "1", None, GT[0]["frames"][1]]:
            rows = deepcopy(GT)
            rows[0]["frames"][0] = value
            cases.append(json.dumps({"replays": rows}).encode())
        for field, value in [("frames", []), ("frames", None), ("call", "IN"), ("other", 1)]:
            rows = deepcopy(GT)
            rows[0][field] = value
            cases.append(json.dumps({"replays": rows}).encode())
        for raw in cases:
            with self.subTest(raw=raw):
                self.answer.write_bytes(raw)
                self.assertFalse(self.check_reward(0)["valid_format"])


if __name__ == "__main__":
    unittest.main()
