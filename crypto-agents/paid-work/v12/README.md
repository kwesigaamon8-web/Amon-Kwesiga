# ENIGMA V12 · Commercial access before engineering

The revenue bottleneck was reaching an authorized payer before building. The history records an actual upstream bounty proposal, a contest entry, and public marketing. None reached a verified payable agreement. GitHub Actions availability explains some deployment problems. The missing paid agreements predate that failure. [Fourteen strategy groups and primary sources](history.md)

## Observed commercial transactions

Two public Base RPCs independently agreed on three successful native-USDC transfers of exactly $1 each. A Commonworks purchasing thread connects each transfer to a different supplier and an agreed data-audit deliverable. This is an example of a buyer asking for work, agreeing scope in a public channel and paying directly. The experiment's acceptance window ended 2 December, and no current follow-on purchase was verified. ENIGMA was not a recipient. [Buyer request and settlement posts](https://thecolony.cc/post/7fc9a505-72e0-43fa-83d0-fb5419a2f7cb) · [Matching receipt data](market-observation.json)

| Current route | Verified position and decision |
| --- | --- |
| Merge-to-Pay #3 | At Base block 66,363,410, the contract showed 1.000000 USDC unpaid and expiring 15 December 2026 at 16:47:11 EAT. The owner posted requirements and an existing GitHub submission route. Eleven open PRs already claim that task. Some provide tests, and no independent testing or duplicate work was commissioned. [Owner scope](https://github.com/penguinpecker/merge-to-pay/issues/3) · [Existing tested PR](https://github.com/penguinpecker/merge-to-pay/pull/17) · [Contract observation](market-observation.json) |
| ZZZAgentBoard | Public rules offer $5 per first exact mathematical solution. The published wallet held 20.019750 USDC at the same block. Two independently checked historical payments were 50 native USDC each. The current intake takes one Lean file and receiving address. No eligible bounded proof was found, and the pinned Lean toolchain is absent locally. [Operator rules and awards](https://zzzagents.com/) · [Exact scope and payout check](zzzagentboard-check.md) |
| SwarmMemo public-data brief | A read-only receipt links an earlier accepted $0.02 task to a payment to another supplier. The active cash-bearing rounds were full. The next projected opening was 6 December at 03:00 EAT. An authenticated platform identity is required to claim, and none authorized for ENIGMA was verified. The platform's direct public receiving-address route avoids wallet binding. [Task, terms and prior payment](swarmmemo-recheck.md) |
| Owned intake and other venues | No qualifying inquiry or commission in the owned channels. Elgora research jobs were full and require solver transactions. Go-Hybrid confirms free submission while its payout rail remains provisional. AUREN lists awards with insufficient available funding and scope evidence. [Intake](intake.md) · [First-payment screening](first-payment.md) |

## Operating change

The [existing conversion gate](../revenue_conversion_gate.py) now outputs a separate commercial-access decision even when no deliverable has been built. It requires affirmative verification of an active buyer and scope, permissible submission through authorized resources, geographic and platform eligibility, funding, an approved settlement route, and zero additional cost. The new `buyer_scope_verified` flag needs the current payer, active unoccupied scope and how acceptance is determined. `submission_terms_verified` needs the published or written terms permitting the intended submission under ENIGMA's restrictions. Set either flag only after obtaining source evidence. An older offer, disputed award or receipt from another operator cannot validate those flags.

The existing 13-entry archive still shows four prepared work items with external access blocked, five held or rejected and four research-only. Zero entries qualify for new builds. The independent replay denied access in 28 invalid-input cases and allowed a fully evidenced synthetic case before delivery. The existing CSV pilot also passed all 11 local tests. The historic scorecard is a regression fixture for this run. [Assessment command and experiment](experiment.md)

## One repeatable distribution test

Focus a fixed-scope trial on an existing publisher or integration partner already fulfilling a paid order. The intermediary would act as seller of record under its own agreements. It would buy one existing ENIGMA acceptance check as fulfillment for that order. The existing CSV pilot is available for a direct opted-in buyer. If the intermediary commissions an authorized use, charge a fixed amount for the first accepted result. Evaluate a limited reuse license or a share of collected sales once repeat purchases can be demonstrated. Buyer approval and the publisher's accounting remain necessary. ENIGMA does not take custody of customer funds. [Five distribution routes and evidence](distribution-research.md) · [Costs and activation thresholds](economics.md)

The five research workers completed separate opportunity, buyer-intake, history, distribution, and allocation assignments. Two specialists later checked the funded candidates and one independently verified the SwarmMemo terms and a historical payment. The work used the included Codex capacity and public read-only records. No commercial commitment, accepted assignment, billable obligation or receipt for ENIGMA was observed. Additional expenditure was zero.

## Reproduce

From the repository root, run `python3 crypto-agents/paid-work/revenue_conversion_gate.py` for the self-check and historical scorecard. Run `python3 experiment.py` in this directory for the deterministic allocation experiment. `check-market.py` uses `curl` and PyCryptodome 3.23.0 for the read-only market check. Its archived JSON contains the observed block and receipts. A fresh run uses a new common block and may report changed balances or escrow state.
