"""Check the packaged, dependency-free route comparison on paired observations."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "intentweft"
EXAMPLE = SKILL / "assets" / "route-timings.synthetic.csv"
HEADER = EXAMPLE.read_text(encoding="utf-8").splitlines()[0] + "\n"


def compare(path):
    return subprocess.run(
        [sys.executable, "-B", str(SKILL / "scripts" / "compare_routes.py"), str(path)],
        capture_output=True, text=True, encoding="utf-8",
    )


class RouteComparisonTests(unittest.TestCase):
    def test_tail_regression_and_absent_pairs_are_visible(self):
        output = compare(EXAMPLE)
        self.assertEqual(output.returncode, 0, output.stderr)
        groups = {(row["client_region"], row["start"], row["cache"]): row for row in json.loads(output.stdout)}
        self.assertEqual(len(groups), 4)
        warm = groups["eu", "warm", "miss"]
        self.assertEqual(warm["matched_successes"], 20)
        self.assertEqual(warm["p50_ms"]["delta"], -10)
        self.assertEqual(warm["p95_ms"], {"baseline": 108, "candidate": 240, "delta": 132})
        cold = groups["eu", "cold", "miss"]
        self.assertIsNone(cold["p95_ms"])
        self.assertEqual(cold["outcomes"]["candidate"], {"timeout": 1})
        self.assertEqual(groups["apac", "warm", "miss"]["outcomes"]["candidate"], {"missing": 1})

    def test_only_correct_pairs_contribute_to_either_percentile(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "timing pairs.csv"
            path.write_text(HEADER + "1,a,x,warm,bypass,50,50\n2,a,x,warm,bypass,900,mismatch\n"
                            "3,a,x,warm,bypass,error,1200\n4,b,x,warm,bypass,0,0\n", encoding="utf-8-sig")
            output = compare(path)
        self.assertEqual(output.returncode, 0, output.stderr)
        first, second = json.loads(output.stdout)
        self.assertEqual(first["p95_ms"], {"baseline": 50, "candidate": 50, "delta": 0})
        self.assertEqual(first["cases"], 3)
        self.assertEqual(first["outcomes"], {"baseline": {"error": 1}, "candidate": {"mismatch": 1}})
        self.assertEqual(second["p50_ms"]["baseline"], 0)

    def test_invalid_samples_cannot_silently_change_counts(self):
        row = "one,r,x,cold,miss,1,2\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observations.csv"
            for data in ("", row * 2, row.replace("cold", "hot"), row.replace("miss", "mss"),
                         row.replace(",1,", ",nan,"), row.replace(",1,", ",-1,"), row.replace(",1,", ",,")):
                with self.subTest(data=data):
                    path.write_text(HEADER + data, encoding="utf-8")
                    output = compare(path)
                    self.assertEqual(output.returncode, 2, output.stderr)
                    self.assertEqual(output.stdout, "")
