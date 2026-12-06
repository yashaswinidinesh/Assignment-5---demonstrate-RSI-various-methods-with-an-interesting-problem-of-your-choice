"""
Part 4 — recursive comparison at matched evaluation budget: run Budget RSI,
SO-RSI, RSIFlow, and a naive full-sweep baseline across the whole synthetic
test suite, and compare final pass-rate quality per unit of evaluation
budget spent -- the honest claim this course cares about.
"""
import numpy as np
from common.flaky_env import make_test_suite
from common.metrics import EvalBudget, matched_budget_report
from part1_budget_rsi.scorer import budget_rsi_repair, naive_full_sweep_repair
from part3_rsiflow.meta_agent import rsiflow_repair


def run_comparison(n_tests=10, seed=0):
    suite = make_test_suite(n_tests=n_tests, seed=seed)
    results = {"naive_full_sweep": {"rates": [], "budget": EvalBudget()},
               "budget_rsi": {"rates": [], "budget": EvalBudget()},
               "rsiflow": {"rates": [], "budget": EvalBudget()}}

    for i, test in enumerate(suite):
        rng = np.random.default_rng(100 + i)
        _, rate = naive_full_sweep_repair(test, rng, results["naive_full_sweep"]["budget"])
        results["naive_full_sweep"]["rates"].append(rate)

        rng = np.random.default_rng(100 + i)
        _, rate = budget_rsi_repair(test, rng, results["budget_rsi"]["budget"])
        results["budget_rsi"]["rates"].append(rate)

        rng = np.random.default_rng(100 + i)
        _, rate, _ = rsiflow_repair(test, rng, results["rsiflow"]["budget"])
        results["rsiflow"]["rates"].append(rate)

    summary = {
        name: {"final_pass_rate": float(np.mean(r["rates"])), "budget": r["budget"].spent}
        for name, r in results.items()
    }
    return summary, results


if __name__ == "__main__":
    summary, _ = run_comparison()
    print(matched_budget_report(summary))
