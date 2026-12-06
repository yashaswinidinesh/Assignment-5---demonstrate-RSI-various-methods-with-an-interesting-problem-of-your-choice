"""
Second-Order RSI: diagnose *why* a repair attempt failed before patching
again, using three probes over the repair-attempt history, plus an inquiry
memory that persists diagnoses across iterations so the same mistake isn't
repeated.
"""
from dataclasses import dataclass, field


@dataclass
class Attempt:
    edit_name: str
    predicted_rate: float
    observed_rate: float


@dataclass
class InquiryMemory:
    diagnosed_ineffective: set = field(default_factory=set)
    diagnosed_oscillating: set = field(default_factory=set)
    mismatch_count: int = 0

    def blocks(self, edit_name: str) -> bool:
        return edit_name in self.diagnosed_ineffective or edit_name in self.diagnosed_oscillating


def recurrence_probe(history: list[Attempt], threshold=0.03) -> set[str]:
    """Flags edits that were tried more than once with no real improvement."""
    flagged = set()
    seen = {}
    for a in history:
        prev = seen.get(a.edit_name)
        if prev is not None and abs(a.observed_rate - prev) < threshold:
            flagged.add(a.edit_name)
        seen[a.edit_name] = a.observed_rate
    return flagged


OPPOSING_PAIRS = {
    ("add_retry", "wrong_fix_add_sleep"),
    ("mock_clock", "wrong_fix_add_sleep"),
}


def opposing_edits_probe(history: list[Attempt]) -> set[str]:
    """Flags when the agent alternates between two edits that address the
    same symptom in contradictory ways -- a sign it's thrashing, not
    improving."""
    names = [a.edit_name for a in history]
    flagged = set()
    for a, b in OPPOSING_PAIRS:
        if a in names and b in names:
            flagged |= {a, b}
    return flagged


def expectation_mismatch_probe(history: list[Attempt], threshold=0.15) -> set[str]:
    """Flags edits where the scorer's prediction and reality disagreed a
    lot -- evidence the readout is miscalibrated for this kind of edit."""
    flagged = set()
    for a in history:
        if abs(a.predicted_rate - a.observed_rate) > threshold:
            flagged.add(a.edit_name)
    return flagged


def run_all_probes(history: list[Attempt], memory: InquiryMemory) -> dict:
    rec = recurrence_probe(history)
    osc = opposing_edits_probe(history)
    mismatch = expectation_mismatch_probe(history)
    memory.diagnosed_ineffective |= rec
    memory.diagnosed_oscillating |= osc
    memory.mismatch_count += len(mismatch)
    return {"recurrence": rec, "opposing": osc, "mismatch": mismatch}
