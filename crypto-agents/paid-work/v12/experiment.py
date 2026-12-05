#!/usr/bin/env python3
"""Offline synthetic comparison of overlap-aware distribution choices."""

from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
from random import Random


APPROVED = {"BTC_MAINNET", "VALIDATED_NATIVE_BASE_USDC"}


def rejection_reasons(route):
    checks = {
        "permission_not_confirmed": route.get("permission") is not True,
        "cash_cost_or_unknown": route.get("cash_cost_cents") != 0,
        "account_needed_or_unknown": route.get("requires_account") is not False,
        "enigma_signature_needed_or_unknown": route.get("requires_enigma_signature") is not False,
        "unapproved_or_unvalidated_rail": route.get("settlement") not in APPROVED,
        "platform_settlement_permission_unconfirmed": route.get("platform_allows_settlement") is not True,
    }
    return [reason for reason, fails in checks.items() if fails]


def audience(route, eligible_payers):
    return set(route["audience"]) & eligible_payers


def coverage(plan, eligible_payers):
    return set().union(*(audience(route, eligible_payers) for route in plan))


def summary(plan, eligible_payers):
    payers = coverage(plan, eligible_payers)
    return {
        "routes": [route["id"] for route in plan],
        "effort": sum(route["effort"] for route in plan),
        "gross_reach": sum(route["gross_reach"] for route in plan),
        "qualified_route_occurrences": sum(len(audience(route, eligible_payers)) for route in plan),
        "distinct_eligible_payers": len(payers),
        "payer_ids": sorted(payers),
    }


def gross_reach_plan(routes, eligible_payers, budget):
    plan, seen = [], set()
    for route in sorted(routes, key=lambda row: (-row["gross_reach"], row["id"])):
        permitted_payers = audience(route, eligible_payers)
        if route["effort"] <= budget and permitted_payers - seen:
            plan.append(route)
            seen |= permitted_payers
            budget -= route["effort"]
    return plan


def marginal_plan(routes, eligible_payers, budget):
    remaining, plan, seen = list(routes), [], set()
    while available := [r for r in remaining if r["effort"] <= budget]:
        def rank(route):
            new_payers = len(audience(route, eligible_payers) - seen)
            return (-Fraction(new_payers, route["effort"]), route["effort"], route["id"])

        picked = min(available, key=rank)
        new_payers = audience(picked, eligible_payers) - seen
        if not new_payers:
            break
        plan.append(picked)
        seen |= new_payers
        budget -= picked["effort"]
        remaining.remove(picked)
    return plan


def exact_plan(routes, eligible_payers, budget):
    ordered = sorted(routes, key=lambda route: route["id"])
    best, best_rank = (), (0, 0, 0, ())
    for count in range(1, len(ordered) + 1):
        for candidate in combinations(ordered, count):
            effort = sum(route["effort"] for route in candidate)
            if effort > budget:
                continue
            rank = (-len(coverage(candidate, eligible_payers)), effort, count,
                    tuple(route["id"] for route in candidate))
            if rank < best_rank:
                best, best_rank = candidate, rank
    return best


METHODS = {
    "gross_reach": gross_reach_plan,
    "marginal_payers_per_effort": marginal_plan,
    "exact_maximum_distinct_payers": exact_plan,
}
EXACT = "exact_maximum_distinct_payers"


def compare(routes, buyers, budget):
    allowed = [route for route in routes if not rejection_reasons(route)]
    results = {name: summary(method(allowed, buyers, budget), buyers) for name, method in METHODS.items()}
    allowed_ids = {route["id"] for route in allowed}
    for result in results.values():
        assert set(result["routes"]) <= allowed_ids
        assert result["effort"] <= budget
        assert result["distinct_eligible_payers"] <= results[EXACT]["distinct_eligible_payers"]
    return results


def stress(route_templates, buyers):
    rng = Random(12_611)
    candidates = sorted(buyers)
    totals = {name: 0 for name in METHODS}
    lower_than_exact = {name: 0 for name in METHODS if name != EXACT}
    for _ in range(128):
        routes = [dict(route, audience=[p for p in candidates if rng.random() < 0.38])
                  for route in route_templates]
        eligible = {p for p in candidates if rng.random() < 0.8}
        scores = compare(routes, eligible, rng.randint(2, 9))
        counts = {name: result["distinct_eligible_payers"] for name, result in scores.items()}
        for name, count in counts.items():
            totals[name] += count
            if name != EXACT and count < counts[EXACT]:
                lower_than_exact[name] += 1
    return {"runs": 128, "seed": 12_611, "average_distinct_payers": {
        name: round(total / 128, 3) for name, total in totals.items()
    }, "runs_below_exact": lower_than_exact}


def main():
    fixture = json.loads(Path(__file__).with_name("experiment.fixtures.json").read_text(encoding="utf-8"))
    assert fixture["mode"] == "SYNTHETIC_NOT_COMMERCIAL_EVIDENCE"
    buyers = set(fixture["synthetically_qualified_payers"])
    routes = fixture["routes"]
    assert len({route["id"] for route in routes}) == len(routes)
    assert all(isinstance(route["effort"], int) and route["effort"] > 0 for route in routes)
    budget = fixture["effort_budget"]
    excluded = {
        route["id"]: rejection_reasons(route)
        for route in routes
        if rejection_reasons(route)
    }
    assert excluded == {
        "platform-fiat-only": ["unapproved_or_unvalidated_rail", "platform_settlement_permission_unconfirmed"],
        "paid-entry-program": ["cash_cost_or_unknown"],
        "wallet-signing-program": ["enigma_signature_needed_or_unknown"],
        "off-platform-contact-list": ["permission_not_confirmed", "platform_settlement_permission_unconfirmed"],
        "unconfirmed-new-account": ["permission_not_confirmed", "account_needed_or_unknown",
                                    "unapproved_or_unvalidated_rail", "platform_settlement_permission_unconfirmed"],
    }
    assert len(rejection_reasons({})) == 6

    primary = compare(routes, buyers, budget)
    assert [p["distinct_eligible_payers"] for p in primary.values()] == [10, 12, 14]
    assert all("PENDING-AUTHORITY" not in p["payer_ids"] and "PENDING-RAIL" not in p["payer_ids"]
               for p in primary.values())
    revoked = [dict(r, permission=False) if r["id"] == "intermediary-b" else r for r in routes]
    shocked = compare(revoked, buyers - {"P15", "P16"}, budget)
    assert shocked[EXACT]["distinct_eligible_payers"] == 11
    no_confirmed_buyers = compare(routes, set(), budget)
    assert all(not plan["routes"] for plan in no_confirmed_buyers.values())
    sensitivity = [compare(routes, buyers, limit)[EXACT]["distinct_eligible_payers"] for limit in range(9)]
    assert sensitivity == sorted(sensitivity) and sensitivity[0] == 0 and sensitivity[-1] == 18

    print(json.dumps({
        "mode": fixture["mode"],
        "budget_effort_units_not_money": budget,
        "primary_scenario": primary,
        "permission_and_payer_shock": shocked,
        "exact_distinct_count_for_budgets_0_to_8": sensitivity,
        "empty_buyer_control": no_confirmed_buyers,
        "excluded_even_with_nominal_payout": [
            {"route": r["id"], "advertised_usd_fixture_only": r["advertised_usd"], "reasons": excluded[r["id"]]}
            for r in sorted(routes, key=lambda route: -route["advertised_usd"]) if r["id"] in excluded
        ],
        "seeded_overlap_stress": stress(routes, buyers),
        "actual_actions_or_sales_inferred": False,
        "additional_spend_usd": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
