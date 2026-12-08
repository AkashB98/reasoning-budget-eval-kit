"""CLI: demo / report / check.

SYNTHETIC DATA ONLY -- every solver is a deterministic stand-in; no
LLM, no network, no real reasoning data.

Exit codes:
  check : 0 = knee finder + cost method pass against planted truth,
          1 = they do not, 2 = bad input
  others: 0 = success, 2 = usage / IO error
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from report import build_report  # noqa: E402
from tasks import TASK_CLASSES  # noqa: E402

EXIT_OK, EXIT_FAIL, EXIT_ERROR = 0, 1, 2


def _dump(obj):
    print(json.dumps(obj, indent=2, sort_keys=True))


def _validate(args):
    if args.epsilon <= 0 or args.epsilon >= 1:
        raise ValueError("epsilon must be in (0, 1)")
    if getattr(args, "task_class", None) and args.task_class not in TASK_CLASSES:
        raise ValueError(f"unknown task class: {args.task_class}")


def cmd_report(args):
    _validate(args)
    report = build_report(seed=args.seed, epsilon=args.epsilon)
    if args.task_class:
        report = {"task_class": args.task_class,
                  "class": report["classes"][args.task_class],
                  "budgets": report["budgets"], "epsilon": args.epsilon}
    _dump(report)
    return EXIT_OK


def cmd_check(args):
    if getattr(args, "input", None) and not os.path.exists(args.input):
        print(f"error: input not found: {args.input}", file=sys.stderr)
        return EXIT_ERROR
    _validate(args)
    report = build_report(seed=args.seed, epsilon=args.epsilon)
    for name, c in sorted(report["classes"].items()):
        print(f"{name}: planted_knee={c['planted_knee']} "
              f"found_knee={c['found_knee']} "
              f"error_steps={c['knee_error_steps']}")
    print(f"mean_knee_error_steps={report['mean_knee_error_steps']} "
          f"no_knee_correct={report['no_knee_correctly_reported']} "
          f"boundary_passed={report['boundary_case']['passed']}")
    if report["method_passes"]:
        print("check PASS: knee finder recovers planted knees, reports "
              "the no-knee class as no-knee, boundary case exact")
        return EXIT_OK
    print("check FAIL: method does not recover planted ground truth")
    return EXIT_FAIL


def cmd_demo(args):
    import demo as demo_mod
    try:
        return demo_mod.run()
    except AssertionError as exc:
        print(f"demo FAILED: {exc}", file=sys.stderr)
        return EXIT_FAIL


def build_parser():
    p = argparse.ArgumentParser(
        prog="cli.py",
        description="Reasoning budget eval kit (synthetic data only).")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, helptext in (
            ("report", cmd_report, "curves -> knee detection -> cost report"),
            ("check", cmd_check, "CI gate: 0 method passes / 1 fails / 2 error")):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("--seed", type=int, default=42)
        sp.add_argument("--epsilon", type=float, default=0.03)
        sp.add_argument("--task-class", default=None,
                        choices=sorted(TASK_CLASSES))
        sp.add_argument("--input", default=None)
        sp.set_defaults(func=fn)
    sub.add_parser("demo", help="run the end-to-end demo").set_defaults(func=cmd_demo)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
