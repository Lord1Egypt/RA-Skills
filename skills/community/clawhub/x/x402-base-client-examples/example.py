"""x402 client example (Python).

Install: pip install x402 httpx eth-account
Run with a funded Base wallet: PRIVATE_KEY=0x... python example.py
"""
import asyncio
import os

from eth_account import Account
from x402.clients.httpx import x402HttpxClient

USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"


async def main() -> None:
    private_key = os.environ.get("PRIVATE_KEY")
    if not private_key:
        raise RuntimeError("Set PRIVATE_KEY to a funded Base wallet key")
    account = Account.from_key(private_key)

    async with x402HttpxClient(account=account) as client:
        for url in [
            f"https://evm-decoder-x402.arrheniusquark.workers.dev/token-audit?token={USDC}",
            "https://abi-selector-x402.arrheniusquark.workers.dev/selector?selector=0xa9059cbb",
            "https://base-price-quote-x402.arrheniusquark.workers.dev/eth-price",
        ]:
            response = await client.get(url)
            print(url, response.status_code, response.text)

        response = await client.post(
            "https://solidity-ai-audit-x402.arrheniusquark.workers.dev/audit",
            json={"code": "contract Vault { function withdraw() external { payable(msg.sender).transfer(address(this).balance); } }"},
        )
        print("audit", response.status_code, response.text)


if __name__ == "__main__":
    asyncio.run(main())
