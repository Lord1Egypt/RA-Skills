// x402 client example (TypeScript)
// Install: npm install @x402/fetch @x402/evm viem
// Run with a funded Base wallet: PRIVATE_KEY=0x... npx tsx example.ts
import { wrapFetchWithPayment } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm";
import { privateKeyToAccount } from "viem/accounts";

const privateKey = process.env.PRIVATE_KEY as `0x${string}`;
if (!privateKey) throw new Error("Set PRIVATE_KEY to a funded Base wallet key");

const account = privateKeyToAccount(privateKey);
const fetchWithPayment = wrapFetchWithPayment(fetch, account, new ExactEvmScheme());

async function getJson(url: string) {
  const res = await fetchWithPayment(url);
  console.log(url, res.status, await res.text());
}

async function postJson(url: string, body: unknown) {
  const res = await fetchWithPayment(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  console.log(url, res.status, await res.text());
}

const USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";

await getJson(`https://evm-decoder-x402.arrheniusquark.workers.dev/token-audit?token=${USDC}`);
await getJson("https://abi-selector-x402.arrheniusquark.workers.dev/selector?selector=0xa9059cbb");
await getJson("https://base-price-quote-x402.arrheniusquark.workers.dev/eth-price");
await postJson("https://solidity-ai-audit-x402.arrheniusquark.workers.dev/audit", {
  code: "contract Vault { function withdraw() external { payable(msg.sender).transfer(address(this).balance); } }",
});
