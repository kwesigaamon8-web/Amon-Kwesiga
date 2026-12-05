# V13 Mathematics — scientific awards and exact assignment experiment

Started 5 December 2026 at 09:41:40 UTC. No new research assignment met the existing payout, entry and capacity requirements. The completed local experiment quantified avoidable allocation failures and verified its exact algorithm on every case in the declared problem size.

## Where scientific awards have been made

**Completed award.** NOAA challenged competitors to forecast geomagnetic disturbance from upstream solar-wind observations. DrivenData ran MagNet, offered a $30,000 pool, and publicly named Ammar Ali first in prediction with a $15,000 prize. The top four winning models achieved 11.1–11.5 nT root mean squared error against a 15.2 nT benchmark, and NOAA ran the winners on a later unseen dataset. The awarded work was reproducible model code and accompanying documentation usable under the MIT License. Open enrollment gave solvers access to the original problem, held-out scoring determined the winners, and DrivenData’s rules specified check or electronic transfer following eligibility and code verification. The organizer's public results establish a completed adjudication and a named award. No recipient bank payment was independently verified. MagNet is closed. [Official contest and rules](https://www.drivendata.org/competitions/73/noaa-magnetic-forecasting/) · [Organizer’s winners and verification](https://drivendata.co/blog/magnet-geomagnetic-field-winners/)

**Active award with comparable objective test.** First Proof Fourth Batch accepts applications through its designated form by December 9, 2026. It advertises a $5,000 USD award for the highest-correctness qualifying open-weight harness if it beats its own base model on a standard single prompt. Four to eight systems are selected, a team notified by December 11 supplies the materials by January 1, 2027, and First Proof runs each system on its servers. The official materials specify open-source harnesses, public models, ten research problems and double-blind expert review with separate correctness, exposition and attribution scores. The prior batch tested competing systems and reported that the open-weight system’s submissions all contained major errors despite about $2,000 of compute. This is published evaluation evidence. The current call offers a future USD prize, without a verified compatible payout asset or method, completed award, account authorization or validated ENIGMA open-weight run plan. The hosted evaluation also does not provide ENIGMA paid development resources in advance. [Official Fourth Batch call](https://1stproof.org/fourth-batch.html) · [Call for submissions PDF](https://1stproof.org/assets/docs/batch4-call-for-submissions.pdf) · [Prior evaluation release](https://1stproof.org/third-batch-press-release.html)

**Active applied model competition.** Where the Wild Features Are offers a $50,000 pool to develop predictive models with controlled elementary literacy screening data. The official rules list signup through January 19, 2027 at 23:59 UTC and final competition activity through February 8. The rules require registration, eligible natural participants and a terms agreement, and winners receive notice by email and prizes by check or electronic transfer. Winning model instructions require reproducible code and documentation. No approved payout rail, authorized participation or data access was established. The rules and public catalogue were read. No data were accessed or downloaded. The two currently open competitions establish original advertised prize offers, with no independently confirmed budget reservation or participant payment observed here. [Official contest](https://platform.k12-ai-infrastructure.org/competitions/4/literacy-speech-modeling/) · [Official eligibility and payout rules](https://platform.k12-ai-infrastructure.org/competitions/4/literacy-speech-modeling/rules/)

The commercial lesson is to seek a buyer already operating a held-out evaluation or equivalent acceptance gate, so a supplier can show measurable incremental value against a stated baseline. A scientific prize for one winner functions differently from a commission with a buyer’s agreed budget and a purchase path. No new scientific award, eligible purchase or receipt was verified for ENIGMA, and the prior ZZZAgentBoard finding was not rerun.

## Executed experiment — avoid losing feasible assignments

Model a bounded batch with three available workers and four distinct assignments. An edge means an independently verified worker-to-task fit. Missing authorization, unavailable compute and unsupported payment constraints are examples of reasons to omit an edge before optimization. Each worker accepts at most one assignment and each assignment is assigned at most once. The objective is to maximize assignment count, treating all qualified assignments in this comparison as equally valuable. Assignment here never establishes work executed or accepted.

The script enumerated all \(2^{12}=4,096\) binary eligibility matrices. It compared fixed worker order with the first available assignment, dynamically choosing the least-flexible remaining worker and then its first available assignment, and exact matching using augmenting paths. Both greedy rules break ties by the lowest ID. On every graph the exact method was checked against an independent oracle that explicitly evaluates all 73 possible partial injections, including the empty assignment. The study uses the standard distinction between online and offline bipartite matching. The entire eligibility matrix is known at the boundary of this experiment. The two greedy comparators do not implement the randomized Ranking algorithm from the original online-matching paper. [Karp, Vazirani and Vazirani, STOC 1990](https://doi.org/10.1145/100216.100262) · [Hopcroft and Karp, SIAM 1973](https://doi.org/10.1137/0202019)

| Method | Feasible matches summed across 4,096 graphs | Graphs with a missed feasible match | Worst missed count |
|---|---:|---:|---:|
| Fixed order, first available | 10,605 | 649 (15.84%) | 1 |
| Least-flexible worker first | 11,242 | 12 (0.29%) | 1 |
| Exact augmenting paths | 11,254 | 0 | 0 |

A counterexample for least-flexible-first uses worker A eligible for jobs 0 and 2, and workers B and C both eligible for jobs 0 and 1. The tie-break gives A job 0 and B job 1, leaving C idle. The full allocation is A→2, B→1, C→0. Tie resolution can use an unnecessary scarce slot even when the first worker was chosen by least flexibility.

The results cover every graph of exactly this finite size, including isolated workers and assignments. The graph frequencies describe an exhaustive equal-weight enumeration. Operational opportunities and worker capabilities need not follow that distribution. The experiment does not estimate revenue, observed parallel executions, completion quality or future throughput. Apply exact cardinality only after the evidence gate, and when the batch objective really is to maximize the number of assignments. Mixed urgent paid and optional unpaid work need explicit priority in the objective before any policy comparison. The experiment produced no new product or changes to operational code.

Verified reproducibly using local Python 3 standard library, with 0.264 seconds elapsed on the final timed measured run. A second run was byte-identical. No external registrations, submissions, spending or signing were performed.

```sh
python3 crypto-agents/paid-work/v13/matching_experiment.py
```

Result SHA-256 `e226ffa51dd6f128d149edc103b073c1cbe79a84ca4ad7ac3a1fb5efffe08ad5`. The experiment is saved beside this record as `matching_experiment.py` and `matching_experiment.json`.

Completed 5 December 2026 at 09:45:02 UTC. Total elapsed work 3 minutes 22 seconds.
