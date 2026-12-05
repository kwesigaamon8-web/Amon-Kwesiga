# Offline AI migration acceptance pack

Use this prototype with saved structured outputs when a buyer changes one model, prompt, or integration. The buyer defines the expected fields and their values independently of both runs. Work with synthetic or approved non-sensitive files. The prototype uses the Python standard library and invokes no models or network services.

## Run the synthetic example

```sh
python3 -B -m unittest -v
python3 -B prototype.py sample.json > sample-result.json
```

The input contains three arrays keyed by stable, trimmed strings. `expectations` has rows `{ "id": "example", "expected": { "count": 2 } }`. `baseline` and `candidate` have rows `{ "id": "example", "output": { "count": 2 } }`. Freeze the expectations before inspecting either output set. Duplicate IDs within a set, duplicate JSON object keys, invalid row shapes, and non-finite numbers stop the run. Array order has no effect.

An expectation names one or more top-level scalar fields. JSON integers, decimals, booleans, strings, and null use exact type and value checks. Decimal notation and integer notation represent different types in this prototype. Decimals are parsed without binary floating-point conversion. Additional output fields are outside the checks. An absent run row is missing. A null output or absent expectation is unverifiable. A missing *field* in an object with a complete run is a failed check.

A baseline pass followed by a candidate failure creates a new review candidate. Baseline and candidate failures remain preexisting even when their observed failure reasons differ. The tool lists repairs separately. It groups cases by the exact sorted field names, failure reasons, and types and leaves the source values out of the report. The resulting groups are evidence for buyer review. Error type and field agreement alone do not establish one shared root cause.

The fictional sample has nine cases, including three new failing cases grouped as two candidate classes, one preexisting failure, one recovery, one unchanged pass, one missing candidate row and two unverifiable rows. The sample demonstrates the mechanism only.

**Illustrative fee hypothesis** · $35 equivalent per distinct *new failure class* independently reproduced and accepted by the buyer under agreed terms, with a maximum of two classes and $70 equivalent. The result contains candidate groups and this cap only. Recovered, preexisting, missing, and unverifiable cases do not enter the fee hypothesis. The tool never reports a charge, acceptance, or payment.
