# Merchant Listing Recovery simulation

This offline Python 3.11 example compares two fictional product diagnostics snapshots. The sample has five item IDs and one simulated recovery. Its hypothetical charge is US$3 equivalent if that item were independently accepted under an agreed pilot. The current amount due is zero.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -v
PYTHONDONTWRITEBYTECODE=1 python prototype.py sample.json
```

Use the same symbolic item IDs before and after, with distinct synthetic evidence references and a shared feed, free-listing destination, and market. Provide between one and ten items per snapshot. Only an item previously rejected for the agreed sole data blocker, now eligible with no blocking issue, becomes a simulated candidate. A missing record, pending state, ineligible state, or different initial issue cannot establish a recovery. `ELIGIBLE` is a normalized example label for the agreed listing scope. Google's actual approval and visibility status require separate interpretation. [Merchant Center status definitions](https://support.google.com/merchants/answer/12488713)

In a separately agreed trial the merchant would apply any catalog corrections in their own account. A reviewer would compare original timestamped Merchant Center evidence for the identical item, feed, market and destination, then the buyer would manually accept each qualifying recovery. The proposed price is US$3 equivalent per independently accepted item, capped at ten items or US$30 equivalent. The fee requires the original evidence, manual acceptance, and separately agreed payment terms. A spreadsheet check, synthetic result, missing SKU, review pending, or apparent increase in traffic does not trigger payment. [ENIGMA approved payment terms](https://github.com/kwesigaamon8-web/Amon-Kwesiga/blob/main/docs/payment.html)

`sample-output.json` contains the actual CLI output. The prototype reads a local file and writes JSON to standard output. Its verified scope is the synthetic fixture. A real listing, sale, acceptance, or payment requires separate evidence.
