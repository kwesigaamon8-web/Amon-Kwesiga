"""Offline buyer-side renewal comparison. No financial or account actions."""

import argparse
from collections import Counter
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

CENT = Decimal("0.01")
MINIMUM_SAVINGS = Decimal("150")
FEE_RATE = Decimal("0.10")
FEE_CAP = Decimal("60")
MONEY = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is missing")
    return value.strip()


def day(value, label):
    value = text(value, label)
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError(f"{label} must be YYYY-MM-DD")
    return result


def amount(value, label):
    if not isinstance(value, (str, int, Decimal)) or not MONEY.fullmatch(str(value)):
        raise ValueError(f"{label} must be a nonnegative USD amount to the cent")
    return Decimal(str(value))


def section(record, name):
    result = record.get(name)
    if not isinstance(result, dict):
        raise ValueError(f"{name} proof is missing")
    return result


def require_evidence(section, label):
    if section.get("verified") is not True:
        raise ValueError(f"{label} proof is unverified")
    text(section.get("evidence_ref"), f"{label} evidence reference")


def renewal_key(record):
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    buyer = text(record.get("buyer_ref"), "buyer reference")
    subscription = text(record.get("subscription_ref"), "subscription reference")
    start = day(section(record, "before").get("cycle_start"), "first cycle start")
    return buyer.casefold(), subscription.casefold(), start


def comparison(record, start):
    if record.get("currency") != "USD":
        raise ValueError("comparison requires USD throughout")

    before, after, switching = (section(record, name) for name in ("before", "after", "switching"))
    if after.get("state") != "final":
        raise ValueError("replacement or revised charge is not final")
    for proof, label in ((before, "baseline"), (after, "final charge"), (switching, "switching cost")):
        require_evidence(proof, label)

    baseline_scope = text(before.get("scope_ref"), "baseline buyer-approved scope")
    if baseline_scope != text(after.get("scope_ref"), "final buyer-approved scope"):
        raise ValueError("charges do not cover the same buyer-approved scope")

    end = day(before.get("cycle_end"), "first cycle end")
    actual_start = day(after.get("cycle_start"), "final cycle start")
    actual_end = day(after.get("cycle_end"), "final cycle end")
    if end <= start or (actual_start, actual_end) != (start, end):
        raise ValueError("charges do not cover the same valid first billing cycle")

    if day(before.get("documented_on"), "baseline evidence date") >= start:
        raise ValueError("baseline must be documented before the cycle starts")
    if day(after.get("documented_on"), "final charge evidence date") < start:
        raise ValueError("final charge predates the billing cycle")

    baseline = amount(before.get("charge"), "baseline charge")
    final = amount(after.get("charge"), "final charge")
    cost = amount(switching.get("cost"), "incremental switching cost")
    with localcontext() as context:
        context.prec = max(28, len(str(baseline)), len(str(final)), len(str(cost))) + 6
        savings = baseline - final - cost
        passes_threshold = savings >= MINIMUM_SAVINGS
        fee = min(FEE_CAP, savings * FEE_RATE) if passes_threshold else Decimal("0")
        fee = fee.quantize(CENT, rounding=ROUND_HALF_UP)

    return {
        "status": "FEE_PROPOSAL" if passes_threshold else "NO_FEE",
        "cycle_start": start.isoformat(),
        "cycle_end": end.isoformat(),
        "baseline_charge_usd": f"{baseline:.2f}",
        "final_charge_usd": f"{final:.2f}",
        "switching_cost_usd": f"{cost:.2f}",
        "net_savings_usd": f"{savings:.2f}",
        "proposed_fee_usd": f"{fee:.2f}",
        "buyer_confirmation_required": True,
    }


def evaluate(data):
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("input must contain a records list")
    if type(data.get("synthetic")) is not bool:
        raise ValueError("declare whether input is synthetic")
    records = data["records"]
    keys = []
    errors = {}
    for index, record in enumerate(records):
        try:
            keys.append(renewal_key(record))
        except ValueError as error:
            keys.append(None)
            errors[index] = str(error)

    counts = Counter(key for key in keys if key is not None)
    results = []
    for index, (record, key) in enumerate(zip(records, keys)):
        try:
            if key is None:
                raise ValueError(errors[index])
            if counts[key] > 1:
                raise ValueError("duplicate buyer, subscription and billing cycle")
            result = comparison(record, key[2])
        except ValueError as error:
            result = {
                "status": "REJECTED",
                "reason": str(error),
                "proposed_fee_usd": None,
                "buyer_confirmation_required": True,
            }
        results.append({"record": index + 1, **result})

    return {
        "synthetic": data["synthetic"],
        "notice": "Decision-support only. The buyer must confirm evidence and terms. No charge or collection is made.",
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="local JSON evidence batch")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), parse_float=Decimal)
        result = evaluate(data)
    except (OSError, ValueError) as error:
        print(f"Input rejected: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
