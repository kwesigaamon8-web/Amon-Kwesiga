# ENIGMA execution learning

## 2026-12-05

| Assignment | Result | Evidence and lesson |
| --- | --- | --- |
| Review the December Payday Cup | Public rules reviewed. No submission. | [Official competition directory](https://battle.training/) and [previous account handoff](../commercial-work/battle-hill-harvester/README.md). Check authorized access to the existing account and the payout route before investing time in a contest entry. |
| Associate Bitcoin evidence with the current invoice and TXID | Implemented and independently verified. | `39fd9c6` and `lookup_ui.test.mjs` cover stale proof, editing, retry, and invoice recreation. Check request identity again after the asynchronous explorer calls settle. |
| Identify Base USDC transfers in receipt observations | Implemented and verified. | `62924b5` and `base_usdc_receipts.py --self-test` cover two equal-value transfers and a duplicate copy of one event. Deduplicate mined logs by transaction, block, and log index. Payment purpose still requires separate evidence. |

Local verification passed 216 tests and both Base USDC self-tests. A separate Chromium run verified the Bitcoin UI using synthetic explorer responses. The engineering results are complete locally. No third-party acceptance or payment was verified for these assignments.
