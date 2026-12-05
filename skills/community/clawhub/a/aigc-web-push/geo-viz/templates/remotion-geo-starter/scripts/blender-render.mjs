#!/usr/bin/env node
// Cinematic terrain plate with Blender (Cycles, CPU), then an MP4 that the BlenderFlyover scene overlays.
//   node scripts/blender-render.mjs                       # full shot, 1920x1080, 360 frames
//   node scripts/blender-render.mjs --res=960x540 --frames=150-209   # part of the shot → out/blender-preview.mp4
//   node scripts/blender-render.mjs --resume              # keep finished frames after an interruption
// Needs: `node scripts/fetch-data.mjs flyover blender`, and Blender 4.2+ (BLENDER=/path/to/blender or on PATH).
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";

import { FPS, resolveScenes } from "./lib/film.mjs";

const arg = (k, d) => process.argv.find((a) => a.startsWith(`--${k}=`))?.split("=")[1] ?? d;

const cfg = JSON.parse(readFileSync(new URL("../scenes.config.json", import.meta.url), "utf8"));
const sceneList = resolveScenes(JSON.parse(readFileSync(new URL("../src/scene-list.json", import.meta.url), "utf8")), cfg);
const seconds = sceneList.find((s) => s.id === "BlenderFlyover")?.seconds ?? 12;
const total = Math.round(seconds * FPS);
const res = arg("res", "1920x1080");
const frames = arg("frames", `0-${total - 1}`);
const pitch = cfg.flyover.pitch;

const blender = process.env.BLENDER ?? "blender";
if (spawnSync(blender, ["--version"], { stdio: "ignore" }).status !== 0) {
  console.error(`Blender not found ("${blender}"). Install Blender 4.2 LTS and set BLENDER=/path/to/blender.`);
  process.exit(1);
}
if (!existsSync("public/geo/blender/scene.json")) {
  console.error('Missing public/geo/blender/scene.json. Run "node scripts/fetch-data.mjs flyover blender" first.');
  process.exit(1);
}

if (process.argv.includes("--resume")) {
  const was = existsSync("out/blender/res.txt") ? readFileSync("out/blender/res.txt", "utf8") : res;
  if (was !== res) {
    console.error(`out/blender holds ${was} frames; resume with --res=${was}, or run without --resume.`);
    process.exit(1);
  }
  // A frame interrupted mid-render leaves an empty placeholder that Blender would skip.
  for (const f of existsSync("out/blender") ? readdirSync("out/blender") : []) {
    if (statSync(`out/blender/${f}`).size === 0) rmSync(`out/blender/${f}`);
  }
} else {
  rmSync("out/blender", { recursive: true, force: true });
}
mkdirSync("out/blender", { recursive: true });
writeFileSync("out/blender/res.txt", res);
const t0 = Date.now();
const r = spawnSync(
  blender,
  ["-b", "-P", "scripts/blender/terrain.py", "--", "--data", "public/geo/blender", "--out", "out/blender/f_####", "--res", res, "--frames", frames, "--total", String(total), "--pitch", String(pitch)],
  { stdio: ["ignore", "ignore", "inherit"] },
);
if (r.status !== 0) process.exit(r.status ?? 1);
const pngs = readdirSync("out/blender").filter((f) => f.endsWith(".png")).sort();
console.log(`Blender: ${pngs.length} frames in ${Math.round((Date.now() - t0) / 1000)} s`);

// The scene plays public/geo/blender/flyover.mp4 from its first frame, so only a complete render goes there;
// a partial one (--frames) goes to out/ for a look.
const nums = pngs.map((f) => Number(f.match(/(\d+)\.png$/)[1]));
const [lo, hi] = frames.split("-").map(Number);
const missing = [];
for (let n = lo; n <= hi; n++) if (!nums.includes(n)) missing.push(n);
if (missing.length) {
  console.error(`Missing frames ${missing.slice(0, 10).join(", ")}${missing.length > 10 ? ` (+${missing.length - 10})` : ""} in out/blender. Run again with --resume.`);
  process.exit(1);
}
const full = lo === 0 && hi === total - 1;
const target = full ? "public/geo/blender/flyover.mp4" : "out/blender-preview.mp4";
const enc = spawnSync(
  "npx",
  ["remotion", "ffmpeg", "-y", "-loglevel", "error", "-framerate", String(FPS), "-start_number", String(lo), "-i", "out/blender/f_%04d.png", "-frames:v", String(hi - lo + 1), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "10", target],
  { stdio: "inherit" },
);
if (enc.status !== 0) process.exit(enc.status ?? 1);
console.log(`→ ${target}`);
