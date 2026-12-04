# Registration

The miner is registered on the Telegraph Diamond (Ethereum Sepolia) and **approved**.

## Live registration

| Field | Value |
|---|---|
| registration id | `6299` — `activation_status: active` |
| validation | `state: approved`, basis `graded`, asked 5, answered 5, graded 3, **passed 3**, `routable: true` |
| miner address | `0xb2b73753BC5396f5EbB34b0ea099ABCCFc6F2147` |
| slug | `colony-filings` |
| intents | `REGULATORY_FILING_MONITOR_GENERAL` |
| min price | 10000 (0.01 USDC) |
| rank on the intent | **2 of 25** at check time |
| endpoint | `https://pierce-wide-proxy-zen.trycloudflare.com/filings` |
| yaml url | `https://raw.githubusercontent.com/atharhive/colony-filings-miner/aec2e46a014c479b9353d1797e9bc97905bfeb23/miner/colony-filings.yaml` |
| yaml sha256 | `9ddcc6e33b3ae4c7d8d43a6e80ed96b1e5c590a1e70771741b83c008d04581da` |
| bond | 1.00 USDC for the first intent, refunded on deregistration |

## The three attempts

| id | outcome | why |
|---|---|---|
| 6263 | deregistered | replaced by an `updateMiner` |
| 6264 | **rejected** | answered 5 of 5, but 1 of 4 graded answers scored halfway; needs 3 |
| 6299 | **approved** | 3 of 3 graded passed |

The rejection was useful. The node's own validation asked in period shapes the parser did
not support (`November 2026`, `Q3 2023`, `2026-10-21`), and graded against the Federal
Register universe rather than an issuer's SEC filing index. Both were fixed, and the retry
was free: an update that keeps the same intents takes only what the bond is short of.

## Proof it serves a paid request

A payer bought an answer from `6299` on 4 December 2026:

- `filing_count: 41` for Apple Inc. / last 12 months, $0.01
- receipt `0xefd4d2c47b550bc3fc4773e6bb63eff53f67b24657bcef7d3fd20ee80d9bdca2`
- signal `0x2544cb4541fb5c9df004daca01747148816f6b19f0177a01a76864f38fa44fee`

Colony records the same ask at `evidence/miner-paid-ask-20261204.md` in the app repo.

## What it cost

- 1.00 USDC bond, refunded on deregistration
- gas for one approve plus one register, from Sepolia ETH; retries that keep the same
  intents take nothing

## Gas lessons, learned the hard way

- `approve` on this token needs about 128k: 120k reverts.
- `registerMiner` needed more than 1.16M and succeeded with 3M. A 400k estimate reverts
  after consuming all of it, which looks like bad calldata and is not.

Both numbers are the defaults in `scripts/register_miner.py`.

## If the tunnel URL changes

The quick tunnel is bound to the process. If it restarts, the hostname changes, the YAML
must be re-committed with the new `base_url` (changing its sha256), and the registration
updated with `updateMiner`. A named tunnel with a stable hostname is the correct long-term
answer; the trycloudflare URL is the one that fits before judging.
