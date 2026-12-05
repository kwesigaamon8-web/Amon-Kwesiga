"""Reject fake/noncash earning leads before allocating B1/B2 AI time.

Source metadata in conversion-targets.json is a dated human-reviewed snapshot;
this script does not independently validate an on-chain transaction or contact.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path("crypto-agents/paid-work")
INPUT=ROOT/"conversion-targets.json"
OUTPUT=Path("paid-opportunity-reports/conversion-scorecard.json")


def read_evidence_time(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.utcoffset() is not None else None


def offer_evidence_reasons(candidate, as_of):
    evidence = candidate.get("offer_evidence")
    if not isinstance(evidence, dict):
        return ["SCOPED_OFFER_EVIDENCE_MISSING"]
    if not evidence.get("offer_url") or evidence["offer_url"] != candidate.get("source_url"):
        return ["OFFER_EVIDENCE_SOURCE_MISMATCH"]
    checked_at = read_evidence_time(evidence.get("checked_at"))
    if checked_at is None or checked_at > as_of:
        return ["OFFER_EVIDENCE_TIME_NOT_VERIFIED"]
    closes_at = evidence.get("closes_at")
    if closes_at is None:
        return []
    closes = read_evidence_time(closes_at)
    if closes is None:
        return ["OFFER_DEADLINE_NOT_VERIFIED"]
    return ["OFFER_DEADLINE_PASSED"] if closes <= as_of else []


def commercial_access(candidate, conversion_failures, as_of):
    """Check the buyer path independently of whether we have built anything."""
    required = {
        "buyer_scope_verified": "ACTIVE_BUYER_AND_SCOPE_NOT_VERIFIED",
        "auth_submission_available": "AUTHORIZED_SUBMISSION_NOT_VERIFIED",
        "eligibility_verified": "ELIGIBILITY_NOT_VERIFIED",
        "funding_verified": "FUNDING_NOT_VERIFIED",
        "payout_route_verified": "PAYOUT_ROUTE_NOT_VERIFIED",
        "submission_terms_verified": "ZERO_SPEND_SUBMISSION_TERMS_NOT_VERIFIED",
    }
    reasons = list(conversion_failures)
    for field, reason in required.items():
        if candidate.get(field) is not True and reason not in reasons:
            reasons.append(reason)
    if candidate.get("spend_required") is not False and "OWNER_SPENDING_PROHIBITED" not in reasons:
        reasons.append("ZERO_ADDITIONAL_COST_NOT_VERIFIED")
    reasons.extend(offer_evidence_reasons(candidate, as_of))
    return {"verified_for_build_review": not reasons, "reasons": reasons}


def evaluate(x, *, as_of=None):
    fail=[]
    if x["reward_kind"]!="transferable_crypto":
        fail.append("NOT_CRYPTO_CASH")
    if x["region"] not in ("global","uganda"):
        fail.append("REGION_NOT_VERIFIED_FOR_UGANDA")
    if x.get("spend_required",False):
        fail.append("OWNER_SPENDING_PROHIBITED")
    if not x.get("source_url","").startswith("https://"):
        fail.append("SOURCE_URL_MISSING")
    if x.get("receipt_verified") and not all(x.get(k) for k in ("txid","amount","network","payer_context")):
        fail.append("RECEIPT_WITHOUT_CHAIN_AND_PAYER_EVIDENCE")
    if x.get("submission_verified") and not x.get("submission_url"):
        fail.append("SUBMISSION_WITHOUT_ACCEPTANCE_ROUTE")
    access = commercial_access(x, fail, as_of or datetime.now(timezone.utc))
    if x.get("auth_submission_available"):
        fail = list(access["reasons"])
        if x.get("ready_deliverable") is not True:
            fail.append("DELIVERABLE_NOT_READY")
    if fail:
        status="REJECT_OR_HOLD"
    elif x.get("receipt_verified"):
        status="DECLARED_RECEIPT_NEEDS_EXTERNAL_CHAIN_CHECK"
    elif x.get("accepted"):
        status="ACCEPTED_AWAITING_RECEIPT"
    elif x.get("submission_verified"):
        status="SUBMITTED_PENDING_ACCEPTANCE"
    elif x.get("auth_submission_available"):
        status="ELIGIBLE_ACTIONABLE_WITH_PERMITTED_ACCESS"
    elif x.get("ready_deliverable"):
        status="DELIVERABLE_READY_EXTERNAL_AUTH_BLOCKED"
    else:
        status="RESEARCH_NOT_SUBMITTABLE"
    return {"id":x["id"],"source":x.get("source_url"),"status":status,
            "reasons":fail,"owner_action":x.get("owner_action",""),
            "commercial_access":access,
            "no_earned_revenue_inferred":True}

def test():
    a={"id":"test","reward_kind":"transferable_crypto","region":"global",
       "source_url":"https://example.com","ready_deliverable":True}
    assert evaluate(a)["status"]=="DELIVERABLE_READY_EXTERNAL_AUTH_BLOCKED"
    assert "REGION_NOT_VERIFIED_FOR_UGANDA" in evaluate(a|{"region":"ukraine"})["reasons"]
    assert "NOT_CRYPTO_CASH" in evaluate(a|{"reward_kind":"service_credit"})["reasons"]
    assert "OWNER_SPENDING_PROHIBITED" in evaluate(a|{"spend_required":True})["reasons"]
    assert "RECEIPT_WITHOUT_CHAIN_AND_PAYER_EVIDENCE" in evaluate(a|{"receipt_verified":True})["reasons"]
    assert evaluate(a|{"submission_verified":True,"submission_url":"https://example.com/issue"})["status"]=="SUBMITTED_PENDING_ACCEPTANCE"
    waiting=evaluate(a|{"auth_submission_available":True})
    assert waiting["status"]=="REJECT_OR_HOLD"
    assert {"ELIGIBILITY_NOT_VERIFIED", "FUNDING_NOT_VERIFIED", "PAYOUT_ROUTE_NOT_VERIFIED"} <= set(waiting["reasons"])
    ready=a|{"auth_submission_available":True,"eligibility_verified":True,
             "funding_verified":True,"payout_route_verified":True}
    assert evaluate(ready)["status"]=="REJECT_OR_HOLD"
    assert "DELIVERABLE_NOT_READY" in evaluate(ready|{"ready_deliverable":False})["reasons"]
    assert not evaluate(ready)["commercial_access"]["verified_for_build_review"]
    before_build = ready | {
        "ready_deliverable": False,
        "buyer_scope_verified": True,
        "submission_terms_verified": True,
        "spend_required": False,
        "offer_evidence": {
            "offer_url": ready["source_url"],
            "checked_at": "2026-12-05T08:45:00+00:00",
            "closes_at": "2026-12-08T12:36:50+00:00",
        },
    }
    as_of = datetime.fromisoformat("2026-12-05T09:00:00+00:00")
    assert evaluate(before_build, as_of=as_of)["commercial_access"] == {
        "verified_for_build_review": True, "reasons": []
    }
    assert evaluate(before_build | {"ready_deliverable": True}, as_of=as_of)["status"] == (
        "ELIGIBLE_ACTIONABLE_WITH_PERMITTED_ACCESS"
    )
    for field, value, reason in [
        ("buyer_scope_verified", False, "ACTIVE_BUYER_AND_SCOPE_NOT_VERIFIED"),
        ("auth_submission_available", False, "AUTHORIZED_SUBMISSION_NOT_VERIFIED"),
        ("eligibility_verified", False, "ELIGIBILITY_NOT_VERIFIED"),
        ("payout_route_verified", "true", "PAYOUT_ROUTE_NOT_VERIFIED"),
        ("funding_verified", False, "FUNDING_NOT_VERIFIED"),
        ("submission_terms_verified", False, "ZERO_SPEND_SUBMISSION_TERMS_NOT_VERIFIED"),
        ("spend_required", None, "ZERO_ADDITIONAL_COST_NOT_VERIFIED"),
        ("spend_required", True, "OWNER_SPENDING_PROHIBITED"),
    ]:
        access = evaluate(before_build | {field: value}, as_of=as_of)["commercial_access"]
        assert access == {"verified_for_build_review": False, "reasons": [reason]}, access
    evidence = before_build["offer_evidence"]
    for change, expected in [
        ({"offer_url": "https://example.org/a-different-offer"}, "OFFER_EVIDENCE_SOURCE_MISMATCH"),
        ({"checked_at": "2026-12-05T09:30:00+00:00"}, "OFFER_EVIDENCE_TIME_NOT_VERIFIED"),
        ({"checked_at": "2026-12-05T08:45:00"}, "OFFER_EVIDENCE_TIME_NOT_VERIFIED"),
        ({"closes_at": "unknown"}, "OFFER_DEADLINE_NOT_VERIFIED"),
        ({"closes_at": "2026-12-05T09:00:00+00:00"}, "OFFER_DEADLINE_PASSED"),
    ]:
        row = before_build | {"offer_evidence": evidence | change}
        assert evaluate(row, as_of=as_of)["commercial_access"] == {
            "verified_for_build_review": False, "reasons": [expected]
        }
    open_ended = before_build | {"offer_evidence": evidence | {"closes_at": None}}
    assert evaluate(open_ended, as_of=as_of)["commercial_access"]["verified_for_build_review"]
    print("CRYPTO_PAYMENT_CONVERSION_GATE_SELF_TEST_PASS")

def run():
    test()
    candidates=json.loads(INPUT.read_text())
    assert len(candidates)==len({x["id"] for x in candidates})
    result=[evaluate(x) for x in candidates]
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(result,indent=2)+"\n")
    counters={k:sum(y["status"]==k for y in result)
              for k in sorted({y["status"] for y in result})}
    buyer_access_count = sum(row["commercial_access"]["verified_for_build_review"] for row in result)
    print("ACTUAL_PAYMENT_CONVERSION_GATES",json.dumps(
        {"candidate_count":len(result),"status_counts":counters,
         "commercial_access_verified_for_build_review":buyer_access_count,
         "verified_income_from_pipeline":False}))
    for y in result:
        print("PAYMENT_GATE",y["id"],y["status"],
              ";".join(y["reasons"]) or y["owner_action"])

if __name__=="__main__":run()
