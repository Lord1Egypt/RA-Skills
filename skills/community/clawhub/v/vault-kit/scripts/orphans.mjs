#!/usr/bin/env node
// List pages with no inbound [[wikilinks]]. Links in Home/README/_index count.
import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, walkMd, writeIfChanged, rel, today } from './lib.mjs';

const cfg = loadConfig();
const EXCLUDE_FILES = new Set(["Home.md", "AGENTS.md", "README.md", "_index.md"]);
const all = walkMd(cfg.vault, { excludeDirs: cfg.excludeDirs });
const candidates = all.filter((f) => !EXCLUDE_FILES.has(path.basename(f)));
const incoming = new Set();
for (const abs of all) {
  const text = fs.readFileSync(abs, 'utf8');
  for (const m of text.matchAll(/\[\[([^\]]+)\]\]/g)) {
    let t = m[1].split('|')[0].split('#')[0].trim().replace(/\.md$/i, '');
    if (t) incoming.add(t.replace(/\\/g, "/"));
  }
}
function linked(relPath) {
  const n = relPath.replace(/\.md$/i, '');
  const base = n.split('/').pop();
  for (const t of incoming) if (t === n || t === base || t.endsWith("/" + base)) return true;
  return false;
}
const orphans = candidates.map((abs) => rel(cfg.vault, abs)).filter((r) => !linked(r));
const byDir = new Map();
for (const r of orphans) {
  const top = r.split('/')[0];
  byDir.set(top, (byDir.get(top) || 0) + 1);
}
const day = today();
let md = "---\ntype: note\nstatus: draft\nowner: bot\ndate: " + day + "\ngenerator: orphans.mjs\ntags: [maintenance, index]\n---\n\n";
md += "# Orphan report · " + day + "\n\n";
md += "> Pages with no inbound wikilinks. Paths are code-formatted so this report does not create links.\n\n";
md += "Total: " + candidates.length + " pages; orphans: **" + orphans.length + "** (" + (orphans.length / Math.max(1, candidates.length) * 100).toFixed(1) + "%).\n\n";
md += "| Folder | Orphans |\n|---|---:|\n";
for (const [d, n] of [...byDir.entries()].sort((a, b) => b[1] - a[1])) md += "| " + d + " | " + n + " |\n";
md += "\n## List\n\n";
for (const r of orphans.sort()) md += "- `" + r + "`\n";
const out = path.join(cfg.vault, cfg.maintenanceDir, "orphans-" + day + ".md");
writeIfChanged(out, md);
console.log("report " + rel(cfg.vault, out) + " total=" + candidates.length + " orphans=" + orphans.length);