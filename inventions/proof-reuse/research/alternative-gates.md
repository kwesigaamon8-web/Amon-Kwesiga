# Pact and Acceptance Gate comparison

Ran an original Python standard-library replay of documented behaviors against two fictional requests for the same two-row CSV evidence. The only changed input was the current authority for buyer B, from granted to revoked. No package installation, live broker, external runtime, account, publication or spend was required. The fixtures are in `alternative-gates-input.json`. Run `python3 alternative-gates.py` in this directory to regenerate the result. [Pact Broker versioning and matrix](https://docs.pact.io/pact_broker/overview) · [Pact deploy gate](https://docs.pact.io/pact_broker/can_i_deploy) · [Acceptance Gate maintainer demonstration](https://github.com/a2aproject/A2A/discussions/2213)

| Locally reproduced behavior | Identical evidence, active buyer permission | Identical evidence, revoked buyer permission |
|---|---|---|
| Pact matrix with the buyer as an independent named consumer lacking its own verification | Unknown | Unknown |
| Pact matrix using one shared named application and the same provider-version/contract result | Verified | Verified |
| Acceptance Gate-style artifact presence, frozen SHA-256 and deterministic content predicates | Accept | Accept |
| Same predicates with a trusted, current buyer permission fact | Accept | Reject |

The contract SHA-256 and artifact SHA-256 stayed fixed. Controls also verified that a changed provider version gives unknown, a missing permission fact gives unknown, and a line-ending change with equivalent CSV semantics fails the exact-byte artifact predicate. The last column does not dispute the technical pass. It rejects eligibility to reuse evidence under the current buyer policy. Both decisions leave acceptance and payment independently unverified.

The source project shared in the A2A discussion is an independent pre-release acceptance tool. Its documented predicate language can already compare a supplied policy value. Adding a differently named gate or another receipt schema offers little differentiation. The significant question is whether a buyer can trust the issuer, current scoped permission, test environment, exact fixture and omission list without commissioning the same work again. Existing Pact consumers can represent buyers distinctly and benefit from native compatibility controls. If an existing broker plus a thin buyer authorization adapter delivers equivalent evidence and decisions, adopt it.

In the recorded five-repeat microbenchmark of 5,000 calls per operation, median time per call was 0.111 µs for a preloaded matrix lookup, 1.963 µs for a fresh deterministic check of both CSV rows, and 3.111 µs for local artifact predicates plus the policy fact. These timings omit setup, data transfer, authentication and independent review. The toy case did not demonstrate operational savings. A credible subsequent test needs at least one expensive buyer-selected check that a second evaluator actually waives, a changed fixture or runtime that forces a safe rerun, and measured review-plus-delta cost against full rerun.
