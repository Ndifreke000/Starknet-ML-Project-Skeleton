"""Read a range of Starknet blocks, with receipts, into one row per transaction."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import requests

from src.config import rpc_urls

BATCH = 10      # blocks asked for in one request
TRIES = 5       # attempts per request, spread over all the nodes


class FetchError(RuntimeError):
    pass


def _int(value):
    if value is None:
        return 0
    return int(value, 16) if isinstance(value, str) else int(value)


def _host(url):
    """Only the host name: a private node address can carry a key in its path."""
    return urlsplit(url).hostname or "unknown node"


class Node:
    """A small JSON-RPC client that retries and moves to the next node on failure."""

    def __init__(self, urls=None, session=None, sleep=time.sleep):
        self.urls = urls or rpc_urls()
        self.session = session or requests.Session()
        self.sleep = sleep
        self.used = set()

    def call(self, calls):
        """calls: list of (method, params). Returns the results in the same order."""
        payload = [{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
                   for i, (m, p) in enumerate(calls)]
        problem = ""
        for attempt in range(TRIES):
            url = self.urls[attempt % len(self.urls)]
            try:
                response = self.session.post(url, json=payload, timeout=60)
                if response.status_code != 200:
                    raise ValueError(f"HTTP {response.status_code}")
                answer = response.json()
                if not isinstance(answer, list):
                    raise ValueError(str(answer)[:200])
                by_id = {item["id"]: item for item in answer}
                results = []
                for i in range(len(calls)):
                    if "result" not in by_id.get(i, {}):
                        raise ValueError(str(by_id.get(i, {}).get("error", "missing answer"))[:200])
                    results.append(by_id[i]["result"])
                self.used.add(_host(url))
                return results
            except requests.RequestException as error:
                # The full message can hold the address, so only the kind is kept.
                problem = f"{_host(url)}: {type(error).__name__}"
            except (ValueError, KeyError, TypeError) as error:
                problem = f"{_host(url)}: {error}"
            if attempt < TRIES - 1:
                self.sleep(min(2 ** attempt, 15))
        raise FetchError(f"No answer after {TRIES} tries. Last problem: {problem}")


def pick_blocks(newest, start=None, end=None, step=43, count=1200):
    """The block numbers to read, oldest first. Without a start, count back from the end."""
    if step < 1 or count < 1:
        raise ValueError("step and count must be 1 or more")
    end = newest if end is None else end
    if end > newest:
        raise ValueError(f"end block {end} is after the newest block {newest}")
    if start is None:
        start = max(0, end - step * (count - 1))
    if start < 0 or start > end:
        raise ValueError("start block must be between 0 and the end block")
    return list(range(start, end + 1, step))


def _inner_calls(tx):
    """Accounts put the number of calls first in the calldata. 0 when it is not there."""
    calldata = tx.get("calldata") or []
    if tx.get("type") != "INVOKE" or not calldata:
        return 0
    first = _int(calldata[0])
    return first if first <= len(calldata) else 0


def block_rows(block):
    """One dict per transaction in a starknet_getBlockWithReceipts answer."""
    rows = []
    for item in block["transactions"]:
        tx, receipt = item["transaction"], item["receipt"]
        gas = receipt.get("execution_resources", {})
        fee = receipt.get("actual_fee", {})
        rows.append({
            "block_number": block["block_number"],
            "block_timestamp": block["timestamp"],
            "tx_hash": receipt["transaction_hash"],
            "tx_type": f"{tx['type']}_V{_int(tx.get('version'))}",
            # New accounts and messages from Ethereum have no sender, only a contract.
            "sender": tx.get("sender_address") or receipt.get("contract_address")
            or tx.get("contract_address"),
            "nonce": _int(tx.get("nonce")),
            "calldata_len": len(tx.get("calldata") or tx.get("constructor_calldata") or []),
            "inner_calls": _inner_calls(tx),
            "signature_len": len(tx.get("signature") or []),
            "tip": _int(tx.get("tip")),
            "fee": _int(fee.get("amount")),
            "fee_unit": fee.get("unit"),
            "l2_gas": _int(gas.get("l2_gas")),
            "l1_data_gas": _int(gas.get("l1_data_gas")),
            "events": len(receipt.get("events") or []),
            "messages_to_l1": len(receipt.get("messages_sent") or []),
            "reverted": int(receipt.get("execution_status") == "REVERTED"),
        })
    return rows


def fetch(out_dir: Path, start=None, end=None, step=43, count=1200, node=None):
    """Collect the range and save raw.csv and collection.json. Fails if any block is missing."""
    node = node or Node()
    newest = node.call([("starknet_blockNumber", [])])[0]
    numbers = pick_blocks(newest, start, end, step, count)
    print(f"Reading {len(numbers)} blocks, {numbers[0]} to {numbers[-1]}, step {step}")
    rows, times = [], []
    for i in range(0, len(numbers), BATCH):
        part = numbers[i:i + BATCH]
        blocks = node.call([("starknet_getBlockWithReceipts", [{"block_number": n}]) for n in part])
        for number, block in zip(part, blocks):
            if block["block_number"] != number:
                raise FetchError(f"Asked for block {number}, got {block['block_number']}")
            times.append(block["timestamp"])
            rows.extend(block_rows(block))
        done = i + len(part)
        if done % 100 == 0 or done == len(numbers):
            print(f"  {done} of {len(numbers)} blocks, {len(rows)} transactions")
    if not rows:
        raise FetchError("The blocks held no transactions")
    df = pd.DataFrame(rows)

    def utc(seconds):
        return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    info = {
        "nodes": sorted(node.used),
        "collected_at": utc(time.time()),
        "first_block": numbers[0],
        "last_block": numbers[-1],
        "step": step,
        "blocks_read": len(numbers),
        "transactions": len(df),
        "first_block_time": utc(min(times)),
        "last_block_time": utc(max(times)),
        "hours_covered": round((max(times) - min(times)) / 3600, 2),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "raw.csv", index=False)
    (out_dir / "collection.json").write_text(json.dumps(info, indent=2) + "\n")
    return df
