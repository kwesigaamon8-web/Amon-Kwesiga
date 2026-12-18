# Tiny CSV cleanup pilot

**Indicative quote: US$5 equivalent** for one authorized, anonymized or synthetic UTF-8 CSV with up to 100 data records, 20 columns, and 256 KiB. The pilot uses AI-assisted preparation and a tested local CSV tool. You receive a cleaned CSV and a JSON quality summary.

We trim outer whitespace, remove fully blank records, and keep the first occurrence of each exact whole-row match after trimming. Distinct rows that share an identifier stay in the file. The output preserves column order, row order, empty cells within retained rows, and literal text such as leading zeros. The quality summary accounts for each removed row and flags formula-like cells for review before spreadsheet import.

## Fictional sample

A fictional dispatch export contained 13 data records across five columns. The tool retained eight, removed three exact duplicates and removed two blank records. Both dispatches with ID `0007` remained because their depots and quantities differed. The output also retained the quantity text `0012.50`, a blank dispatch note, quoted commas and the text `Crème label`.

- [Fictional input](fictional-dispatch-input.csv)
- [Cleaned CSV](cleaned.csv)
- [Quality summary](quality-summary.json)
- [Repeated order ID check](repeated-order-ids.json)

## Acceptance checklist for an agreed pilot

- [ ] The supplied file is authorized, anonymized or synthetic, and within the record, column and size limits.
- [ ] Output headers and retained records follow the agreed formatting and order. Leading zeros and text values import correctly as text.
- [ ] The quality summary reconciles the data records. Kept records plus exact duplicates removed plus blank records removed equal the source count.
- [ ] A repeated identifier with distinct field values remains present. Any flagged formula-like cells are identified for manual review.
- [ ] The buyer checks the delivered CSV and JSON against these criteria and records acceptance or requests a correction within the agreed scope.

To request a quote, share the column headings, approximate size and desired outcome, using fictional or anonymized examples. Please keep confidential files out of the public form. Agree the scope, delivery date, acceptance checks, payment timing, exact satoshi amount and the confirmed B1 native Bitcoin mainnet recipient before any payment. Enquiries are free. [Work request form](https://github.com/kwesigaamon8-web/Amon-Kwesiga/issues/new?template=paid-work-request.yml) · [Approved payment instructions](https://github.com/kwesigaamon8-web/Amon-Kwesiga/blob/main/docs/payment.html)
