"""
Synthetic flaky-test environment (laptop-scale, seeded).

Each test is a small bundle of 4 underlying "flakiness causes":
  timing, shared_state, test_order, randomness

Each cause has a severity in [0, 1]. The test's true per-run failure
probability is a noisy combination of active causes' severities. We only
ever *observe* flakiness by actually running the test n times (like a real
CI system would) -- the agent never sees the true severities directly.
"""
import numpy as np

CAUSES = ["timing", "shared_state", "test_order", "randomness"]


class FlakyTest:
    def __init__(self, name: str, severities: dict, rng: np.random.Generator):
        self.name = name
        self.severities = severities  # cause -> [0,1]
        self.rng = rng

    def true_fail_prob(self) -> float:
        # causes compound roughly independently
        p_pass = 1.0
        for c in CAUSES:
            p_pass *= (1.0 - self.severities.get(c, 0.0) * 0.6)
        return 1.0 - p_pass

    def run_once(self) -> bool:
        """Returns True if the test PASSED this run."""
        return self.rng.random() > self.true_fail_prob()

    def run_n(self, n: int) -> float:
        """Observed pass rate over n executions -- the only thing an agent
        or evaluator can actually measure (cost = n test runs)."""
        passes = sum(self.run_once() for _ in range(n))
        return passes / n


def make_test_suite(n_tests: int = 12, seed: int = 0) -> list[FlakyTest]:
    rng = np.random.default_rng(seed)
    suite = []
    for i in range(n_tests):
        # each test is dominated by 1-2 causes, a little noise on the rest
        n_active = rng.integers(1, 3)
        active = rng.choice(CAUSES, size=n_active, replace=False)
        severities = {c: (rng.uniform(0.5, 0.95) if c in active else rng.uniform(0.0, 0.15)) for c in CAUSES}
        suite.append(FlakyTest(f"test_{i:02d}", severities, rng))
    return suite
