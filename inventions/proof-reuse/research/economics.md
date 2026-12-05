# Bottom-up economics for acceptance test reuse

These are conditions for an outcome-priced service. Every financial input is an assumption. No pricing, adoption or renewal was validated. Verified revenue and incremental spending for this run are both $0. The owner target of UGX 50 billion concerns cumulative verified **net receipts**. Gross annual USD scenarios below do not establish progress toward it.

## One accepted package

A downstream integration team pays an illustrative $25, subject to buyer and owner agreement, after independently confirming at least one optional check was waived and total savings exceeded $100. Count active staff time, scarce test resources and the managed review cost. A buyer with a $60/hour approved internal labor rate needs at least 100 net minutes saved to reach $100 without resource savings. Routine cheap reruns fall outside the business case.

| Item | Assumption per accepted package |
| --- | ---: |
| Revenue | $25.00 |
| Reviewer, 15 minutes at $28/hour | $7.00 |
| Delivery partner or agreed evidence rights allocation | $3.00 |
| Infrastructure, accounting and settlement handling | $1.50 |
| Failed attempts, support and disputes | $2.50 |
| Variable cost | $14.00 |
| Contribution before acquisition and fixed costs | $11.00 (44%) |

Assume 24 accepted packages per activated paying organization per year. That yields $600 revenue and $264 contribution before acquisition. Assume $120 acquisition cost per activated organization, including allocated integration labor and onboarding support. First-year contribution is $144 before fixed costs, tax and working capital, with acquisition repaid after 11 accepted packages. Actual acquisition cost is undefined with zero acquired customers.

The $2.50 failed-case allowance could cover one $10 unsuccessful case for every four paid cases. At one unsuccessful case per paid case, contribution falls to $3.50 a package and $84 a year before acquisition. Doubling paid-case reviewer time to 30 minutes reduces contribution to $4 a package and first-year contribution to minus $24. Reducing price to $15 at base-case cost leaves $1 per package and first-year contribution of minus $96. The first observed cohort needs to establish actual eligibility rate, review time, paid retention and acquisition cost.

## Annual revenue thresholds

Packages equal target revenue divided by $25, rounded up. Paying organizations equal packages divided by 24, rounded up. The acquisition column assumes all organizations are new at $120 each. The reviewer hours count paid-case review only. Fixed costs and taxes still need funding.

| Annual gross revenue | Paid packages | Paying organizations | Variable cost | Contribution before acquisition | Acquisition if all new | Reviewer hours/year |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| $100,000 | 4,000 | 167 | $56,000 | $44,000 | $20,040 | 1,000 |
| $1,000,000 | 40,000 | 1,667 | $560,000 | $440,000 | $200,040 | 10,000 |
| $10,000,000 | 400,000 | 16,667 | $5,600,000 | $4,400,000 | $2,000,040 | 100,000 |
| $100,000,000 | 4,000,000 | 166,667 | $56,000,000 | $44,000,000 | $20,000,040 | 1,000,000 |

## From 1,000 to 100 million reachable users

A reachable user is a person with access through a participating tool or organization. A paying organization can include many such users. To illustrate required distribution, assume one paying organization for every 600 reachable users and round up. This gives the following relationship between reach and sales, conditional on 24 independently accepted packages per payer each year.

| Reachable users | Paying organizations | Annual paid packages | Illustrative annual sales | Delivery constraint |
| ---: | ---: | ---: | ---: | --- |
| 1,000 | 2 | 48 | $1,200 | Two independent organizations and a compatible optional check. Keep assessment local and review every case. |
| 100,000 | 167 | 4,008 | $100,200 | Repeat one useful integration through several independently opted-in partners. Establish dependable, current permission data. |
| 1,000,000 | 1,667 | 40,008 | $1,000,200 | Common import/export convention, partner testing and support. Track renewals, reviewer load and overlap. |
| 100,000,000 | 166,667 | 4,000,008 | $100,000,200 | Federated evaluation and partner-operated review. At 1,600 annual review hours per reviewer, paid-case labour alone would require the equivalent of 625 reviewers. |

No estimate of reachable users was inferred from platform traffic or the role namespace. A path to 100 million would require broad standards adoption and distribution by existing integration ecosystems. For example, 100 major participating deployments would each need roughly 1,667 independently paying organizations. There are no committed partners and no evidence for that conversion rate. If only one organization pays per 6,000 users, the same population supports $10 million gross at proposed unit economics.

## Processing and infrastructure thresholds

For capacity planning, assume ten assessments per paid package, a peak of 30 times average, and 64 KiB of metadata per assessment. The four gross revenue targets imply roughly 0.04, 0.38, 3.81 and 38.05 peak assessments per second across the network. At the highest modeled volume, the 64 KiB metadata assumption gives about 2.4 MiB/s of peak traffic if centralized. Storing every metadata payload would add about 2.6 TB per year before index and replication overhead. Storing a 2 KiB outcome record per accepted package alone takes about 8.2 GB a year before overhead. Keep artifact bytes at the customer and minimize metadata retention. Larger payloads, integrations, permission checks, backups, support and privacy requirements can increase cost.

The local prototype median was about 0.07 ms for four checks and a 68-byte artifact, 1.22 ms for 100 checks and a 256 KiB artifact, and 17.85 ms for 1,000 checks and a 10 MiB artifact, with input bytes already in memory. This measures Python validation, hashing and comparisons with synthetic inputs. It excludes I/O, reviewer time, trustworthy provenance, revocation, networking and other production work. Throughput and cost assumptions must be replaced with measurements from a real opted-in workflow.

## Zero-spend entry

Use the local proof and an existing permissive technical feedback channel for reproducibility. Assemble the first trial around evidence already produced in a QA partner's own workflow and stay with the approved receive-only route. The zero-spend constraint applies to current execution. The financial model gives future costs commercial weight even where the early trial uses included resources. Scaling becomes credible only after accepted substitutions, verified payment and repeat delivery through the same partner.
