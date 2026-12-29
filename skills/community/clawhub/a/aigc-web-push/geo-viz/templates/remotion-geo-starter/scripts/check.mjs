#!/usr/bin/env node
// Machine checks before delivery; each exits non-zero with what to fix.
//   node scripts/check.mjs plan                      # film.json plan rules + end credits + DataV schematic notices
//   node scripts/check.mjs frames out/stills         # full-bleed: no boxed map / no terrain-plate edge (PNG, folder, or MP4)
//   node scripts/check.mjs motion out/Film-Landscape.mp4   # shake, repeated frames, stagnant stretches, tone ruptures
//   node scripts/check.mjs                           # plan, then frames on out/stills/ and motion on out/Film-*.mp4 if present
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { basename, join } from "node:path";
import { assertFilmPlan, filmTimeline, resolveScenes } from "./lib/film.mjs";
import { assertFlyoverSpeed } from "./lib/flyover.mjs";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const scenes = () => resolveScenes(read("../src/scene-list.json"), read("../scenes.config.json"));

// ---------- plan (+ delivery: end credits, schematic notices) ----------
function checkPlan() {
  if (!existsSync(new URL("../film.json", import.meta.url))) return console.log("plan: no film.json, skipped");
  const cfg = read("../scenes.config.json");
  const sceneList = scenes();
  const t = filmTimeline(read("../film.json"), sceneList);
  assertFilmPlan(t, sceneList, cfg);
  // Flights: the fetched route against the shot's length (a long route squeezed into a short shot looks fast-forwarded).
  const path = new URL("../public/geo/flyover/path.json", import.meta.url);
  if (t.shots.some((s) => /Flyover$/.test(s.shot.scene ?? "")) && existsSync(path)) {
    const p = JSON.parse(readFileSync(path, "utf8"));
    const fo = cfg.flyover;
    const seconds = sceneList.find((s) => s.secondsFrom === "flyover").seconds;
    assertFlyoverSpeed({ lenKm: (p.coords.length - 1) * p.stepKm, lookAheadKm: fo.lookAheadKm, seconds, heightAboveGround: fo.heightAboveGround, pitch: fo.pitch });
  }
  console.log("plan: OK (story rules + end credits + schematic notices)");
}

// ---------- frames: full-bleed ----------
/**
 * A map, globe or image boxed in a card: a straight-edged rectangle of content covering 20–92 % of the frame,
 * with mostly empty background all round it (titles and captions in the margin are allowed). Content is any
 * 8×8 cell with texture. A globe has curved edges and passes; so does a
 * small inset over a full-bleed map, since the area around it is not empty.
 */
function boxedArea(px, W, H) {
  const C = 8, gw = Math.floor(W / C), gh = Math.floor(H / C);
  const tex = new Float32Array(gw * gh);
  for (let cy = 0; cy < gh; cy++) for (let cx = 0; cx < gw; cx++) {
    let m = 0;
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) m += px[(cy * C + y) * W + cx * C + x];
    m /= C * C;
    let t = 0;
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) t += Math.abs(px[(cy * C + y) * W + cx * C + x] - m);
    tex[cy * gw + cx] = t / (C * C);
  }
  // Texture only: glows and gradients behind a card are smooth, so they count as empty.
  const on = (cx, cy) => tex[cy * gw + cx] > 2.5;
  const fill = (x0, y0, x1, y1) => {
    let n = 0;
    for (let cy = y0; cy < y1; cy++) for (let cx = x0; cx < x1; cx++) n += on(cx, cy);
    return n / Math.max(1, (x1 - x0) * (y1 - y0));
  };
  // Candidate edges: where the share of content cells per column/row jumps.
  const colFill = Array.from({ length: gw }, (_, cx) => fill(cx, 0, cx + 1, gh));
  const rowFill = Array.from({ length: gh }, (_, cy) => fill(0, cy, gw, cy + 1));
  // Candidate edges: content starts (or stops) right after a column/row of almost none.
  const edges = (f, n) => {
    const out = [];
    for (let i = 2; i < n - 1; i++) if (f[i - 1] <= 0.1 && f[i - 2] <= 0.1 && f[i] >= 0.25) out.push({ i, start: true });
    for (let i = 1; i < n - 2; i++) if (f[i + 1] <= 0.1 && f[i + 2] <= 0.1 && f[i] >= 0.25) out.push({ i: i + 1, start: false });
    return out;
  };
  const xs = edges(colFill, gw), ys = edges(rowFill, gh);
  let found = null;
  for (const l of xs.filter((e) => e.start)) for (const r of xs.filter((e) => !e.start && e.i > l.i))
    for (const t of ys.filter((e) => e.start)) for (const b of ys.filter((e) => !e.start && e.i > t.i)) {
      const area = ((r.i - l.i) * (b.i - t.i)) / (gw * gh);
      if (area < 0.2 || area > 0.92 || (found && area <= found.area)) continue;
      const F = fill(l.i, t.i, r.i, b.i);
      if (F < 0.3) continue;
      // Straight edges: the strip just inside each side is about as full as the box along its whole length
      // (a globe's outermost column is only a short chord), and the strip outside is empty.
      const strip = (x0, y0, x1, y1, vertical) => {
        if (fill(x0, y0, x1, y1) < 0.6 * F) return false;
        for (let k = 0; k < 3; k++) {
          const part = vertical
            ? fill(x0, y0 + Math.floor(((y1 - y0) * k) / 3), x1, y0 + Math.floor(((y1 - y0) * (k + 1)) / 3))
            : fill(x0 + Math.floor(((x1 - x0) * k) / 3), y0, x0 + Math.floor(((x1 - x0) * (k + 1)) / 3), y1);
          if (part < 0.3 * F) return false;
        }
        return true;
      };
      if (!strip(l.i, t.i, l.i + 2, b.i, true) || !strip(r.i - 2, t.i, r.i, b.i, true)) continue;
      if (!strip(l.i, t.i, r.i, t.i + 2, false) || !strip(l.i, b.i - 2, r.i, b.i, false)) continue;
      // Empty all round: content outside the box is only titles and notes.
      let outN = 0, outAll = 0;
      for (let cy = 0; cy < gh; cy++) for (let cx = 0; cx < gw; cx++) {
        if (cx >= l.i && cx < r.i && cy >= t.i && cy < b.i) continue;
        outAll++;
        outN += on(cx, cy);
      }
      if (outN / outAll > 0.2) continue;
      found = { area, box: [l.i * C, t.i * C, r.i * C, b.i * C] };
    }
  return found;
}

/**
 * Terrain / Blender plate edge in frame: a long straight cut where textured ground meets smooth sky
 * (the floating-tile look with black/grey void). Distinct from boxedArea (UI card with empty margins).
 */
function plateEdge(px, W, H) {
  const C = 8, gw = Math.floor(W / C), gh = Math.floor(H / C);
  const tex = new Float32Array(gw * gh);
  for (let cy = 0; cy < gh; cy++) for (let cx = 0; cx < gw; cx++) {
    let m = 0;
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) m += px[(cy * C + y) * W + cx * C + x];
    m /= C * C;
    let t = 0;
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) t += Math.abs(px[(cy * C + y) * W + cx * C + x] - m);
    tex[cy * gw + cx] = t / (C * C);
  }
  const rough = (cx, cy) => tex[cy * gw + cx] > 3.5;
  const smooth = (cx, cy) => tex[cy * gw + cx] < 1.8;
  // Horizontal cut: a long run of cells that are rough below and smooth above (or the reverse).
  let best = 0;
  for (let cy = Math.floor(gh * 0.2); cy < Math.floor(gh * 0.85); cy++) {
    let run = 0;
    for (let cx = 0; cx < gw; cx++) {
      const up = rough(cx, cy) && smooth(cx, cy - 1);
      const down = rough(cx, cy) && cy + 1 < gh && smooth(cx, cy + 1);
      if (up || down) run++;
      else {
        best = Math.max(best, run);
        run = 0;
      }
    }
    best = Math.max(best, run);
  }
  // Vertical cut: textured left/right of a long column next to smooth void.
  for (let cx = Math.floor(gw * 0.12); cx < Math.floor(gw * 0.88); cx++) {
    let run = 0;
    for (let cy = Math.floor(gh * 0.15); cy < gh; cy++) {
      const left = rough(cx, cy) && smooth(cx - 1, cy);
      const right = rough(cx, cy) && cx + 1 < gw && smooth(cx + 1, cy);
      if (left || right) run++;
      else {
        best = Math.max(best, run);
        run = 0;
      }
    }
    best = Math.max(best, run);
  }
  // ~35% of the short side as a continuous cut is enough to look like a floating plate.
  if (best >= Math.floor(Math.min(gw, gh) * 0.35)) return { cells: best };
  return null;
}

/** Frames of the film that move or scale everything on purpose (transitions, the fade-out), or an empty set. */
function filmTransitionFrames() {
  const skip = new Set();
  if (!existsSync(new URL("../film.json", import.meta.url))) return skip;
  const t = filmTimeline(read("../film.json"), scenes());
  for (const s of t.shots) for (let f = s.from - 2; f <= s.from + s.transition.frames + 2; f++) skip.add(f);
  for (let f = t.durationInFrames - t.fadeOut - 2; f < t.durationInFrames; f++) skip.add(f);
  return skip;
}

async function checkFrames(inputs) {
  const { default: sharp } = await import("sharp");
  const { decode, H, probe, useShape, W } = await import("./lib/motion.mjs");
  const items = [];
  const filmSkip = filmTransitionFrames();
  // Stills are named <Composition>-<frame>.png; film frames inside a transition are skipped.
  const inTransition = (name) => /^Film-/.test(name) && filmSkip.has(Number(name.match(/-(\d+)\.png$/)?.[1]));
  for (const input of inputs) {
    if (statSync(input).isDirectory()) {
      for (const f of readdirSync(input).filter((f) => f.endsWith(".png") && !inTransition(f)).sort()) items.push({ name: f, file: join(input, f) });
    } else if (input.endsWith(".mp4")) {
      const { width, height, fps } = probe(input);
      useShape(width, height);
      const step = Math.max(1, Math.round(fps));
      const skip = /^Film-/.test(basename(input)) ? filmSkip : new Set();
      await decode(input, (n, px) => skip.has(n) || items.push({ name: `${basename(input)} @ ${(n / fps).toFixed(1)} s`, px, shape: [width, height] }), step);
    } else if (!inTransition(basename(input))) items.push({ name: basename(input), file: input });
  }
  const bad = [];
  for (const it of items) {
    if (it.px) useShape(...it.shape);
    else {
      const m = await sharp(it.file).metadata();
      useShape(m.width, m.height);
    }
    const px = it.px ?? new Uint8Array(await sharp(it.file).resize(W, H, { fit: "fill" }).greyscale().raw().toBuffer());
    const b = boxedArea(px, W, H);
    const pct = (v, n) => Math.round((v / n) * 100);
    if (b) bad.push(`${it.name}: a box of ${(b.area * 100).toFixed(0)} % of the frame (x ${pct(b.box[0], W)}–${pct(b.box[2], W)} %, y ${pct(b.box[1], H)}–${pct(b.box[3], H)} % of the frame)`);
    const edge = plateEdge(px, W, H);
    if (edge) bad.push(`${it.name}: terrain plate edge in frame (straight cut ~${edge.cells} cells) — widen blender margin / camera or re-fetch`);
  }
  if (bad.length) {
    throw new Error(`frames: ${bad.length} of ${items.length} frames fail full-bleed checks:\n  ${bad.join("\n  ")}\nMaps, terrain, imagery and globes must fill the frame (no UI card boxing, no floating terrain-plate edge); keep insets under about a quarter of it.`);
  }
  console.log(`frames: OK (${items.length} frames, no boxed maps or plate edges)`);
}

// ---------- motion: shake, stutter, stagnation and tone ruptures (scripts/lib/motion.mjs) ----------
/** The film's transitions and fade-out move everything on purpose; other videos skip nothing. */
async function motion(file) {
  const { checkMotion, checkStagnation, profileChange, toneJumpWarnings } = await import("./lib/motion.mjs");
  const skip = /^Film-/.test(basename(file)) ? filmTransitionFrames() : new Set();
  await checkMotion(file, { skip });
  const profile = await profileChange(file);
  await checkStagnation(file, { skip, profile });
  for (const w of toneJumpWarnings(profile)) console.warn(`warning: ${basename(file)}: ${w}`);
}

const [cmd = "all", ...rest] = process.argv.slice(2);
try {
  if (cmd === "plan") checkPlan();
  else if (cmd === "frames") await checkFrames(rest.length ? rest : ["out/stills"]);
  else if (cmd === "motion") {
    if (!rest.length) throw new Error("Usage: node scripts/check.mjs motion <file.mp4>…");
    for (const f of rest) await motion(f);
  } else if (cmd === "all") {
    checkPlan();
    if (existsSync("out/stills")) await checkFrames(["out/stills"]);
    const films = existsSync("out") ? readdirSync("out").filter((f) => /^Film-.*\.mp4$/.test(f)) : [];
    for (const f of films) await motion(join("out", f));
  } else throw new Error(`Unknown check "${cmd}". Use plan, frames, motion, or nothing for all.`);
} catch (e) {
  console.error(String(e.message ?? e));
  process.exit(1);
}
