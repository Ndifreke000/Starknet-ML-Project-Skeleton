"""Repeat the first run (August 2025) on its saved data, with its three features."""
import pandas as pd

from src.config import ORIGINAL_DIR
from src.train import fit, flag


def reproduce():
    df = pd.read_csv(ORIGINAL_DIR / "processed_with_anomaly.csv", dtype={"tx_hash": str})
    # "hour" is 14 in every row, so it adds nothing. It stays here to repeat the run as it was.
    features = df[["calldata_len", "hour", "tx_type_code"]]
    now = flag(fit(features, seed=42, trees=200, share="auto"), features)
    return len(df), int(now.sum()), int((now == (df["anomaly"] == 1)).sum())
