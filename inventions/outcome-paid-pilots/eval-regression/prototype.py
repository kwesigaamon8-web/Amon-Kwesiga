"""Offline comparison of two saved output sets against independent expectations."""

import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path


def no_duplicate_object_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def load_document(raw):
    return json.loads(
        raw,
        object_pairs_hook=no_duplicate_object_keys,
        parse_float=Decimal,
        parse_constant=reject_constant,
    )


def field_type(value):
    kinds = {
        type(None): "null",
        bool: "boolean",
        int: "integer",
        Decimal: "decimal",
        str: "string",
        dict: "object",
        list: "array",
    }
    return kinds[type(value)]


def index_rows(document, section, field, *, expected=False):
    rows = document.get(section)
    if not isinstance(rows, list):
        raise ValueError(f"{section} must be an array")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"{section} rows must be objects")
        case_id = row.get("id")
        if not isinstance(case_id, str) or not case_id or case_id != case_id.strip():
            raise ValueError(f"{section} rows need non-empty, trimmed string IDs")
        if case_id in result:
            raise ValueError(f"duplicate ID in {section}: {case_id}")
        if field not in row:
            raise ValueError(f"{section} case {case_id} requires {field}")
        payload = row[field]
        if expected and (
            not isinstance(payload, dict)
            or not payload
            or any(isinstance(value, (dict, list)) for value in payload.values())
        ):
            raise ValueError(f"{section} case {case_id} needs non-empty scalar fields")
        if not expected and payload is not None and not isinstance(payload, dict):
            raise ValueError(f"{section} case {case_id} requires an object or null output")
        result[case_id] = payload
    return result


def field_failures(expected, output):
    failures = []
    for name, value in sorted(expected.items()):
        want = field_type(value)
        if name not in output:
            failures.append((name, "missing_field", want, "missing"))
            continue
        found = field_type(output[name])
        if found != want:
            failures.append((name, "type_mismatch", want, found))
        elif output[name] != value:
            failures.append((name, "value_mismatch", want, found))
    return tuple(failures)


def describe(failures):
    return [
        {"field": field, "reason": reason, "expected_type": want, "observed_type": found}
        for field, reason, want, found in failures
    ]


def compare(document):
    if not isinstance(document, dict):
        raise ValueError("input must be a JSON object")
    expectations = index_rows(document, "expectations", "expected", expected=True)
    baseline = index_rows(document, "baseline", "output")
    candidate = index_rows(document, "candidate", "output")
    rows = []
    classes = defaultdict(list)
    case_ids = sorted(expectations.keys() | baseline.keys() | candidate.keys())
    for case_id in case_ids:
        missing = [name for name, entries in (("baseline", baseline), ("candidate", candidate))
                   if case_id not in entries]
        unavailable = [name for name, entries in (("baseline", baseline), ("candidate", candidate))
                       if case_id in entries and entries[case_id] is None]
        if case_id not in expectations or unavailable or missing:
            reasons = ["missing_expectation"] if case_id not in expectations else []
            reasons.extend(f"missing_{name}" for name in missing)
            reasons.extend(f"unavailable_{name}" for name in unavailable)
            status = "unverifiable" if case_id not in expectations or unavailable else "missing"
            rows.append({"id": case_id, "status": status, "reasons": reasons})
            continue
        before = field_failures(expectations[case_id], baseline[case_id])
        after = field_failures(expectations[case_id], candidate[case_id])
        if before:
            status = "preexisting_failure" if after else "recovered"
        elif after:
            status = "new_failure"
            classes[after].append(case_id)
        else:
            status = "unchanged_pass"
        rows.append({"id": case_id, "status": status,
                     "baseline_failures": describe(before), "candidate_failures": describe(after)})
    return {
        "report_status": "review_only",
        "case_counts": dict(Counter(row["status"] for row in rows)),
        "cases": rows,
        "review_candidates": [
            {"signature": describe(signature), "case_ids": ids}
            for signature, ids in sorted(classes.items())
        ],
        "fee_hypothesis": {"usd_per_buyer_reproduced_class": 35,
                           "maximum_classes": 2, "maximum_usd_equivalent": 70},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="saved expectations, baseline and candidate JSON")
    args = parser.parse_args()
    try:
        report = compare(load_document(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.exit(2, f"Invalid input: {error}\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
