"""Full report: curves -> knee detection vs planted truth -> cost method.

For every task class: the accuracy-vs-budget curve, cost-per-correct at
each budget, the planted knee, the found knee, and the detection error
in grid steps. The no-knee class is scored on agreement (finder must
return None). The single planted boundary instance is checked exactly.
"""
from __future__ import annotations

from finder import cheapest_within, find_knee, knee_error_steps
from tasks import (BUDGETS, INSTANCES_PER_CLASS, TASK_CLASSES,
                   boundary_instance, run_curve, solve)


def boundary_case():
    """The single planted early-termination boundary case, checked at
    budget-1, budget, and budget x2 around the exact requirement."""
    inst = boundary_instance()
    req = inst["required_tokens"]
    below = solve(inst, req - 1)
    exact = solve(inst, req)
    above = solve(inst, req * 2)
    passed = (below == {"correct": False, "tokens_used": req - 1}
              and exact == {"correct": True, "tokens_used": req}
              and above == {"correct": True, "tokens_used": req})
    return {"required_tokens": req, "below": below, "exact": exact,
            "above": above, "passed": passed}


def build_report(seed=42, epsilon=0.03):
    classes = {}
    errors = []
    for name, spec in TASK_CLASSES.items():
        curve = run_curve(name, seed=seed)
        budgets = [r["budget"] for r in curve]
        accs = [r["accuracy"] for r in curve]
        found = find_knee(budgets, accs, epsilon=epsilon)
        planted = spec["knee"]
        err = knee_error_steps(planted, found, budgets)
        if err is not None:
            errors.append(err)
        pick = cheapest_within(curve)
        classes[name] = {
            "planted_knee": planted,
            "found_knee": found,
            "knee_error_steps": err,
            "no_knee_agreement": (planted is None and found is None),
            "curve": curve,
            "cost_pick": ({"budget": pick["budget"],
                           "accuracy": pick["accuracy"],
                           "cost_per_correct": pick["cost_per_correct"]}
                          if pick else None),
        }
    knee_classes_ok = all(
        c["knee_error_steps"] is not None and c["knee_error_steps"] <= 1
        for c in classes.values() if c["planted_knee"] is not None)
    no_knee_ok = all(c["no_knee_agreement"] for c in classes.values()
                     if c["planted_knee"] is None)
    boundary = boundary_case()
    return {
        "budgets": BUDGETS,
        "instances_per_class": INSTANCES_PER_CLASS,
        "epsilon": epsilon,
        "seed": seed,
        "classes": classes,
        "mean_knee_error_steps": (round(sum(errors) / len(errors), 6)
                                  if errors else None),
        "knee_classes_within_one_step": knee_classes_ok,
        "no_knee_correctly_reported": no_knee_ok,
        "boundary_case": boundary,
        "method_passes": bool(knee_classes_ok and no_knee_ok
                              and boundary["passed"]),
    }
