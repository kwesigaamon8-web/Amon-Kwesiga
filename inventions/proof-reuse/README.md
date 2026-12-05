# Buyer-controlled test reuse

A supplier delivers the same artifact to two independent buyers. The second buyer can compare a prior passing test with its own requirements before deciding whether to repeat the test. The sampler covers artifact bytes, test definition, fixture, runtime context, the intended recipient, purpose and time window. Unmatched checks go back to the buyer for rerun.

This is the bounded proof selected from 30 hypotheses after two independent reviews. Its commercial hypothesis is payment for a buyer-confirmed reduction in duplicate reviewer labor. [Hypotheses](research/hypotheses.md) · [Selection and validation](research/decision.md) · [Economics](research/economics.md)

## Run the proof

From this directory with Python 3.10 or newer:

```bash
python3 demo.py
python3 -m unittest discover -v
```

The demonstration runs four local assertions over a two-row fictional catalogue. In both policies, one result is withheld by its sharing scope and one underlying assertion failed. Those two checks require reruns. The matching buyer sees two remaining candidates for review. The second buyer has a different fixture and context, so all four checks require reruns. Both recipients are fictional.

To exercise the CLI, generate a synthetic receipt and policies in a new temporary directory:

```bash
demo_dir="$(mktemp -d)"
python3 demo.py "$demo_dir"
python3 proof_reuse.py --policy "$demo_dir/policy.json" \
  --receipt "$demo_dir/receipt.json" --artifact "$demo_dir/artifact.csv" \
  --as-of 2026-12-05
```

Repeat with `changed-policy.json` to see only reruns. `--as-of` sets the evaluation day. Use the actual day for a live review and a historical day for a replay.

The assessment is offline, with no third-party dependencies. It compares each buyer check against a dictionary keyed by ID. Hashing and parsing take time proportional to the inputs and the check comparison is linear in the combined lists. The CLI limits the receipt and policy to 512 KiB apiece, the artifact to 10 MiB and each check list to 1,000 entries. A valid decision report exits 0, including a report requiring all checks to rerun. Malformed inputs exit 2 without a decision report.

## Trust and acceptance

The buyer must independently trust the local policy, obtain the exact original receipt digest through a trusted channel and confirm the original verifier, provenance and current permission. The pin protects those receipt bytes from substitution. The receipt and policy carry fingerprints of the check definition, fixture and runtime. The assessment compares those claims, while the buyer owns how they are measured and bound to the run. The demo derives the fingerprints from its own source, fixture parameters and runtime description for reproducibility. For a real review, the buyer would need an independently vouched-for source and an authoritative way to confirm grant withdrawal and check under their own policy. A revoked digest can be removed from the buyer's trusted inputs.

The report leaves acceptance to the buyer. It neither executes the original verifier nor moves money. Keep buyer, supplier and proprietary data local. See [how to trial one optional check](research/decision.md#the-first-buyer-test) with the existing permissioned intake.
