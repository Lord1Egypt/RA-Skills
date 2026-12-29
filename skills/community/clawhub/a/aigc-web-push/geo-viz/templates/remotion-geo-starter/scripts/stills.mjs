#!/usr/bin/env node
// Representative frames for every composition, before any full render.
//   node scripts/stills.mjs                    # every scene (SpaceZoom: one frame per caption)
//   node scripts/stills.mjs RouteMap-Landscape # some
//   node scripts/stills.mjs Film-Landscape     # the film: middle of every shot and of every transition
//   node scripts/stills.mjs ChinaLocator-Landscape --frames=60,200   # specific frames
import { readFileSync } from "node:fs";
import { pool, remotion, workers } from "./lib/remotion-run.mjs";
import { FPS, assertFilmPlan, filmCheckFrames, filmTimeline, resolveScenes } from "./lib/film.mjs";
import { spaceCamera } from "./lib/space.mjs";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const cfg = read("../scenes.config.json");
const sceneList = resolveScenes(read("../src/scene-list.json"), cfg);
const seconds = Object.fromEntries(sceneList.map((s) => [s.id, s.seconds]));
const args = process.argv.slice(2);
const framesArg = args.find((a) => a.startsWith("--frames="));
const picked = framesArg ? framesArg.slice(9).split(",").map(Number) : null;
const names = args.filter((a) => !a.startsWith("--"));
const ids = names.length ? names : Object.keys(seconds).flatMap((s) => cfg.formats.map((f) => `${s}-${f.id}`));

const framesFor = (id) => {
  const scene = id.split("-")[0];
  if (scene === "Film") {
    const timeline = filmTimeline(read("../film.json"), sceneList);
    assertFilmPlan(timeline, sceneList, cfg);
    return filmCheckFrames(timeline);
  }
  if (!(scene in seconds)) throw new Error(`No composition "${id}". Use Film-<format> or <Scene>-<format>, e.g. RouteMap-Landscape.`);
  const total = Math.round(seconds[scene] * FPS);
  if (scene === "SpaceZoom") {
    // The captions follow the zoom, so check each one where it is fully shown, then the landing.
    const zoomAt = (f) => spaceCamera({ ...cfg.space, target: [0, 0] }, f / (total - 1)).zoom;
    const at = (z) => { let f = 0; while (f < total - 1 && zoomAt(f) < z) f++; return f; };
    return [...new Set([Math.round(total * 0.06), ...cfg.space.stages.map((st) => at((st.fromZoom + st.toZoom) / 2)), total - 1])];
  }
  // 20 % / 45 % / 75 % / last: past the intro fades, the main move, the end state.
  return [Math.round(total * 0.2), Math.round(total * 0.45), Math.round(total * 0.75), total - 1];
};

const tasks = ids.flatMap((id) =>
  (picked ?? framesFor(id)).map((frame) => async () => {
    const out = `out/stills/${id}-${String(frame).padStart(4, "0")}.png`;
    const gl = await remotion("still", [id, out, `--frame=${frame}`]);
    console.log(`${out} (gl=${gl})`);
  }),
);
console.log(`${tasks.length} stills, ${workers()} workers`);
await pool(tasks);
