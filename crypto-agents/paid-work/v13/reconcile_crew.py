"""Rebuild the crew's public qualification sample from explorer and node evidence."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


PAYER = "0xfc1e390266f3b29179b5d63a7937a689d1e5279a"
SUPPLIER = "0x852054d02ffb4fc8d485631fe026e8a8a146ed01"
NATIVE_USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
FIRST, LAST = 53_350_927, 54_960_121
EXPLORER = "https://basescan.org/tokentxns?a=" + PAYER
NODES = ["https://base-rpc.publicnode.com", "https://mainnet.base.org"]


def curl(url, *arguments):
    return subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--max-time", "15", *arguments, url],
        check=True, capture_output=True, text=True,
    ).stdout


def explorer_page(number):
    html = curl(EXPLORER + "&p=" + str(number))
    match = re.search(r"Page\s+" + str(number) + r"\s+of\s+(\d+)", html)
    exported = re.search(r"const quickExportTokentxnsData\s*=\s*'(\[.*?\])';", html)
    if not match or not exported:
        raise ValueError(f"Explorer export unavailable for page {number}")
    return int(match[1]), json.loads(exported[1])


def rpc(node, method, parameters):
    if method not in ("eth_chainId", "eth_getTransactionReceipt"):
        raise ValueError("unsupported RPC method")
    request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": parameters})
    reply = json.loads(curl(node, "--header", "Content-Type: application/json", "--data", request))
    if "result" not in reply:
        raise ValueError(f"{node}: {reply['error']}")
    return reply["result"]


def payer_logs(receipt, txid):
    if receipt["status"] != "0x1" or receipt["transactionHash"].lower() != txid:
        raise ValueError(f"unsuccessful receipt {txid}")
    rows = []
    for event in receipt["logs"]:
        topics = event["topics"]
        if (event["address"].lower() == NATIVE_USDC and not event.get("removed")
                and len(topics) == 3 and topics[0] == TRANSFER and "0x" + topics[1][-40:] == PAYER):
            rows.append((
                int(receipt["blockNumber"], 16), int(event["logIndex"], 16),
                "0x" + topics[2][-40:].lower(), int(event["data"], 16),
            ))
    return rows


def check_tx(txid):
    first = payer_logs(rpc(NODES[0], "eth_getTransactionReceipt", [txid]), txid)
    second = payer_logs(rpc(NODES[1], "eth_getTransactionReceipt", [txid]), txid)
    if first != second:
        raise ValueError(f"node receipt disagreement for {txid}")
    return txid, first


def amount_text(value):
    return f"{value // 1_000_000}.{value % 1_000_000:06d}"


def main():
    for node in NODES:
        if rpc(node, "eth_chainId", []) != "0x2105":
            raise ValueError("unexpected chain")
    pages, first = explorer_page(1)
    if pages > 12:
        raise ValueError("public listing exceeds the scope of this experiment")
    observations = list(first)
    for page in range(2, pages + 1):
        total, rows = explorer_page(page)
        if total != pages:
            raise ValueError("pagination changed during retrieval")
        observations.extend(rows)
    candidate_times = {}
    sample_rows = 0
    for row in observations:
        if row["Sender"].lower() != PAYER or row["Token"] != "USDC(USDC)":
            continue
        block = int(row["BlockNo"])
        in_sample = FIRST <= block <= LAST
        is_repeat_candidate = row["Receiver"].lower() == SUPPLIER
        if in_sample or is_repeat_candidate:
            txid = row["Txhash"].lower()
            dt = datetime.strptime(row["DateTime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
            previous = candidate_times.setdefault(txid, dt.strftime("%Y-%m-%dT%H:%M:%SZ"))
            if previous != dt.strftime("%Y-%m-%dT%H:%M:%SZ"):
                raise ValueError(f"explorer timestamp mismatch: {txid}")
            sample_rows += in_sample
    with ThreadPoolExecutor(max_workers=3) as pool:
        logs = [
            (block, index, txid, candidate_times[txid], recipient, value)
            for txid, rows in pool.map(check_tx, candidate_times)
            for block, index, recipient, value in rows
        ]
    matching = [entry for entry in sorted(logs) if FIRST <= entry[0] <= LAST]
    events = {(row[0], row[1]) for row in matching}
    if len(events) != sample_rows or len(events) != len(matching):
        raise ValueError("event count differs between the public index and the nodes")
    lines = ["tx_hash,block,time_utc,from,to,amount_usdc"]
    lines.extend(
        f"{txid},{block},{stamp},{PAYER},{recipient},{amount_text(value)}"
        for block, _, txid, stamp, recipient, value in matching
    )
    sample = "\n".join(lines).encode("ascii")
    repeats = [entry for entry in sorted(logs) if entry[4] == SUPPLIER and entry[5] > 0]
    summary = {
        "chain_id": 8453,
        "range": [FIRST, LAST],
        "cutoff": datetime.now(UTC).isoformat(),
        "explorer": EXPLORER,
        "nodes": NODES,
        "pages": pages,
        "rows": len(matching),
        "bytes": len(sample),
        "sha256": sha256(sample).hexdigest(),
        "repeat_supplier_transfers": [
            {"txid": txid, "block": block, "log_index": index, "time_utc": stamp,
             "amount_usdc": amount_text(value)}
            for block, index, txid, stamp, recipient, value in repeats
        ],
        "repeat_supplier_transfer_total_usdc": amount_text(sum(entry[5] for entry in repeats)),
    }
    Path("crew-reproduction.csv").write_bytes(sample)
    Path("crew-reproduction.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
