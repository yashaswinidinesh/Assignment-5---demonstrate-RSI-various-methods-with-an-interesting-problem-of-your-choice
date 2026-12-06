"""Thin runner matching the README's documented `python part1_budget_rsi/demo.py` command."""
import numpy as np
from common.flaky_env import make_test_suite
from common.metrics import EvalBudget, matched_budget_report
from part1_budget_rsi.scorer import budget_rsi_repair, naive_full_sweep_repair


def main():
    suite = make_test_suite(n_tests=1, seed=0)
    test = suite[0]
    print("Target test severities:", {k: round(v, 2) for k, v in test.severities.items()})

    budget_a = EvalBudget()
    name_a, rate_a = budget_rsi_repair(test, np.random.default_rng(1), budget_a)
    budget_b = EvalBudget()
    name_b, rate_b = naive_full_sweep_repair(test, np.random.default_rng(1), budget_b)

    print(matched_budget_report({
        "budget_rsi": {"final_pass_rate": rate_a, "budget": budget_a.spent},
        "naive_full_sweep": {"final_pass_rate": rate_b, "budget": budget_b.spent},
    }))
    print(f"\nBudget RSI picked '{name_a}' using {budget_a.spent} test runs.")
    print(f"Naive sweep picked '{name_b}' using {budget_b.spent} test runs (every candidate evaluated in full).")


if __name__ == "__main__":
    main()
