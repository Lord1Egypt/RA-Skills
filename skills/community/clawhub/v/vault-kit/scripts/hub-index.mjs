#!/usr/bin/env node
// Build README indexes for large folders (one wikilink per page).
import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, walkMd, writeIfChanged, today } from './lib.mjs';

const cfg = loadConfig();
for (const hub of cfg.hubs || []) {
  const absDir = path.join(cfg.vault, hub.dir);
  if (!fs.existsSync(absDir)) { console.log("skip (missing) " + hub.dir); continue; }
  const pages = walkMd(absDir).filter((p) => !["README.md", "_index.md"].includes(path.basename(p)));
  const map = new Map();
  for (const abs of pages) {
    const relPath = path.relative(absDir, abs).split(path.sep).join('/').replace(/\.md$/, '');
    const key = (hub.groupBy === 'month' ? (relPath.match(/^\d{4}-\d{2}/) || ['Other'])[0] : (relPath.includes('/') ? relPath.split('/')[0] : 'Overview'));
    if (!map.has(key)) map.set(key, []);
    const text = fs.readFileSync(abs, "utf8");
    const m = text.match(/^#\s+(.+)$/m);
    map.get(key).push({ link: hub.dir + "/" + relPath, title: m ? m[1].trim() : path.basename(abs, ".md") });
  }
  let md = "---\ntype: index\nstatus: current\nowner: bot\ndate: " + today() + "\ngenerator: hub-index.mjs\n---\n\n";
  md += "# " + (hub.title || hub.dir) + "\n\n> " + (hub.intro || "") + "\n\n";
  for (const [k, arr] of [...map.entries()].sort()) {
    md += "## " + k + "\n\n";
    for (const p of arr.sort((a, b) => a.link.localeCompare(b.link))) md += "- [[" + p.link + "|" + p.title.replace(/\|/g, "-") + "]]\n";
    md += "\n";
  }
  const out = path.join(absDir, "README.md");
  writeIfChanged(out, md);
  console.log(hub.dir + " links=" + pages.length);
}