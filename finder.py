"""The knee finder and the cost-per-correct method under test.

The method is deliberately simple and is the thing being MEASURED, not
assumed: walk the accuracy-vs-budget curve and call the knee the first
budget after which every subsequent per-doubling accuracy gain stays
below `epsilon`. If the gains never stay below epsilon, there is no
knee in range and the finder must say so (None) -- a class with no
planted knee is the control that keeps the finder honest.

Knee-detection error is measured in grid steps (doublings): 0 means the
finder landed exactly on the planted knee, 1 means one doubling off.
"""
from __future__ import annotations

DEFAULT_EPSILON = 0.03


def find_knee(budgets, accuracies, epsilon=DEFAULT_EPSILON):
    """Return the knee budget, or None if the curve never plateaus.

    budgets/accuracies are parallel lists in increasing budget order.
    The knee is the first budget b_i (i >= 1) such that every gain
    accuracies[j+1] - accuracies[j] for j >= i is < epsilon. Returns
    None when no such budget exists (curve still climbing at the end)
    or when the inputs are degenerate.
    """
    if len(budgets) != len(accuracies) or len(budgets) < 3:
        raise ValueError("need >= 3 paired budget/accuracy points")
    if any(budgets[i] >= budgets[i + 1] for i in range(len(budgets) - 1)):
        raise ValueError("budgets must be strictly increasing")
    if epsilon <= 0:
        raise ValueError("epsilon must be > 0")
    gains = [accuracies[i + 1] - accuracies[i]
             for i in range(len(accuracies) - 1)]
    # i stops at len-2: a knee at the final grid point can never be
    # confirmed, because no subsequent gain exists to show the plateau.
    for i in range(1, len(budgets) - 1):
        if all(g < epsilon for g in gains[i:]):
            return budgets[i]
    return None


def knee_error_steps(planted_knee, found_knee, budgets):
    """Absolute knee-detection error in grid steps; None if either side
    has no knee (the no-knee agreement case is scored separately)."""
    if planted_knee is None or found_knee is None:
        return None
    return abs(budgets.index(found_knee) - budgets.index(planted_knee))


def cheapest_within(curve, tolerance=0.02):
    """Cost-per-correct method: the cheapest budget (by cost-per-correct)
    whose accuracy is within `tolerance` of the curve's best accuracy.

    Returns the curve row, or None for an empty curve. This is the
    operating point a practitioner would actually pick.
    """
    if not curve:
        return None
    best_acc = max(r["accuracy"] for r in curve)
    candidates = [r for r in curve
                  if r["accuracy"] >= best_acc - tolerance
                  and r["cost_per_correct"] is not None]
    if not candidates:
        return None
    return min(candidates, key=lambda r: (r["cost_per_correct"], r["budget"]))
