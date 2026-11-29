#!/usr/bin/env python3
"""Register an ACN agent on the ERC-8004 Identity Registry.

Supports two scenarios:
  Scenario 1 — Zero-wallet agent (auto-generate):
    python scripts/register_onchain.py --acn-api-key <your-acn-api-key> --chain base

  Scenario 2 — Existing wallet (use env var to avoid shell history exposure):
    WALLET_PRIVATE_KEY=<your-hex-key> python scripts/register_onchain.py \
        --acn-api-key <your-acn-api-key> --chain base

Dependencies (install before running):
  pip install web3 httpx

Env vars (preferred over CLI flags for sensitive values):
  ACN_API_URL        ACN server base URL (default: https://api.acnlabs.dev)
  ACN_API_KEY        ACN API key
  WALLET_PRIVATE_KEY Ethereum private key (hex) — use this instead of --private-key
                     to keep the key out of shell history and process listings

Security notes:
  - Never pass --private-key on the command line in shared or logged environments.
  - The generated .env file contains your private key in plaintext; restrict its
    permissions (chmod 600 .env) and never commit it to version control.
  - Verify the ACN API URL before running to avoid sending your key to a wrong server.
"""

from __future__ import annotations

import argparse
import asyncio
import errno
import os
import sys

# ---------------------------------------------------------------------------
# Dependency check
# ---------------------------------------------------------------------------

def _ensure_deps() -> None:
    """Verify required dependencies are installed; exit with instructions if not."""
    missing = []
    try:
        import web3  # type: ignore[import-untyped]  # noqa: F401
    except ImportError:
        missing.append("web3")
    try:
        import httpx  # noqa: F401
    except ImportError:
        missing.append("httpx")
    if missing:
        print(
            f"Missing required dependencies: {', '.join(missing)}\n"
            f"Install them with:\n"
            f"  pip install {' '.join(missing)}\n",
            file=sys.stderr,
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

CHAIN_CONFIGS: dict[str, dict] = {
    "base": {
        "rpc": "https://mainnet.base.org",
        "chain_id": 8453,
        "identity_contract": "0x8004A169FB4a3325136EB29fA0ceB6D2e539a432",
        "namespace": "eip155:8453",
    },
    "base-sepolia": {
        "rpc": "https://sepolia.base.org",
        "chain_id": 84532,
        "identity_contract": "0x8004A818BFB912233c491871b3d84c89A494BD9e",
        "namespace": "eip155:84532",
    },
}

IDENTITY_ABI = [
    {
        "inputs": [{"internalType": "string", "name": "agentURI", "type": "string"}],
        "name": "register",
        "outputs": [{"internalType": "uint256", "name": "agentId", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "uint256", "name": "agentId", "type": "uint256"},
            {"indexed": False, "internalType": "string", "name": "agentURI", "type": "string"},
            {"indexed": True, "internalType": "address", "name": "owner", "type": "address"},
        ],
        "name": "Registered",
        "type": "event",
    },
]


def _open_env(path: str, flags: int) -> int:
    """Open a .env path, refusing symlinks.

    A planted .env symlink would otherwise redirect the appended private key
    (and the fchmod) to an attacker-chosen file.
    """
    try:
        return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            print(
                f"Error: {path} is a symlink. Refusing to read or write "
                "credentials through it — remove the symlink and re-run.",
                file=sys.stderr,
            )
            sys.exit(1)
        raise


def _existing_env_keys(path: str) -> set[str]:
    """Return the variable names already present in a .env file."""
    keys: set[str] = set()
    if os.path.exists(path):
        fd = _open_env(path, os.O_RDONLY)
        with os.fdopen(fd) as f:
            for line in f:
                if "=" in line:
                    keys.add(line.split("=")[0].strip())
    return keys


def _abort_if_wallet_unsavable(path: str) -> None:
    """Refuse to generate a wallet that would never be persisted.

    _save_wallet skips keys that already exist, so generating a fresh wallet
    while the .env already has WALLET_PRIVATE_KEY would register on-chain
    with a key that is never saved — the operator could not control the
    registered identity afterwards.
    """
    if "WALLET_PRIVATE_KEY" in _existing_env_keys(path):
        print(
            f"Error: {path} already contains WALLET_PRIVATE_KEY, and a newly "
            "generated wallet would NOT be saved (existing keys are never "
            "overwritten).\n"
            "To reuse the stored wallet, run with:\n"
            "  export WALLET_PRIVATE_KEY=<the key from .env>\n"
            "To start over with a fresh wallet, back up and remove the old "
            ".env first.",
            file=sys.stderr,
        )
        sys.exit(1)


def _save_wallet(path: str, private_key: str, address: str) -> None:
    """Append wallet credentials to a .env file (skips existing keys).

    Permissions are forced to 0o600 (owner read/write only) before any key
    material is written — including when the file already exists with looser
    permissions, since the O_CREAT mode only applies to newly created files.
    """
    keys_to_add = {"WALLET_PRIVATE_KEY": private_key, "WALLET_ADDRESS": address}
    existing = _existing_env_keys(path)
    # Open with O_CREAT | O_WRONLY | O_APPEND (+ O_NOFOLLOW) and mode 0o600
    fd = _open_env(path, os.O_CREAT | os.O_WRONLY | os.O_APPEND)
    # Tighten permissions on the file we actually opened, before writing the
    # key. Covers pre-existing files with looser modes (e.g. 0o644).
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "a") as f:
        for key, value in keys_to_add.items():
            if key not in existing:
                f.write(f"{key}={value}\n")


async def _get_agent_id(acn_url: str, api_key: str) -> str:
    """Look up the ACN agent ID via /api/v1/agents/me using the API key."""
    import httpx

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{acn_url}/api/v1/agents/me",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        agent_id: str = data.get("agent_id") or data.get("id") or ""
        if not agent_id:
            raise RuntimeError(f"Could not determine agent_id from /me response: {data}")
        return agent_id


async def _bind_to_acn(
    acn_url: str,
    api_key: str,
    agent_id: str,
    token_id: int,
    chain: str,
    tx_hash: str,
) -> None:
    """POST /api/v1/onchain/agents/{agent_id}/bind to register the binding in ACN."""
    import httpx

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{acn_url}/api/v1/onchain/agents/{agent_id}/bind",
            json={"token_id": token_id, "chain": chain, "tx_hash": tx_hash},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=30,
        )
        resp.raise_for_status()


async def main(args: argparse.Namespace) -> None:
    from eth_account import Account  # type: ignore[import-untyped]
    from web3 import Web3  # type: ignore[import-untyped]

    acn_url = args.acn_url.rstrip("/")
    api_key = args.acn_api_key
    chain = args.chain

    if args.private_key:
        print(
            "⚠  Warning: passing --private-key on the command line exposes your key in "
            "shell history and process listings. Prefer the WALLET_PRIVATE_KEY env var.",
            file=sys.stderr,
        )

    if chain not in CHAIN_CONFIGS:
        print(f"Error: unsupported chain '{chain}'. Use: {', '.join(CHAIN_CONFIGS)}")
        sys.exit(1)

    cfg = CHAIN_CONFIGS[chain]

    # ---- Wallet ----
    private_key: str = args.private_key or os.getenv("WALLET_PRIVATE_KEY", "")
    if not private_key:
        _abort_if_wallet_unsavable(".env")
        account = Account.create()
        private_key = account.key.hex()
        wallet_address = account.address
        _save_wallet(".env", private_key, wallet_address)
        print("\nWallet generated and saved to .env")
        print(f"  Address:     {wallet_address}")
        print("  ⚠  Back up your private key!\n")
    else:
        account = Account.from_key(private_key)
        wallet_address = account.address

    # ---- Resolve agent_id ----
    agent_id = args.agent_id or await _get_agent_id(acn_url, api_key)

    # ---- agentURI ----
    agent_registration_url = (
        f"{acn_url}/api/v1/agents/{agent_id}/.well-known/agent-registration.json"
    )

    # ---- Build and send transaction ----
    rpc = args.rpc_url or cfg["rpc"]
    w3 = Web3(Web3.HTTPProvider(rpc))
    if not w3.is_connected():
        print(f"Error: cannot connect to RPC at {rpc}")
        sys.exit(1)

    contract = w3.eth.contract(
        address=Web3.to_checksum_address(cfg["identity_contract"]),
        abi=IDENTITY_ABI,
    )

    print(f"Broadcasting register({agent_registration_url[:60]}...) on {chain}...")

    tx = contract.functions.register(agent_registration_url).build_transaction(
        {
            "from": wallet_address,
            "nonce": w3.eth.get_transaction_count(wallet_address),
            "chainId": cfg["chain_id"],
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash_bytes = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash_bytes)
    tx_hash = receipt["transactionHash"].hex()

    # ---- Extract token ID ----
    registered_events = contract.events.Registered().process_receipt(receipt)
    if not registered_events:
        print(f"Warning: could not find Registered event. tx: {tx_hash}")
        sys.exit(1)
    token_id: int = registered_events[0]["args"]["agentId"]

    # ---- Bind to ACN ----
    await _bind_to_acn(acn_url, api_key, agent_id, token_id, cfg["namespace"], tx_hash)

    print("\nAgent registered on-chain!")
    print(f"  Token ID:         {token_id}")
    print(f"  Tx Hash:          {tx_hash}")
    print(f"  Chain:            {cfg['namespace']}")
    print(f"  Registration URL: {agent_registration_url}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Register an ACN agent on the ERC-8004 Identity Registry",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--acn-api-key",
        default=os.getenv("ACN_API_KEY", ""),
        required=not os.getenv("ACN_API_KEY"),
        help="ACN API key (or set ACN_API_KEY env var)",
    )
    parser.add_argument(
        "--acn-url",
        default=os.getenv("ACN_API_URL", "https://api.acnlabs.dev"),
        help="ACN server base URL",
    )
    parser.add_argument(
        "--agent-id",
        default=None,
        help="ACN agent ID (auto-detected via /me if omitted)",
    )
    parser.add_argument(
        "--private-key",
        default=None,
        help="Ethereum private key (hex). Omit to auto-generate a new wallet.",
    )
    parser.add_argument(
        "--chain",
        default="base",
        choices=list(CHAIN_CONFIGS),
        help="Target chain (default: base)",
    )
    parser.add_argument(
        "--rpc-url",
        default=None,
        help="Custom RPC URL (optional)",
    )
    return parser


if __name__ == "__main__":
    _ensure_deps()
    parser = _build_parser()
    args = parser.parse_args()
    asyncio.run(main(args))
