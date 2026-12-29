#!/usr/bin/env node
// Full MP4 renders, split into frame ranges across parallel workers (RENDER_WORKERS overrides how many).
//   node scripts/render-all.mjs                     # all
//   node scripts/render-all.mjs GlobeRoute-Portrait # some
import { readFileSync } from "node:fs";
import { FPS, assertFilmPlan, filmTimeline, resolveScenes } from "./lib/film.mjs";
import { checkFilmAudio, renderVideos, workers } from "./lib/remotion-run.mjs";

const cfg = JSON.parse(readFileSync(new URL("../scenes.config.json", import.meta.url), "utf8"));
const sceneList = resolveScenes(JSON.parse(readFileSync(new URL("../src/scene-list.json", import.meta.url), "utf8")), cfg);
const scenes = sceneList.map((s) => s.id);
const ids = process.argv.slice(2).length ? process.argv.slice(2) : scenes.flatMap((s) => cfg.formats.map((f) => `${s}-${f.id}`));

let timeline = null;
if (ids.some((id) => id.startsWith("Film-"))) {
  timeline = filmTimeline(JSON.parse(readFileSync(new URL("../film.json", import.meta.url), "utf8")), sceneList);
  assertFilmPlan(timeline, sceneList, cfg);
  checkFilmAudio(timeline, FPS);
}

const jobs = ids.map((id) => {
  const scene = id.split("-")[0];
  if (scene === "Film") {
    const audio = timeline.audio && { file: `public/${timeline.audio.file}`, volume: timeline.audio.volume, fadeOut: timeline.audioFadeOut / FPS };
    const sfx = (timeline.sfx ?? []).map((e) => ({ ...e, file: `public/${e.file}` }));
    return { id, out: `out/${id}.mp4`, frames: timeline.durationInFrames, fps: FPS, audio, sfx };
  }
  const s = sceneList.find((x) => x.id === scene);
  if (!s) throw new Error(`No composition "${id}". Use Film-<format> or <Scene>-<format>, e.g. RouteMap-Landscape.`);
  return { id, out: `out/${id}.mp4`, frames: Math.round(s.seconds * FPS), fps: FPS };
});

const started = Date.now();
console.log(`${jobs.length} video(s), ${workers()} workers`);
await renderVideos(jobs, (job, gl) => console.log(`${job.out} (gl=${gl}, ${((Date.now() - started) / 1000).toFixed(0)} s)`));
