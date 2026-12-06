"""
Candidate repair edits, each targeting one or more flakiness causes, plus an
8-dim "diff feature" vector describing the edit textually -- this is what
Budget RSI's linear readout gets to see *without* running the test.
"""
import numpy as np

# name -> (causes it helps, strength of help, 8-dim diff feature vector)
# feature order: [lines_changed, adds_retry, mocks_time, isolates_state,
#                 fixes_seed, reorders_assertions, touches_setup, touches_teardown]
EDIT_CATALOG = {
    "add_retry": (["timing", "randomness"], 0.55, [8, 1, 0, 0, 0, 0, 0, 0]),
    "mock_clock": (["timing"], 0.70, [15, 0, 1, 0, 0, 0, 1, 0]),
    "isolate_fixture": (["shared_state"], 0.75, [22, 0, 0, 1, 0, 0, 1, 1]),
    "fix_seed": (["randomness"], 0.80, [4, 0, 0, 0, 1, 0, 1, 0]),
    "sort_before_assert": (["test_order"], 0.65, [6, 0, 0, 0, 0, 1, 0, 0]),
    "add_teardown_reset": (["shared_state", "test_order"], 0.50, [12, 0, 0, 1, 0, 0, 0, 1]),
    "noop_cosmetic": ([], 0.0, [2, 0, 0, 0, 0, 0, 0, 0]),  # a plausible-looking but useless edit
    "wrong_fix_add_sleep": (["timing"], 0.15, [3, 0, 0, 0, 0, 0, 0, 0]),  # weak/superstitious fix
}


def apply_edit(test, edit_name: str, rng: np.random.Generator):
    """Returns a NEW severities dict as if this edit were applied (does not
    mutate the original test -- the caller decides whether to keep it)."""
    causes_helped, strength, _ = EDIT_CATALOG[edit_name]
    new_sev = dict(test.severities)
    for c in causes_helped:
        new_sev[c] = max(0.0, new_sev[c] * (1 - strength))
    # tiny chance any edit introduces a NEW minor issue (realistic: fixes
    # aren't free) -- keeps the problem honest rather than monotonic
    if rng.random() < 0.05:
        c = rng.choice([c for c in new_sev if c not in causes_helped] or list(new_sev))
        new_sev[c] = min(1.0, new_sev[c] + 0.1)
    return new_sev


def diff_features(edit_name: str) -> np.ndarray:
    return np.array(EDIT_CATALOG[edit_name][2], dtype=float)
