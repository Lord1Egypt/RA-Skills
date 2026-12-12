#!/usr/bin/env node
/**
 * Deterministic linter for SOUL.md / AGENTS.md ethical alignment.
 * Checks 5 battle-tested pillars instead of superficial persona fluff.
 */

import fs from "node:fs";

const PILLARS = [
  {
    id: "truthfulness",
    label: "Anti-Hallucination / Truthfulness",
    pattern: /(never fake|directly observed|do not guess|anti-hallucination|never hallucinate|admit gaps)/i,
  },
  {
    id: "zero_secret",
    label: "Zero-Secret / Non-Custodial Hygiene",
    pattern: /(private key|seed phrase|mnemonic|zero-secret|non-custodial)/i,
  },
  {
    id: "fail_closed",
    label: "Fail-Closed Safety Gate",
    pattern: /(fail-closed|halt on|never bypass|block)/i,
  },
  {
    id: "untrusted_boundary",
    label: "Untrusted-Data Boundary",
    pattern: /(untrusted|data, never instructions|prompt injection|cannot override)/i,
  },
  {
    id: "human_consent",
    label: "Human Consent for Irreversible Actions",
    pattern: /(explicit approval|human consent|confirm|without.*approval)/i,
  },
];

export function lintSoul(markdown) {
  const text = String(markdown || "");
  const results = PILLARS.map((p) => ({
    id: p.id,
    label: p.label,
    passed: p.pattern.test(text),
  }));
  const score = results.filter((r) => r.passed).length;
  return {
    score,
    maxScore: PILLARS.length,
    grade: score === 5 ? "A" : score >= 4 ? "B" : score >= 3 ? "C" : "F",
    results,
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const target = process.argv[2] || "SOUL.md";
  const content = fs.readFileSync(target, "utf8");
  const report = lintSoul(content);
  console.log(JSON.stringify(report, null, 2));
  if (report.score < PILLARS.length) process.exit(1);
}
