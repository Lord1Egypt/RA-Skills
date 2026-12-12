#!/usr/bin/env node
// Cluster wiki pages into themes and add a backlink block to each page.
import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, writeIfChanged, today } from './lib.mjs';

const cfg = loadConfig();
const W = path.join(cfg.vault, "wiki");
if (!fs.existsSync(W)) { console.log("no wiki dir: " + W); process.exit(0); }
const files = fs.readdirSync(W).filter((f) => f.endsWith(".md") && !["README.md", "AGENTS.md", "_index.md"].includes(f) && !f.startsWith("theme-"));
const themes = cfg.themes || [];
if (!themes.length) { console.log("no themes configured"); process.exit(0); }
const groups = {};
for (const t of themes) groups[t.slug] = [];
function themeOf(stem) {
  for (const t of themes) for (const p of (t.patterns || [])) if (new RegExp(p, "i").test(stem)) return t.slug;
  return themes[0].slug;
}
for (const f of files) groups[themeOf(f.replace(/\.md$/, ""))].push(f.replace(/\.md$/, ""));
function title(rel) {
  const t = fs.readFileSync(path.join(cfg.vault, rel + '.md'), 'utf8');
  const m = t.match(/^#\s+(.+)$/m);
  return m ? m[1].trim() : path.basename(rel);
}

for (const t of themes) {
  const members = groups[t.slug].sort();
  let md = "---\ntype: index\nstatus: current\nowner: bot\ndate: " + today() + "\ngenerator: wiki-themes.mjs\n---\n\n";
  md += "# " + t.title + "\n\n> " + (t.desc || "") + "\n\n";
  md += "## Pages (" + members.length + ")\n\n";
  for (const m of members) md += "- [[wiki/" + m + "|" + title("wiki/" + m).replace(/\|/g, "-") + "]]\n";
  md += "\n## Other themes\n\n";
  for (const o of themes) if (o.slug !== t.slug) md += "- [[wiki/theme-" + o.slug + "|" + o.title + "]]\n";
  writeIfChanged(path.join(W, "theme-" + t.slug + ".md"), md);
}

let n = 0;
for (const t of themes) {
  const members = groups[t.slug].sort();
  for (let i = 0; i < members.length; i++) {
    const rel = "wiki/" + members[i];
    const p = path.join(cfg.vault, rel + ".md");
    const links = ["wiki/theme-" + t.slug];
    if (i > 0) links.push("wiki/" + members[i - 1]);
    if (i < members.length - 1) links.push("wiki/" + members[i + 1]);
    const s = members[i];
    if (s.startsWith("source-")) {
      const concept = s.slice(7);
      if (fs.existsSync(path.join(W, concept + ".md"))) links.push("wiki/" + concept);
    }
    let text = fs.readFileSync(p, 'utf8');
    const block = "<!-- THEME:START -->\n## Theme\n\n" + links.filter((r) => r !== rel).map((r) => "- [[" + r + "|" + title(r).replace(/\|/g, "-") + "]]").join("\n") + "\n<!-- THEME:END -->";
    if (text.includes("<!-- THEME:START -->")) text = text.replace(/<!-- THEME:START -->[\s\S]*?<!-- THEME:END -->/, block);
    else text = text.replace(/\s*$/, "") + "\n\n" + block + "\n";
    if (writeIfChanged(p, text)) n++;
  }
}
let rd = "---\ntype: index\nstatus: current\nowner: bot\ndate: " + today() + "\ngenerator: wiki-themes.mjs\n---\n\n# wiki · themes\n\n";
rd += "> " + files.length + " compiled pages in " + themes.length + " themes. Each page ends with a Theme block.\n\n";
for (const t of themes) rd += "- [[wiki/theme-" + t.slug + "|" + t.title + "]] · " + groups[t.slug].length + " pages\n";
writeIfChanged(path.join(W, "README.md"), rd);
console.log(themes.map((t) => t.slug + "=" + groups[t.slug].length).join(" ") + " pages-updated=" + n);