# reasoning-budget-eval-kit

**How much reasoning budget is enough? This kit tests a knee-finder — and a cost-per-correct pick — against ground truth it planted itself: known knees, one class with no knee at all, and one exact boundary case. If the finder can't recover knees it can see, it has no business advising on knees it can't.**

Token-efficient reasoning work keeps asking the same practical question: accuracy climbs with reasoning budget, then flattens — where is the knee, and what does each correct answer cost on either side of it? The honest way to evaluate a knee-finding *method* is not to run it on a real model and admire the curve it draws (that is circular: the "knee" is whatever the finder says it is). It is to plant knees at known budgets, run the finder blind, and measure the detection error. That is what this repo does, end to end, with seeded synthetic tasks and deterministic solver stand-ins.

> **Synthetic data only.** The "solvers" are deterministic stand-ins — an instance carries a planted `required_tokens` and a slip flag, and the stand-in succeeds iff the budget covers the requirement and the instance does not slip. No LLM, no real reasoning, no network, no API keys. **Every effect size in this README is a synthetic artifact of the planted numbers** and says nothing about any real model.

Stdlib-only Python 3. Zero third-party imports.

## Motivation

Motivated by the Hub spotlight arXiv:2612.10965 (Dec 7, 2026) on token-efficient reasoning — the observation that reasoning tokens buy accuracy with sharply diminishing returns. This kit is an independent, synthetic methods artifact: it does **not** reproduce that paper's experiments or claim its figures; it tests whether a simple knee-finder and cost-per-correct rule can recover *planted* diminishing-returns structure.

## The headline: planted knees recovered exactly — and the no-knee control holds

Four task classes, 200 instances each, budgets doubling 16 → 1024 tokens. The finder (first budget after which every subsequent per-doubling accuracy gain stays below ε = 0.03; a knee at the final grid point is unconfirmable by construction and never reported):

| Task class | Planted knee | Found knee | Error (grid steps) | Plateau accuracy |
|---|---|---|---|---|
| short_chain | 64 | 64 | **0** | 0.895 |
| medium_chain | 128 | 128 | **0** | 0.900 |
| long_chain | 512 | 512 | **0** | 0.910 |
| no_knee_open_ended | **none** | **none** | — (agreement) | still climbing: 0.70 at 1024 |

Mean knee-detection error across the three knee classes: **0.0 grid steps**. The control matters as much as the hits: the no-knee class (log-uniform token needs stretching past the grid) climbs 0.01 → 0.135 → 0.245 → 0.355 → 0.485 → 0.58 → 0.70 and the finder correctly returns *no knee* instead of inventing one at the last budget it can see.

## Accuracy-vs-budget and cost-per-correct, per class

Cost-per-correct is total tokens *actually used* ÷ correct answers. Solvers early-terminate at an instance's requirement, so past the knee the cost-per-correct goes flat instead of punishing the larger budget — the budget you *grant* is not the budget you *spend* when the solver stops on its own.

| Class | Budget → accuracy (cost-per-correct) |
|---|---|
| short_chain | 16 → 0.09 (172.7) · 32 → 0.31 (91.1) · **64 → 0.895 (43.8)** · 128 → 0.895 (43.8) · 256 → 0.895 (43.8) · 512 → 0.895 (43.8) · 1024 → 0.895 (43.8) |
| medium_chain | 16 → 0.005 (3200) · 32 → 0.105 (296.7) · 64 → 0.39 (140.4) · **128 → 0.90 (80.4)** · 256 → 0.90 (80.4) · 512 → 0.90 (80.4) · 1024 → 0.90 (80.4) |
| long_chain | 16 → 0.00 (—) · 32 → 0.01 (3200) · 64 → 0.06 (1051.3) · 128 → 0.165 (718.0) · 256 → 0.355 (586.9) · **512 → 0.91 (311.0)** · 1024 → 0.91 (311.0) |
| no_knee_open_ended | 16 → 0.01 (1600) · 32 → 0.135 (227.0) · 64 → 0.245 (230.2) · 128 → 0.355 (280.3) · 256 → 0.485 (351.4) · 512 → 0.58 (495.5) · 1024 → 0.70 (655.3) |

The cost-per-correct method under test — *cheapest budget (by cost-per-correct) whose accuracy is within 0.02 of the best* — picks **64 / 128 / 512** for the three knee classes: exactly the planted knees. For the no-knee class it picks the largest budget (1024), which is the honest answer there too: with no plateau in range, the tolerance rule has nothing cheaper to point at, and the rising cost-per-correct (227 → 655) is the quantitative warning that this class is not done buying accuracy.

## The planted boundary case: early termination, exactly at the edge

Early termination is folded in as **one** planted boundary case, not a subsystem: a single instance with `required_tokens = 128`, exactly on a grid point.

| Budget | Correct? | Tokens used |
|---|---|---|
| 127 | no | 127 (shortfall burns the grant) |
| 128 | yes | 128 |
| 256 | yes | **128** (terminated early; did not burn the grant) |

Eval G3 pins all three rows exactly. This is the whole early-termination story of the kit, stated once, tested once — no separate scheduler, no speculative machinery.

## An honest note on the method

The knee finder is **not new, and this repo does not present it as new**. It is the standard marginal-gain threshold rule: the knee is where per-doubling accuracy gains fall below a stated ε and stay there. The contribution is the discipline around it: planted ground-truth knees so the error is *measured* (0.0 steps here — on this synthetic structure, with these slip rates), a no-knee control class the finder must refuse to call, an explicit unconfirmable-final-point rule, early termination credited in the cost accounting, and the boundary case pinned exactly. A finder that had failed any of these would have been reported failing; the evals are the contract, not decoration.

## Quickstart

```bash
python3 cli.py report     # curves -> knee detection vs planted truth (JSON)
python3 cli.py check; echo $?   # 0 = finder + cost method pass vs planted truth
python3 demo.py           # end to end with asserts
python3 -m unittest discover -s tests   # 26 tests
python3 evals/run_evals.py              # 10 golden evals
```

`check` exit codes: **0** = planted knees recovered within one grid step, no-knee class reported as no-knee, boundary case exact; **1** = the method fails planted truth; **2** = bad input (e.g. epsilon outside (0, 1), or a named input file that does not exist). `report` accepts `--task-class`, `--seed`, and `--epsilon`.

## How this maps to a customer POC

- **Pre-declared budget grid:** the customer fixes the reasoning budgets to probe and the accuracy target *before* anyone tunes anything — the grid and ε are inputs, not post-hoc choices.
- **Knee with a receipt:** the recommended operating budget ships with the full accuracy-vs-budget curve and the cost-per-correct at every grid point, so "stop at 128" is a number with a table behind it, not a vibe.
- **No-knee honesty:** if accuracy is still climbing at the top of the grid, the POC says so — and quotes the rising cost-per-correct — instead of manufacturing a plateau at the largest budget tested.
- **Early termination credited:** cost is tokens actually used, so a solver that stops when it is done is not charged for the budget it was merely granted.

## Architecture

| Module | Job |
|---|---|
| `tasks.py` | Seeded synthetic task classes with planted knees (and one planted no-knee), deterministic solver stand-ins with early termination, accuracy/cost curves, the single boundary instance |
| `finder.py` | The method under test: marginal-gain knee finder, knee-error in grid steps, cost-per-correct operating-point pick |
| `report.py` | Curves → knee detection vs planted truth → cost picks, plus the exact boundary-case check |
| `cli.py` | `demo` / `report` / `check` (exit 0/1/2) |
| `demo.py` | End to end with asserts: knees, no-knee control, cost picks, boundary case, check gate |

## Evals

`python3 evals/run_evals.py` → **10/10 golden evals**, report committed at `evals/eval_report.json`:

- **G1** knee finder recovers every planted knee exactly (0 grid steps; mean error 0.0)
- **G2** no-knee class reported as no-knee (finder returns None on a still-climbing curve)
- **G3** planted early-termination boundary case exact (127 fails / 128 succeeds / 256 uses only 128)
- **G4** cost-per-correct pick lands on the planted knee for every knee class
- **G5** accuracy at the planted knee equals the plateau (> 0.85) for every knee class
- **G6** cost-per-correct reported per budget per class, positive wherever defined
- **G7** early termination: tokens used never exceed the requirement once the budget covers it
- **G8** CLI `check` exit codes 0 / 2 / 2 (pass / bad epsilon / missing file)
- **G9** full report deterministic: same seed → identical report
- **G10** finder is not a plateau-always heuristic: a still-climbing hand curve returns None

Unit tests: `python3 -m unittest discover -s tests` → **26 tests**, covering hand-computed solver outcomes (shortfall, slip, exact boundary), generation determinism and planted-need bounds, monotone curves that plateau at the knee, finder behaviour on hand curves (including the unconfirmable final point), CLI exit codes, and a no-network guard (sockets blocked).

## Scope and honest limits

- **Synthetic, planted knees.** The knees are built in at known budgets, so "the finder recovers them" proves the machinery on this structure — clean plateaus, uniform/log-uniform needs, independent slips. Real reasoning curves are noisier, non-monotone in places, and their knees (if any) are not planted for your convenience.
- **The solvers are deterministic stand-ins.** Nothing here reasons. Accuracy patterns, plateau heights, and every cost number are artifacts of `required_tokens` draws and slip rates chosen for this kit.
- **ε is a stated convention.** ε = 0.03 per doubling decides what "flat" means; a different ε can move a found knee by a grid step on a noisier curve. The kit exposes it as a CLI flag rather than hiding it.
- **Grid resolution.** Knees are only measurable at grid points; a real knee between 128 and 256 is reported as one of them, with the error metric honest about the step size.
- **Early termination is one boundary case.** Real early-exit behaviour (confidence thresholds, verifier-triggered stops) is richer than "stops at the requirement"; this kit deliberately models only the planted exact-fit case.

## Why this project

Forward-deployed AI work runs on other people's token budgets. "Give it more reasoning" is the most expensive default in the field, and the fix is a method you have *validated*: plant the ground truth, measure the finder's error, include the control where the right answer is "there is no knee here", and publish the cost-per-correct table next to the recommendation. This repo shows that discipline end to end on a problem small enough to verify completely.

## License

MIT — see LICENSE.
