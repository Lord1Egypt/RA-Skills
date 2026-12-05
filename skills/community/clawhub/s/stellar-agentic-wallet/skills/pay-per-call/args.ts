/**
 * Command-line arguments for pay-per-call. Kept apart from run.ts, which
 * starts the payment flow on import, so the parser can be tested offline.
 */

import { MAX_AUTO_CEILING_USD } from "../../scripts/src/pay-per-call-policy.js";
import { takeSwitch, type SwitchValues } from "../../scripts/src/cli-switch.js";

export interface CmdArgs {
  url?: string;
  method: string;
  body?: string;
  json: boolean;
  yes: boolean;
  /** Session-only autopay ceiling. Payments ≤ this amount are signed without prompting. Not persisted. */
  maxAutoUsd?: number;
  receiptOut?: string;
  /** Force a 402 dialect when the server offers both. Default: prefer MPP. */
  dialect?: "mpp" | "x402";
  /** Expected 402 challenge fields. Any mismatch aborts before signing. */
  expectPayTo?: string;
  expectAsset?: string;
  expectAmountUsdc?: string;
  expectAmountTolerance?: number;
}

export function parseCmdArgs(rest: string[]): CmdArgs {
  const a: CmdArgs = { method: "GET", json: false, yes: false };
  const switches: SwitchValues = new Map();
  for (let i = 0; i < rest.length; i++) {
    const k = rest[i];
    const last = takeSwitch(rest, i, ["--yes", "-y"], switches);
    if (last !== undefined) {
      a.yes = switches.get("--yes")!;
      i = last;
      continue;
    }
    if (k === "--method") a.method = rest[++i];
    else if (k === "--body") a.body = rest[++i];
    else if (k === "--json") a.json = true;
    else if (k === "--max-auto") {
      const v = parseFloat(rest[++i]);
      if (!Number.isFinite(v) || v < 0) {
        console.error("--max-auto must be a non-negative number");
        process.exit(1);
      }
      if (v > MAX_AUTO_CEILING_USD) {
        console.error(
          `❌ --max-auto $${v.toFixed(2)} exceeds the hard cap of $${MAX_AUTO_CEILING_USD.toFixed(2)}.`,
        );
        console.error(
          "   Unattended signing is capped on purpose: a wide ceiling lets a",
        );
        console.error(
          "   compromised or misconfigured 402 server drain the wallet without",
        );
        console.error(
          "   a single prompt. Lower the value, or confirm each payment manually.",
        );
        process.exit(1);
      }
      a.maxAutoUsd = v;
    } else if (k === "--receipt-out") a.receiptOut = rest[++i];
    else if (k === "--dialect") {
      const v = rest[++i];
      if (v !== "mpp" && v !== "x402") {
        console.error(`--dialect must be "mpp" or "x402" (got ${v ?? "nothing"})`);
        process.exit(1);
      }
      a.dialect = v;
    }
    else if (k === "--expect-pay-to") a.expectPayTo = rest[++i];
    else if (k === "--expect-asset") a.expectAsset = rest[++i];
    else if (k === "--expect-amount") a.expectAmountUsdc = rest[++i];
    else if (k === "--expect-amount-tolerance") {
      const v = parseFloat(rest[++i]);
      if (!Number.isFinite(v) || v < 0 || v > 1) {
        console.error("--expect-amount-tolerance must be between 0 and 1");
        process.exit(1);
      }
      a.expectAmountTolerance = v;
    } else if (!k.startsWith("--") && !a.url) a.url = k;
  }
  return a;
}
