import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from prototype import compare, load_document


HERE = Path(__file__).parent


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.sample = load_document((HERE / "sample.json").read_text(encoding="utf-8"))

    def test_sample_classification(self):
        report = compare(self.sample)
        self.assertEqual(report["report_status"], "review_only")
        self.assertEqual(report["case_counts"], {
            "new_failure": 3, "preexisting_failure": 1, "recovered": 1,
            "unchanged_pass": 1, "missing": 1, "unverifiable": 2,
        })

    def test_deduplicates_new_failures_by_sorted_signature(self):
        classes = compare(self.sample)["review_candidates"]
        self.assertEqual(len(classes), 2)
        self.assertEqual(classes[0], {"signature": [{"field": "count",
            "reason": "type_mismatch", "expected_type": "integer", "observed_type": "string"}],
            "case_ids": ["a-count", "b-count"]})
        self.assertEqual(classes[1]["case_ids"], ["c-label"])

    def test_different_failure_on_existing_failure_is_not_a_new_class(self):
        existing = next(row for row in compare(self.sample)["cases"] if row["id"] == "d-existing")
        self.assertEqual(existing["status"], "preexisting_failure")
        self.assertEqual(existing["baseline_failures"][0]["observed_type"], "integer")
        self.assertEqual(existing["candidate_failures"][0]["reason"], "value_mismatch")

    def test_incomplete_evidence_is_kept_separate(self):
        rows = {row["id"]: row for row in compare(self.sample)["cases"]}
        self.assertEqual(rows["g-missing"], {"id": "g-missing", "status": "missing",
                                             "reasons": ["missing_candidate"]})
        self.assertEqual(rows["h-no-expectation"]["reasons"], ["missing_expectation"])
        self.assertEqual(rows["i-unavailable"]["reasons"], ["unavailable_baseline"])

    def test_duplicate_case_ids_fail_in_every_section(self):
        for section in ("expectations", "baseline", "candidate"):
            with self.subTest(section=section):
                duplicate = {**self.sample, section: [*self.sample[section], self.sample[section][0]]}
                with self.assertRaisesRegex(ValueError, f"duplicate ID in {section}"):
                    compare(duplicate)

    def test_rejects_ambiguous_or_nonfinite_json(self):
        for raw, phrase in (("{\"a\":1,\"a\":2}", "duplicate JSON key"),
                            ("{\"a\":NaN}", "non-finite")):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, phrase):
                    load_document(raw)

    def test_multiple_classes_still_have_one_fixed_fee_hypothesis(self):
        self.sample["candidate"][5]["output"] = {}
        report = compare(self.sample)
        self.assertEqual(len(report["review_candidates"]), 3)
        self.assertEqual(report["fee_hypothesis"], {"usd_per_buyer_reproduced_class": 35,
            "maximum_classes": 2, "maximum_usd_equivalent": 70})

    def test_shuffled_arrays_are_deterministic(self):
        reversed_rows = {key: list(reversed(rows)) for key, rows in self.sample.items()}
        self.assertEqual(compare(self.sample), compare(reversed_rows))

    def test_cli_replays_and_fails_closed_on_duplicate(self):
        command = [sys.executable, str(HERE / "prototype.py")]
        sample = str(HERE / "sample.json")
        output = subprocess.check_output([*command, sample])
        self.assertEqual(output, subprocess.check_output([*command, sample]))
        self.assertEqual(json.loads(output)["report_status"], "review_only")
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.json"
            invalid.write_text('{"expectations":[],"expectations":[]}', encoding="utf-8")
            result = subprocess.run([*command, str(invalid)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("duplicate JSON key", result.stderr)


if __name__ == "__main__":
    unittest.main()
