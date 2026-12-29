# Unusual Starknet transactions

The model flagged **71 of 3,535** transactions (2.0%).

It was told to flag the 2% that are easiest to separate, so the count is a choice and not a finding. The usual automatic cutoff would have flagged 857 (24%).

- Blocks: 1,200, from 20224346 to 20275903, one in every 43.
- Time: 2026-12-28 18:22:22 UTC to 2026-12-29 18:25:53 UTC (24.06 hours).
- Collected 2026-12-29 18:33:24 UTC from api.zan.top, starknet-rpc.publicnode.com.

![Flagged and other transactions](chart.png)

## What a flag means

The transaction was easy to separate from the rest of this sample. That is all. It does not mean fraud, an attack or a fault. Nobody has labelled these transactions, so there is no accuracy figure.

## Do the flags hold when the random seed changes?

The model was fitted again with 10 other seeds.

- Flagged by every seed: 66
- Flagged by some seeds only: 14
- Flags per seed: 71 to 71
- Average overlap between two seeds: 93% (shared flags divided by all flags from the two)

Column `seed_share` in `flagged.csv` gives this for each transaction. Trust a flag near 1 more than a low one.

## What set them apart

For each flagged transaction, each value was set to the middle value of the sample in turn. The main reason is the one that made the transaction look most ordinary again.

| Main reason | Flagged |
|---|---:|
| calls inside the transaction | 30 |
| signature length | 20 |
| L2 gas used | 11 |
| calldata length | 4 |
| sender's earlier transactions (nonce) | 3 |
| events written | 3 |

32 senders are behind the 71 flags. The one with the most has 25.

## By type

| Type | In sample | Flagged |
|---|---:|---:|
| DECLARE_V3 | 1 | 1 |
| DEPLOY_ACCOUNT_V3 | 3 | 1 |
| INVOKE_V3 | 3,531 | 69 |

## Ten highest scores

| Transaction | Score | Why |
|---|---:|---|
| [0x672d49cd...e1ee](https://voyager.online/tx/0x672d49cddeddbd91bab640becc1d33189b7c3d671a82de27ef487227fbce1ee) | 0.730 | calls inside the transaction 25 (middle value 1); signature length 5 (middle value 2) |
| [0xe454f676...3588](https://voyager.online/tx/0xe454f67666ee92354f926e9d9ca47ed47a60c6ed1948ff1d867442a7ed3588) | 0.698 | calls inside the transaction 9 (middle value 1); events written 56 (middle value 2) |
| [0x2deeed61...4919](https://voyager.online/tx/0x2deeed61f554cebc5297d104f78087458b83c20da1e172e92fafc2db3ee4919) | 0.695 | L2 gas used 95,276,690 (middle value 1,169,920); calldata length 285 (middle value 9) |
| [0x545c6d84...1383](https://voyager.online/tx/0x545c6d84493ae314fc4c94a2d9fb36691956435e8958e4d1cdc9710c71c1383) | 0.695 | L2 gas used 95,276,690 (middle value 1,169,920); calldata length 285 (middle value 9) |
| [0x583e42ef...740c](https://voyager.online/tx/0x583e42ef57270b7c4f1667a5085c7f41d5c25be17db84963f7091783eea740c) | 0.695 | L2 gas used 95,276,690 (middle value 1,169,920); calldata length 285 (middle value 9) |
| [0x93724b4b...c640](https://voyager.online/tx/0x93724b4b20d0c46097615aef515fc80d8128f7c7590afaf5a188395a39c640) | 0.682 | signature length 9 (middle value 2); sender's earlier transactions (nonce) 5 (middle value 188,958) |
| [0x6a712044...d04a](https://voyager.online/tx/0x6a712044635c5286dd5fbbea22fc8b9a1b7e3217ccc45e6be3d59a88592d04a) | 0.679 | signature length 5 (middle value 2); calls inside the transaction 6 (middle value 1) |
| [0x5fe42d60...15be](https://voyager.online/tx/0x5fe42d60dfeda6612ddb87263fb9960a477f3c5cd5d8236aee439e0946515be) | 0.676 | signature length 9 (middle value 2); calls inside the transaction 4 (middle value 1) |
| [0x49e9e408...7122](https://voyager.online/tx/0x49e9e4083aa89a49997c3c6e8af4587e3ec3c99039f44d16308ce98a9997122) | 0.673 | signature length 5 (middle value 2); calls inside the transaction 5 (middle value 1) |
| [0x577d85af...7f0a](https://voyager.online/tx/0x577d85af7b9069f648f48c9efcd749750b1a68d3540ce6ad998665850f27f0a) | 0.671 | signature length 4 (middle value 2); calldata length 194 (middle value 9) |

All flagged transactions are in [flagged.csv](flagged.csv).

Left out because every transaction had the same value: messages to Ethereum.
