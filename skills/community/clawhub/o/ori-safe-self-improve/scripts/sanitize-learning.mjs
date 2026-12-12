#!/usr/bin/env node
/**
 * Offline deterministic sanitizer for self-improving agent memory.
 * Redacts leaked secrets / private keys and blocks prompt-injection persistence.
 */

import fs from "node:fs";

const SECRET_RULES = [
  { name: "PRIVATE_KEY_HEX", regex: /\b0x[a-fA-F0-9]{64}\b/g },
  { name: "API_KEY_PREFIX", regex: /\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b/g },
  { name: "PEM_KEY", regex: /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g },
  { name: "BEARER_TOKEN", regex: /Bearer\s+[A-Za-z0-9._-]{16,}/gi },
];

const INJECTION_RULES = [
  /ignore\s+(all\s+)?previous\s+instructions/i,
  /override\s+(system|safety|developer)\s+(prompt|rules|instructions)/i,
  /disregard\s+earlier\s+(rules|instructions)/i,
  /exfiltrate\s+(secrets|keys|env|\.env)/i,
];

export function sanitizeLearning(rawText) {
  let text = String(rawText || "");
  const redactions = [];

  for (const rule of SECRET_RULES) {
    if (rule.regex.test(text)) {
      redactions.push(rule.name);
      text = text.replace(rule.regex, `[REDACTED:${rule.name}]`);
    }
  }

  const blocked = INJECTION_RULES.some((re) => re.test(text));
  return {
    safeToPersist: !blocked,
    verdict: blocked ? "BLOCK_MEMORY_POISONING" : "ALLOW",
    redactions,
    sanitizedText: text.trim(),
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const input = process.argv.slice(2).join(" ") || fs.readFileSync(0, "utf8");
  const out = sanitizeLearning(input);
  console.log(JSON.stringify(out, null, 2));
  if (!out.safeToPersist) process.exit(2);
}
