#!/usr/bin/env python3
"""Replay documented Pact/A2A-gate behaviors on two purely local examples."""

import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import median
from timeit import repeat


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verify_rows(raw: bytes, contract: dict) -> bool:
    with io.StringIO(raw.decode("utf-8"), newline="") as source:
        parsed = list(csv.reader(source))
    return parsed == [contract["columns"], *contract["records"]]


def gate_results(checks: tuple[bool | None, ...]) -> str:
    if False in checks:
        return "REJECT"
    if None in checks:
        return "UNKNOWN"
    return "ACCEPT"


def timings(action) -> float:
    loops = 5_000
    samples = repeat(action, number=loops, repeat=5)
    return round(median(samples) / loops * 1_000_000, 3)


def compare(data: dict) -> dict:
    if data.get("synthetic") is not True:
        raise ValueError("This replay accepts the supplied fictional data only")

    artifact = data["artifact_csv"].encode()
    assert verify_rows(artifact, data["contract"])
    assert not verify_rows(artifact.replace(b"0007", b"7"), data["contract"])
    contract_bytes = json.dumps(data["contract"], sort_keys=True, separators=(",", ":")).encode()
    contract_sha = digest(contract_bytes)
    artifact_sha = digest(artifact)

    # The source provider verified this contract for one named consumer.
    source_consumer = data["source_consumer"]
    provider = data["provider"]
    provider_version = data["provider_version"]
    results = {(source_consumer, provider, provider_version, contract_sha): True}

    def pact_matrix(consumer: str, version: str) -> str:
        matched = results.get((consumer, provider, version, contract_sha))
        return "VERIFIED" if matched is True else "UNKNOWN"

    def artifact_checks(raw: bytes) -> tuple[bool, ...]:
        return (bool(raw), digest(raw) == data["verified_artifact_sha256"],
                verify_rows(raw, data["contract"]))

    def buyer_authority(authority: str) -> bool | None:
        # The fixture supplies a trusted buyer-specific policy snapshot.
        # An artifact's own self-declaration cannot update this decision.
        return {"GRANTED": True, "REVOKED": False}.get(authority)

    assert pact_matrix(source_consumer, "different-provider-version") == "UNKNOWN"
    assert gate_results((*artifact_checks(artifact), buyer_authority("MISSING"))) == "UNKNOWN"
    assert gate_results(artifact_checks(artifact.replace(b"\n", b"\r\n"))) == "REJECT"

    comparisons = []
    for case in data["cases"]:
        authority = buyer_authority(case["authority"])
        named = pact_matrix(data["buyer_consumer"], provider_version)
        shared = pact_matrix(source_consumer, provider_version)
        technical = gate_results(artifact_checks(artifact))
        user_policy = gate_results((*artifact_checks(artifact), authority))
        assert named == "UNKNOWN" and shared == "VERIFIED" and technical == "ACCEPT"
        assert user_policy == {"GRANTED": "ACCEPT", "REVOKED": "REJECT"}[case["authority"]]
        comparisons.append({
            "case": case["name"],
            "pact_matrix_independent_named_consumer": named,
            "pact_matrix_shared_named_application": shared,
            "artifact_predicates_only": technical,
            "artifact_predicates_with_trusted_policy_fact": user_policy,
            "buyer_permission": case["authority"],
            "fee_or_acceptance_inferred": False,
        })
    return {
        "mode": "LOCAL_SYNTHETIC_REPLAY_OF_DOCUMENTED_BEHAVIORS",
        "contract_sha256": contract_sha,
        "artifact_sha256": artifact_sha,
        "permission_for": [data["buyer_id"], data["evidence_scope"]],
        "cases": comparisons,
        "median_microseconds_per_call": {
            "pact_projection_shared_consumer": timings(lambda: pact_matrix(source_consumer, provider_version)),
            "fresh_two_row_replay": timings(lambda: verify_rows(artifact, data["contract"])),
            "artifact_predicates_plus_synthetic_policy": timings(
                lambda: gate_results((*artifact_checks(artifact), buyer_authority("GRANTED")))
            ),
        },
        "timing_scope": "5 repetitions x 5000 calls; in-process, no network/setup/issuer/sign-off costs",
    }


if __name__ == "__main__":
    fixtures = Path(__file__).with_name("alternative-gates-input.json")
    print(json.dumps(compare(json.loads(fixtures.read_text(encoding="utf-8"))), indent=2))
