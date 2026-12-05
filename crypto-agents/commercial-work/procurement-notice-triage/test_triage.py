from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from triage import parse_time, triage


HEADER = "issuer,notice_id,evidence_url,closes_at,upfront_fee,fee_currency\n"
AS_OF = "2026-12-05T12:00:00+03:00"


class TriageTests(unittest.TestCase):
    def screen(self, text):
        return triage(StringIO(HEADER + text), parse_time(AS_OF))

    def test_deadline_at_as_of_is_expired_across_offsets(self):
        expired, upcoming = self.screen(
            "Issuer,A,https://example.org/notices/A,2026-12-05T09:00:00Z,0,\n"
            "Issuer,B,https://example.org/notices/B,2026-12-05T12:00:01+03:00,0,\n"
        )
        self.assertEqual(expired["status"], "EXPIRED")
        self.assertEqual(upcoming["status"], "REVIEW_REQUIRED")
        self.assertEqual(upcoming["records"][0]["closes_at_utc"], "2026-12-05T09:00:01Z")

    def test_positive_decimal_fee_and_unknown_or_zero_fee_are_distinct(self):
        paid, missing, free = self.screen(
            "Issuer,A,https://example.org/notices/A,2026-12-06T12:00+03:00,0.00000000000001,kes\n"
            "Issuer,B,https://example.org/notices/B,2026-12-06T12:00+03:00,,\n"
            "Issuer,C,https://example.org/notices/C,2026-12-06T12:00+03:00,0.00,\n"
        )
        self.assertEqual([paid["status"], missing["status"], free["status"]],
                         ["UPFRONT_FEE", "MISSING_EVIDENCE", "REVIEW_REQUIRED"])
        self.assertEqual(paid["records"][0]["upfront_fee"], "0.00000000000001")
        self.assertEqual(paid["records"][0]["fee_currency"], "KES")

    def test_bad_evidence_and_naive_deadline_are_reported(self):
        [notice] = self.screen("Issuer,A,http://example.org/notices/A,2026-12-06T12:00:00,NaN,UGX\n")
        self.assertEqual(notice["status"], "MISSING_EVIDENCE")
        self.assertEqual(len(notice["reasons"]), 3)
        self.assertIsNone(notice["records"][0]["evidence_url"])
        self.assertIsNone(notice["records"][0]["closes_at_utc"])

    def test_invalid_evidence_ports_are_reported(self):
        for port in ("invalid", "65536", "0"):
            with self.subTest(port=port):
                [notice] = self.screen(
                    f"Issuer,A,https://example.org:{port}/notices/A,2026-12-06T12:00+03:00,0,\n"
                )
                self.assertEqual(notice["status"], "MISSING_EVIDENCE")
                self.assertIsNone(notice["records"][0]["evidence_url"])

        [notice] = self.screen("Issuer,A,https://example.org:443/notices/A,2026-12-06T12:00+03:00,0,\n")
        self.assertEqual(notice["status"], "REVIEW_REQUIRED")

    def test_duplicate_identity_preserves_original_and_addendum_references(self):
        original = "https://example.org/notices/A?publication=2026#scope"
        addendum = "https://example.org/notices/A/addenda/1"
        notice, distinct = self.screen(
            f"Public  Agency,A-1,{original},2026-12-06T12:00+03:00,0.00,\n"
            f"public agency,a-1,{addendum},2026-12-06T09:00Z,0,\n"
            "Other Agency,A-1,https://example.org/notices/A,2026-12-06T09:00Z,0,\n"
        )
        self.assertEqual(notice["status"], "REVIEW_REQUIRED")
        self.assertEqual(len(notice["reasons"]), 1)
        self.assertEqual([r["evidence_url"] for r in notice["records"]], [original, addendum])
        self.assertEqual(distinct["issuer"], "Other Agency")

    def test_conflicting_addendum_requires_review_of_both_records(self):
        [notice] = self.screen(
            "Agency,A-1,https://example.org/notices/A,2026-12-05T09:00Z,100,UGX\n"
            "Agency,A-1,https://example.org/notices/A/addendum,2026-12-07T09:00Z,0,\n"
        )
        self.assertEqual(notice["status"], "REVIEW_REQUIRED")
        self.assertIn("latest official notice and addenda", notice["reasons"][0])
        self.assertEqual([r["status"] for r in notice["records"]], ["EXPIRED", "REVIEW_REQUIRED"])

    def test_missing_identity_rows_are_not_deduplicated(self):
        notices = self.screen(
            "Agency,,https://example.org/notices/1,2026-12-07T09:00Z,0,\n"
            "Agency,,https://example.org/notices/2,2026-12-07T09:00Z,0,\n"
        )
        self.assertEqual([n["status"] for n in notices], ["MISSING_EVIDENCE", "MISSING_EVIDENCE"])

    def test_malformed_input_header_and_rows_are_refused(self):
        for text in ("issuer,issuer\n", HEADER + "too,few,fields\n"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "CSV"):
                triage(StringIO(text), parse_time(AS_OF))

    def test_cli_accepts_bom_csv_and_reports_normalized_reference_time(self):
        with TemporaryDirectory() as temporary:
            source = Path(temporary) / "notices.csv"
            source.write_text(HEADER + "Agency,A,https://example.org/notices/A,2026-12-07T09:00Z,0,\n",
                              encoding="utf-8-sig")
            command = [sys.executable, str(Path(__file__).with_name("triage.py")), str(source), "--as-of"]
            result = subprocess.run([*command, AS_OF], text=True, capture_output=True, check=True, timeout=5)
            output = json.loads(result.stdout)
            self.assertEqual(output["as_of_utc"], "2026-12-05T09:00:00Z")
            self.assertEqual(output["notices"][0]["status"], "REVIEW_REQUIRED")
            rejected = subprocess.run([*command, "2026-12-05T12:00"], text=True, capture_output=True, timeout=5)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("explicit UTC offset", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
