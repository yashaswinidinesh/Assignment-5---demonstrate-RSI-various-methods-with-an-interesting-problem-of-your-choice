"""
RSIFlow: a meta-agent re-orchestrates the *workflow itself* as the
bottleneck moves between stages -- early on diagnosis is the slow step
(many candidate edits, little signal), later verification is (need more
repeated runs to confirm a borderline-good edit actually holds up).
"""
import numpy as np
from common.flaky_env import FlakyTest
from common.edits import EDIT_CATALOG, apply_edit
from common.metrics import EvalBudget

STAGES = ["diagnose", "verify"]


def bottleneck_signal(candidates_remaining: int, top_candidate_variance: float) -> str:
    """Heuristic the meta-agent uses to decide where the bottleneck is."""
    if candidates_remaining > 2:
        return "diagnose"  # still too many unexplored options -> spend on breadth
    if top_candidate_variance > 0.02:
        return "verify"  # down to a favorite, but noisy -> spend on confirming it
    return "done"


def rsiflow_repair(test: FlakyTest, rng: np.random.Generator, budget: EvalBudget,
                    small_n=6, verify_n=25, max_rounds=10):
    parent_rate = test.run_n(small_n)
    budget.charge(small_n, "parent_probe")

    remaining = list(EDIT_CATALOG.keys())
    scored = {}  # name -> list of observed rates so far
    stage_log = []

    for round_i in range(max_rounds):
        top_name = max(scored, key=lambda k: np.mean(scored[k])) if scored else None
        top_var = np.var(scored[top_name]) if top_name and len(scored[top_name]) > 1 else 1.0
        stage = bottleneck_signal(len(remaining), top_var)
        stage_log.append(stage)

        if stage == "done":
            break
        elif stage == "diagnose":
            # breadth: cheaply sample a new candidate with a small run count
            name = remaining.pop(0)
            new_sev = apply_edit(test, name, rng)
            shadow = FlakyTest(test.name, new_sev, rng)
            observed = shadow.run_n(small_n)
            budget.charge(small_n, f"diagnose:{name}")
            scored.setdefault(name, []).append(observed)
        else:  # verify
            # depth: spend extra runs confirming the current favorite
            new_sev = apply_edit(test, top_name, rng)
            shadow = FlakyTest(test.name, new_sev, rng)
            observed = shadow.run_n(verify_n)
            budget.charge(verify_n, f"verify:{top_name}")
            scored.setdefault(top_name, []).append(observed)

    best_name = max(scored, key=lambda k: np.mean(scored[k]))
    best_rate = float(np.mean(scored[best_name]))
    return best_name, best_rate, stage_log


def fixed_workflow_repair(test: FlakyTest, rng: np.random.Generator, budget: EvalBudget,
                           n_runs=15):
    """Baseline: a FIXED workflow (always diagnose-then-verify in equal
    proportion) that doesn't adapt to where the bottleneck actually is."""
    best_name, best_rate = None, -1
    for name in EDIT_CATALOG:
        new_sev = apply_edit(test, name, rng)
        shadow = FlakyTest(test.name, new_sev, rng)
        observed = shadow.run_n(n_runs)
        budget.charge(n_runs, f"fixed:{name}")
        if observed > best_rate:
            best_name, best_rate = name, observed
    return best_name, best_rate


def main():
    from common.flaky_env import make_test_suite
    test = make_test_suite(n_tests=1, seed=2)[0]

    budget_flow = EvalBudget()
    name_f, rate_f, stages = rsiflow_repair(test, np.random.default_rng(1), budget_flow)
    budget_fixed = EvalBudget()
    name_fx, rate_fx = fixed_workflow_repair(test, np.random.default_rng(1), budget_fixed)

    print("RSIFlow stage sequence:", stages)
    print(f"RSIFlow picked '{name_f}', rate={rate_f:.3f}, budget={budget_flow.spent}")
    print(f"Fixed workflow picked '{name_fx}', rate={rate_fx:.3f}, budget={budget_fixed.spent}")


if __name__ == "__main__":
    main()
