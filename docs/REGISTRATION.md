# Registration

The miner is registered on the Telegraph Diamond (Ethereum Sepolia). This file records
the exact transaction so anyone can check it without trusting this repo.

| Field | Value |
|---|---|
| registration id | `6263` (returned by the dry run and emitted on-chain) |
| transaction | `0x24b717680e54b6b55dbf716214f6f3b6f1e260593256f4643e17ee32111b4325` |
| status | success, 5 logs, bond settled in test USDC |
| miner address | `0xb2b73753BC5396f5EbB34b0ea099ABCCFc6F2147` |
| intents | `REGULATORY_FILING_MONITOR_GENERAL` |
| min price | 10000 (0.01 USDC) |
| yaml url | `https://raw.githubusercontent.com/atharhive/colony-filings-miner/260e532a7d32bcb30abcbc0fff157f16e3b3552e/miner/colony-filings.yaml` |
| yaml sha256 | `0cbcbe0dd19eae370d5d0cbf6550a7f60754f91c92ad21d798a23520b77b840c` |
| endpoint | `https://pierce-wide-proxy-zen.trycloudflare.com/filings` |
| bond | 1.00 USDC for the first intent, approved 1.10 |

## Node indexing

`GET /api/miners/6263` returned 404 for the first several minutes, and the intent's miner
list still showed 25 entries without `colony-filings`. Registration is on-chain and the
YAML is publicly reachable, so this is the node's indexer, not the spec. The known fix in
this situation is `updateMiner`, which re-points the registration and gives the indexer a
second look:

```
scripts/register_miner.py --update 6263 --yaml-url <same url>
```

## What it cost

- 1.00 USDC bond, refunded on deregistration
- gas for one approve plus one registration, from Sepolia ETH

## Gas lessons, learned the hard way

- `approve` on this token needs about 128k: 120k reverts.
- `registerMiner` needed more than 1.16M and succeeded with 3M. A 400k estimate reverts
  after consuming all of it, which looks like a bad calldata and is not.

Both numbers are now the defaults in `scripts/register_miner.py`.

## If the tunnel URL changes

The quick tunnel is bound to the process. If it restarts, the hostname changes and the
registration must be updated with `validateMiner`/`updateMiner`; the YAML has to be
re-committed with the new `base_url`, which changes its sha256. A named tunnel with a
stable hostname is the correct long-term answer.
