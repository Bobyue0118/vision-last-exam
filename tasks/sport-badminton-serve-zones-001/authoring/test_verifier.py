"""Run with python3 authoring/test_verifier.py from the task root."""

import csv
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())["zones"]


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

    def test_annotations(self):
        with (ROOT / "authoring/clips.csv").open(encoding="utf-8", newline="") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual([int(r["clip"]) for r in rows], list(range(1, 21)))
        self.assertEqual([int(r["zone"]) for r in rows], GT)
        self.assertEqual({r["serve"] for r in rows}, {"low", "flick"})
        self.assertEqual({r["discipline"] for r in rows}, {"MD", "XD"})
        self.assertEqual(len({(r["source"], r["first"]) for r in rows}), len(rows))
        for camera in {r["source"] for r in rows}:
            serves = [r["serve"] for r in rows if r["source"] == camera]
            self.assertEqual(serves.count("low"), serves.count("flick"))
        for row in rows:
            rear = row["serve"] == "flick"
            self.assertEqual(int(row["zone"]) in (3, 4), rear)
            self.assertGreater(int(row["lane_frame"]), int(row["last"]))
            self.assertEqual(int(row["last"]) - int(row["first"]), 19)
            self.assertGreater(int(row["check_frame"]), int(row["last"]))

    def test_single_error_in_every_position(self):
        for i, actual in enumerate(GT):
            for alternative in range(1, 6):
                if alternative == actual:
                    continue
                with self.subTest(clip=i + 1, zone=alternative):
                    wrong = GT.copy()
                    wrong[i] = alternative
                    self.answer.write_text(json.dumps({"zones": wrong}))
                    report = self.check_reward(0)
                    self.assertEqual(report["matched"], 19)
                    self.assertFalse(report["per_clip_correct"][i])

    def test_constant_baselines(self):
        for zone in range(1, 6):
            self.answer.write_text(json.dumps({"zones": [zone] * 20}))
            self.assertTrue(self.check_reward(0)["valid_format"])

    def test_malformed_or_ambiguous(self):
        seq = json.dumps(GT)
        cases = [
            b"",
            b"{",
            b"\xff",
            b"[]",
            b"null",
            b"{}",
            b'{"zones":[NaN]}',
            b'{"zones":[Infinity]}',
            f'{{"zones":{seq},"zones":{seq}}}'.encode(),
            f'{{"zones":{seq},"extra":0}}'.encode(),
            f'{{"zones":{seq}," zones":{seq}}}'.encode(),
        ]
        for value in [
            None,
            {},
            True,
            1,
            "1",
            [0],
            [21],
            [1.0],
            [True],
            [False],
            ["2"],
            [None],
            [[]],
            GT + GT[-1:],
            GT[:-1],
            [],
        ]:
            cases.append(json.dumps({"zones": value}).encode())
        for bad in (True, False, 1.0, "1", None, 0, 6, [], {}):
            cases.append(json.dumps({"zones": [bad] + GT[1:]}).encode())
        for raw in cases:
            with self.subTest(raw=raw):
                self.answer.write_bytes(raw)
                self.assertFalse(self.check_reward(0)["valid_format"])


if __name__ == "__main__":
    unittest.main()
