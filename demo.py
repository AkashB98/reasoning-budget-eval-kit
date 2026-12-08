"""End-to-end demo: curves -> knee finder vs planted truth -> cost picks.

SYNTHETIC DATA ONLY. The solvers are deterministic stand-ins; every
stage asserts against the planted ground truth.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli import EXIT_OK, main as cli_main  # noqa: E402
from report import build_report  # noqa: E402


def run():
    print("== reasoning-budget-eval-kit demo ==")
    report = build_report()

    print("\n== 1. accuracy-vs-budget curves and knee detection ==")
    for name, c in sorted(report["classes"].items()):
        accs = " ".join(f"{r['budget']}:{r['accuracy']:.2f}"
                        for r in c["curve"])
        print(f"   {name}: {accs}")
        print(f"      planted_knee={c['planted_knee']} "
              f"found_knee={c['found_knee']} "
              f"error_steps={c['knee_error_steps']}")
        if c["planted_knee"] is not None:
            assert c["knee_error_steps"] is not None
            assert c["knee_error_steps"] <= 1, name
        else:
            assert c["found_knee"] is None, name

    print("\n== 2. cost-per-correct picks (cheapest within 0.02 of best) ==")
    for name, c in sorted(report["classes"].items()):
        pick = c["cost_pick"]
        print(f"   {name}: budget={pick['budget']} "
              f"accuracy={pick['accuracy']} "
              f"cost_per_correct={pick['cost_per_correct']}")
        assert pick["cost_per_correct"] > 0

    b = report["boundary_case"]
    print("\n== 3. planted early-termination boundary case ==")
    print(f"   required={b['required_tokens']} below={b['below']} "
          f"exact={b['exact']} above={b['above']}")
    assert b["passed"] is True

    print("\n== 4. CLI check gate ==")
    code = cli_main(["check"])
    print(f"   check exit={code}")
    assert code == EXIT_OK
    print("\nDemo OK: planted knees recovered, no-knee class reported as "
          "no-knee, boundary case exact, check gate green.")
    return 0


if __name__ == "__main__":
    sys.exit(run())
