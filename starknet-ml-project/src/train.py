"""Isolation Forest: flag, check the flags against other seeds, and say why."""
import itertools

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

TREES = 1000      # 200 trees gave flags that moved more from seed to seed
SHARE = 0.02      # flag the 2% that are easiest to separate: a choice, not a finding
MAIN_SEED = 42
CHECK_SEEDS = range(10)


def fit(features, seed=MAIN_SEED, trees=TREES, share=SHARE):
    model = IsolationForest(n_estimators=trees, contamination=share, random_state=seed)
    return model.fit(features)


def score(model, features):
    """0 to 1. Higher is easier to separate."""
    return -model.score_samples(features)


def flag(model, features):
    return model.predict(features) == -1


def stability(features, seeds=CHECK_SEEDS, share=SHARE):
    """Refit with each seed. Returns the share of seeds that flag each row, and a summary."""
    flags = np.array([flag(fit(features, s, share=share), features) for s in seeds])
    overlaps = []
    for a, b in itertools.combinations(flags, 2):
        either = (a | b).sum()
        overlaps.append((a & b).sum() / either if either else 1.0)
    seed_share = flags.mean(axis=0)
    counts = flags.sum(axis=1)
    return seed_share, {
        "seeds": len(flags),
        "fewest_flagged": int(counts.min()),
        "most_flagged": int(counts.max()),
        "flagged_by_all": int((seed_share == 1).sum()),
        "flagged_by_some": int(((seed_share > 0) & (seed_share < 1)).sum()),
        "mean_overlap": float(np.mean(overlaps)) if overlaps else 1.0,
    }


def reasons(model, features, rows):
    """Set one value at a time to the sample median and see how far the score falls.

    The value whose change makes the row look most ordinary comes first. This explains
    the model's choice. It does not explain why somebody sent the transaction.
    """
    chosen = features.loc[rows]
    if chosen.empty:
        return pd.DataFrame(index=chosen.index, columns=["reason_1", "reason_2"])
    base = score(model, chosen)
    drops = pd.DataFrame(index=chosen.index)
    for column in features:
        changed = chosen.copy()
        changed[column] = features[column].median()
        drops[column] = base - score(model, changed)
    order = np.argsort(-drops.to_numpy(), axis=1, kind="stable")
    names = np.array(drops.columns)
    out = pd.DataFrame({"reason_1": names[order[:, 0]]}, index=chosen.index)
    if len(names) > 1:
        out["reason_2"] = names[order[:, 1]]
        out.loc[np.take_along_axis(drops.to_numpy(), order, 1)[:, 1] <= 0, "reason_2"] = ""
    else:
        out["reason_2"] = ""
    return out
