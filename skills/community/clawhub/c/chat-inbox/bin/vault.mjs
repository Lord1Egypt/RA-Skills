#!/usr/bin/env node
// CLI entry: vault-kit index|orphans|queue|themes|hubs|triage|all|demo
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const cmd = process.argv[2] || "help";
const rest = process.argv.slice(3);
const map = {
  index: 'index-dirs.mjs',
  orphans: 'orphans.mjs',
  queue: 'ingest-queue.mjs',
  themes: 'wiki-themes.mjs',
  hubs: 'hub-index.mjs',
  triage: 'inbox-triage.mjs',
  demo: 'demo.mjs'
};
const run = (name, args) => {
  const r = spawnSync(process.execPath, [path.join(here, '..', 'scripts', name), ...args], { stdio: 'inherit', env: process.env });
  if (r.status !== 0) process.exit(r.status || 1);
};

if (cmd === "all") {
  for (const name of ["index-dirs.mjs", "orphans.mjs", "ingest-queue.mjs", "wiki-themes.mjs", "inbox-triage.mjs"]) run(name, []);
} else if (map[cmd]) {
  run(map[cmd], rest);
} else {
  console.log("Usage: vault-kit <command>");
  console.log("  index    Generate _index.md for configured folders");
  console.log("  orphans  Write an orphan-page report");
  console.log("  queue    Write the raw-to-wiki ingest queue");
  console.log("  themes   Cluster wiki pages into themes");
  console.log("  hubs     Build README indexes for large folders");
  console.log("  triage   Sort captured chat JSONL into inbox drawers");
  console.log("  all      index + orphans + queue + themes + triage");
  console.log("  demo     Build a throwaway vault and run everything");
}