"""Local, offline tests for B1/B2 actual database and web-server operation."""
from __future__ import annotations
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import command_check, connect, initialize, routes_check, run_once, snapshot, handler_for

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "evidence.sqlite3")
        initialize(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_no_fake_payment_and_real_local_work(self):
        order = command_check()
        self.assertEqual(order["status"], "PASS")
        self.assertTrue(order["mirror_and_cascade_match"])
        self.assertFalse(order["independent_ai_comprehension_proved"])
        self.assertEqual(routes_check()["status"], "PASS")
        first = run_once(self.path)
        second = run_once(self.path)
        third = run_once(self.path)
        self.assertEqual([first["status"], second["status"]], ["PASS", "PASS"])
        self.assertEqual(third["status"], "NO_ELIGIBLE_LOCAL_TASK")
        self.assertEqual(len(snapshot(self.path, "receipts")), 2)
        self.assertEqual(len([x for x in snapshot(self.path, "tasks")
                              if x["status"] == "QUEUED"]), 2)
        self.assertFalse(routes_check()["blockchain_receipts_checked"])

    def test_concurrent_invocations_claim_distinct_local_tasks(self):
        first_check_started = threading.Event()
        second_claim_started = threading.Event()

        def observe_claim(statement):
            if first_check_started.is_set() and (
                statement == "BEGIN IMMEDIATE" or "SET status='RUNNING'" in statement
            ):
                second_claim_started.set()

        def connect_with_trace(path):
            db = connect(path)
            db.set_trace_callback(observe_claim)
            return db

        def check_command():
            first_check_started.set()
            self.assertTrue(second_claim_started.wait(5), "Second worker did not attempt a claim")
            return command_check()

        # setUp has already initialized the database. Skip re-seeding so the
        # second invocation can reach the claim while the first task is running.
        with (
            patch("app.initialize"),
            patch("app.connect", connect_with_trace),
            patch("app.command_check", check_command),
            ThreadPoolExecutor(2) as pool,
        ):
            first = pool.submit(run_once, self.path)
            self.assertTrue(first_check_started.wait(5), "First worker did not start its check")
            second = pool.submit(run_once, self.path)
            self.assertEqual(first.result(timeout=12)["task_id"], "order-integrity")
            self.assertEqual(second.result(timeout=12)["task_id"], "btc-routes")

        self.assertCountEqual(
            [row["task_id"] for row in snapshot(self.path, "receipts")],
            ["order-integrity", "btc-routes"],
        )

    def test_unexpected_failure_rolls_back_claim(self):
        with patch("app.command_check", side_effect=RuntimeError("interrupted check")):
            with self.assertRaisesRegex(RuntimeError, "interrupted check"):
                run_once(self.path)

        self.assertEqual(snapshot(self.path, "receipts"), [])
        retried = run_once(self.path)
        self.assertEqual((retried["task_id"], retried["status"]), ("order-integrity", "PASS"))

    def test_server_read_only_api(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(self.path))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:" + str(server.server_port)
        try:
            for endpoint in ("/health", "/command", "/tasks", "/receipts"):
                with urllib.request.urlopen(base + endpoint, timeout=3) as response:
                    self.assertEqual(response.status, 200)
                    doc = json.load(response)
                    self.assertIsInstance(doc, dict)
            with self.assertRaises(urllib.error.HTTPError) as exc:
                urllib.request.urlopen(
                    urllib.request.Request(base + "/tasks", data=b"{}",
                                           method="POST"), timeout=3)
            self.assertEqual(exc.exception.code, 501)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=4)

if __name__ == "__main__":
    unittest.main()
