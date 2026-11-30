#!/usr/bin/env python3
"""Register the Colony filings miner on the Telegraph Diamond (Ethereum Sepolia).

    python3 scripts/register_miner.py --dry     # free: simulate, print the id or revert
    python3 scripts/register_miner.py           # approve the bond, then register

The YAML URL is pinned to a commit, so the bytes behind it cannot change and the
on-chain hash stays true. The bond is test USDC at face value: $1 for the first intent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from eth_account import Account
from eth_abi import encode
from eth_utils import keccak

RPC = os.environ.get("RPC", "https://ethereum-sepolia-rpc.publicnode.com")
CHAIN_ID = 11155111
DIAMOND = "0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b"
USDC = "0xcc194e1a843B658526D0D5C431f670028582Ae17"
INTENTS = ["REGULATORY_FILING_MONITOR_GENERAL"]
MIN_PRICE_USDC = 10_000  # $0.01, the protocol floor


def rpc(method: str, params: list):
    req = urllib.request.Request(
        RPC,
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={"Content-Type": "application/json"},
    )
    out = json.loads(urllib.request.urlopen(req, timeout=40).read())
    if "error" in out:
        raise RuntimeError(out["error"].get("message", str(out["error"])))
    return out["result"]


def send(acct, to: str, data: str, gas: int = 3_000_000) -> str:
    nonce = int(rpc("eth_getTransactionCount", [acct.address, "pending"]), 16)
    base = int(rpc("eth_getBlockByNumber", ["latest", False])["baseFeePerGas"], 16)
    tx = {
        "to": to, "data": data, "value": 0, "gas": gas,
        "maxFeePerGas": base * 2 + 10**9, "maxPriorityFeePerGas": 10**9,
        "chainId": CHAIN_ID, "nonce": nonce, "type": 2,
    }
    signed = acct.sign_transaction(tx)
    raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction
    return rpc("eth_sendRawTransaction", ["0x" + raw.hex()])


def wait(tx: str) -> dict:
    for _ in range(80):
        receipt = rpc("eth_getTransactionReceipt", [tx])
        if receipt:
            return receipt
        time.sleep(3)
    raise RuntimeError(f"no receipt for {tx}")


def load_key() -> str:
    key = os.environ.get("TELEGRAPH_PRIVATE_KEY")
    if key:
        return key
    path = Path.home() / ".telegraph" / "wallet.json"
    data = json.loads(path.read_text())
    return data.get("private_key") or data.get("key") or data.get("privateKey")


def calldata(yaml_url: str, yaml_hash: bytes, fee: str, intents: list[str], update_id: int | None = None) -> str:
    if update_id is None:
        selector = keccak(text="registerMiner(string,bytes32,address,uint256,string[])")[:4]
        body = encode(["string", "bytes32", "address", "uint256", "string[]"],
                      [yaml_url, yaml_hash, fee, MIN_PRICE_USDC, intents])
    else:
        selector = keccak(text="updateMiner(uint256,string,bytes32,address,uint256,string[])")[:4]
        body = encode(["uint256", "string", "bytes32", "address", "uint256", "string[]"],
                      [update_id, yaml_url, yaml_hash, fee, MIN_PRICE_USDC, intents])
    return "0x" + selector.hex() + body.hex()


def approve_data(amount: int) -> str:
    selector = keccak(text="approve(address,uint256)")[:4]
    return "0x" + selector.hex() + encode(["address", "uint256"], [DIAMOND, amount]).hex()


def balance_of(token: str, who: str) -> int:
    data = "0x70a08231" + "0" * 24 + who[2:].lower()
    return int(rpc("eth_call", [{"to": token, "data": data}, "latest"]), 16)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="miner/colony-filings.yaml")
    ap.add_argument("--yaml-url", required=True, help="public URL of those exact bytes")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--bond-usdc", type=float, default=1.10)
    ap.add_argument("--update", type=int, default=None, help="re-point an existing registration id")
    args = ap.parse_args()

    raw = Path(args.yaml).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    acct = Account.from_key(load_key())
    fee_address = os.environ.get("FEE_ADDRESS", acct.address)

    print(f"miner      {acct.address}")
    print(f"yaml sha   {digest}")
    print(f"yaml url   {args.yaml_url}")
    print(f"usdc       {balance_of(USDC, acct.address) / 1e6:.6f}")
    print(f"eth        {int(rpc('eth_getBalance', [acct.address, 'latest']), 16) / 1e18:.4f}")

    data = calldata(args.yaml_url, bytes.fromhex(digest), fee_address, INTENTS, args.update)

    bond = int(args.bond_usdc * 1_000_000)
    if not args.dry and args.update is None:
        if balance_of(USDC, acct.address) < bond:
            print(f"not enough USDC: need {args.bond_usdc}")
            return 1
        print("approve    sending")
        receipt = wait(send(acct, USDC, approve_data(bond), gas=250_000))
        print(f"approve    status={receipt['status']} tx={receipt['transactionHash']}")

    try:
        simulated = rpc("eth_call", [{"from": acct.address, "to": DIAMOND, "data": data}, "latest"])
        print(f"dry run    registrationId would be {int(simulated, 16)}")
    except RuntimeError as exc:
        print(f"dry run    REVERT: {exc}")
        if args.dry:
            return 1
        raise

    if args.dry:
        return 0

    print("update     sending" if args.update else "register   sending")
    receipt = wait(send(acct, DIAMOND, data))
    print(f"register   status={receipt['status']} tx={receipt['transactionHash']}")
    for log in receipt.get("logs", []):
        print(f"  log  {log['address']}  topic0={log['topics'][0][:18]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
