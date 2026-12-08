"""Golden evals for reasoning-budget-eval-kit.

Deterministic: eval_report.json is byte-identical across runs
(no timestamps, no temp paths). Run: python3 evals/run_evals.py
"""
from __future__ import annotations

import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cli import main as cli_main  # noqa: E402
from finder import find_knee  # noqa: E402
from report import build_report  # noqa: E402
from tasks import BUDGETS, boundary_instance, run_curve, solve  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(name, passed, detail=""):
    RESULTS.append({"name": name, "passed": bool(passed), "detail": detail})
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}"
          + (f" - {detail}" if detail else ""))
    return passed


def _run_cli(argv):
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return cli_main(argv)


def main():
    print("== golden evals: reasoning-budget-eval-kit ==")
    report = build_report()
    classes = report["classes"]

    knee_errs = {n: c["knee_error_steps"] for n, c in classes.items()
                 if c["planted_knee"] is not None}
    check("G1 knee finder recovers every planted knee exactly (0 steps)",
          all(e == 0 for e in knee_errs.values())
          and report["mean_knee_error_steps"] == 0.0,
          f"errors={knee_errs} mean={report['mean_knee_error_steps']}")

    nk = classes["no_knee_open_ended"]
    check("G2 no-knee class is reported as no-knee (finder returns None)",
          nk["planted_knee"] is None and nk["found_knee"] is None
          and report["no_knee_correctly_reported"] is True,
          f"found_knee={nk['found_knee']} "
          f"accuracies={[r['accuracy'] for r in nk['curve']]}")

    b = report["boundary_case"]
    check("G3 planted early-termination boundary case is exact",
          b["passed"] is True and b["below"]["correct"] is False
          and b["exact"]["tokens_used"] == b["required_tokens"]
          and b["above"]["tokens_used"] == b["required_tokens"],
          f"required={b['required_tokens']} below={b['below']} "
          f"exact={b['exact']} above={b['above']}")

    picks_ok = all(
        c["cost_pick"]["budget"] == c["planted_knee"]
        for c in classes.values() if c["planted_knee"] is not None)
    check("G4 cost-per-correct pick lands on the planted knee per class",
          picks_ok,
          " ".join(f"{n}={c['cost_pick']['budget']}"
                   for n, c in sorted(classes.items())))

    plateau_ok = True
    for c in classes.values():
        if c["planted_knee"] is None:
            continue
        ki = BUDGETS.index(c["planted_knee"])
        accs = [r["accuracy"] for r in c["curve"]]
        plateau_ok = plateau_ok and accs[ki] == accs[-1] and accs[ki] > 0.85
    check("G5 accuracy at the planted knee equals the plateau (> 0.85)",
          plateau_ok,
          " ".join(f"{n}={[r['accuracy'] for r in c['curve']]}"
                   for n, c in sorted(classes.items())
                   if c["planted_knee"] is not None))

    cpc_ok = all(
        row["cost_per_correct"] is not None and row["cost_per_correct"] > 0
        for c in classes.values() for row in c["curve"]
        if row["n_correct"] > 0)
    check("G6 cost-per-correct reported per budget per class, positive "
          "where defined", cpc_ok,
          f"classes={len(classes)} budgets={len(BUDGETS)}")

    inst = boundary_instance()
    et_ok = all(solve(inst, b_)["tokens_used"] <= inst["required_tokens"]
                for b_ in BUDGETS if b_ >= inst["required_tokens"])
    curve = run_curve("medium_chain")
    et_ok = et_ok and all(
        row["total_tokens"] <= 200 * row["budget"] for row in curve)
    check("G7 early termination: tokens used never exceed the need when "
          "the budget covers it", et_ok,
          f"boundary req={inst['required_tokens']}")

    codes = (_run_cli(["check"]), _run_cli(["check", "--epsilon", "0"]),
             _run_cli(["check", "--input", "/tmp/no-such-reasoning-xyz.json"]))
    check("G8 CLI check exit codes 0 / 2 / 2 (pass / bad epsilon / "
          "missing file)", codes == (0, 2, 2), f"codes={codes}")

    again = build_report()
    check("G9 full report is deterministic (same seed -> same report)",
          json.dumps(report, sort_keys=True)
          == json.dumps(again, sort_keys=True),
          "two build_report() calls byte-identical as JSON")

    hand = find_knee([10, 20, 40, 80, 160], [0.1, 0.3, 0.5, 0.7, 0.9])
    check("G10 finder is not a plateau-always heuristic: a still-climbing "
          "hand curve returns None", hand is None, f"found={hand}")

    passed = sum(1 for r in RESULTS if r["passed"])
    headline = {
        n: {"planted_knee": c["planted_knee"], "found_knee": c["found_knee"],
            "knee_error_steps": c["knee_error_steps"],
            "cost_pick": c["cost_pick"]}
        for n, c in sorted(classes.items())}
    payload = {"total": len(RESULTS), "passed": passed,
               "failed": len(RESULTS) - passed, "results": RESULTS,
               "headline": {"classes": headline,
                            "mean_knee_error_steps":
                                report["mean_knee_error_steps"],
                            "boundary_case": report["boundary_case"]}}
    with open(os.path.join(HERE, "eval_report.json"), "w",
              encoding="utf-8") as fh:
        fh.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"\n{passed}/{len(RESULTS)} golden evals passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
