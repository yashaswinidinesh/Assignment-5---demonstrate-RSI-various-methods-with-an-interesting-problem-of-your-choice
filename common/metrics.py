"""Shared metrics: pass rate, evaluation cost, and matched-budget comparison."""
from dataclasses import dataclass, field


@dataclass
class EvalBudget:
    """Tracks how many actual test executions ("runs") a method has spent --
    this is the real-world cost RSI methods are trying to economize on."""
    spent: int = 0
    log: list = field(default_factory=list)

    def charge(self, n_runs: int, label: str = ""):
        self.spent += n_runs
        self.log.append((label, n_runs))

    def __repr__(self):
        return f"EvalBudget(spent={self.spent})"


def matched_budget_report(results: dict[str, dict]) -> str:
    """results: method_name -> {'final_pass_rate': float, 'budget': int}"""
    lines = ["Method               Final pass rate   Eval budget (test runs)"]
    for name, r in results.items():
        lines.append(f"{name:<20} {r['final_pass_rate']:>14.3f}   {r['budget']:>10d}")
    return "\n".join(lines)
