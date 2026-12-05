/**
 * add-trustline — add a USDC Classic trustline to this account.
 *
 * You need a Classic trustline to HOLD USDC on Stellar. SAC balances
 * (Soroban token contract) do NOT need a trustline — but if you want
 * to receive Classic USDC payments, swap on the DEX, or cash out, you do.
 *
 * Usage:
 *   ./node_modules/.bin/tsx skills/check-balance/add-trustline.ts [base flags]
 *
 * Base flags: --secret-file, --network, --horizon-url  (see cli-config.ts)
 *
 * On mainnet (pubnet) the command asks for confirmation before it signs and
 * submits, unless --yes is passed. Without a terminal and without --yes it
 * stops before signing. Testnet does not prompt.
 */

import * as readline from "node:readline/promises";

import {
  Asset,
  Horizon,
  Keypair,
  Networks,
  Operation,
  TransactionBuilder,
  BASE_FEE,
} from "@stellar/stellar-sdk";
import { parseBase, type BaseConfig } from "../../scripts/src/cli-config.js";
import { loadSecretFromBase } from "../../scripts/src/secret.js";
import { takeSwitch, type SwitchValues } from "../../scripts/src/cli-switch.js";

const USDC_ISSUERS: Record<string, string> = {
  testnet: "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5",
  pubnet: "GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN",
};

interface RunInputs {
  base: BaseConfig;
  secret: string;
  /**
   * Called on mainnet after the "already exists" check and before anything
   * is signed. Return false to stop. Callers that already asked the user
   * (onboard) leave it unset.
   */
  confirmMainnet?: () => Promise<boolean>;
}

/** Parse --yes / -y from the arguments left over after the base flags. */
export function parseYes(rest: string[]): boolean {
  const switches: SwitchValues = new Map();
  for (let i = 0; i < rest.length; i++) {
    const last = takeSwitch(rest, i, ["--yes", "-y"], switches);
    if (last === undefined) throw new Error(`Unknown argument: ${rest[i]}`);
    i = last;
  }
  return switches.get("--yes") ?? false;
}

/**
 * Mainnet gate for the CLI: --yes approves, a terminal is asked, and a
 * non-interactive run without --yes is refused before any signing.
 */
export async function confirmMainnetTrustline(
  yes: boolean,
  isTTY: boolean,
  ask: (prompt: string) => Promise<string>,
): Promise<boolean> {
  if (yes) return true;
  if (!isTTY) {
    console.error(
      "Adding a mainnet trustline signs and submits a transaction (fee about 100 stroops, locks 0.5 XLM reserve). " +
        "Not running on a terminal, so it cannot be confirmed here. Re-run with --yes once the user has approved.",
    );
    return false;
  }
  const ans = await ask(
    "Add USDC trustline on mainnet? Signs and submits a transaction, locks 0.5 XLM reserve. (yes/no) ",
  );
  return ans.trim().toLowerCase() === "yes";
}

/**
 * Add a USDC Classic trustline. Exported so callers (e.g. onboard)
 * can invoke this in-process instead of spawning a child tsx call.
 * The CLI entry point at the bottom of this file wraps the same
 * function for direct `./node_modules/.bin/tsx add-trustline.ts` invocations.
 */
export async function runAddTrustline(inputs: RunInputs): Promise<void> {
  const { base, secret } = inputs;
  const passphrase =
    base.network === "pubnet" ? Networks.PUBLIC : Networks.TESTNET;
  const keypair = Keypair.fromSecret(secret);
  const pubkey = keypair.publicKey();
  const horizon = new Horizon.Server(base.horizonUrl);

  const issuer = USDC_ISSUERS[base.network];
  const usdc = new Asset("USDC", issuer);

  const account = await horizon.loadAccount(pubkey);

  const already = account.balances.some(
    (b) =>
      "asset_code" in b &&
      b.asset_code === "USDC" &&
      b.asset_issuer === issuer,
  );
  if (already) {
    console.log(`Trustline to USDC (${base.network}) already exists.`);
    console.log(`  Issuer: ${issuer}`);
    return;
  }

  if (base.network === "pubnet" && inputs.confirmMainnet) {
    if (!(await inputs.confirmMainnet())) {
      console.error("Trustline not added. Nothing was signed.");
      process.exitCode = 1;
      return;
    }
  }

  console.log(`Adding USDC trustline on ${base.network}...`);
  console.log(`  Account: ${pubkey}`);
  console.log(`  Issuer:  ${issuer}`);

  const tx = new TransactionBuilder(account, {
    fee: BASE_FEE,
    networkPassphrase: passphrase,
  })
    .addOperation(Operation.changeTrust({ asset: usdc }))
    .setTimeout(60)
    .build();

  tx.sign(keypair);
  const result = await horizon.submitTransaction(tx);

  console.log("");
  console.log(`✅ Trustline added`);
  console.log(`   Tx hash: ${result.hash}`);
  console.log(
    `   View:    https://stellar.expert/explorer/${base.network === "pubnet" ? "public" : "testnet"}/tx/${result.hash}`,
  );
  console.log("");
  console.log("Minimum balance increased by 0.5 XLM (one new subentry).");
}

async function main() {
  // Arguments are checked before the key is loaded.
  const { base, rest } = parseBase(process.argv.slice(2));
  const yes = parseYes(rest);
  const secret = loadSecretFromBase(base);
  await runAddTrustline({
    base,
    secret,
    confirmMainnet: () =>
      confirmMainnetTrustline(yes, Boolean(process.stdin.isTTY), async (prompt) => {
        const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
        const ans = await rl.question(prompt);
        rl.close();
        return ans;
      }),
  });
}

// Run as CLI only when invoked directly (not when imported by
// another skill such as onboard).
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch((err) => {
    if (err?.response?.data) {
      console.error("Horizon error:", JSON.stringify(err.response.data, null, 2));
    } else {
      console.error(err);
    }
    process.exit(1);
  });
}
