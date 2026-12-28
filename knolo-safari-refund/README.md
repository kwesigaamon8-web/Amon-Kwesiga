# Safari refund holdback

Knolo Open-Source Challenge [#294](https://github.com/HiveForensics-AI/knolo-core/issues/294) · Lane 3 · Apache-2.0

A tour operator has already refunded part of a deposit. While the customer disputes another part, how much can the operator still return? This fictional example distinguishes a temporary hold from a settled refund. It also shows why the original cancellation time matters when the dispute closes days later.

## Replay the example

Use Node.js 24 and npm. Install the locked packages once, then run the tests and example locally. No API key, customer data or wallet is needed.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
node explain.mjs
```

The included [example](example.json) uses a 100,000 UGX deposit, 10,000 already returned, a 15,000 disputed amount and a cancellation 47 hours before departure. The policy retains 20,000. The first payment ceiling is 55,000. Subsequent rows below assume that amount was paid. The last two rows are alternative outcomes.

| Event | Returned, including settled disputes | Held | Fee | Available to refund |
| --- | ---: | ---: | ---: | ---: |
| Cancellation | 10,000 | 15,000 | 20,000 | 55,000 |
| First payment made | 65,000 | 15,000 | 20,000 | 0 |
| Operator wins | 65,000 | 0 | 20,000 | 15,000 |
| Guest wins | 80,000 | 0 | 20,000 | 0 |

For inputs outside the supported range the calculator throws. If the contractual fee and the returned or reserved amounts would exceed the deposit, it reports zero available and flags the record for manual review. Times are canonical UTC timestamps with millisecond precision. All amounts are whole UGX. The policy is invented for this demonstration.

## Separate retrieval from arithmetic

- [Cutoff](notes/cutoff.md) defines the 48-hour boundary and freezes the original cancellation date.
- [Hold](notes/hold.md) defines the maximum refund and exceptions.
- [Release](notes/release.md) separates a lifted hold from money returned by a dispute decision.

The local Knolo MCP server searches the three notes independently. Each step in the example cites the exact bundle used for its rule. The query receipts check retrieval integrity. The calculator and tests check the amounts. Neither establishes that a real-world transaction took place.

## Rebuild in a copy

The supplied proof directory preserves the original receipts. In a separate working copy, run the following commands to generate replacement receipts and update their hashes in the example.

```sh
node build.mjs
node verify.mjs --record
node explain.mjs > example.json
npm test
```

The build mounts only the three notes, uses a temporary empty home, and excludes memory, skills and transcripts. The server runs locally over stdio. Each new receipt has its own time and identifier. A clean rebuild reproduced the same image byte for byte on Node 24.24.0.

## Pinned evidence

- Image SHA-256 `75894869b47e6f0c4693a6c3f42b741764ffd8cc9bf02c5cc4288941ca759f50`
- State root `sha256-eac328d4272543eb0d9bd59224bcb159ff6f2e6591ce434067408a7a9954c808`
- [Image](proof/files.v5) · [Pin](proof/pin.json) · [Test run](TEST_RESULTS.txt)

| Query | Redacted receipt | Verify output | Cite output |
|---|---|---|---|
| Departure cutoff | [Bundle](proof/cutoff.bundle.json) | [Verified](proof/cutoff.verify.json) | [Citation](proof/cutoff.cite.json) |
| Dispute holdback | [Bundle](proof/hold.bundle.json) | [Verified](proof/hold.verify.json) | [Citation](proof/hold.cite.json) |
| Dispute resolution | [Bundle](proof/release.bundle.json) | [Verified](proof/release.verify.json) | [Citation](proof/release.cite.json) |

Check one bundle directly with the installed CLI.

```sh
node node_modules/@knolo/cli/bin/knolo.mjs receipt verify proof/release.bundle.json --pack proof/files.v5
node node_modules/@knolo/cli/bin/knolo.mjs receipt cite proof/release.bundle.json --pack proof/files.v5
```

AI assistance was used to create the code, fictional data, documentation and tests. The example is provided under the Apache License 2.0 in [LICENSE](LICENSE).
