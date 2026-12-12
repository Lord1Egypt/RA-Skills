import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

for (const rel of ["README.md", "SKILL.md", "SECURITY.md", "LICENSE"]) {
  assert.ok(fs.existsSync(path.join(root, rel)), `Missing required file: ${rel}`);
}

const skill = fs.readFileSync(path.join(root, "SKILL.md"), "utf8");
assert.match(skill, /Non-Custodial/i);
assert.match(skill, /Free Preview First/i);
assert.match(skill, /Fail-Closed/i);

const ORI_BASE = process.env.ORI_BASE_URL || "https://ori-sovereign-portal.chanathep-b.workers.dev";
if (process.env.SKIP_LIVE_NETWORK !== "1") {
  // Verify SoulPass eligibility preview works cleanly
  const res = await fetch(`${ORI_BASE}/api/v1/soulpass/certify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ erc8004Id: 1234477 }),
  });
  assert.equal(res.status, 200, "Expected HTTP 200 from SoulPass preview");
  const data = await res.json();
  assert.equal(data.eligible, true);
  assert.equal(data.verdict, "CERTIFIED_ELIGIBLE");
}

console.log("OK: ori-butler-skill ethical & live checks passed.");
