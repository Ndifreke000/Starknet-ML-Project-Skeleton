"""No test here uses the network."""
import json

import numpy as np
import pandas as pd
import pytest

import main
from src import config
from src.fetch_data import FetchError, Node, block_rows, fetch, pick_blocks
from src.original import reproduce
from src.preprocess import add_context, build_features
from src.train import fit, flag, reasons, score, stability


def tx(number, kind="INVOKE", calldata=("0x1", "0x2", "0x3"), status="SUCCEEDED", **extra):
    body = {"type": kind, "version": "0x3", "nonce": "0x5", "calldata": list(calldata),
            "sender_address": "0xabc", "signature": ["0x1", "0x2"], "tip": "0xa", **extra}
    receipt = {"transaction_hash": hex(number), "actual_fee": {"amount": "0x10", "unit": "FRI"},
               "execution_status": status, "events": [{}, {}], "messages_sent": [],
               "execution_resources": {"l1_gas": 0, "l2_gas": 100, "l1_data_gas": 7}}
    return {"transaction": body, "receipt": receipt}


def block(number, txs):
    return {"block_number": number, "timestamp": 1_700_000_000 + number, "transactions": txs}


class Answer:
    def __init__(self, body, status=200):
        self.body, self.status_code = body, status

    def json(self):
        return self.body


class FakeSession:
    """Fails the first `failures` requests, then answers like a node."""

    def __init__(self, failures=0):
        self.failures, self.asked = failures, []

    def post(self, url, json, timeout):
        self.asked.append(url)
        if len(self.asked) <= self.failures:
            return Answer({}, 503)
        out = []
        for call in json:
            if call["method"] == "starknet_blockNumber":
                result = 100
            else:
                number = call["params"][0]["block_number"]
                result = block(number, [tx(number)])
            out.append({"id": call["id"], "result": result})
        return Answer(out[::-1])  # a node may answer a batch in any order


@pytest.fixture
def sample():
    """300 ordinary rows and one that is very different."""
    rng = np.random.default_rng(0)
    n = 300
    raw = pd.DataFrame({
        "tx_hash": [hex(i) for i in range(n + 1)], "tx_type": "INVOKE_V3",
        "sender": [hex(i % 30) for i in range(n + 1)],
        "nonce": rng.integers(50, 60, n + 1), "calldata_len": rng.integers(10, 14, n + 1),
        "inner_calls": rng.integers(1, 3, n + 1), "signature_len": 2,
        "events": rng.integers(2, 5, n + 1), "messages_to_l1": 0,
        "l2_gas": rng.integers(1000, 1300, n + 1), "l1_data_gas": rng.integers(100, 130, n + 1),
        "tip": 0.0, "reverted": 0})
    raw.loc[n, ["calldata_len", "l2_gas", "events"]] = [5000, 90_000_000, 400]
    return raw


def test_block_range():
    assert pick_blocks(100, step=10, count=3) == [80, 90, 100]
    assert pick_blocks(100, start=5, end=9, step=2) == [5, 7, 9]
    for bad in ({"end": 101}, {"start": 50, "end": 40}, {"step": 0}):
        with pytest.raises(ValueError):
            pick_blocks(100, **bad)


def test_rows_from_a_block():
    deploy = tx(2, "DEPLOY_ACCOUNT", constructor_calldata=["0x1", "0x2"])
    del deploy["transaction"]["sender_address"], deploy["transaction"]["calldata"]
    deploy["receipt"]["contract_address"] = "0xdef"
    odd = tx(3, calldata=["0xffff"], status="REVERTED")
    first, second, third = block_rows(block(9, [tx(1), deploy, odd]))
    assert (first["calldata_len"], first["inner_calls"], first["events"]) == (3, 1, 2)
    assert (first["tx_type"], first["l2_gas"], first["reverted"]) == ("INVOKE_V3", 100, 0)
    assert (second["sender"], second["calldata_len"], second["inner_calls"]) == ("0xdef", 2, 0)
    assert (third["inner_calls"], third["reverted"]) == (0, 1)


def test_fetch_retries_on_the_next_node(tmp_path):
    session = FakeSession(failures=1)
    node = Node(["https://one.example/key", "https://two.example"], session, sleep=lambda s: None)
    df = fetch(tmp_path, start=88, end=99, step=1, node=node)
    assert df["block_number"].tolist() == list(range(88, 100))
    assert session.asked[:2] == ["https://one.example/key", "https://two.example"]
    info = json.loads((tmp_path / "collection.json").read_text())
    assert info["blocks_read"] == info["transactions"] == 12
    assert "key" not in json.dumps(info["nodes"])


def test_fetch_gives_up_without_saving(tmp_path):
    node = Node(["https://one.example/key"], FakeSession(failures=99), sleep=lambda s: None)
    with pytest.raises(FetchError) as error:
        fetch(tmp_path, node=node)
    assert "/key" not in str(error.value)
    assert not list(tmp_path.iterdir())


def test_node_address_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("STARKNET_RPC_URL", "https://a.example, https://b.example")
    assert config.rpc_urls() == ["https://a.example", "https://b.example"]
    monkeypatch.delenv("STARKNET_RPC_URL")
    assert config.rpc_urls() == config.DEFAULT_RPC_URLS


def test_features(sample):
    df = add_context(pd.concat([sample, sample.head(5)]))
    assert len(df) == len(sample)  # repeats are dropped
    assert df.loc[1, "sender_txs"] == 10
    features, constant = build_features(df)
    assert set(constant) == {"signature_len", "messages_to_l1", "tip", "reverted", "type_share"}
    assert np.allclose(features["events"], np.log1p(df["events"]))
    assert (features.nunique() > 1).all()


def test_features_refuse_missing_values(sample):
    sample["l2_gas"] = sample["l2_gas"].astype(float)
    sample.loc[3, "l2_gas"] = np.nan
    with pytest.raises(ValueError, match="l2_gas"):
        build_features(add_context(sample))


def test_model_finds_and_explains_the_odd_one(sample):
    features, _ = build_features(add_context(sample))
    model = fit(features)
    scores = score(model, features)
    flags = flag(model, features)
    assert scores.argmax() == 300 and flags[300]
    assert flags.sum() == 6  # 2% of 301
    assert scores[flags].min() > scores[~flags].max()
    why = reasons(model, features, [300])
    assert why.loc[300, "reason_1"] in {"calldata_len", "l2_gas", "events"}
    share, summary = stability(features, seeds=range(3))
    assert share[300] == 1
    assert summary["fewest_flagged"] <= summary["most_flagged"]
    assert 0 <= summary["mean_overlap"] <= 1


def test_report_from_saved_files(sample, tmp_path):
    sample["block_number"] = 1
    sample["fee"] = 1.0
    sample.to_csv(tmp_path / "raw.csv", index=False)
    (tmp_path / "collection.json").write_text(json.dumps({
        "nodes": ["example"], "collected_at": "now", "first_block": 1, "last_block": 1, "step": 1,
        "blocks_read": 1, "first_block_time": "a", "last_block_time": "b", "hours_covered": 0}))
    main.analyse(tmp_path)
    flagged = pd.read_csv(tmp_path / "flagged.csv")
    assert flagged.loc[0, "tx_hash"] == hex(300)
    assert f"**{len(flagged)} of 301**" in (tmp_path / "report.md").read_text()
    assert (tmp_path / "chart.png").stat().st_size > 10_000


def test_first_run_can_be_repeated():
    assert reproduce() == (521, 74, 521)
