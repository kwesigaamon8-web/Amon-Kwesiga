# V11 execution evidence

The run used the existing Cloud workspace, Python 3.12, the repository's existing Flask test environment, public read-only sources and five Codex subagents. No invocation of a GitHub Actions job, independent ENIGMA B1/B2 provider or paid compute service contributed to these results. The organization role namespace counts describe addressable positions.

| Actual executor | Completed first assignment | Completed second assignment |
| --- | --- | --- |
| Trade researcher | [Trade and logistics proposals](lane-trade.md) | [Thirty distinct hypotheses and operator route check](hypotheses.md) |
| Public-services researcher | [Agriculture and public-service proposals](lane-public.md) | [Public-data replay and facility verification economics](field-route.md) |
| Technology researcher | [Technology and ownership proposals](lane-tech.md) | [Independent review B](review-b.md) |
| Infrastructure researcher | [Infrastructure and labor proposals](lane-infrastructure.md) | [Executable comparison of documented alternatives](alternative-gates.md) |
| Evidence researcher | [Evidence and access proposals](lane-evidence.md) | [Independent review A and subsequent static proof review](review-a.md) |
| Coordinating Codex executor | [Decision](decision.md) and [economics](economics.md) | [Offline prototype and verification](../README.md) |

Ten primary subagent assignments produced inspectable artifacts. The timestamped technology lane reported 09:07:14–09:10:36 UTC. The five first and five second artifacts were present by 09:15:20 UTC, yielding approximately 1.24 completed parallel assignments per minute over that observed eight-minute window. This throughput denominator is elapsed time from the earliest recorded lane start, with concurrent worker time and final verification excluded. Review A reported 09:10:28–09:13:30 UTC, and review B reported 09:10:49–09:14:54 UTC. Local checks and published files are recorded separately from buyer acceptance and verified payment.

## Reproduction

- `python3 -m unittest discover -s inventions/proof-reuse -v` passed all 16 tests, including receipt modification, artifact modification, buyer and purpose scope, age and expiry, unsupported prior outcomes and per-check changes. The demo's matching buyer reported two review candidates and two required reruns. Its changed buyer reported four required reruns. The evidence researcher independently reran both CLI cases and recomputed the source, fixture, context, receipt and artifact digests in Python 3.11 from 09:17:55 to 09:18:14 UTC.
- `python3 inventions/proof-reuse/research/alternative-gates.py` reproduced the recorded synthetic decisions for current and revoked permission. Timings vary across runs. The comparison reimplements documented decision cases and uses no external fixture or runtime.
- A separate comparison opened two public PVDAQ files and parsed 824 readings. Neither file carried enough information to decide whether a specific facility service commitment had been met. [Public source, checksums and decision inputs](field-route.md)
- The pre-existing repository suite ran 23 tests in the Flask virtual environment on this branch and on a detached `origin/main` at `4fc9e0088b5b2ff1940095fb369548e1dcf34a3d`. Both runs reproduced the same two failures in `test_render_status`: the studio payment page expected content and the payment-route test. They were outside the prototype.

No independent buyer agreed to a substitution or fee. No work was accepted for payment and no attributable payment was verified. Additional spend was $0.
