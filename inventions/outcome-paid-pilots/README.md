# Outcome-priced pilots

The buyer agrees what measurable change counts, authorizes the evidence, and confirms the outcome before any fee becomes due. Each trial has a small scope and a published cap. The buyer controls their existing tools and accounts. Each prototype runs locally on fictional inputs and produces a proposed result for review.

[22 commercial hypotheses and the shortlist scores](HYPOTHESES.md)

| Rank | Pilot | Definition of a payable outcome, subject to agreement | Synthetic result |
| --- | --- | --- | --- |
| 1 | [Merchant Listing Recovery](merchant-listings/README.md) | $3 equivalent per independently accepted recovered item, up to ten and $30 total. | One candidate from five items. Proposed maximum on this example is $3. Amount due is $0. |
| 2 | [AI Migration Regression](eval-regression/README.md) | $35 equivalent per new failure class the buyer reproduces and accepts, capped at two classes and $70. | Three newly failing cases grouped into two review candidates. |
| 3 | [Renewal Avoidance Receipt](renewal-receipt/README.md) | 10% of verified net first-cycle savings when the savings reach $150, capped at $60. | $400 baseline less $190 revised charge and $30 switching cost gives $180 in synthetic savings and an $18 conditional fee. |

## Merchant pilot

A merchant with 5–10 blocked items can bring one correctable product-data issue in one feed, target market, and Google Free Listings destination. The merchant keeps the original status exports and applies accurate corrections through its own account. The proposed fee counts each stable item once only after matching first-party evidence shows it changed from rejected for the agreed issue to eligible in that same scope, and the buyer accepts the recovery. Pending, deleted, hidden, disputed, or still-blocked items have a fee of zero.

Use the [existing quote form](https://github.com/kwesigaamon8-web/Amon-Kwesiga/issues/new?template=paid-work-request.yml) and select **Other original digital service**. Write “Merchant Listing Recovery” with the issue type, approximate count, market, and a fictional example. Keep credentials, real exports, and private data out of the public form. Agree the verification window, exact fee basis, and owner-approved payment route separately before starting. [Payment policy](../../docs/payment.html)

For the first authorized cohort, record hands-on time, eligible recoveries, tool costs the buyer already faces, accepted outcomes, and collection time. At 45 minutes of hands-on work, one recovery would gross $4/hour and five recoveries would gross $20/hour before review and follow-up. FeedClear currently offers three free applied fixes, so use the pilot only where independent destination-specific recovery evidence adds value. Stop expanding the offer if an eligible buyer rejects the fee or a completed cohort takes more time than its receipts justify. [FeedClear plan](https://apps.shopify.com/merchwell-feedclear)

## Validation at this checkpoint

Two merchants advertised budgets of $80 and $300 for broader feed work. An evaluation buyer advertised $6,000 for a larger project. These were buyer-authored market signals. Direct marketplace pages returned HTTP 403 and the marketplace requires on-platform communication and payment, so those listings did not supply a permitted route for this offer. The checked ENIGMA intake threads yielded zero outside buyer enquiries. No customer acceptance, paid trial, or receipt was verified. [Buyer listing](https://www.upwork.com/freelance-jobs/apply/Google-Merchant-Center_~022125586443180455963/) · [Marketplace payment rules](https://support.upwork.com/hc/en-us/articles/360052511133-Circumvention-and-why-it-s-against-the-rules) · [ENIGMA intake](https://github.com/kwesigaamon8-web/Amon-Kwesiga/issues/35)

The commercial test is one eligible merchant independently using that intake and approving the capped fee basis. A completed trial requires the merchant's initial proof, its later status and separate written acceptance. Receipt verification follows only after an independently matched transaction from an agreed payer. The two secondary pilots stay at prototype stage until demand warrants further work.

## Reproduce the prototypes

Use Python 3.11 or later from the repository root. All 25 unit tests passed under Python 3.11.18, and all three CLI runs exactly reproduced the checked-in synthetic JSON results.

```sh
pilot=inventions/outcome-paid-pilots
for name in merchant-listings renewal-receipt eval-regression; do
  python3 -B -m unittest discover -s "$pilot/$name" -v
  python3 -B "$pilot/$name/prototype.py" "$pilot/$name/sample.json"
done
```
