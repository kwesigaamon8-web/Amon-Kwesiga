import copy
import json
from pathlib import Path
import unittest

from prototype import evaluate

HERE = Path(__file__).resolve().parent
SAMPLE = json.loads((HERE / "sample.json").read_text(encoding="utf-8"))


class RenewalReceiptTests(unittest.TestCase):
    def fixture(self):
        return copy.deepcopy(SAMPLE["records"][0])

    def decision(self, record):
        return evaluate({"synthetic": True, "records": [record]})["results"][0]

    def test_sample_keeps_realized_planned_duplicate_and_cost_only_cases_separate(self):
        result = evaluate(SAMPLE)
        self.assertTrue(result["synthetic"])
        self.assertEqual(
            [row["status"] for row in result["results"]],
            ["FEE_PROPOSAL", "REJECTED", "REJECTED", "REJECTED", "NO_FEE"],
        )
        self.assertEqual(result["results"][0]["net_savings_usd"], "180.00")
        self.assertEqual(result["results"][0]["proposed_fee_usd"], "18.00")
        self.assertTrue(all(row["buyer_confirmation_required"] for row in result["results"]))

    def test_fee_threshold_uses_net_savings_before_rounding(self):
        for final, savings, fee in (
            ("220.01", "149.99", "0.00"),
            ("220.00", "150.00", "15.00"),
            ("219.95", "150.05", "15.01"),
        ):
            with self.subTest(final=final):
                record = self.fixture()
                record["after"]["charge"] = final
                row = self.decision(record)
                self.assertEqual(row["net_savings_usd"], savings)
                self.assertEqual(row["proposed_fee_usd"], fee)

    def test_fee_cap_and_negative_net(self):
        record = self.fixture()
        record["before"]["charge"] = "1000.00"
        self.assertEqual(self.decision(record)["proposed_fee_usd"], "60.00")
        record["switching"]["cost"] = "845.00"
        row = self.decision(record)
        self.assertEqual((row["net_savings_usd"], row["proposed_fee_usd"]), ("-35.00", "0.00"))

    def test_duplicate_cycle_is_rejected_for_both_rows_regardless_of_order(self):
        first = self.fixture()
        second = self.fixture()
        second["buyer_ref"] = first["buyer_ref"].upper()
        second["subscription_ref"] = " " + first["subscription_ref"] + " "
        second["before"]["cycle_end"] = "2026-03-01"
        for rows in ([first, second], [second, first]):
            results = evaluate({"synthetic": True, "records": rows})["results"]
            self.assertTrue(all(row["status"] == "REJECTED" and "duplicate" in row["reason"]
                                for row in results))

    def test_missing_or_unverified_evidence_and_planned_change_fail_closed(self):
        for section, field, replacement in (
            ("before", "verified", False),
            ("after", "verified", "true"),
            ("after", "state", "planned"),
            ("switching", "evidence_ref", ""),
            ("switching", "verified", False),
        ):
            with self.subTest(section=section, field=field):
                record = self.fixture()
                record[section][field] = replacement
                row = self.decision(record)
                self.assertEqual(row["status"], "REJECTED")
                self.assertIsNone(row["proposed_fee_usd"])

    def test_unmatched_scope_cycle_and_dates_do_not_produce_a_fee(self):
        for section, field, replacement in (
            ("after", "scope_ref", "reduced-capability"),
            ("after", "cycle_start", "2026-02-01"),
            ("after", "cycle_end", "2026-04-01"),
            ("before", "documented_on", "2026-01-01"),
            ("after", "documented_on", "2025-12-31"),
        ):
            with self.subTest(section=section, field=field):
                record = self.fixture()
                record[section][field] = replacement
                self.assertEqual(self.decision(record)["status"], "REJECTED")

    def test_invalid_money_and_unsupported_currency_fail_closed(self):
        for value in (True, "-1.00", "1.001", "NaN", None):
            with self.subTest(value=value):
                record = self.fixture()
                record["after"]["charge"] = value
                self.assertEqual(self.decision(record)["status"], "REJECTED")
        record = self.fixture()
        record["currency"] = "UGX"
        self.assertEqual(self.decision(record)["status"], "REJECTED")

    def test_unsupported_input_shape_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate({"records": []})


if __name__ == "__main__":
    unittest.main()
