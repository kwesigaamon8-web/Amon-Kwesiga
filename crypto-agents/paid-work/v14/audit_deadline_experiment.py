"""Compare one-reviewer scheduling rules on a fully enumerated small domain."""

import json
from collections import Counter
from fractions import Fraction
from itertools import accumulate, permutations, product

JOB_COUNT = 3
JOB_TYPES = tuple(product((1, 2, 3), (2, 3, 4), (1, 2, 4)))
ORDERS = tuple(order for size in range(JOB_COUNT + 1) for order in permutations(range(JOB_COUNT), size))


def earliest_due(jobs, job_ids):
    return sorted(job_ids, key=lambda i: (jobs[i][1], i))


def on_time(jobs, order):
    return all(
        finish <= jobs[i][1]
        for i, finish in zip(order, accumulate(jobs[j][0] for j in order))
    )


def oracle(jobs):
    """Search every partial schedule without assuming earliest-due-date order."""
    optimum = most_jobs = 0
    best_order = ()
    for order in ORDERS:
        if not on_time(jobs, order):
            continue
        value = sum(jobs[i][2] for i in order)
        if value > optimum:
            optimum, best_order = value, order
        most_jobs = max(most_jobs, len(order))
    return optimum, most_jobs, best_order


def exact(jobs):
    """Keep the best on-time value at each attainable finish time."""
    value_at_time = {0: 0}
    for i in earliest_due(jobs, range(JOB_COUNT)):
        duration, deadline, value = jobs[i]
        options = value_at_time.copy()
        for finish, accepted_value in value_at_time.items():
            end = finish + duration
            if end <= deadline:
                options[end] = max(options.get(end, 0), accepted_value + value)
        value_at_time = options
    return max(value_at_time.values())


def greedy(jobs, order):
    """Keep a candidate only if the resulting entire subset can still finish."""
    selected = []
    for i in order:
        trial = earliest_due(jobs, (*selected, i))
        if on_time(jobs, trial):
            selected = trial
    return sum(jobs[i][2] for i in selected), selected


def most_on_time_jobs(jobs):
    """Moore–Hodgson control for the unweighted version of the problem."""
    selected = []
    elapsed = 0
    for i in earliest_due(jobs, range(JOB_COUNT)):
        selected.append(i)
        elapsed += jobs[i][0]
        if elapsed > jobs[i][1]:
            longest = max(selected, key=lambda j: (jobs[j][0], j))
            selected.remove(longest)
            elapsed -= jobs[longest][0]
    if not on_time(jobs, selected):
        raise AssertionError((jobs, selected))
    return len(selected)


def main():
    regret = {"earliest_deadline": Counter(), "value_per_time": Counter()}
    totals = Counter()
    witnesses = {}

    for jobs in product(JOB_TYPES, repeat=JOB_COUNT):
        optimum, count_optimum, best_order = oracle(jobs)
        if exact(jobs) != optimum or most_on_time_jobs(jobs) != count_optimum:
            raise AssertionError(f"Exact method or unweighted control disagrees with oracle: {jobs}")
        totals["exact"] += optimum
        orders = {
            "earliest_deadline": earliest_due(jobs, range(JOB_COUNT)),
            "value_per_time": sorted(
                range(JOB_COUNT),
                key=lambda i: (-Fraction(jobs[i][2], jobs[i][0]), jobs[i][1], i),
            ),
        }
        results = {name: greedy(jobs, order) for name, order in orders.items()}
        totals["earliest_deadline_strictly_beats_value_per_time"] += int(
            results["earliest_deadline"][0] > results["value_per_time"][0]
        )
        totals["value_per_time_strictly_beats_earliest_deadline"] += int(
            results["value_per_time"][0] > results["earliest_deadline"][0]
        )

        for name, (score, order) in results.items():
            loss = optimum - score
            if loss < 0:
                raise AssertionError((jobs, score, optimum))
            regret[name][loss] += 1
            totals[name] += score
            if name not in witnesses or witnesses[name]["missed_value"] < loss:
                witnesses[name] = {
                    "jobs_duration_deadline_value": jobs,
                    "greedy_order": order,
                    "optimal_order": best_order,
                    "greedy_value": score,
                    "optimal_value": optimum,
                    "missed_value": loss,
                }

    result = {
        "cases": len(JOB_TYPES) ** JOB_COUNT,
        "partial_orders_per_case": len(ORDERS),
        "job_types": len(JOB_TYPES),
        "totals": dict(totals),
        "cases_by_missed_value": regret,
        "largest_losses": witnesses,
        "exact_oracle_disagreements": 0,
        "unweighted_control_oracle_disagreements": 0,
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
