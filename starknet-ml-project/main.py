"""Collect, build features, fit the model and write a report with a chart.

    python main.py             read about one day of new blocks (needs internet)
    python main.py --saved     use the saved sample (no internet)
    python main.py --original  repeat the first run from August 2025 (no internet)
"""
import argparse
import json
import sys

from src.config import BLOCKS, LATEST_DIR, SAMPLE_DIR, STEP
from src.fetch_data import FetchError, fetch
from src.original import reproduce
from src.preprocess import add_context, build_features, load_raw
from src.report import write
from src.train import MAIN_SEED, SHARE, fit, flag, reasons, score, stability
from src.visualize import plot


def analyse(folder, share=SHARE):
    """Read raw.csv in the folder and write the report files beside it."""
    df = add_context(load_raw(folder / "raw.csv"))
    info = json.loads((folder / "collection.json").read_text())
    features, constant = build_features(df)
    print(f"Model reads {features.shape[1]} values for each of {len(df)} transactions")
    model = fit(features, MAIN_SEED, share=share)
    df["score"] = score(model, features)
    df["flagged"] = flag(model, features).astype(int)
    df["seed_share"], stable = stability(features, share=share)
    df = df.join(reasons(model, features, df.index[df["flagged"] == 1]))
    plot(df, folder / "chart.png")
    write(df, info, constant, stable, share, folder)
    print(f"Flagged {df['flagged'].sum()} of {len(df)}; "
          f"{stable['flagged_by_all']} are flagged by all {stable['seeds']} check seeds")
    print(f"Report: {folder / 'report.md'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find unusual Starknet transactions.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--saved", action="store_true", help="use the saved sample, no internet")
    mode.add_argument("--original", action="store_true", help="repeat the August 2025 run")
    parser.add_argument("--start-block", type=int, help="first block (default: count back from the end)")
    parser.add_argument("--end-block", type=int, help="last block (default: the newest)")
    parser.add_argument("--step", type=int, default=STEP, help=f"read one block in every STEP ({STEP})")
    parser.add_argument("--blocks", type=int, default=BLOCKS,
                        help=f"how many blocks when --start-block is not given ({BLOCKS})")
    parser.add_argument("--share", type=float, default=SHARE,
                        help=f"share of transactions to flag, up to 0.5 ({SHARE})")
    args = parser.parse_args(argv)
    if not 0 < args.share <= 0.5:
        parser.error("--share must be above 0 and at most 0.5")

    if args.original:
        total, flagged, same = reproduce()
        print(f"Flagged {flagged} of {total}. {same} of {total} rows match the saved result.")
        return 0
    if args.saved:
        analyse(SAMPLE_DIR, args.share)
        return 0
    try:
        fetch(LATEST_DIR, args.start_block, args.end_block, args.step, args.blocks)
    except (FetchError, ValueError) as error:
        print(f"Could not collect: {error}", file=sys.stderr)
        print("Try another node with STARKNET_RPC_URL, or run: python main.py --saved", file=sys.stderr)
        return 1
    analyse(LATEST_DIR, args.share)
    return 0


if __name__ == "__main__":
    sys.exit(main())
