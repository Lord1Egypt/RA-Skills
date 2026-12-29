#!/usr/bin/env node
// Canonical machine-QA entry for any video produced with this skill (geo or not). The implementation lives in
// the geo template so that copies of it inside works carry the same checks; this entry forwards to it:
//   node scripts/qa-video.mjs <video.mp4>… [--skip=12.0-13.2] [--contact-sheet=sheet.png] [--motion-only]
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const impl = join(dirname(fileURLToPath(import.meta.url)), "..", "geo-viz", "templates", "remotion-geo-starter", "scripts", "lib", "motion.mjs");
const r = spawnSync(process.execPath, [impl, ...process.argv.slice(2)], { stdio: "inherit" });
process.exit(r.status ?? 1);
