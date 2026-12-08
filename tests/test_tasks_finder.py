import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from finder import cheapest_within, find_knee, knee_error_steps
from tasks import (BUDGETS, TASK_CLASSES, boundary_instance,
                   generate_instances, run_curve, solve)


class TestSolver(unittest.TestCase):
    def test_shortfall_burns_budget_and_fails(self):
        self.assertEqual(solve({"required_tokens": 100, "slips": False}, 50),
                         {"correct": False, "tokens_used": 50})

    def test_sufficient_budget_early_terminates(self):
        self.assertEqual(solve({"required_tokens": 100, "slips": False}, 900),
                         {"correct": True, "tokens_used": 100})

    def test_slip_fails_but_still_terminates(self):
        self.assertEqual(solve({"required_tokens": 100, "slips": True}, 900),
                         {"correct": False, "tokens_used": 100})

    def test_exact_budget_boundary(self):
        inst = boundary_instance()
        req = inst["required_tokens"]
        self.assertFalse(solve(inst, req - 1)["correct"])
        self.assertTrue(solve(inst, req)["correct"])
        self.assertEqual(solve(inst, req * 2)["tokens_used"], req)

    def test_bad_budget_rejected(self):
        with self.assertRaises(ValueError):
            solve({"required_tokens": 1, "slips": False}, 0)


class TestGeneration(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(generate_instances("medium_chain", seed=3),
                         generate_instances("medium_chain", seed=3))

    def test_knee_class_requirements_within_knee(self):
        for name, spec in TASK_CLASSES.items():
            if spec["knee"] is not None:
                insts = generate_instances(name)
                self.assertTrue(all(i["required_tokens"] <= spec["knee"]
                                    for i in insts), name)

    def test_no_knee_class_exceeds_grid(self):
        insts = generate_instances("no_knee_open_ended")
        self.assertTrue(any(i["required_tokens"] > BUDGETS[-1]
                            for i in insts))

    def test_unknown_class_rejected(self):
        with self.assertRaises(ValueError):
            generate_instances("nope")


class TestCurves(unittest.TestCase):
    def test_accuracy_monotone_and_plateaus_at_knee(self):
        for name, spec in TASK_CLASSES.items():
            curve = run_curve(name)
            accs = [r["accuracy"] for r in curve]
            self.assertEqual(accs, sorted(accs), name)
            if spec["knee"] is not None:
                ki = BUDGETS.index(spec["knee"])
                self.assertEqual(accs[ki], accs[-1], name)

    def test_cost_per_correct_none_when_no_correct(self):
        curve = run_curve("long_chain")
        self.assertIsNone(curve[0]["cost_per_correct"])
        self.assertEqual(curve[0]["n_correct"], 0)


class TestFinder(unittest.TestCase):
    def test_finds_planted_knees(self):
        for name, spec in TASK_CLASSES.items():
            if spec["knee"] is None:
                continue
            curve = run_curve(name)
            found = find_knee(BUDGETS, [r["accuracy"] for r in curve])
            self.assertEqual(found, spec["knee"], name)

    def test_no_knee_class_returns_none(self):
        curve = run_curve("no_knee_open_ended")
        self.assertIsNone(find_knee(BUDGETS,
                                    [r["accuracy"] for r in curve]))

    def test_flat_curve_has_no_confirmed_knee(self):
        # A knee at the last-but-one point needs a confirming gain after
        # it; a curve flat only at the very end is unconfirmed.
        self.assertIsNone(find_knee([1, 2, 4], [0.5, 0.5, 0.9]))

    def test_hand_curve(self):
        budgets = [10, 20, 40, 80, 160]
        self.assertEqual(find_knee(budgets, [0.1, 0.4, 0.8, 0.81, 0.82]), 40)
        self.assertIsNone(find_knee(budgets, [0.1, 0.3, 0.5, 0.7, 0.9]))

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError):
            find_knee([1, 2], [0.1, 0.2])
        with self.assertRaises(ValueError):
            find_knee([2, 1, 4], [0.1, 0.2, 0.3])
        with self.assertRaises(ValueError):
            find_knee([1, 2, 4], [0.1, 0.2, 0.3], epsilon=0)

    def test_error_steps(self):
        self.assertEqual(knee_error_steps(64, 128, BUDGETS), 1)
        self.assertEqual(knee_error_steps(64, 64, BUDGETS), 0)
        self.assertIsNone(knee_error_steps(None, 64, BUDGETS))
        self.assertIsNone(knee_error_steps(64, None, BUDGETS))

    def test_cheapest_within_picks_knee(self):
        for name, spec in TASK_CLASSES.items():
            if spec["knee"] is None:
                continue
            pick = cheapest_within(run_curve(name))
            self.assertEqual(pick["budget"], spec["knee"], name)


if __name__ == "__main__":
    unittest.main()
