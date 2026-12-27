"""Run with python3 authoring/test_verifier.py from the task root."""

import csv
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())["predictions"]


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

    def test_clip_order_and_cutoffs(self):
        with (ROOT / "authoring/clips.csv").open(encoding="utf-8", newline="") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual([r["kind"] for r in rows], GT)
        self.assertEqual(len({(r["source"], r["last"]) for r in rows}), len(GT))
        self.assertEqual(len(set(GT)), 2)
        k = 0
        for i, r in enumerate(rows, 1):
            self.assertEqual(r["clip"], f"{i:02d}")
            self.assertEqual(int(r["start"]), k)
            self.assertGreater(int(r["check"]), int(r["last"]))
            k += int(r["last"]) - int(r["first"]) + 1
            self.assertEqual(int(r["end"]), k - 1)
        for answer in set(GT):
            self.answer.write_text(json.dumps({"predictions": [answer] * len(GT)}))
            self.assertTrue(self.check_reward(0)["valid_format"])

    def test_single_error_in_every_position(self):
        for i, label in enumerate(GT):
            with self.subTest(clip=i + 1):
                wrong = GT.copy()
                wrong[i] = next(other for other in GT if other != label)
                self.answer.write_text(json.dumps({"predictions": wrong}))
                report = self.check_reward(0)
                self.assertEqual(report["matched"], len(GT) - 1)
                self.assertFalse(report["per_clip_correct"][i])

    def test_malformed_or_ambiguous(self):
        seq = json.dumps(GT)
        cases = [
            b"",
            b"{",
            b"\xff",
            b"[]",
            b"null",
            b"{}",
            b'{"predictions":[NaN]}',
            b'{"predictions":[Infinity]}',
            f'{{"predictions":{seq},"predictions":{seq}}}'.encode(),
            f'{{"predictions":{seq},"extra":0}}'.encode(),
            f'{{"predictions":{seq}," predictions":{seq}}}'.encode(),
        ]
        for value in [GT[:-1], GT + GT[:1], None, {}, True, 1, [], "HEADS", " tails", "\ud800"]:
            pred = value if isinstance(value, list) and value else [value] + GT[1:]
            cases.append(json.dumps({"predictions": pred}).encode())
        for raw in cases:
            with self.subTest(raw=raw):
                self.answer.write_bytes(raw)
                self.assertFalse(self.check_reward(0)["valid_format"])


if __name__ == "__main__":
    unittest.main()
