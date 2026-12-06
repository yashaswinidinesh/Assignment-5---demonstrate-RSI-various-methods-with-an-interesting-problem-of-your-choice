"""
Budget RSI: a linear readout predicts an edit's held-out pass-rate
improvement from (parent pass rate + diff features), fit on a small
*steering split* of fully-evaluated (edit, outcome) pairs. Most candidate
edits are then scored for FREE (no test runs) and only the top-K are
actually spent evaluation budget on.
"""
import numpy as np
from common.edits import EDIT_CATALOG, apply_edit, diff_features
from common.flaky_env import FlakyTest


def collect_steering_split(test: FlakyTest, n_steering_edits: int, n_runs: int,
                            rng: np.random.Generator, budget):
    """Fully evaluate a handful of edits to fit the linear readout."""
    edit_names = list(EDIT_CATALOG.keys())
    chosen = rng.choice(edit_names, size=min(n_steering_edits, len(edit_names)), replace=False)
    X, y = [], []
    parent_rate = test.run_n(n_runs)
    budget.charge(n_runs, "steering:parent_rate")
    for name in chosen:
        new_sev = apply_edit(test, name, rng)
        shadow = FlakyTest(test.name, new_sev, rng)
        observed = shadow.run_n(n_runs)
        budget.charge(n_runs, f"steering:{name}")
        X.append(np.concatenate([[parent_rate], diff_features(name)]))
        y.append(observed - parent_rate)  # improvement
    return np.array(X), np.array(y), parent_rate


def fit_linear_readout(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Closed-form ridge regression (small, stable on a handful of points)."""
    lam = 1e-2
    Xb = np.hstack([X, np.ones((len(X), 1))])
    w = np.linalg.solve(Xb.T @ Xb + lam * np.eye(Xb.shape[1]), Xb.T @ y)
    return w


def score_all_edits_free(w: np.ndarray, parent_rate: float) -> dict[str, float]:
    """Score EVERY candidate edit using only the fitted readout -- zero
    additional test runs spent."""
    scores = {}
    for name in EDIT_CATALOG:
        feat = np.concatenate([[parent_rate], diff_features(name), [1.0]])
        scores[name] = float(feat @ w)
    return scores


def budget_rsi_repair(test: FlakyTest, rng: np.random.Generator, budget,
                       n_steering_edits=4, n_runs=15, top_k=2) -> tuple[str, float]:
    X, y, parent_rate = collect_steering_split(test, n_steering_edits, n_runs, rng, budget)
    w = fit_linear_readout(X, y)
    scores = score_all_edits_free(w, parent_rate)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    best_name, best_rate = None, -1
    for name, _ in ranked[:top_k]:
        new_sev = apply_edit(test, name, rng)
        shadow = FlakyTest(test.name, new_sev, rng)
        observed = shadow.run_n(n_runs)
        budget.charge(n_runs, f"verify_top_k:{name}")
        if observed > best_rate:
            best_name, best_rate = name, observed
    return best_name, best_rate


def naive_full_sweep_repair(test: FlakyTest, rng: np.random.Generator, budget, n_runs=15):
    """Baseline: fully evaluate EVERY candidate edit (no scoring shortcut)."""
    best_name, best_rate = None, -1
    for name in EDIT_CATALOG:
        new_sev = apply_edit(test, name, rng)
        shadow = FlakyTest(test.name, new_sev, rng)
        observed = shadow.run_n(n_runs)
        budget.charge(n_runs, f"full_sweep:{name}")
        if observed > best_rate:
            best_name, best_rate = name, observed
    return best_name, best_rate
