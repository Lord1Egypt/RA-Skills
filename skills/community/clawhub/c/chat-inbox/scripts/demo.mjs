#!/usr/bin/env node
// Build a throwaway vault, run the pipeline, print what was generated.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = fs.mkdtempSync(path.join(os.tmpdir(), "llm-wiki-vault-demo-"));
const vault = path.join(root, "vault");
const capture = path.join(root, "capture");
const w = (p, s) => { fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, s, "utf8"); };

w(path.join(vault, "Home.md"), "# Home\n\n- [[10 Work/Work|Work]]\n- [[20 Projects/Alpha|Alpha]]\n- [[30 Notes/Welcome|Welcome]]\n- [[wiki/llm-wiki|LLM wiki]]\n");
w(path.join(vault, "AGENTS.md"), "# Rules\n\n- frontmatter on every page\n- draft is never promoted automatically\n");
w(path.join(vault, "10 Work", "README.md"), "# Work\n\n- [[10 Work/Work]]\n");
w(path.join(vault, "10 Work", "Work.md"), "---\ntype: note\nstatus: current\nowner: me\ndate: 2026-01-02\nupdated: 2026-01-02\ntags: [work]\nrelated:\n  - \"[[10 Work/README]]\"\n---\n\n# Work\n\nCurrent client work and follow-ups.\n");
w(path.join(vault, "10 Work", "Client-A.md"), "# Client A\n\nNo inbound link yet. This page should show up as an orphan.\n");
w(path.join(vault, "20 Projects", "Alpha.md"), "---\ntype: spec\nstatus: draft\nowner: me\ndate: 2026-01-03\nupdated: 2026-01-03\ntags: [project]\n---\n\n# Alpha\n\nA small CLI that ships this month.\n");
w(path.join(vault, "30 Notes", "Welcome.md"), "# Welcome\n\nStart here.\n");
w(path.join(vault, "raw", "2026-01-05-example-source.md"), "---\ntype: research\nstatus: draft\nowner: me\ndate: 2026-01-05\ntags: [example]\n---\n\n# Example source\n\nOriginal material that has not been compiled yet.\n");
w(path.join(vault, "raw", "2026-01-04-compiled-source.md"), "---\ntype: research\nstatus: draft\nowner: me\ndate: 2026-01-04\ntags: [example]\n---\n\n# Compiled source\n\nCompiled to [[wiki/source-compiled-source]].\n");
w(path.join(vault, "wiki", "llm-wiki.md"), "# LLM wiki\n\nA vault where raw sources are compiled into reusable pages.\n");
w(path.join(vault, "wiki", "source-compiled-source.md"), "# source-compiled-source\n\nCompiled example.\n");

const rows = [
  { ts: "2026-01-05T09:12:00+08:00", channel: "demo", messageId: "m1", content: "w: client invoice is late" },
  { ts: "2026-01-05T09:20:00+08:00", channel: "demo", messageId: "m2", content: "t: tomorrow remind me to pay the bill" },
  { ts: "2026-01-05T18:02:00+08:00", channel: "demo", messageId: "m3", content: "l: dinner with family" },
  { ts: "2026-01-05T21:30:00+08:00", channel: "demo", messageId: "m4", content: "i: what if we launch a CLI" },
  { ts: "2026-01-06T08:40:00+08:00", channel: "demo", messageId: "m5", content: "launch roadmap for Alpha" },
  { ts: "2026-01-06T08:41:00+08:00", channel: "demo", messageId: "m6", content: "ok" },
  { ts: "2026-01-06T09:10:00+08:00", channel: "telegram", messageId: "t1", content: "w: telegram client call at 3pm" }
];
for (const ch of ["demo", "telegram"]) {
  for (const day of ["2026-01-05", "2026-01-06"]) {
    const rs = rows.filter((r) => r.channel === ch && r.ts.startsWith(day));
    if (rs.length) w(path.join(capture, ch, "raw-" + day + ".jsonl"), rs.map((r) => JSON.stringify(r)).join("\n") + "\n");
  }
}

const cfg = {
  vault, locale: "en", owner: "me",
  indexDirs: [{ dir: "10 Work", depth: 1 }, { dir: "20 Projects", depth: 1 }],
  excludeDirs: [".obsidian", ".git", "90 Templates", "00 Inbox"],
  rawDir: "raw", maintenanceDir: "00 Inbox/Maintenance",
  hubs: [{ dir: "raw", groupBy: "month", title: "Raw sources", intro: "Original material." }],
  themes: [
    { slug: "agents", title: "Agents & workflows", desc: "LLM wikis and tooling", patterns: ["llm|wiki|agent|ingest"] },
    { slug: "business", title: "Business", desc: "Launches and growth", patterns: ["launch|pricing|market"] }
  ],
  inbox: {
    enabled: true, channels: ["demo", "telegram"], captureRoot: path.join(root, "capture"), outDir: "00 Inbox/Inbox",
    prefixes: [{ token: "w", area: "work" }, { token: "l", area: "life" }, { token: "t", kind: "todo" }, { token: "i", kind: "idea" }],
    volumes: [{ id: "10", label: "10 Work", hub: "[[10 Work/Work]]", keywords: ["client", "invoice"] }, { id: "20", label: "20 Projects", hub: "[[20 Projects/Projects]]", keywords: ["launch", "roadmap"] }],
    lifeKeywords: ["family", "dinner", "weather"],
    todoKeywords: ["remind", "tomorrow", "deadline"],
    ideaKeywords: ["what if", "idea"],
    minChars: 2, ignoreExact: ["ok", "okay", "thanks"]
  }
};
const cfgFile = path.join(root, "vault.config.json");
fs.writeFileSync(cfgFile, JSON.stringify(cfg, null, 2));

const scripts = ["index-dirs.mjs", "orphans.mjs", "ingest-queue.mjs", "wiki-themes.mjs", "hub-index.mjs", "inbox-triage.mjs"];
for (const s of scripts) {
  console.log("\n$ node scripts/" + s);
  const r = spawnSync(process.execPath, [path.join(here, s)], { stdio: "inherit", env: { ...process.env, VAULT_CONFIG: cfgFile } });
  if (r.status !== 0) process.exit(r.status || 1);
}

console.log("\n--- generated files ---");
const list = spawnSync("find", [vault, "-name", "*.md", "-newer", cfgFile], { encoding: "utf8" });
for (const f of (list.stdout || "").trim().split("\n").filter(Boolean).slice(0, 30)) console.log(f.replace(vault + "/", ""));
const dayFile = path.join(vault, "00 Inbox/Inbox/2026-01-05.md");
if (fs.existsSync(dayFile)) { console.log("\n--- 00 Inbox/Inbox/2026-01-05.md ---\n"); console.log(fs.readFileSync(dayFile, "utf8")); }
if (process.argv.includes("--keep")) console.log("\nkept: " + root);
else fs.rmSync(root, { recursive: true, force: true });