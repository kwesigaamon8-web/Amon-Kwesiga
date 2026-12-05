"""Run one routed B2 economic brief against the bundled, dated snapshot."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from uuid import uuid4

from open_data_report_pilot import format_execution_record, format_report, json_sha256
from virtual_role_dispatch import make_manifest

SNAPSHOT = Path(__file__).with_name("world_bank_east_africa_snapshot_2026-11-22.json")
COUNTRY_NAMES = {"KE": "Kenya", "UG": "Uganda", "TZ": "Tanzania"}
RECEIPT_SCHEMA = "ENIGMA_OPEN_DATA_EXECUTION_RECEIPT_V1"
RUN_ID = re.compile(r"[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}")  # uuid4().hex


def select_assignment(manifest: dict, role_id: str) -> tuple[dict, dict, str]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("assignments"), list):
        raise ValueError("expected a bounded router manifest")
    assignments = manifest["assignments"]
    canonical = make_manifest(manifest.get("seed"), len(assignments))
    if json_sha256(manifest) != json_sha256(canonical):
        raise ValueError("manifest differs from the deterministic router output")
    for index, assignment in enumerate(assignments):
        if assignment["virtual_role_id"] == role_id:
            country = assignment["country_iso_3166_alpha2"]
            if (assignment["company"] != "B2" or assignment["lane"] != "economic-indicators"
                    or country not in COUNTRY_NAMES):
                raise ValueError("choose a B2 economic-indicators assignment for KE, UG, or TZ")
            return assignment, assignments[index - 1], country
    raise ValueError("role is absent from the manifest")


def read_existing(bundle: Path, task_id: str, task: dict) -> dict:
    receipt = json.loads((bundle / "receipt.json").read_text(encoding="utf-8"))
    report = (bundle / "report.md").read_bytes()
    checks = {
        "schema": RECEIPT_SCHEMA,
        "status": "EXECUTED_PYTHON_PROCESS_ONLY",
        "task_id": task_id,
        "task": task,
        "report": "report.md",
        "report_sha256": hashlib.sha256(report).hexdigest(),
        "parent_id": "OWNER/CHIEF_D/B2",
        "model_inference_completed": False,
        "delivered_to_customer": False,
        "buyer_acceptance": "NONE",
        "incoming_txid": "NOT_VERIFIED",
    }
    if not isinstance(receipt, dict) or any(receipt.get(key) != value for key, value in checks.items()):
        raise ValueError("existing bundle failed the receipt and report integrity check")

    run_id = receipt.get("run_id")
    role_id = receipt.get("virtual_role_id")
    executor = receipt.get("executor")
    if not (
        isinstance(run_id, str) and RUN_ID.fullmatch(run_id)
        and isinstance(role_id, str) and re.fullmatch(r"VROLE-[0-9]{14}", role_id)
        and isinstance(executor, dict) and executor.get("kind") == "python"
        and type(executor.get("pid")) is int and executor["pid"] > 0
        and format_execution_record(role_id, receipt["parent_id"], run_id).encode("utf-8") in report.splitlines()
    ):
        raise ValueError("existing bundle failed the receipt and report integrity check")
    return receipt


def run_assignment(manifest: dict, role_id: str, data: dict, bundle_dir: Path) -> dict:
    assignment, b1, country = select_assignment(manifest, role_id)
    task = {
        "kind": "east-africa-macroeconomic-brief-v1",
        "country_iso_3166_alpha2": country,
        "input_sha256": json_sha256(data),
    }
    task_id = json_sha256(task)
    bundle = bundle_dir / task_id
    if bundle.exists():
        receipt = read_existing(bundle, task_id, task)
        return {"status": "ALREADY_COMPLETED", "bundle": str(bundle), "receipt": receipt}

    # Run identifiers track individual invocations. An unchanged work scope can
    # be requested by a different virtual role on a later router run.
    run_id = uuid4().hex
    parent = assignment["hierarchy_parent"]
    report = format_report(data, "macro", role_id, parent, run_id,
                           focus_country=COUNTRY_NAMES[country]).encode("utf-8")
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "status": "EXECUTED_PYTHON_PROCESS_ONLY",
        "execution_scope": "OFFLINE_DEMONSTRATION",
        "task_id": task_id,
        "task": task,
        "run_id": run_id,
        "github_run_id": os.environ.get("GITHUB_RUN_ID"),
        "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "executor": {"kind": "python", "pid": os.getpid()},
        "virtual_role_id": role_id,
        "parent_id": parent,
        "task_pair_id": assignment["task_pair_id"],
        "paired_b1_role_id": b1["virtual_role_id"],
        "manifest_sha256": json_sha256(manifest),
        "report": "report.md",
        "report_sha256": hashlib.sha256(report).hexdigest(),
        "snapshot_validation": "PASSED",
        "model_inference_completed": False,
        "delivered_to_customer": False,
        "buyer_acceptance": "NONE",
        "incoming_txid": "NOT_VERIFIED",
    }

    bundle_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".enigma-", dir=bundle_dir) as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        (stage / "report.md").write_bytes(report)
        (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        try:
            # An existing published, nonempty directory cannot be replaced.
            stage.rename(bundle)
        except OSError:
            if not bundle.is_dir():
                raise
            receipt = read_existing(bundle, task_id, task)
            return {"status": "ALREADY_COMPLETED", "bundle": str(bundle), "receipt": receipt}
    return {"status": receipt["status"], "bundle": str(bundle), "receipt": receipt}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--role-id", required=True)
    parser.add_argument("--input", type=Path, default=SNAPSHOT)
    parser.add_argument("--bundle-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = run_assignment(manifest, args.role_id, data, args.bundle_dir)
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as exc:
        parser.exit(1, f"assignment report failed: {exc}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
