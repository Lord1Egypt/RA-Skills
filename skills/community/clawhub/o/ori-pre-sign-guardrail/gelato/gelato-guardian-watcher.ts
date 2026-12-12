/**
 * ORI Sovereign Garden — Serverless Mainnet Keeper (Gelato Web3 Function)
 *
 * Runs periodically on Gelato's decentralized keeper network (no monthly VPS/Akash
 * server needed; gas/execution funded only on-chain via Gelato 1Balance when
 * `canExec: true`).
 *
 * Flow:
 *   1) Reads Golem Autoimmune Firewall (#13) status on Base Mainnet for watched addresses
 *   2) Notifies the ORI Cloudflare Worker Edge (`/api/v1/agent/trust-check` or webhook)
 *   3) Optionally returns `canExec: true` with on-chain calldata if a guarded contract
 *      needs an automated on-chain state update.
 *
 * UserArgs (`userArgs`):
 *   - oriBaseUrl: "https://ori-sovereign-portal.chanathep-b.workers.dev"
 *   - watchedAddresses: comma-separated 0x addresses to monitor
 *   - registryAddress: (optional) on-chain contract to notify if a target turns unsafe
 */

import {
  Web3Function,
  type Web3FunctionContext,
} from "@gelatonetwork/web3-functions-sdk";
import { Contract, Interface } from "ethers";

const GOLEM_FIREWALL = "0xb5Af7f0FC9659B034361C5F5B940c3e8E617DD4F";
const GOLEM_ABI = ["function isSafe(address target) view returns (bool)"];
const REGISTRY_ABI = ["function flagUnsafeTarget(address target) external"];

Web3Function.onRun(async (context: Web3FunctionContext) => {
  const { userArgs, multiChainProvider, storage } = context;
  const provider = multiChainProvider.default();

  const oriBaseUrl = String(
    userArgs.oriBaseUrl || "https://ori-sovereign-portal.chanathep-b.workers.dev"
  ).replace(/\/$/, "");
  const rawAddresses = String(userArgs.watchedAddresses || "")
    .split(",")
    .map((s) => s.trim())
    .filter((s) => /^0x[a-fA-F0-9]{40}$/.test(s));

  if (rawAddresses.length === 0) {
    return { canExec: false, message: "No valid watchedAddresses configured." };
  }

  const firewall = new Contract(GOLEM_FIREWALL, GOLEM_ABI, provider);
  const flagged: string[] = [];

  for (const addr of rawAddresses) {
    const safe: boolean = await firewall.isSafe(addr);
    if (!safe) flagged.push(addr);

    // Sync check to ORI Cloudflare Worker (Free Tier edge)
    await fetch(`${oriBaseUrl}/api/v1/agent/trust-check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ targetAddress: addr }),
    }).catch(() => null);
  }

  await storage.set("lastCheckAt", new Date().toISOString());
  await storage.set("lastFlagged", JSON.stringify(flagged));

  const registryAddress = String(userArgs.registryAddress || "").trim();
  if (flagged.length > 0 && /^0x[a-fA-F0-9]{40}$/.test(registryAddress)) {
    const iface = new Interface(REGISTRY_ABI);
    return {
      canExec: true,
      callData: flagged.map((target) => ({
        to: registryAddress,
        data: iface.encodeFunctionData("flagUnsafeTarget", [target]),
      })),
    };
  }

  return {
    canExec: false,
    message: `Checked ${rawAddresses.length} target(s); flagged=${flagged.length}.`,
  };
});
