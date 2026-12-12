#!/usr/bin/env node
// Find raw sources that have not been compiled into the wiki yet.
// Four checks: explicit marker, explicit wikilink, filename token overlap, manual allowlist.
import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, walkMd, writeIfChanged, today } from './lib.mjs';

const cfg = loadConfig();
const RAW = path.join(cfg.vault, cfg.rawDir);
if (!fs.existsSync(RAW)) { console.log("no raw dir: " + RAW); process.exit(0); }
const STOP = new Set(["video","videos","github","tools","tool","agent","agents","ai","the","and","with","from","open","source","app","apps","index","readme","session"]);
const manual = new Set(cfg.ingestManualCovered || []);

function tokens(s) {
  return s.toLowerCase().replace(/\.[a-z]+$/, '').replace(/^\d{4}-\d{2}-\d{2}-/, '').split(/[^a-z0-9]+/).filter((t) => t.length >= 4 && !STOP.has(t));
}
const raw = fs.readdirSync(RAW).filter((f) => f.endsWith(".md") && f !== "README.md");
const pages = walkMd(cfg.vault, { excludeDirs: cfg.excludeDirs });
const pageText = pages.map((p) => fs.readFileSync(p, "utf8")).join("\n");
const pageNames = pages.map((p) => ({ p, t: new Set(tokens(path.basename(p, ".md"))) }));

function covered(f) {
  const text = fs.readFileSync(path.join(RAW, f), "utf8");
  if (/compiled|ingested|已编译/i.test(text)) return true;
  for (const m of text.matchAll(/\[\[([^\]|#]+)/g)) {
    const t = m[1].trim().replace(/^\.\.\//, '');
    if (fs.existsSync(path.join(cfg.vault, t + '.md'))) return true;
    if (fs.existsSync(path.join(cfg.vault, 'wiki', path.basename(t) + '.md'))) return true;
  }
  if (pageText.includes(f)) return true;
  const rt = tokens(f);
  for (const w of pageNames) {
    let common = 0;
    for (const t of rt) if (w.t.has(t)) common++;
    if (common >= 2) return true;
    if (rt.some((t) => t.length >= 6 && w.t.has(t))) return true;
  }
  return false;
}

const pending = raw.filter((f) => !manual.has(f) && !covered(f));
const day = today();
let md = "---\ntype: note\nstatus: draft\nowner: bot\ndate: " + day + "\ngenerator: ingest-queue.mjs\ntags: [maintenance, ingest]\n---\n\n";
md += "# Ingest queue · " + day + "\n\n";
md += "> " + raw.length + " raw sources; **" + pending.length + "** not compiled after four checks.\n\n";
for (const f of pending.sort()) md += "- `" + cfg.rawDir + "/" + f + "`\n";
const out = path.join(cfg.vault, cfg.maintenanceDir, "ingest-queue-" + day + ".md");
writeIfChanged(out, md);
console.log("raw=" + raw.length + " pending=" + pending.length + " report=" + out);
for (const f of pending) console.log("  " + f);