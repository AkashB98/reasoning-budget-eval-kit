import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cli import main as cli_main
from report import build_report


def _run(argv):
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return cli_main(argv)


class TestReport(unittest.TestCase):
    def test_method_passes(self):
        r = build_report()
        self.assertTrue(r["method_passes"])
        self.assertEqual(r["mean_knee_error_steps"], 0.0)
        self.assertTrue(r["no_knee_correctly_reported"])
        self.assertTrue(r["boundary_case"]["passed"])

    def test_deterministic(self):
        self.assertEqual(json.dumps(build_report(), sort_keys=True),
                         json.dumps(build_report(), sort_keys=True))

    def test_every_class_reports_curve_and_costs(self):
        r = build_report()
        for c in r["classes"].values():
            self.assertEqual(len(c["curve"]), len(r["budgets"]))
            for row in c["curve"]:
                if row["n_correct"]:
                    self.assertGreater(row["cost_per_correct"], 0)


class TestCli(unittest.TestCase):
    def test_check_passes(self):
        self.assertEqual(_run(["check"]), 0)

    def test_check_bad_epsilon(self):
        self.assertEqual(_run(["check", "--epsilon", "0"]), 2)

    def test_check_missing_input(self):
        self.assertEqual(
            _run(["check", "--input", "/tmp/no-such-reasoning-xyz.json"]), 2)

    def test_report_for_one_class(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["report", "--task-class", "short_chain"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["class"]["planted_knee"], 64)


if __name__ == "__main__":
    unittest.main()
