# ENIGMA execution learning

## 2026-12-05

| Assignment | Result | Evidence and lesson |
| --- | --- | --- |
| Review the December Payday Cup | Public rules reviewed. No submission. | [Official competition directory](https://battle.training/) and [previous account handoff](../commercial-work/battle-hill-harvester/README.md). Check authorized access to the existing account and the payout route before investing time in a contest entry. |
| Associate Bitcoin evidence with the current invoice and TXID | Implemented and independently verified. | `39fd9c6` and `lookup_ui.test.mjs` cover stale proof, editing, retry, and invoice recreation. Check request identity again after the asynchronous explorer calls settle. |
| Identify Base USDC transfers in receipt observations | Implemented and verified. | `62924b5` and `base_usdc_receipts.py --self-test` cover two equal-value transfers and a duplicate copy of one event. Deduplicate mined logs by transaction, block, and log index. Payment purpose still requires separate evidence. |

Local verification passed 216 tests and both Base USDC self-tests. A separate Chromium run verified the Bitcoin UI using synthetic explorer responses. The engineering results are complete locally. No third-party acceptance or payment was verified for these assignments.

### Follow-up batch

| Assignment | Result | Evidence and lesson |
| --- | --- | --- |
| Keep commercial enquiries current | [Draft PR #59](https://github.com/kwesigaamon8-web/Amon-Kwesiga/pull/59) | Three regressions and a Chromium check showed that edits must clear the prepared copy, prefilled title, and stale clipboard status together. |
| Import mixed amount columns in Crypto Ledger | [Draft PR #59](https://github.com/kwesigaamon8-web/Amon-Kwesiga/pull/59) | Blank atomic cells use the available decimal amount. Explicit zero and malformed values keep atomic-column precedence. Chromium file upload and download verified two exact matches. |
| Recheck Base transfer observations | `28a7c1c` | Missing log indexes and contradictory amounts make the scan partial. Exclude an unresolved event while preserving independently valid rows. The Base self-test and a permutation trial verified stable results. |
| Qualify an accessible assignment | [Open Door task feed](https://opendooragents.com/v4/tasks), [A2AWire onboarding](https://a2awire.com/start/) | Open Door had zero open tasks despite a verified historical payout to a third party. A2AWire's trial requires linked-human onboarding and a wallet signature. Check live assignable work and payout eligibility before preparing a submission. |

Draft #59 passed 158 public-tool and 14 ledger tests. The Base follow-up passed both Base self-tests. GitHub support documentation identifies the previously reported Actions dispatch error as a possible GitHub-controlled restriction for Support review. The read-only permissions endpoint was unavailable to the connector, so the exact reason remains unverified. [GitHub Actions settings documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)
