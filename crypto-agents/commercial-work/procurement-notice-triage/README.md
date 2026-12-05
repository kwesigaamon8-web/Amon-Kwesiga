# Public procurement notice triage

Review a manually recorded shortlist before allocating bid-preparation time. The Python 3.11 CLI reads a local CSV and writes JSON to standard output. Record organization names and public bid-notice identifiers and URLs only. Use the ENIGMA Research Studio buyer brief to identify which issuer documents to check. [Uganda and Kenya procurement brief](../../../docs/reports/2026-12-05_UGANDA_KENYA_SOFTWARE_PROCUREMENT.md)

## Example

Save this fictional input as `notices.csv`.

```csv
issuer,notice_id,evidence_url,closes_at,upfront_fee,fee_currency
Example Authority,ICT-014,https://example.org/notices/ICT-014,2026-12-05T08:30Z,0,
Sample Agency,ICT-021,https://example.org/notices/ICT-021,2026-12-12T11:00+03:00,100000,UGX
Sample Agency,ICT-022,https://example.org/notices/ICT-022,2026-12-12T11:00+03:00,,
Example Authority,ICT-015,https://example.org/notices/ICT-015,2026-12-15T11:00+03:00,0,
example authority,ict-015,https://example.org/notices/ICT-015/addendum,2026-12-15T08:00Z,0.00,
```

Run from the repository root.

```sh
python crypto-agents/commercial-work/procurement-notice-triage/triage.py notices.csv --as-of 2026-12-05T12:00:00+03:00
```

This example produces four notices with the statuses `EXPIRED`, `UPFRONT_FEE`, `MISSING_EVIDENCE`, and `REVIEW_REQUIRED`. The final notice retains both HTTPS evidence URLs. The supplied comparison time makes results reproducible.

## Recording and interpreting notices

- Use all six columns. Keep the exact notice ID and a public HTTPS link to the original notice or addendum. Keep individual names, contact information, supplier IDs, and credentials out of the file. Add another row for each issuer addendum you want to retain.
- Enter dates as ISO 8601 local times with an explicit offset, such as `2026-12-15T11:00+03:00`, or in UTC with `Z`. Enter non-negative decimal fees without grouping separators or symbols. Leave an unknown fee blank. Enter zero only after you have checked the notice. Record the currency code for any positive fee.
- The CLI groups records by issuer and notice ID ignoring case and repeated issuer whitespace. It retains each source record, including its input line, URL and individual status. If duplicate records differ on deadline, fee or status, check the latest issuer documents before acting.
- For a single record, `EXPIRED` means the recorded closing time is at or before `--as-of`. `UPFRONT_FEE` means the record shows a positive upfront amount. `MISSING_EVIDENCE` means a field required for screening is absent or malformed. `REVIEW_REQUIRED` means someone still needs to verify eligibility, scope, submission route, taxes, security deposits, and payment terms. The JSON carries all recorded reasons.

The tool reads only the supplied file. It makes no network requests and cannot verify authenticity, notice changes, funding, eligibility, acceptance, or an award. Use the issuing authority's current documents before making a bid decision. Keep procurement plans and awards outside this shortlist.

```sh
python -m unittest discover -s crypto-agents/commercial-work/procurement-notice-triage -v
```
