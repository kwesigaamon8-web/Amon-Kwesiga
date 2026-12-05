from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from open_data_assignment_pilot import SNAPSHOT, run_assignment
from open_data_report_pilot import format_report
from virtual_role_dispatch import make_manifest


class OpenDataAssignmentTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / "out"
        self.manifest = make_manifest("repro-420", 4)
        self.role = self.manifest["assignments"][1]["virtual_role_id"]
        self.data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

    def run_trial(self):
        return run_assignment(self.manifest, self.role, self.data, self.output)

    def test_bundle_links_report_and_receipt_to_selected_b2_role(self):
        result = self.run_trial()
        bundle = Path(result["bundle"])
        receipt = result["receipt"]
        report = (bundle / "report.md").read_bytes()
        self.assertEqual(result["status"], "EXECUTED_PYTHON_PROCESS_ONLY")
        self.assertEqual(receipt, json.loads((bundle / "receipt.json").read_text(encoding="utf-8")))
        self.assertEqual(receipt["report_sha256"], hashlib.sha256(report).hexdigest())
        self.assertEqual(receipt["virtual_role_id"], self.role)
        self.assertEqual(receipt["parent_id"], "OWNER/CHIEF_D/B2")
        self.assertEqual(receipt["paired_b1_role_id"], self.manifest["assignments"][0]["virtual_role_id"])
        self.assertIn(receipt["run_id"].encode(), report)
        self.assertIn(b"How did Uganda's published 2025 macroeconomic ratios", report)
        self.assertFalse(receipt["delivered_to_customer"])
        self.assertFalse(receipt["model_inference_completed"])
        self.assertEqual(receipt["buyer_acceptance"], "NONE")
        self.assertEqual(receipt["incoming_txid"], "NOT_VERIFIED")

    def test_same_scope_is_deduplicated_across_router_seeds(self):
        first = self.run_trial()
        another_manifest = make_manifest("second-182", 2)
        another_role = another_manifest["assignments"][1]["virtual_role_id"]
        self.assertNotEqual(self.role, another_role)
        with patch("open_data_assignment_pilot.format_report") as formatter:
            second = run_assignment(another_manifest, another_role, self.data, self.output)
        formatter.assert_not_called()
        self.assertEqual(second, {**first, "status": "ALREADY_COMPLETED"})

    def test_new_snapshot_creates_a_distinct_task(self):
        first = self.run_trial()
        self.data["topics"]["macro"]["indicators"][0]["values"]["Uganda"] = 3.7
        second = self.run_trial()
        self.assertEqual(second["status"], "EXECUTED_PYTHON_PROCESS_ONLY")
        self.assertNotEqual(first["receipt"]["task_id"], second["receipt"]["task_id"])
        self.assertNotEqual(first["receipt"]["run_id"], second["receipt"]["run_id"])

    def test_rejects_b1_wrong_lane_unsupported_country_and_tampering(self):
        outside = make_manifest("case-0", 2)
        for manifest, index in ((self.manifest, 0), (self.manifest, 3), (outside, 1)):
            with self.subTest(manifest=manifest["seed"], index=index):
                role = manifest["assignments"][index]["virtual_role_id"]
                with self.assertRaisesRegex(ValueError, "choose a B2 economic-indicators"):
                    run_assignment(manifest, role, self.data, self.output)
        self.manifest["assignments"][1]["hierarchy_parent"] = "OWNER/CHIEF_D/B1"
        with self.assertRaisesRegex(ValueError, "deterministic router output"):
            self.run_trial()
        self.assertFalse(self.output.exists())

    def test_integrity_failure_is_not_reused_as_completed_work(self):
        result = self.run_trial()
        (Path(result["bundle"]) / "report.md").write_text("different report", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "integrity check"):
            self.run_trial()

    def test_missing_or_invalid_cached_execution_identity_is_rejected(self):
        result = self.run_trial()
        receipt = result["receipt"]
        receipt_path = Path(result["bundle"]) / "receipt.json"
        for field, value in (
            ("run_id", None),
            ("run_id", "not-a-run-id"),
            ("run_id", "0" * 32),
            ("executor", None),
            ("executor", "python"),
            ("executor", {"kind": "model", "pid": 100}),
            ("executor", {"kind": "python", "pid": True}),
            ("executor", {"kind": "python", "pid": 0}),
        ):
            with self.subTest(field=field, value=value):
                incomplete = receipt.copy()
                if value is None:
                    del incomplete[field]
                else:
                    incomplete[field] = value
                receipt_path.write_text(json.dumps(incomplete), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "integrity check"):
                    self.run_trial()

    def test_cached_execution_identity_must_match_the_report(self):
        result = self.run_trial()
        receipt = result["receipt"]
        receipt_path = Path(result["bundle"]) / "receipt.json"
        for field, value in (
            ("run_id", "7a52bbbc53eb496e8f8af9ded7a6099a"),
            ("virtual_role_id", "VROLE-09042427101276"),
            ("parent_id", "OWNER/CHIEF_D/B1"),
        ):
            with self.subTest(field=field):
                self.assertNotEqual(receipt[field], value)
                receipt_path.write_text(json.dumps({**receipt, field: value}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "integrity check"):
                    self.run_trial()

    def test_failed_publish_leaves_no_bundle_and_can_retry(self):
        with patch.object(Path, "rename", side_effect=OSError("synthetic publish failure")):
            with self.assertRaisesRegex(OSError, "synthetic publish failure"):
                self.run_trial()
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertEqual(self.run_trial()["status"], "EXECUTED_PYTHON_PROCESS_ONLY")

    def test_concurrent_publish_keeps_only_one_result(self):
        ready = Barrier(2)

        def sync_and_format(*args, **kwargs):
            ready.wait(timeout=5)
            return format_report(*args, **kwargs)

        with patch("open_data_assignment_pilot.format_report", side_effect=sync_and_format):
            with ThreadPoolExecutor(max_workers=2) as workers:
                futures = [workers.submit(self.run_trial) for _ in range(2)]
                first, second = (future.result(timeout=10) for future in futures)
        self.assertCountEqual([first["status"], second["status"]],
                              ["EXECUTED_PYTHON_PROCESS_ONLY", "ALREADY_COMPLETED"])
        self.assertEqual(first["receipt"], second["receipt"])
        self.assertEqual(list(self.output.iterdir()), [Path(first["bundle"])])


if __name__ == "__main__":
    unittest.main()
