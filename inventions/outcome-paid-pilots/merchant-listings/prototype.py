"""Compare two fictional merchant diagnostics snapshots without network access."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


UNIT_USD = 3
MAX_ITEMS = 10
STATES = {"REJECTED", "ELIGIBLE", "PENDING", "PROCESSING", "LIMITED", "HIDDEN", "DELETED"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}")


def valid_token(value: object) -> bool:
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def read_snapshot(raw: object, label: str) -> tuple[dict, str, dict]:
    if not isinstance(raw, dict):
        raise ValueError(f"{label} snapshot is required")

    scope = raw.get("scope")
    if (
        not isinstance(scope, dict) or set(scope) != {"feed_id", "destination", "market"}
        or not valid_token(scope["feed_id"]) or scope["destination"] != "FREE_LISTINGS"
        or not isinstance(scope["market"], str) or not re.fullmatch(r"[A-Z]{2}", scope["market"])
    ):
        raise ValueError(f"{label} must specify one feed, FREE_LISTINGS destination and two-letter market")

    evidence = raw.get("evidence_ref")
    if not valid_token(evidence):
        raise ValueError(f"{label} requires a distinct synthetic evidence reference")

    records = raw.get("items")
    if not isinstance(records, list) or not 1 <= len(records) <= MAX_ITEMS:
        raise ValueError(f"{label} must list 1 to {MAX_ITEMS} items")

    indexed = {}
    for record in records:
        if not isinstance(record, dict) or not valid_token(record.get("item_id")):
            raise ValueError(f"{label} has a missing or invalid item ID")
        item_id = record["item_id"]
        if item_id in indexed:
            raise ValueError(f"{label} has a duplicate item ID: {item_id}")
        status = record.get("status")
        issues = record.get("blocking_issues")
        if not isinstance(status, str) or status not in STATES:
            raise ValueError(f"{label} item {item_id} has an unsupported status")
        if not isinstance(issues, list) or any(not valid_token(issue) for issue in issues):
            raise ValueError(f"{label} item {item_id} requires a list of blocking issue codes")
        indexed[item_id] = (status, set(issues))
    return scope, evidence, indexed


def finding(before: tuple, after: tuple, agreed_issue: str) -> str:
    before_status, before_issues = before
    after_status, after_issues = after
    if before_status != "REJECTED":
        return "BASELINE_NOT_REJECTED"
    if agreed_issue not in before_issues:
        return "BASELINE_DIFFERENT_ISSUE"
    if len(before_issues) != 1:
        return "BASELINE_MULTIPLE_BLOCKERS"
    if after_status != "ELIGIBLE":
        return "AFTER_NOT_ELIGIBLE"
    if after_issues:
        return "AFTER_BLOCKING_ISSUE_REMAINS"
    return "SIMULATED_CANDIDATE"


def compare(document: object) -> dict:
    if not isinstance(document, dict) or document.get("synthetic_demo") is not True:
        raise ValueError("Only explicitly labeled synthetic demonstrations are supported")
    agreed_issue = document.get("agreed_issue")
    if not valid_token(agreed_issue):
        raise ValueError("A single agreed product-data issue code is required")

    scope, before_ref, before = read_snapshot(document.get("before"), "Before")
    after_scope, after_ref, after = read_snapshot(document.get("after"), "After")
    if scope != after_scope:
        raise ValueError("Snapshots must cover the same feed, destination and market")
    if before_ref == after_ref:
        raise ValueError("Snapshots must have distinct evidence references")
    if before.keys() != after.keys():
        raise ValueError("Snapshots must contain the same agreed item IDs")

    checks = [{"item_id": item_id, "finding": finding(before[item_id], after[item_id], agreed_issue)}
              for item_id in sorted(before)]
    candidates = [check["item_id"] for check in checks if check["finding"] == "SIMULATED_CANDIDATE"]
    return {
        "mode": "SYNTHETIC_SIMULATION_ONLY",
        "scope": scope,
        "agreed_issue": agreed_issue,
        "synthetic_evidence_refs": {"before": before_ref, "after": after_ref},
        "checks": checks,
        "simulated_candidate_ids": candidates,
        "conditional_quote": {
            "currency_basis": "USD_EQUIVALENT",
            "per_independently_accepted_item_usd": UNIT_USD,
            "max_items": MAX_ITEMS,
            "maximum_usd": MAX_ITEMS * UNIT_USD,
            "if_all_candidates_were_independently_accepted_usd": len(candidates) * UNIT_USD,
            "amount_due_usd": 0,
            "requires_original_first_party_evidence": True,
            "requires_manual_buyer_acceptance": True,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_file", type=Path, help="Local JSON containing fictional diagnostic records")
    args = parser.parse_args()
    try:
        document = json.loads(args.snapshot_file.read_text(encoding="utf-8"))
        result = compare(document)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not compare synthetic snapshots: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
