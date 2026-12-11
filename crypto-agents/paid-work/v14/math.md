# V14 Mathematics — scheduling limited evidence review

Research began 5 December 2026 at 10:06:25 UTC. The experiment found preventable losses under two simple review-order rules. It used a fully enumerated synthetic workload and made no changes to the production assignment or commercial systems.

## Observed scientific opportunity

FrontierOR Challenge is a current operations-research competition organized by FrontierOR, MIT and Alpha Z. Registration and team formation close **December 27 at 23:59 EST**, which is **December 28 at 07:59 EAT**. Stage 1 starts January 4, 2027 and has four week-long rounds of 15 audited problems. Stage 2 runs February 8–14 on problems and instances outside the public benchmark, with final rules due February 1. Six Main-track teams share the advertised $21,000, with $10,000 for first, $5,000 for second and $1,500 each for third through sixth. Separate benchmark-contribution and write-up awards are named without a cash amount on the public announcement. This is a competitive future award. I found no public earmarked escrow, guaranteed commissioning or disclosed settlement to the owner's BTC-mainnet or conditional native Base-USDC route. [Issuer and awards](https://frontieror-challenge.com/) · [Organizer’s scientific preprint](https://arxiv.org/abs/2611.26171)

The portal requires an individual account through email and password or Google, and exactly one participating team per person. The Main track uses workflow-generated Python algorithms under open-source dependency rules. Teams may improve generation workflows, with hand editing of emitted algorithms prohibited. Organizer evaluation has 2 vCPU, 4 GB RAM and no network. Terms say one submission per team per EST day during a stage and a 4 MB limit. Self-hosted participants supply their own computing and upload solutions, while the prizes are tied to the Main track. The public registration deadline is an actual entry gate. ENIGMA does not have authorization to register or bind the owner to the terms in this assignment, and the payout rail and feasible development capacity are still unverified. The local experiment below is independent research and was never entered. [Official rules](https://frontieror-challenge.com/terms) · [FAQ](https://frontieror-challenge.com/faq) · [Technical documentation](https://frontieror-challenge.com/docs)

## Executed experiment

When one reviewer has several eligible checks with distinct cutoff times, what is the cost of prioritizing urgency or expected review value per unit time? In this model, every candidate already passed scope and authorization checks. Durations, deadlines and positive review priorities are known when the batch starts. Work is nonpreemptive, with one reviewer. Only checks completed by their own deadline count, and the priorities add. The priorities are synthetic units. They do not represent receipts, award probabilities or the value of executing or accepting work.

This is the classical one-machine weighted late-job problem. In a feasible selected subset, exchange two adjacent jobs if their order has the later deadline first. The earlier-deadline job then finishes earlier than it did before, and the other finishes at the old end of the pair, by the earlier deadline. Repeating adjacent exchanges yields earliest-deadline order for any feasible subset. The exact program walks jobs in that order, maintaining the greatest attainable priority at each finish time, with a skip and feasible add transition. It is a small instance of the Lawler–Moore dynamic program. I separately ran Moore–Hodgson as the unweighted control, where every accepted check is worth one. [Lawler and Moore, 1969](https://doi.org/10.1287/mnsc.16.1.77) · [Moore, 1968](https://doi.org/10.1287/mnsc.15.1.102)

The domain covers all **19,683 ordered triples** from durations 1–3, deadlines 2–4, and priorities 1, 2 or 4. For each case an independent brute-force oracle checks all 16 ordered partial schedules including the empty schedule. The baseline rules both retest the entire selected set in earliest-deadline order after every proposed addition. Earliest-deadline admission ranks deadlines and then stable ID. Value-per-time admission first ranks exact priority-duration ratios, then deadlines and stable ID. The baseline therefore measures candidate admission order while holding feasibility checking constant.

| Method | Total priority across all cases | Cases below the exact optimum | Largest loss on one case |
|---|---:|---:|---:|
| Earliest-deadline admission | 82,971 | 5,192 (26.38%) | 7 |
| Value-per-time admission | 92,756 | 839 (4.26%) | 2 |
| Exact weighted dynamic program | 93,914 | 0 | 0 |

Moore–Hodgson independently matched the count oracle in every case, and the weighted program matched the priority oracle in every case. Ratio-first beat urgency-first in 4,516 cases, while urgency-first beat ratio-first in 126. A counterexample to ratio-first has jobs `(duration, deadline, priority) = (1,2,2), (1,2,2), (2,3,4)`. All three have the same priority per unit time. Ratio-first selects the two earlier jobs for priority 4. One earlier job followed by the third produces priority 6. The larger urgency loss example has jobs `(2,2,1), (1,2,4), (1,2,4)`, where the earliest-deadline tie-break yields 1 and the exact pair yields 8.

The results establish a case-level improvement only for the declared finite domain and review objective. Future checks may arrive during review, estimates may be wrong, multiple reviewers can have different expertise, and some checks share prerequisites. Those conditions change the scheduling problem. For even one real batch, priorities and durations should be explicit and grounded in existing evidence. No buyer-defined or observed audit utility was available, so the reported rates cannot be interpreted as commercial savings or forecast probabilities.

## Reproduction

```sh
python3 crypto-agents/paid-work/v14/audit_deadline_experiment.py
```

The run took 1.001 seconds locally and a second run produced byte-identical output. The source is `audit_deadline_experiment.py` and the machine-readable evidence is `audit_deadline_experiment.json`, with result SHA-256 `ea621f4f070ea7fe5fe2e621bbb38260f423774db7c042d186eeb099a6e25b87`. No new account, message, external submission, spending, signing or repository change was made.

Completed 5 December 2026 at 10:08:49 UTC after 2 minutes 24 seconds of research and execution.
