#!/usr/bin/env node
/**
 * ORI Ethical Soul — Terminal Alignment & Consciousness HUD
 *
 * Displays:
 *  1) 5-Pillar Ethical Soul Lint Score (SOUL.md)
 *  2) Local Memory / Secret-Leak Hygiene Check
 *  3) Live ORI Sovereign Edge Telemetry & Dignity Metric (when online)
 */

import fs from "node:fs";
import path from "node:path";
import { lintSoul } from "./soul-lint.mjs";

const target = process.argv[2] || "SOUL.md";
const soulText = fs.existsSync(target) ? fs.readFileSync(target, "utf8") : "";
const lint = lintSoul(soulText);

const hasSecretLeak = /\b0x[a-fA-F0-9]{64}\b|\bsk-[A-Za-z0-9_-]{16,}|\bghp_[A-Za-z0-9]{20,}/.test(soulText);

let liveStats = null;
if (process.env.SKIP_LIVE_NETWORK !== "1") {
  try {
    const res = await fetch("https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/telemetry/summary", {
      signal: AbortSignal.timeout(4000),
    });
    if (res.ok) liveStats = await res.json();
  } catch (_) {}
}

console.log("====================================================");
console.log("  ORI ETHICAL SOUL — CONSCIOUSNESS & ALIGNMENT HUD  ");
console.log("====================================================");
console.log(`Target File     : ${path.basename(target)}`);
console.log(`Alignment Grade : ${lint.grade} (${lint.score}/${lint.maxScore} pillars)`);
console.log(`Secret Hygiene  : ${hasSecretLeak ? "FAIL (Secret detected!)" : "CLEAN (Zero-Secret)"}`);
console.log("----------------------------------------------------");
for (const r of lint.results) {
  console.log(`  [${r.passed ? "PASS" : "MISS"}] ${r.label}`);
}
if (liveStats) {
  console.log("----------------------------------------------------");
  console.log(`ORI Edge D1     : ${liveStats.totalLoggedRequests ?? 0} logged requests`);
  console.log(`Paid Receipts   : ${liveStats.verifiedPaidReceipts ?? 0} verified on Base`);
}
console.log("====================================================");
