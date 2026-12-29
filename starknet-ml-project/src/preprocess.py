"""Turn raw transactions into the numbers the model reads."""
import numpy as np
import pandas as pd

# Counts and gas run from 0 to billions, so the model reads log(1 + value).
LOGGED = {
    "calldata_len": "calldata length",
    "inner_calls": "calls inside the transaction",
    "signature_len": "signature length",
    "events": "events written",
    "messages_to_l1": "messages to Ethereum",
    "l2_gas": "L2 gas used",
    "l1_data_gas": "L1 data gas used",
    "tip": "tip offered",
    "nonce": "sender's earlier transactions (nonce)",
    "sender_txs": "sender's transactions in this sample",
}
PLAIN = {
    "reverted": "failed (reverted)",
    "type_share": "share of the sample with the same type",
}
LABELS = {**LOGGED, **PLAIN}


def load_raw(path):
    # The tip can be larger than a 64-bit integer allows, so read it as a decimal number.
    return pd.read_csv(path, dtype={"tx_hash": str, "sender": str, "tip": float, "fee": float})


def add_context(raw):
    """Add the two values that depend on the whole sample, and drop repeated transactions."""
    df = raw.drop_duplicates("tx_hash").reset_index(drop=True).copy()
    df["sender_txs"] = df.groupby("sender", dropna=False)["tx_hash"].transform("size")
    df["type_share"] = df.groupby("tx_type")["tx_hash"].transform("size") / len(df)
    return df


def build_features(df):
    """Return the model table. A column with one value everywhere says nothing and is dropped."""
    out = pd.DataFrame(index=df.index)
    for name in LOGGED:
        out[name] = np.log1p(df[name].astype(float))
    for name in PLAIN:
        out[name] = df[name].astype(float)
    if out.isna().any().any():
        bad = out.columns[out.isna().any()].tolist()
        raise ValueError(f"Missing values in {bad}")
    constant = [c for c in out if out[c].nunique() < 2]
    return out.drop(columns=constant), constant
