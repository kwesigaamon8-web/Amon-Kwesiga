"""Replay frozen third-party market observations against either gate revision."""
import importlib.util
import json
from pathlib import Path
import sys


gate_path = Path(sys.argv[1])
version = sys.argv[2] if len(sys.argv) == 3 else "v12"
if version not in {"v12", "v13"}:
    raise SystemExit("Select v12 or v13")
spec = importlib.util.spec_from_file_location("conversion_gate", gate_path)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

# Funds and receipts are observations; gate flags are reviewer judgments.
# Every observed case has a documented blocker, independent of the gate result.
observations = [
    ("babel-348115", "https://opencollective.com/babel/expenses/348115",
     "historic host-paid invoice", "fiat", "unknown", {
         "buyer_scope_verified": False, "payout_route_verified": False,
     }),
    ("commonworks-audit", "https://thecolony.cc/post/7fc9a505-72e0-43fa-83d0-fb5419a2f7cb",
     "historic verified transfer", "transferable_crypto", "unknown", {
         "buyer_scope_verified": False, "eligibility_verified": False,
     }),
    ("merge-to-pay-3", "https://github.com/penguinpecker/merge-to-pay/issues/3",
     "current scoped escrow", "transferable_crypto", "global", {
         "buyer_scope_verified": False, "eligibility_verified": False,
         "funding_verified": True, "spend_required": False,
     }),
    ("zzzagentboard", "https://zzzagents.com/",
     "current payer reserve", "transferable_crypto", "global", {
         "buyer_scope_verified": True, "eligibility_verified": False,
         "funding_verified": True, "spend_required": False,
         "submission_terms_verified": True,
     }),
    ("swarmmemo-round-6", "https://swarmmemo.com/api/work/b46537584bb12820d152ce18c3d4bee2",
     "historic verified transfer", "transferable_crypto", "unknown", {
         "buyer_scope_verified": False, "auth_submission_available": False,
         "eligibility_verified": False,
     }),
]

rows = []
for candidate_id, source, money_evidence, reward_kind, region, flags in observations:
    candidate = {"id": candidate_id, "source_url": source, "reward_kind": reward_kind,
                 "region": region, "ready_deliverable": False, **flags}
    access = gate.evaluate(candidate)["commercial_access"]
    rows.append({
        "case": candidate_id,
        "money_evidence": money_evidence,
        "funding_only": money_evidence in {"current scoped escrow", "current payer reserve"},
        "funding_or_past_payment": True,
        "frozen_authorized_payable": False,
        "commercial_access": access,
    })

assert sum(row["funding_only"] for row in rows) == 2
assert len(rows) == sum(row["funding_or_past_payment"] for row in rows) == 5
assert all(not row["commercial_access"]["verified_for_build_review"] for row in rows)

# Synthetic reviewer error. Current, scoped supporting facts are absent, and a
# URL pointing to a real history page cannot authenticate stale positive flags.
stale_flags_control = {
    "id": "synthetic-stale-positive-flags",
    "source_url": observations[1][1],
    "reward_kind": "transferable_crypto", "region": "global",
    "ready_deliverable": False, "spend_required": False,
    "buyer_scope_verified": True, "auth_submission_available": True,
    "eligibility_verified": True, "funding_verified": True,
    "payout_route_verified": True, "submission_terms_verified": True,
}
control = gate.evaluate(stale_flags_control)["commercial_access"]
expected = (
    {"verified_for_build_review": True, "reasons": []}
    if version == "v12"
    else {"verified_for_build_review": False, "reasons": ["SCOPED_OFFER_EVIDENCE_MISSING"]}
)
assert control == expected
print(json.dumps({"gate": version, "observations": rows, "synthetic_stale_flags_access": control}, indent=2))
