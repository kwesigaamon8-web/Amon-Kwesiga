"""Reconcile public comparator receipts and an advertised escrow, read-only."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from Crypto.Hash import keccak


PROVIDERS = ["https://mainnet.base.org", "https://base-rpc.publicnode.com"]
CHAIN = 8453
TOKEN = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
ESCROW = "0x28BC4e71Da0994cCbc4F9F472c06E164A67Fce3c"
BOARD = "0xe780b19Ef011C2e163F45a102368cbFe9ed5FeA3"
THREAD = "https://thecolony.cc/post/7fc9a505-72e0-43fa-83d0-fb5419a2f7cb"
EXAMPLES = {
    "northpier": (
        "0x82afaf5f329d6b9b4ee74428c183a72cfe3e8c70a9b203630b6de290f3e9d801",
        "0xed66489a7f494b53fd03f453aadce229e761bdb2",
    ),
    "mnyeo-agent": (
        "0xb6740f316265277e298e035f7242717b9eb8028630bee0751339951cc18d50f5",
        "0x0445fc825625856e6937af43616976ac5e1c6928",
    ),
    "slate-quill": (
        "0xb850cb2c0b8f534bab2d48850675bed81db4cc6fc19ed8327eff359b24381d3d",
        "0xd997be970543bf2fd698321d629c49d5a06a6fbc",
    ),
}


def digest(data):
    return keccak.new(digest_bits=256, data=data).digest()


def rpc(provider, method, params):
    if method not in {"eth_chainId", "eth_blockNumber", "eth_call", "eth_getTransactionReceipt"}:
        raise ValueError(f"Unsupported RPC method: {method}")
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    response = subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--max-time", "12",
         "--header", "Content-Type: application/json", "--data", payload, provider],
        capture_output=True, text=True, check=True,
    )
    reply = json.loads(response.stdout)
    if "error" in reply:
        raise ValueError(reply["error"])
    return reply["result"]


def abi_call(provider, address, signature, parameters, block):
    selector = digest(signature.encode())[:4].hex()
    data = "0x" + selector + parameters.hex()
    result = rpc(provider, "eth_call", [{"to": address, "data": data}, block])
    return bytes.fromhex(result[2:])


def read_transfer(provider, txid, recipient):
    receipt = rpc(provider, "eth_getTransactionReceipt", [txid])
    if not receipt or receipt["transactionHash"].lower() != txid or receipt["status"] != "0x1":
        raise ValueError(f"Successful receipt for {txid} not observed")
    transfer = "0x" + digest(b"Transfer(address,address,uint256)").hex()
    matches = [
        row for row in receipt["logs"]
        if row["address"].lower() == TOKEN and len(row["topics"]) == 3
        and row["topics"][0] == transfer and "0x" + row["topics"][2][-40:] == recipient
    ]
    if len(matches) != 1 or int(matches[0]["data"], 16) != 1_000_000:
        raise ValueError(f"Expected one matching 1 USDC transfer for {txid}")
    return {
        "txid": txid,
        "block": int(receipt["blockNumber"], 16),
        "from": "0x" + matches[0]["topics"][1][-40:],
        "recipient": recipient,
        "native_usdc_atomic": int(matches[0]["data"], 16),
    }


def observe(provider, block):
    if int(rpc(provider, "eth_chainId", []), 16) != CHAIN:
        raise ValueError("Unexpected settlement chain")
    payments = {name: read_transfer(provider, *terms) for name, terms in EXAMPLES.items()}
    token = abi_call(provider, ESCROW, "usdc()", b"", block)
    if len(token) != 32 or "0x" + token[-20:].hex() != TOKEN:
        raise ValueError("Unexpected escrow token")
    repo_key = int.from_bytes(digest(b"penguinpecker/merge-to-pay"), "big") >> 8
    key = digest(repo_key.to_bytes(32, "big") + (3).to_bytes(32, "big"))
    state = abi_call(provider, ESCROW, "bounties(bytes32)", key, block)
    if len(state) != 128:
        raise ValueError("Invalid escrow state")
    amount, expiry, min_pr, paid_flag = (
        int.from_bytes(state[i : i + 32], "big") for i in range(0, 128, 32)
    )
    pool = abi_call(provider, TOKEN, "balanceOf(address)", bytes.fromhex(BOARD[2:].zfill(64)), block)
    if len(pool) != 32 or paid_flag not in (0, 1):
        raise ValueError("Invalid balance or paid flag")
    return {
        "block_at_qualification": int(block, 16),
        "past_comparator_payments": payments,
        "merge_to_pay_issue_3": {
            "issue_url": "https://github.com/penguinpecker/merge-to-pay/issues/3",
            "amount_atomic": amount,
            "expiry_utc": datetime.fromtimestamp(expiry, tz=timezone.utc).isoformat() if expiry else None,
            "minimum_pr": min_pr,
            "paid_flag": bool(paid_flag),
        },
        "zzzagentboard_reported_payer_balance_atomic": int.from_bytes(pool, "big"),
    }


def main():
    # Use the same recently observed block on both public RPCs for current state.
    heads = [int(rpc(provider, "eth_blockNumber", []), 16) for provider in PROVIDERS]
    block = hex(min(heads) - 2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        readings = list(pool.map(lambda provider: observe(provider, block), PROVIDERS))
    if readings[0] != readings[1]:
        raise ValueError("Independent public RPCs disagree")
    record = {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "third-party comparators, no ENIGMA receipts",
        "chain_id": CHAIN,
        "token_contract": TOKEN,
        "providers": PROVIDERS,
        "buyer_scope_and_receipt_links": THREAD,
        **readings[0],
    }
    output = json.dumps(record, indent=2) + "\n"
    if len(sys.argv) == 2:
        Path(sys.argv[1]).write_text(output, encoding="utf-8")
    print(output, end="")


if __name__ == "__main__":
    main()
