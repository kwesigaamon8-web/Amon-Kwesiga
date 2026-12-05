"""Review manually recorded public procurement notices without network access."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
from typing import TextIO
from urllib.parse import urlsplit


COLUMNS = {"issuer", "notice_id", "evidence_url", "closes_at", "upfront_fee", "fee_currency"}
OFFSET_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def parse_time(value: str) -> datetime | None:
    if not OFFSET_TIME.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def utc_text(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def valid_evidence_url(value: str) -> bool:
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        return False
    return bool(url.scheme == "https" and url.hostname and url.username is None
                and (port is None or port > 0)
                and not any(character.isspace() for character in value))


def screen_row(row: dict[str, str], line: int, as_of: datetime) -> dict:
    issuer = row["issuer"].strip()
    notice_id = row["notice_id"].strip()
    evidence = row["evidence_url"].strip()
    if not valid_evidence_url(evidence):
        evidence = None
    deadline = parse_time(row["closes_at"].strip())
    fee = row["upfront_fee"].strip()
    amount = Decimal(fee) if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", fee) else None
    currency = row["fee_currency"].strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        currency = None
    reasons = []
    if not issuer or not notice_id:
        reasons.append("Record both the issuer and notice ID.")
    if evidence is None:
        reasons.append("Record the public HTTPS notice or addendum URL.")
    if deadline is None:
        reasons.append("Record the closing time with an explicit UTC offset.")
    if amount is None:
        reasons.append("Check the notice for an upfront fee. Enter zero only when verified.")
    if amount is not None and amount > 0 and currency is None:
        reasons.append("Verify the currency of the recorded upfront fee.")

    if deadline is not None and deadline <= as_of:
        status = "EXPIRED"
        reasons.append("The recorded closing time has passed or been reached.")
    elif amount is not None and amount > 0:
        status = "UPFRONT_FEE"
        reasons.append("The recorded upfront fee exceeds zero.")
    elif reasons:
        status = "MISSING_EVIDENCE"
    else:
        status = "REVIEW_REQUIRED"
        reasons.append("Review eligibility, scope, submission and commercial terms in the issuer's documents.")

    return {
        "line": line, "issuer": issuer, "notice_id": notice_id, "evidence_url": evidence,
        "closes_at_utc": utc_text(deadline) if deadline is not None else None,
        "upfront_fee": fee if amount is not None else None, "fee_currency": currency,
        "status": status, "reasons": reasons,
    }


def triage(source: TextIO, as_of: datetime) -> list[dict]:
    reader = csv.DictReader(source, strict=True)
    if set(reader.fieldnames or ()) != COLUMNS or len(reader.fieldnames) != len(COLUMNS):
        raise ValueError("CSV header must contain each required column exactly once")

    grouped = {}
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"CSV line {reader.line_num} has a different number of fields than the header")
        record = screen_row(row, reader.line_num, as_of)
        issuer, notice_id = record["issuer"], record["notice_id"]
        key = (" ".join(issuer.casefold().split()), notice_id.casefold()) if issuer and notice_id else reader.line_num
        grouped.setdefault(key, []).append(record)

    notices = []
    for records in grouped.values():
        first = records[0]
        comparisons = {
            (record["status"], record["closes_at_utc"], record["fee_currency"],
             Decimal(record["upfront_fee"]) if record["upfront_fee"] is not None else None)
            for record in records
        }
        status = first["status"]
        reasons = list(dict.fromkeys(reason for record in records for reason in record["reasons"]))
        if len(comparisons) > 1:
            status = "REVIEW_REQUIRED"
            reasons.insert(0, "Reconcile the different records against the latest official notice and addenda.")
        notices.append({
            "issuer": first["issuer"], "notice_id": first["notice_id"],
            "status": status, "reasons": reasons, "records": records,
        })
    return notices


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, help="UTF-8 CSV of manually recorded bid notices")
    parser.add_argument("--as-of", required=True, help="Comparison time with a UTC offset, for example 2026-12-05T12:00:00+03:00")
    args = parser.parse_args()
    as_of = parse_time(args.as_of)
    if as_of is None:
        parser.error("--as-of must be an ISO 8601 date and time with an explicit UTC offset")
    try:
        with args.csv_path.open(encoding="utf-8-sig", newline="") as source:
            notices = triage(source, as_of)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Could not read notices: {exc}\n")
    print(json.dumps({"as_of_utc": utc_text(as_of), "notices": notices}, indent=2))


if __name__ == "__main__":
    main()
