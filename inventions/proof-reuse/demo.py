"""Build a synthetic prior receipt from actual checks on a fictional CSV."""

import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys

from proof_reuse import assess, sha256


ARTIFACT = b"sku,currency,price,detail\nFIC-01,USD,12.50,Example\nFIC-02,USD,0.00,\n"
FIXTURE = b'{"currency": "USD", "minimum_price": "0"}'
AS_OF = date(2026, 12, 5)


def make_demo():
    implementation = Path(__file__).read_bytes()
    fixture = json.loads(FIXTURE)
    runtime = ".".join(str(part) for part in sys.version_info[:3])
    context = f"{sys.implementation.name} {runtime}; UTF-8; CSV excel dialect".encode()
    rows = list(csv.DictReader(ARTIFACT.decode().splitlines()))
    checks = [
        ("unique-sku", len({row["sku"] for row in rows}) == len(rows)),
        ("usd-currency", all(row["currency"] == fixture["currency"] for row in rows)),
        ("nonnegative-price", all(Decimal(row["price"]) >= Decimal(fixture["minimum_price"])
                                  for row in rows)),
        ("detail-present", all(row["detail"] for row in rows)),
    ]
    definitions = [
        {
            "id": check_id,
            "definition_sha256": sha256(implementation + b"\x00" + check_id.encode()),
            "fixture_sha256": sha256(FIXTURE),
            "context_sha256": sha256(context),
        } for check_id, _ in checks
    ]
    artifact_hash = sha256(ARTIFACT)
    receipt = {
        "version": 1,
        "source_buyer": "fictional-source",
        "artifact_sha256": artifact_hash,
        "issued_on": "2026-12-04",
        "expires_on": "2026-12-12",
        "grant": {
            "recipients": ["fictional-buyer", "fictional-buyer-with-change"],
            "purpose": "catalog-review",
            "check_ids": ["unique-sku", "usd-currency", "detail-present"],
        },
        "checks": [
            dict(definition, outcome="pass" if entry[1] else "fail")
            for definition, entry in zip(definitions, checks)
        ],
    }
    receipt_bytes = (json.dumps(receipt, indent=2) + "\n").encode()
    policy = {
        "version": 1,
        "buyer": "fictional-buyer",
        "purpose": "catalog-review",
        "evidence_sha256": sha256(receipt_bytes),
        "artifact_sha256": artifact_hash,
        "max_age_days": 7,
        "checks": definitions,
    }
    return policy, receipt_bytes, ARTIFACT


def alternate_policy(policy):
    changed = dict(policy, buyer="fictional-buyer-with-change")
    changed["checks"] = [dict(check) for check in policy["checks"]]
    changed["checks"][0]["fixture_sha256"] = sha256(b"a different SKU fixture")
    changed["checks"][1]["context_sha256"] = sha256(b"an untested parser context")
    return changed


if __name__ == "__main__":
    policy, receipt, artifact = make_demo()
    alternate = alternate_policy(policy)
    if len(sys.argv) == 2:
        directory = Path(sys.argv[1])
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "artifact.csv").write_bytes(artifact)
        (directory / "receipt.json").write_bytes(receipt)
        (directory / "policy.json").write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")
        (directory / "changed-policy.json").write_text(json.dumps(alternate, indent=2) + "\n",
                                                       encoding="utf-8")
    else:
        examples = {
            "synthetic_matching_buyer": assess(policy, receipt, artifact, AS_OF),
            "synthetic_changed_buyer": assess(alternate, receipt, artifact, AS_OF),
        }
        print(json.dumps(examples, indent=2))
