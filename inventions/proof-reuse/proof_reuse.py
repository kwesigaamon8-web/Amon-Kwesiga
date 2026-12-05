"""Compare a prior artifact check with a second buyer's local reuse policy."""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys


JSON_LIMIT = 512 * 1024
ARTIFACT_LIMIT = 10 * 1024 * 1024
CHECK_LIMIT = 1_000
COMPARISONS = {
    "definition_sha256": "definition_changed",
    "fixture_sha256": "fixture_changed",
    "context_sha256": "context_changed",
}


def read_bounded(path, limit):
    with path.open("rb") as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name}: exceeds {limit} bytes")
    return data


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def fields(obj, expected, label):
    if not isinstance(obj, dict) or set(obj) != set(expected.split()):
        raise ValueError(f"invalid {label} fields")


def digest(value, label):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError(f"invalid {label}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,96}", value):
        raise ValueError("invalid identifier")
    return value


def iso_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected a YYYY-MM-DD date")
    return date.fromisoformat(value)


def identifiers(values):
    if not isinstance(values, list) or len(values) > CHECK_LIMIT:
        raise ValueError("invalid identifier list")
    result = {identifier(value) for value in values}
    if len(result) != len(values):
        raise ValueError("duplicate identifier")
    return result


def checks_by_id(checks, receipt=False):
    if not isinstance(checks, list) or not 0 < len(checks) <= CHECK_LIMIT:
        raise ValueError("expected 1 to 1,000 checks")
    expected = "id " + " ".join(COMPARISONS)
    if receipt:
        expected += " outcome"
    indexed = {}
    for check in checks:
        fields(check, expected, "check")
        check_id = identifier(check["id"])
        if check_id in indexed:
            raise ValueError("duplicate check identifier")
        for key in COMPARISONS:
            digest(check[key], key)
        if receipt and check["outcome"] not in ("pass", "fail", "unknown"):
            raise ValueError("invalid prior check outcome")
        indexed[check_id] = check
    return indexed


def validate_policy(policy):
    fields(policy, "version buyer purpose evidence_sha256 artifact_sha256 max_age_days checks", "policy")
    if type(policy["version"]) is not int or policy["version"] != 1:
        raise ValueError("unsupported policy version")
    identifier(policy["buyer"])
    identifier(policy["purpose"])
    digest(policy["evidence_sha256"], "evidence_sha256")
    digest(policy["artifact_sha256"], "artifact_sha256")
    max_age = policy["max_age_days"]
    if type(max_age) is not int or not 0 <= max_age <= 365:
        raise ValueError("max_age_days must be an integer from 0 to 365")
    return checks_by_id(policy["checks"])


def evidence_scope(evidence, policy, artifact_hash, as_of):
    fields(evidence, "version source_buyer artifact_sha256 issued_on expires_on grant checks", "receipt")
    if type(evidence["version"]) is not int or evidence["version"] != 1:
        raise ValueError("unsupported receipt version")
    identifier(evidence["source_buyer"])
    digest(evidence["artifact_sha256"], "artifact_sha256")
    fields(evidence["grant"], "recipients purpose check_ids", "grant")
    grant = evidence["grant"]
    recipients = identifiers(grant["recipients"])
    purpose = identifier(grant["purpose"])
    issued = iso_day(evidence["issued_on"])
    expires = iso_day(evidence["expires_on"])
    if issued > expires:
        raise ValueError("receipt expiry precedes issue date")
    if evidence["artifact_sha256"] != artifact_hash:
        return "source_artifact_changed"
    if evidence["source_buyer"] == policy["buyer"]:
        return "same_buyer"
    if policy["buyer"] not in recipients or policy["purpose"] != purpose:
        return "outside_reuse_scope"
    if not issued <= as_of <= expires or (as_of - issued).days > policy["max_age_days"]:
        return "outside_reuse_window"
    return None


def compare_check(check, previous, permitted_ids):
    if check["id"] not in permitted_ids:
        return ("check_not_shared",)
    if previous is None:
        return ("no_prior_check",)
    reasons = []
    if previous["outcome"] != "pass":
        reasons.append("prior_check_did_not_pass")
    for key, reason in COMPARISONS.items():
        if check[key] != previous[key]:
            reasons.append(reason)
    return tuple(reasons)


def assess(policy, receipt_bytes, artifact_bytes, as_of):
    buyer_checks = validate_policy(policy)
    receipt_hash = sha256(receipt_bytes)
    artifact_hash = sha256(artifact_bytes)
    previous_checks = {}
    permitted_ids = set()
    if receipt_hash != policy["evidence_sha256"]:
        common_reason = "receipt_not_pinned"
    elif artifact_hash != policy["artifact_sha256"]:
        common_reason = "buyer_artifact_changed"
    else:
        receipt = json.loads(receipt_bytes.decode("utf-8"), object_pairs_hook=unique_object)
        common_reason = evidence_scope(receipt, policy, artifact_hash, as_of)
        if common_reason is None:
            previous_checks = checks_by_id(receipt["checks"], receipt=True)
            permitted_ids = identifiers(receipt["grant"]["check_ids"])
    decisions = []
    for check_id, check in buyer_checks.items():
        reasons = (common_reason,) if common_reason else compare_check(
            check, previous_checks.get(check_id), permitted_ids
        )
        decisions.append({
            "check_id": check_id,
            "decision": "rerun" if reasons else "eligible_for_review",
            "reasons": list(reasons),
        })
    return {"as_of": as_of.isoformat(), "acceptance": "buyer_review_required", "checks": decisions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--as-of", required=True, help="YYYY-MM-DD, supplied by the buyer")
    args = parser.parse_args()
    try:
        policy = json.loads(read_bounded(args.policy, JSON_LIMIT).decode("utf-8"),
                            object_pairs_hook=unique_object)
        result = assess(policy, read_bounded(args.receipt, JSON_LIMIT),
                        read_bounded(args.artifact, ARTIFACT_LIMIT), iso_day(args.as_of))
    except (OSError, ValueError, RecursionError) as error:
        print(f"Proof reuse input error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
