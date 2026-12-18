# Renewal Avoidance Receipt

This offline prototype compares buyer-supplied evidence for the same subscription scope and first billing cycle. It requires a documented pre-cycle charge, a final revised or replacement charge, and the incremental switching cost. The proposed fee is 10% of net USD savings when net savings reach $150. It is rounded to cents and capped at $60. Buyer confirmation of the evidence and terms is required for each result.

## Synthetic sample

| Record | Evidence | Net savings | Proposed fee |
| --- | --- | --- | --- |
| 1 | $400 baseline, $190 final charge and $30 switching cost | $180.00 | $18.00 |
| 2 | Planned replacement charge | Rejected | — |
| 3–4 | Duplicate buyer, subscription and cycle | Both rejected | — |
| 5 | Switching cost uses the remaining savings | $0.00 | $0.00 |

For record 1 the buyer would retain $162.00 if they agreed to the fee. These values are synthetic and represent no contract, payment or buyer interest. The full run is in [sample-output.json](sample-output.json).

## Input and verification

- Each record supplies a buyer reference, subscription reference and USD currency. Each charge includes a buyer-approved scope reference and a matching cycle start and exclusive end date. A comparison requires baseline evidence dated before the cycle start and final evidence dated on or after the start.
- Baseline, final charge and switching cost require evidence references and affirmative verification flags. The buyer or reviewer supplies these flags and checks the underlying evidence offline. The script validates the comparison and does not authenticate invoices or reviewers.
- Duplicate detection covers the records loaded in one invocation. It normalizes case and surrounding whitespace for buyer and subscription references and groups by first cycle start. The script keeps no historical receipt or billing state.
- The CLI reads local files and calculates proposed fees. It does no account access, cancellation, charge or collection. A commercial pilot would require prior written agreement on scope, evidence, fee and dispute handling, followed by buyer confirmation.

## Reproduce

```sh
PYTHONDONTWRITEBYTECODE=1 python prototype.py sample.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -v
```

Eight tests passed. Coverage includes $149.99 and $150.00 threshold cases, half-up rounding, the $60 fee cap, a loss, duplicate handling, missing or unverified and planned evidence, mismatched scope and cycles, and invalid amounts or currency.
