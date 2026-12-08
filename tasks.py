"""Seeded synthetic reasoning tasks and deterministic solver stand-ins.

SYNTHETIC DATA ONLY. There is no LLM here and no real reasoning. Each
task instance is a pair of planted numbers:

    required_tokens -- the reasoning budget the instance needs
    slips           -- True if the stand-in solver gets it wrong anyway

The deterministic solver stand-in succeeds iff the granted budget is at
least required_tokens and the instance does not slip. On success (or a
slip) the solver EARLY-TERMINATES at required_tokens: it never burns
more budget than the instance needs. On a budget shortfall it burns the
whole granted budget and fails.

Each task class plants a ground-truth KNEE: the budget at which accuracy
saturates, because no instance in the class needs more than the knee.
One class plants NO knee: its instances keep needing more budget across
the whole grid, so accuracy never plateaus inside the measured range.
Any accuracy pattern this produces is a synthetic artifact of these
planted numbers -- it says nothing about real models.
"""
from __future__ import annotations

import random

# Budget grid (tokens), doubling steps.
BUDGETS = [16, 32, 64, 128, 256, 512, 1024]

DEFAULT_SEED = 42
INSTANCES_PER_CLASS = 200

# Planted task classes. knee=None means: no knee inside the grid.
# required tokens are drawn uniformly in [min_req, knee] for knee classes
# and in [min_req, max_req] (beyond the grid) for the no-knee class.
TASK_CLASSES = {
    "short_chain": {
        "knee": 64, "min_req": 8, "slip_rate": 0.08,
        "blurb": "Short multi-step chains; saturates early.",
    },
    "medium_chain": {
        "knee": 128, "min_req": 16, "slip_rate": 0.10,
        "blurb": "Medium chains; saturates mid-grid.",
    },
    "long_chain": {
        "knee": 512, "min_req": 32, "slip_rate": 0.12,
        "blurb": "Long chains; saturates late.",
    },
    "no_knee_open_ended": {
        "knee": None, "min_req": 16, "max_req": 8192, "slip_rate": 0.05,
        "blurb": "Open-ended instances whose needs keep growing past "
                 "the grid; accuracy never plateaus in range.",
    },
}

# The single planted early-termination boundary case: one instance whose
# required_tokens lands EXACTLY on a grid budget.
BOUNDARY_REQUIRED = 128
BOUNDARY_SLIPS = False


def _check_class(task_class):
    if task_class not in TASK_CLASSES:
        raise ValueError(f"unknown task class: {task_class}")


def generate_instances(task_class, n=INSTANCES_PER_CLASS, seed=DEFAULT_SEED):
    """Deterministic list of {required_tokens, slips} for a task class."""
    _check_class(task_class)
    if n < 1:
        raise ValueError("n must be >= 1")
    spec = TASK_CLASSES[task_class]
    hi = spec["knee"] if spec["knee"] is not None else spec["max_req"]
    rng = random.Random(seed + sum(ord(c) for c in task_class))
    out = []
    for _ in range(n):
        if spec["knee"] is None:
            # Log-uniform needs: a roughly constant fraction of the
            # remaining instances becomes solvable per budget doubling,
            # so accuracy keeps climbing across the whole grid.
            req = int(spec["min_req"] * (2 ** (rng.random() * 9)))
            req = min(req, hi)
        else:
            req = rng.randint(spec["min_req"], hi)
        out.append({
            "required_tokens": req,
            "slips": rng.random() < spec["slip_rate"],
        })
    return out


def solve(instance, budget):
    """Run the deterministic stand-in solver on one instance.

    Returns {correct, tokens_used}. Early termination: a solver that has
    what it needs stops at required_tokens instead of burning `budget`.
    A budget shortfall burns the full budget and fails.
    """
    if budget < 1:
        raise ValueError("budget must be >= 1")
    req = instance["required_tokens"]
    if budget < req:
        return {"correct": False, "tokens_used": budget}
    return {"correct": not instance["slips"], "tokens_used": req}


def boundary_instance():
    """The one planted boundary instance (required == a grid budget)."""
    return {"required_tokens": BOUNDARY_REQUIRED, "slips": BOUNDARY_SLIPS}


def run_curve(task_class, budgets=BUDGETS, n=INSTANCES_PER_CLASS,
              seed=DEFAULT_SEED):
    """Accuracy and cost-per-correct at each budget for one class.

    Returns a list of {budget, accuracy, total_tokens, n_correct,
    cost_per_correct} in grid order. cost_per_correct is total tokens
    actually used (early termination credited) divided by the number of
    correct answers; None when nothing is correct.
    """
    instances = generate_instances(task_class, n=n, seed=seed)
    rows = []
    for budget in budgets:
        total_tokens, n_correct = 0, 0
        for inst in instances:
            r = solve(inst, budget)
            total_tokens += r["tokens_used"]
            n_correct += 1 if r["correct"] else 0
        rows.append({
            "budget": budget,
            "accuracy": round(n_correct / len(instances), 6),
            "total_tokens": total_tokens,
            "n_correct": n_correct,
            "cost_per_correct": (round(total_tokens / n_correct, 6)
                                 if n_correct else None),
        })
    return rows
