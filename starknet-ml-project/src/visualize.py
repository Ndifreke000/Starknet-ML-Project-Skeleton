"""One picture: where the flagged transactions sit, and what set them apart."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.preprocess import LABELS  # noqa: E402

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
ORDINARY, FLAGGED = "#b4b4b4", "#f47230"


def plot(df, out_path):
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.35, 1]}, facecolor="white")
    flagged = df[df["flagged"] == 1]
    ordinary = df[df["flagged"] == 0]

    for part, color, name, size in ((ordinary, ORDINARY, "Not flagged", 22),
                                    (flagged, FLAGGED, "Flagged", 34)):
        left.scatter(part["calldata_len"], part["l2_gas"], s=size, c=color, alpha=0.75,
                     edgecolors="white", linewidths=0.5, label=f"{name} ({len(part):,})")
    left.set_xscale("symlog", linthresh=1)
    left.set_yscale("log")
    left.set_xlim(left=-0.3)
    left.set_xlabel("Calldata length (log scale)", color=MUTED)
    left.set_ylabel("L2 gas used (log scale)", color=MUTED)
    left.set_title("Each dot is one transaction", loc="left", color=INK, fontsize=11)
    left.legend(frameon=False, loc="upper right", labelcolor=MUTED)
    left.grid(color=GRID, linewidth=0.8)

    counts = flagged["reason_1"].value_counts().sort_values()
    bars = right.barh([LABELS[c] for c in counts.index], counts, color=FLAGGED, height=0.6)
    right.bar_label(bars, fmt="{:,.0f}", padding=4, color=INK)
    right.set_title("What set the flagged ones apart most", loc="left", color=INK, fontsize=11)
    right.set_xticks([])

    for ax in (left, right):
        ax.set_axisbelow(True)
        ax.tick_params(which="both", colors=MUTED, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    fig.suptitle(f"{len(flagged):,} of {len(df):,} Starknet transactions flagged for a closer look",
                 x=0.012, ha="left", color=INK, fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    plt.close(fig)
