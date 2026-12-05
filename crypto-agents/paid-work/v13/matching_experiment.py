"""Exhaustive three-worker, four-assignment matching comparison."""

import json
from collections import Counter
from itertools import product

WORKERS = 3
ASSIGNMENTS = 4
UNMATCHED = -1
CANDIDATES = range(ASSIGNMENTS)
ALL_ALLOCATIONS = tuple(
    choices
    for choices in product((UNMATCHED, *CANDIDATES), repeat=WORKERS)
    if len({c for c in choices if c != UNMATCHED}) == sum(c != UNMATCHED for c in choices)
)


def greedy(eligible, least_flexible=False):
    """Assign each chosen worker their first remaining eligible assignment."""
    pending = list(range(WORKERS))
    taken = set()
    while pending:
        worker = pending[0]
        if least_flexible:
            worker = min(pending, key=lambda w: (len(eligible[w] - taken), w))
        pending.remove(worker)
        available = eligible[worker] - taken
        if available:
            taken.add(min(available))
    return len(taken)


def exact(eligible):
    """Make each assignment available to at most one worker via augmenting paths."""
    owner = {}

    def assign(worker, visited):
        for candidate in sorted(eligible[worker]):
            if candidate in visited:
                continue
            visited.add(candidate)
            if candidate not in owner or assign(owner[candidate], visited):
                owner[candidate] = worker
                return True
        return False

    for worker in range(WORKERS):
        assign(worker, set())
    return len(owner)


def oracle(eligible):
    """Independently check every injection, including partial allocations."""
    return max(
        sum(c != UNMATCHED for c in choices)
        for choices in ALL_ALLOCATIONS
        if all(c == UNMATCHED or c in eligible[w] for w, c in enumerate(choices))
    )


def main():
    scores = Counter()
    gaps = {"fixed_order": Counter(), "least_flexible": Counter()}
    witnesses = {}
    for bitmask in range(1 << (WORKERS * ASSIGNMENTS)):
        eligible = [
            {c for c in CANDIDATES if bitmask & (1 << (w * ASSIGNMENTS + c))}
            for w in range(WORKERS)
        ]
        maximum = exact(eligible)
        if maximum != oracle(eligible):
            raise AssertionError(f"exact result disagrees with oracle on graph {bitmask}")
        scores["exact"] += maximum

        for label, least_flexible in (("fixed_order", False), ("least_flexible", True)):
            outcome = greedy(eligible, least_flexible)
            scores[label] += outcome
            gap = maximum - outcome
            if gap < 0:
                raise AssertionError(f"{label} exceeded optimum on graph {bitmask}")
            gaps[label][gap] += 1
            if gap:
                witness = witnesses.get(label)
                if witness is None or gap > witness["missed_assignments"]:
                    witnesses[label] = {
                        "eligible": [sorted(row) for row in eligible],
                        "greedy": outcome,
                        "maximum": maximum,
                        "missed_assignments": gap,
                    }

    report = {
        "worker_count": WORKERS,
        "assignment_count": ASSIGNMENTS,
        "graphs_exhausted": 1 << (WORKERS * ASSIGNMENTS),
        "independent_injections_per_graph": len(ALL_ALLOCATIONS),
        "scores_summed_across_graphs": dict(scores),
        "graph_count_by_missed_assignments": gaps,
        "worst_gap_examples": witnesses,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
