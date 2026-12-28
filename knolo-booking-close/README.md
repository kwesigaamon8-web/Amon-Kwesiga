# Booking close · one export, two possible balances

A host collected $100, exported the same balance row twice and refunded $15. Is the booking settled? **Only if the host also approved the $15 price reduction.** The same receipts can leave a $15 gap. This Knolo V5 pack lets a local assistant retrieve the rule behind each decision, then run a separate reproducible calculation. Every example is fictional.

## Run it

From this directory on Node.js 24 (tested on Linux with 24.24.0), run the following commands. The tests need only Node. The locked install fetches Knolo from npm unless already cached. Subsequent steps run locally without accounts, models, personal data or a hosted database.

```sh
npm test
npm ci --ignore-scripts --no-audit --no-fund
node replay.mjs --verify
node replay.mjs rebuilt
```

The first replay verifies the supplied image, checks all four portable receipts, compares the saved verify and cite outputs, and prints each decision with the receipt IDs and bundle digests for the applicable rules. The second builds fresh evidence from four allowlisted Markdown files, exports only the skills scope, pins it, mounts it with a temporary read-only policy and queries a local MCP child over stdio. The runner checks that each search returns the intended lesson and a single hit. Choose a new directory name for each rebuild. Timestamps, receipt IDs and bundle digests can change.

## What to inspect

| Case | Input in cents | Decision | Evidence |
| --- | --- | --- | --- |
| Palm 17 | 4000 + 6000 + a copy of the 6000 row | Count 10000 once across two references. Flag row 3. | [Duplicate rule](skills/duplicate-check/SKILL.md) · [Verify](evidence/duplicate-check.verify.txt) · [Cite](evidence/duplicate-check.cite.json) |
| Palm 17 | 1500 refunded against a price of 10000 | Retained cash is 8500. The gap is 0 with an approved reduction or 1500 without it. | [Refund rule](skills/refund-policy/SKILL.md) · [Verify](evidence/refund-policy.verify.txt) · [Cite](evidence/refund-policy.cite.json) |
| Bay 22 | 3000 settled and 7000 pending | Hold. Check the next statement before acting. | [Pending rule](skills/partial-settlement/SKILL.md) · [Verify](evidence/partial-settlement.verify.txt) · [Cite](evidence/partial-settlement.cite.json) |
| Hill 08 | One reference records both 4000 and 4500 | Request a corrected record. Withhold the total. | [Conflict rule](skills/conflict-review/SKILL.md) · [Verify](evidence/conflict-review.verify.txt) · [Cite](evidence/conflict-review.cite.json) |

### Verify one lookup manually

```sh
node_modules/.bin/knolo verify evidence/skills.v5
node_modules/.bin/knolo receipt verify evidence/duplicate-check.json --pack evidence/skills.v5
node_modules/.bin/knolo receipt cite evidence/duplicate-check.json --pack evidence/skills.v5
```

[Image](evidence/skills.v5) · [Pin](evidence/pin.json) · [Reader policy](evidence/policy.json)

- SHA-256 `79de0895bde80de2ba1fe6bf823c94e8f5feeb0ff6fc994f0e8c837e7a3eb8da`
- stateRoot `sha256-a94ba98019b1ec816024976c02abaa1c4fc9c6aff66a72ffc54db03e6df938c0`

### Reuse and limits

Import `closeBooking` from [ledger.mjs](ledger.mjs) for a single booking snapshot. [demo.mjs](demo.mjs) gives runnable input shapes. Use integer minor units in one currency. The provider and event reference must identify a unique event across payment and refund rows. Supply approved reductions separately. Positions in the report start at 1. Only the named fields are compared. The adapter must convert amounts and map reference types before calling the function.

A receipt proves that the retrieved data replays against the pinned pack. The [28 tests](checks.test.mjs) check the arithmetic separately, including all 24 input orders for Palm 17. No test establishes a real transfer, an entitlement to collect, or a customer's identity. This demo never charges anyone, moves money or contacts guests.

Built with Codex AI assistance for [Knolo challenge #294, Lane 3](https://github.com/HiveForensics-AI/knolo-core/issues/294). Based on the upstream [pack sharing](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/pack-share-mount.md) and [receipt bundle](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md) workflows. Pack and code licensed under [Apache-2.0](LICENSE). Dependency licenses remain with their respective projects.
