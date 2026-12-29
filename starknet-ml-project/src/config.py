"""Settings. Every value can be changed with an environment variable."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Public Starknet mainnet nodes that need no key. Both answered on 29 December 2026.
DEFAULT_RPC_URLS = [
    "https://starknet-rpc.publicnode.com",
    "https://api.zan.top/public/starknet-mainnet/rpc/v0_9",
]


def rpc_urls():
    """STARKNET_RPC_URL (one address, or several split by commas), else the public nodes."""
    given = [u.strip() for u in os.environ.get("STARKNET_RPC_URL", "").split(",") if u.strip()]
    return given or list(DEFAULT_RPC_URLS)


# Default range: 1,200 blocks, one in every 43, ending at the newest block. About one day.
BLOCKS = 1200
STEP = 43

SAMPLE_DIR = ROOT / "data" / "sample"      # the saved sample, committed
LATEST_DIR = ROOT / "data" / "latest"      # what a new run collects, not committed
ORIGINAL_DIR = ROOT / "data" / "original"  # the first run, August 2025, never written to
