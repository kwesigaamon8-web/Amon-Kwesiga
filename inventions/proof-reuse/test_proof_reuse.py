import copy
from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from demo import alternate_policy, AS_OF, make_demo
from proof_reuse import assess, read_bounded, sha256


class ProofReuseTests(unittest.TestCase):
    def setUp(self):
        self.policy, self.receipt, self.artifact = make_demo()

    def assess(self, policy=None, receipt=None, artifact=None, as_of=AS_OF):
        return assess(
            self.policy if policy is None else policy,
            self.receipt if receipt is None else receipt,
            self.artifact if artifact is None else artifact,
            as_of,
        )

    def changed_receipt(self, update):
        receipt = json.loads(self.receipt)
        update(receipt)
        encoded = json.dumps(receipt).encode()
        self.policy["evidence_sha256"] = sha256(encoded)
        return encoded

    def assert_rerun(self, report, reason):
        self.assertEqual(report["acceptance"], "buyer_review_required")
        self.assertTrue(all(
            (check["decision"], check["reasons"]) == ("rerun", [reason])
            for check in report["checks"]
        ))

    def test_matching_buyer_gets_only_two_review_candidates(self):
        result = self.assess()
        self.assertEqual(result["acceptance"], "buyer_review_required")
        self.assertEqual([check["decision"] for check in result["checks"]],
                         ["eligible_for_review", "eligible_for_review", "rerun", "rerun"])
        self.assertEqual([check["reasons"] for check in result["checks"]],
                         [[], [], ["check_not_shared"], ["prior_check_did_not_pass"]])

    def test_changed_buyer_must_rerun_fixture_and_context(self):
        result = self.assess(policy=alternate_policy(self.policy))
        self.assertEqual([check["reasons"] for check in result["checks"]],
                         [["fixture_changed"], ["context_changed"], ["check_not_shared"],
                          ["prior_check_did_not_pass"]])

    def test_changed_definition_requires_rerun(self):
        self.policy["checks"][0]["definition_sha256"] = sha256(b"different definition")
        check = self.assess()["checks"][0]
        self.assertEqual(check["reasons"], ["definition_changed"])
        self.assertEqual(check["decision"], "rerun")

    def test_unpinned_bytes_are_rejected_before_parsing(self):
        self.assert_rerun(self.assess(receipt=b"invalid JSON"), "receipt_not_pinned")

    def test_receipt_digest_covers_whitespace(self):
        self.assert_rerun(self.assess(receipt=self.receipt + b" "), "receipt_not_pinned")

    def test_unexpected_artifact_bytes(self):
        self.assert_rerun(self.assess(artifact=self.artifact + b"\n"), "buyer_artifact_changed")

    def test_prior_artifact_does_not_match_buyer_artifact(self):
        changed = self.artifact + b"\n"
        self.policy["artifact_sha256"] = sha256(changed)
        self.assert_rerun(self.assess(artifact=changed), "source_artifact_changed")

    def test_scope_is_buyer_and_purpose_specific(self):
        for field in ("buyer", "purpose"):
            with self.subTest(field=field):
                policy = dict(self.policy, **{field: "different"})
                self.assert_rerun(self.assess(policy=policy), "outside_reuse_scope")

    def test_cannot_count_same_buyer_as_cross_buyer(self):
        receipt = self.changed_receipt(lambda item: item.update(source_buyer=self.policy["buyer"]))
        self.assert_rerun(self.assess(receipt=receipt), "same_buyer")

    def test_expiry_future_receipt_and_policy_age_limit(self):
        for as_of in (date(2026, 12, 3), date(2026, 12, 13)):
            self.assert_rerun(self.assess(as_of=as_of), "outside_reuse_window")
        self.policy["max_age_days"] = 0
        self.assert_rerun(self.assess(), "outside_reuse_window")

    def test_grant_without_a_prior_result_cannot_replace_check(self):
        receipt = self.changed_receipt(lambda item: item["checks"].pop(0))
        self.assertEqual(self.assess(receipt=receipt)["checks"][0]["reasons"], ["no_prior_check"])

    def test_unknown_prior_result_cannot_replace_check(self):
        receipt = self.changed_receipt(lambda item: item["checks"][0].update(outcome="unknown"))
        self.assertEqual(self.assess(receipt=receipt)["checks"][0]["reasons"],
                         ["prior_check_did_not_pass"])

    def test_duplicate_check_identifiers_fail_closed(self):
        duplicate = copy.deepcopy(self.policy)
        duplicate["checks"].append(duplicate["checks"][0])
        with self.assertRaisesRegex(ValueError, "duplicate check"):
            self.assess(policy=duplicate)
        receipt = self.changed_receipt(lambda item: item["checks"].append(item["checks"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate check"):
            self.assess(receipt=receipt)

    def test_pinned_duplicate_json_fields_fail_closed(self):
        receipt = self.receipt.replace(b'"version": 1', b'"version": 1, "version": 1')
        self.policy["evidence_sha256"] = sha256(receipt)
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.assess(receipt=receipt)

    def test_bounded_file_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"123")
            self.assertEqual(read_bounded(path, 3), b"123")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                read_bounded(path, 2)

    def test_cli_report_and_invalid_date_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "policy").write_text(json.dumps(self.policy), encoding="utf-8")
            (path / "receipt").write_bytes(self.receipt)
            (path / "artifact").write_bytes(self.artifact)
            script = Path(__file__).with_name("proof_reuse.py")
            command = [
                sys.executable, str(script), "--policy", str(path / "policy"), "--receipt",
                str(path / "receipt"), "--artifact", str(path / "artifact"), "--as-of",
            ]
            result = subprocess.run(command + [AS_OF.isoformat()], capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout), self.assess())
            error = subprocess.run(command + ["2026-2-2"], capture_output=True, check=False)
            self.assertEqual(error.returncode, 2)
            self.assertEqual(error.stdout, b"")


if __name__ == "__main__":
    unittest.main()
