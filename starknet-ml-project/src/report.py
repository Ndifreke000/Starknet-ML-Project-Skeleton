"""Write report.md and flagged.csv."""
from src.preprocess import LABELS


def _number(value):
    if value == int(value):
        return f"{int(value):,}"
    return f"{value:,.3g}"


def explain(row, medians):
    parts = []
    for key in ("reason_1", "reason_2"):
        name = row[key]
        if name == "type_share":
            parts.append(f"type {row['tx_type']} is {row['type_share']:.1%} of the sample")
        elif name == "reverted":
            parts.append("it failed" if row["reverted"] else "it did not fail")
        elif name:
            parts.append(f"{LABELS[name]} {_number(row[name])} (middle value {_number(medians[name])})")
    return "; ".join(parts)


def write(df, info, constant, stable, share, out_dir):
    flagged = df[df["flagged"] == 1].sort_values("score", ascending=False).copy()
    numeric = [c for c in LABELS if c in df]
    medians = df[numeric].median()
    flagged["why"] = [explain(row, medians) for _, row in flagged.iterrows()]
    columns = ["tx_hash", "block_number", "tx_type", "sender", "score", "seed_share", "why"]
    flagged[columns].round({"score": 4, "seed_share": 2}).to_csv(
        out_dir / "flagged.csv", index=False)

    n, k = len(df), len(flagged)
    automatic = int((df["score"] > 0.5).sum())
    busiest = int(flagged["sender"].value_counts().iloc[0])
    lines = [
        "# Unusual Starknet transactions", "",
        f"The model flagged **{k:,} of {n:,}** transactions ({k / n:.1%}).", "",
        f"It was told to flag the {share:.0%} that are easiest to separate, so the count is a choice "
        f"and not a finding. The usual automatic cutoff would have flagged {automatic:,} "
        f"({automatic / n:.0%}).", "",
        f"- Blocks: {info['blocks_read']:,}, from {info['first_block']} to {info['last_block']}, "
        f"one in every {info['step']}.",
        f"- Time: {info['first_block_time']} to {info['last_block_time']} "
        f"({info['hours_covered']} hours).",
        f"- Collected {info['collected_at']} from {', '.join(info['nodes'])}.", "",
        "![Flagged and other transactions](chart.png)", "",
        "## What a flag means", "",
        "The transaction was easy to separate from the rest of this sample. That is all. "
        "It does not mean fraud, an attack or a fault. Nobody has labelled these transactions, "
        "so there is no accuracy figure.", "",
        "## Do the flags hold when the random seed changes?", "",
        f"The model was fitted again with {stable['seeds']} other seeds.", "",
        f"- Flagged by every seed: {stable['flagged_by_all']:,}",
        f"- Flagged by some seeds only: {stable['flagged_by_some']:,}",
        f"- Flags per seed: {stable['fewest_flagged']:,} to {stable['most_flagged']:,}",
        f"- Average overlap between two seeds: {stable['mean_overlap']:.0%} "
        "(shared flags divided by all flags from the two)", "",
        "Column `seed_share` in `flagged.csv` gives this for each transaction. "
        "Trust a flag near 1 more than a low one.", "",
        "## What set them apart", "",
        "For each flagged transaction, each value was set to the middle value of the sample in turn. "
        "The main reason is the one that made the transaction look most ordinary again.", "",
        "| Main reason | Flagged |", "|---|---:|",
    ]
    lines += [f"| {LABELS[c]} | {v:,} |" for c, v in flagged["reason_1"].value_counts().items()]
    lines += ["", f"{flagged['sender'].nunique()} senders are behind the {k:,} flags. "
              f"The one with the most has {busiest:,}."]
    lines += ["", "## By type", "", "| Type | In sample | Flagged |", "|---|---:|---:|"]
    for name, part in df.groupby("tx_type"):
        lines.append(f"| {name} | {len(part):,} | {int(part['flagged'].sum()):,} |")
    lines += ["", "## Ten highest scores", "", "| Transaction | Score | Why |", "|---|---:|---|"]
    for _, row in flagged.head(10).iterrows():
        short = f"{row['tx_hash'][:10]}...{row['tx_hash'][-4:]}"
        lines.append(f"| [{short}](https://voyager.online/tx/{row['tx_hash']}) "
                     f"| {row['score']:.3f} | {row['why']} |")
    lines += ["", "All flagged transactions are in [flagged.csv](flagged.csv)."]
    if constant:
        lines += ["", "Left out because every transaction had the same value: "
                  + ", ".join(LABELS[c] for c in constant) + "."]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n")
