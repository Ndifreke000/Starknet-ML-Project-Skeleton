# Odd transaction finder for Starknet

Reads transactions from Starknet, a public blockchain, and points to the ones that look least like the rest. It uses an Isolation Forest, a model that needs no labelled examples.

![Flagged and other transactions](starknet-ml-project/data/sample/chart.png)

## Result on the saved sample

The sample holds 3,535 real transactions from 1,200 blocks, spread over 24 hours (28 to 29 December 2026).

- The model flagged 71 transactions, because it was told to flag the 2% that are easiest to separate. **The count is a choice, not a finding.** The usual automatic cutoff would flag 857, or 24%, which is too many to call unusual.
- The model was fitted again with 10 other random seeds. 66 transactions were flagged every time and 14 only some of the time.
- The most common main reasons were many calls packed into one transaction (30), a long signature (20) and high gas use (11).
- The 71 flags come from 32 senders. One sender has 25 of them.

The full [report](starknet-ml-project/data/sample/report.md) and the [list of flagged transactions](starknet-ml-project/data/sample/flagged.csv) give a reason for each one.

## What a flag means

The transaction was easy to separate from the others in the same sample. It does not mean fraud, an attack or a fault. Nobody has labelled these transactions, so this project cannot give an accuracy figure and does not claim one.

## Run it

You need Python 3.12.

```bash
git clone https://github.com/Ndifreke000/Starknet-ML-Project-Skeleton.git
cd Starknet-ML-Project-Skeleton/starknet-ml-project
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py --saved
```

| Command | What it does |
|---|---|
| `python main.py` | Reads about one day of new blocks, then writes the report and chart to `data/latest/` |
| `python main.py --saved` | Repeats the result above from the saved sample, with no internet (about a minute) |
| `python main.py --original` | Repeats the first run from August 2025, with no internet |

Choose the blocks with `--start-block`, `--end-block`, `--step` and `--blocks`. Change how many are flagged with `--share`. For example, this reads 20 blocks in a row and flags 5%:

```bash
python main.py --start-block 1916052 --end-block 1916071 --step 1 --share 0.05
```

### The node

No key is needed. The program uses two public nodes, PublicNode and ZAN, and moves to the other when one fails. Both answered on 29 December 2026. To use your own, set its address:

```bash
export STARKNET_RPC_URL="https://your-node.example"
```

It must support `starknet_getBlockWithReceipts`. A run stops with an error if any block cannot be read, so a sample never has silent gaps.

## How it works

1. **Collect** (`src/fetch_data.py`). Reads one block in every 43, up to the newest, together with the receipts that say what each transaction did.
2. **Features** (`src/preprocess.py`). Builds the numbers in the table below. A number that is the same for every transaction is dropped.
3. **Model** (`src/train.py`). Fits 1,000 trees, checks the flags with 10 other seeds and works out the reasons.
4. **Report** (`src/report.py`, `src/visualize.py`). Writes `report.md`, `flagged.csv` and `chart.png`.

| Feature | Meaning |
|---|---|
| `calldata_len`, `inner_calls`, `signature_len` | Size of the request, how many calls it packs and how long its signature is |
| `l2_gas`, `l1_data_gas`, `events`, `messages_to_l1` | What it used and wrote |
| `tip`, `reverted` | Extra payment offered, and whether it failed |
| `nonce`, `sender_txs` | How active the sender was before, and in this sample |
| `type_share` | How common its type is in the sample |

To find the reasons for a flag, the program sets one value at a time to the middle value of the sample. The value that makes the transaction look most ordinary again is the main reason. This explains the model, not the sender's intention.

## The first run

`data/original/` keeps the files from the first run: 521 transactions from 20 blocks in a row, on 29 August 2025. It flagged 74 with three features, and `--original` still gives the same 74. All 521 were checked against the chain on 29 December 2026 and are real. That run had these problems:

- The blocks cover 86 seconds, so the "hour" feature was 14 for every row and added nothing.
- It counted calldata as 0 for the two new accounts, which each had 3 items.
- `processed.csv` writes `0x` in front of sender numbers that are not hexadecimal. The numbers in `raw.csv` are right.
- The model file, `if_model.pkl`, is kept as a record. The program does not load it.

## Limits

- The sample is one day, and it skips 42 of every 43 blocks. Patterns between neighbouring blocks are not visible.
- "Unusual" depends on the sample. The same transaction may look ordinary on another day.
- One sender made 1,220 of the 3,535 transactions, so what looks normal here leans towards that sender.
- The features describe size and activity. They do not say what a contract does.

## Tests

The tests use no network.

```bash
pip install -r requirements-dev.txt
pytest
```

## License

MIT is the intended license. A `LICENSE` file has not been added yet.
