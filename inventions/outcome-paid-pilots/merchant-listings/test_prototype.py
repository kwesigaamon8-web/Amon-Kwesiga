import json
from pathlib import Path
import subprocess
import sys
import unittest

from prototype import compare


HERE = Path(__file__).resolve().parent


class MerchantRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "sample.json").read_text(encoding="utf-8"))

    def test_only_agreed_status_change_is_a_simulated_candidate(self):
        result = compare(self.data)
        self.assertEqual(result["simulated_candidate_ids"], ["DEMO-101"])
        self.assertEqual({row["item_id"]: row["finding"] for row in result["checks"]}, {
            "DEMO-101": "SIMULATED_CANDIDATE",
            "DEMO-102": "AFTER_NOT_ELIGIBLE",
            "DEMO-103": "BASELINE_DIFFERENT_ISSUE",
            "DEMO-104": "AFTER_BLOCKING_ISSUE_REMAINS",
            "DEMO-105": "AFTER_NOT_ELIGIBLE",
        })
        quote = result["conditional_quote"]
        self.assertEqual(quote["if_all_candidates_were_independently_accepted_usd"], 3)
        self.assertEqual(quote["amount_due_usd"], 0)
        self.assertIs(quote["requires_manual_buyer_acceptance"], True)
        self.assertIs(quote["requires_original_first_party_evidence"], True)

    def test_unchanged_eligible_item_is_not_charged(self):
        first = self.data["before"]["items"][0]
        first["status"] = "ELIGIBLE"
        first["blocking_issues"] = []
        result = compare(self.data)
        self.assertEqual(result["simulated_candidate_ids"], [])
        self.assertEqual(result["checks"][0]["finding"], "BASELINE_NOT_REJECTED")

    def test_multiple_baseline_issues_do_not_establish_attribution(self):
        self.data["before"]["items"][0]["blocking_issues"].append("IMAGE_MISSING")
        result = compare(self.data)
        self.assertEqual(result["checks"][0]["finding"], "BASELINE_MULTIPLE_BLOCKERS")

    def test_missing_and_unpaired_ids_are_refused(self):
        del self.data["before"]["items"][0]["item_id"]
        with self.assertRaisesRegex(ValueError, "missing or invalid item ID"):
            compare(self.data)
        self.data["before"]["items"][0]["item_id"] = "DEMO-111"
        with self.assertRaisesRegex(ValueError, "same agreed item IDs"):
            compare(self.data)

    def test_duplicate_id_is_refused(self):
        self.data["after"]["items"].append(self.data["after"]["items"][0].copy())
        with self.assertRaisesRegex(ValueError, "duplicate item ID"):
            compare(self.data)

    def test_maximum_ten_items_and_conditional_30_dollar_cap(self):
        ids = [f"D-{n}" for n in range(10)]
        for snapshot, status, issues in (("before", "REJECTED", ["PRICE_MISMATCH"]),
                                         ("after", "ELIGIBLE", [])):
            self.data[snapshot]["items"] = [{"item_id": item_id, "status": status, "blocking_issues": issues}
                                             for item_id in ids]
        quote = compare(self.data)["conditional_quote"]
        self.assertEqual(quote["if_all_candidates_were_independently_accepted_usd"], 30)
        self.assertEqual(quote["amount_due_usd"], 0)
        for snapshot in ("before", "after"):
            with self.subTest(snapshot=snapshot):
                self.data[snapshot]["items"].append({"item_id": "D-10", "status": "ELIGIBLE", "blocking_issues": []})
                with self.assertRaisesRegex(ValueError, "1 to 10 items"):
                    compare(self.data)
                self.data[snapshot]["items"].pop()

    def test_scope_same_ref_and_actual_mode_are_refused(self):
        self.data["after"]["scope"]["market"] = "KE"
        with self.assertRaisesRegex(ValueError, "same feed, destination and market"):
            compare(self.data)
        self.data["after"]["scope"]["market"] = "UG"
        self.data["after"]["evidence_ref"] = self.data["before"]["evidence_ref"]
        with self.assertRaisesRegex(ValueError, "distinct evidence references"):
            compare(self.data)
        self.data["synthetic_demo"] = False
        with self.assertRaisesRegex(ValueError, "synthetic demonstrations"):
            compare(self.data)

    def test_cli_outputs_same_synthetic_evidence(self):
        run = subprocess.run([sys.executable, str(HERE / "prototype.py"), str(HERE / "sample.json")],
                             check=True, capture_output=True, text=True, timeout=5)
        self.assertEqual(json.loads(run.stdout), compare(self.data))
        self.assertEqual(run.stderr, "")


if __name__ == "__main__":
    unittest.main()
