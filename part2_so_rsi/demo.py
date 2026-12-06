"""
Demo: repair loop WITH vs WITHOUT SO-RSI diagnostics, on a test where the
naive scorer keeps getting fooled into re-trying a superstitious fix
(wrong_fix_add_sleep) that looks plausible but barely helps.
"""
import numpy as np
from common.flaky_env import FlakyTest
from common.edits import EDIT_CATALOG, apply_edit
from common.metrics import EvalBudget
from part2_so_rsi.probes import Attempt, InquiryMemory, run_all_probes

N_RUNS = 20
CANDIDATES = ["wrong_fix_add_sleep", "add_retry", "mock_clock", "noop_cosmetic", "fix_seed"]


def repair_loop(test: FlakyTest, rng: np.random.Generator, budget: EvalBudget,
                 use_so_rsi: bool, n_iters: int = 6):
    memory = InquiryMemory()
    history: list[Attempt] = []
    best_rate = test.run_n(N_RUNS)
    budget.charge(N_RUNS, "baseline")
    current = test

    for it in range(n_iters):
        # naive policy keeps re-trying the superstitious fix because it
        # "sounds right" (timing issue -> add a sleep) unless SO-RSI has
        # diagnosed it as ineffective
        order = CANDIDATES if (it % 2 == 0) else list(reversed(CANDIDATES))
        pick = None
        for name in order:
            if use_so_rsi and memory.blocks(name):
                continue
            pick = name
            break
        if pick is None:
            pick = order[0]  # nothing left to try, forced repeat

        predicted = best_rate + EDIT_CATALOG[pick][1] * 0.3  # naive optimistic estimate
        new_sev = apply_edit(current, pick, rng)
        shadow = FlakyTest(current.name, new_sev, rng)
        observed = shadow.run_n(N_RUNS)
        budget.charge(N_RUNS, f"iter{it}:{pick}")

        history.append(Attempt(pick, predicted, observed))
        if use_so_rsi:
            run_all_probes(history, memory)

        if observed > best_rate:
            best_rate = observed
            current = shadow

    return best_rate, history, memory


def main():
    rng = np.random.default_rng(42)
    test = FlakyTest("flaky_login_test", {"timing": 0.85, "shared_state": 0.1, "test_order": 0.05, "randomness": 0.1}, rng)

    budget_naive = EvalBudget()
    rate_naive, hist_naive, _ = repair_loop(test, np.random.default_rng(42), budget_naive, use_so_rsi=False)

    budget_so = EvalBudget()
    rate_so, hist_so, memory_so = repair_loop(test, np.random.default_rng(42), budget_so, use_so_rsi=True)

    print(f"Without SO-RSI: final pass rate={rate_naive:.3f}, budget={budget_naive.spent}, "
          f"attempts={[a.edit_name for a in hist_naive]}")
    print(f"With SO-RSI:    final pass rate={rate_so:.3f}, budget={budget_so.spent}, "
          f"attempts={[a.edit_name for a in hist_so]}")
    print(f"SO-RSI diagnosed as ineffective: {memory_so.diagnosed_ineffective}")
    return rate_naive, rate_so, hist_naive, hist_so, memory_so


if __name__ == "__main__":
    main()
