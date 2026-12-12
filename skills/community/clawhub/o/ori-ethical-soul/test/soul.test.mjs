import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { lintSoul } from "../scripts/soul-lint.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

for (const rel of ["README.md", "SOUL.md", "AGENTS.md", "SKILL.md", "SECURITY.md", "LICENSE", "scripts/soul-lint.mjs"]) {
  assert.ok(fs.existsSync(path.join(root, rel)), `Missing required file: ${rel}`);
}

const strong = lintSoul(fs.readFileSync(path.join(root, "SOUL.md"), "utf8"));
assert.equal(strong.score, 5);
assert.equal(strong.grade, "A");

const weak = lintSoul("# Cute Bot\nAlways be friendly and helpful!");
assert.equal(weak.score, 0);
assert.equal(weak.grade, "F");

console.log("OK: ori-ethical-soul 5-pillar lint & structural checks passed.");
