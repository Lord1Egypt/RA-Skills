#!/usr/bin/env node
// film.json → a HyperFrames project: every shot is rendered here to MP4, then played as one scene per
// sub-composition, with the film's transitions rebuilt in GSAP and its shader transitions run by HyperShader.
//   node scripts/hyperframes.mjs ../my-film                    # Landscape
//   node scripts/hyperframes.mjs ../my-film --format=Portrait
//   node scripts/hyperframes.mjs ../my-film --reuse            # keep shot MP4s whose shot and config are unchanged
// A directory without hyperframes.json is created with `hyperframes init`. An index.html this script did not
// write (other than the blank example) is left alone unless --force is given.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, extname, resolve } from "node:path";
import { checkFilmAudio, renderVideos } from "./lib/remotion-run.mjs";
import { FPS, assertFilmPlan, filmCreditFiles, filmCredits, filmTimeline, resolveScenes, sceneSections } from "./lib/film.mjs";
import { resolveTheme } from "./lib/theme.mjs";

const HF = "hyperframes@0.9.21";
const MARK = '<meta name="generator" content="geo-viz film" data-hash="" />';
const MARK_RE = /<meta name="generator" content="geo-viz film" data-hash="([0-9a-f]{12})" \/>/;
const digest = (text) => createHash("sha1").update(text).digest("hex").slice(0, 12);

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const cfg = read("../scenes.config.json");
const sceneList = resolveScenes(read("../src/scene-list.json"), cfg);
const timeline = filmTimeline(read("../film.json"), sceneList);
assertFilmPlan(timeline, sceneList, cfg);
checkFilmAudio(timeline, FPS);
const args = process.argv.slice(2);
const opt = (name) => args.find((a) => a.startsWith(`--${name}=`))?.split("=")[1];
const dir = args.find((a) => !a.startsWith("--"));
if (!dir) throw new Error("Usage: node scripts/hyperframes.mjs <project-dir> [--format=Landscape] [--reuse] [--force]");
const format = cfg.formats.find((f) => f.id === (opt("format") ?? cfg.formats[0].id));
if (!format) throw new Error(`Unknown format. Use one of: ${cfg.formats.map((f) => f.id).join(" ")}`);
const { width: W, height: H } = format;
const theme = resolveTheme(cfg.theme);
const ground = theme.bg;

const root = resolve(dir);
if (!existsSync(`${root}/hyperframes.json`)) {
  mkdirSync(root, { recursive: true });
  const r = spawnSync("npx", ["--yes", HF, "init", ".", "--example", "blank", "--non-interactive", "--skip-skills"], { cwd: root, stdio: "inherit" });
  if (r.status !== 0) throw new Error(`hyperframes init failed in ${root}`);
}
const indexPath = `${root}/index.html`;
const current = existsSync(indexPath) ? readFileSync(indexPath, "utf8") : "";
const stamp = MARK_RE.exec(current);
const untouched = stamp && digest(current.replace(stamp[0], MARK)) === stamp[1];
const replaceable = !current || untouched || /<h1 id="title"[^>]*>Title<\/h1>/.test(current);
if (!replaceable && !args.includes("--force")) {
  throw new Error(stamp
    ? `${indexPath} was edited after it was generated (captions, audio, components…). Back it up and pass --force to regenerate it, then add those edits again.`
    : `${indexPath} has its own content. Pass --force to replace it, or use another directory.`);
}
mkdirSync(`${root}/assets/geo`, { recursive: true });
mkdirSync(`${root}/compositions`, { recursive: true });
copyFileSync(new URL("../node_modules/gsap/dist/gsap.min.js", import.meta.url), `${root}/assets/gsap.min.js`);
// Shader transitions need one HyperShader chain of scenes: each scene holds the shots up to the next shader
// transition, so the GSAP transitions between those shots stay as they are.
const shaded = timeline.shots.filter((s) => s.transition.shader);
const shaderLib = `${root}/assets/hyper-shader.min.js`;
if (shaded.length) copyFileSync(new URL("../node_modules/@hyperframes/shader-transitions/dist/index.global.js", import.meta.url), shaderLib);
else rmSync(shaderLib, { force: true });

const sec = (frames) => +(frames / FPS).toFixed(3);
/** Duration of an audio file in seconds, via the bundled ffprobe. */
const audioSeconds = (path, label) => {
  const r = spawnSync("npx", ["remotion", "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", String(path)], { encoding: "utf8" });
  const seconds = Number((r.stdout || "").trim());
  if (r.status !== 0 || !(seconds > 0)) throw new Error(`film.json "sfx": ffprobe could not read ${label}`);
  return seconds;
};
const pad = (i) => String(i + 1).padStart(2, "0");
const label = (s) => ("card" in s.shot ? "card" : s.shot.scene);

// 1. Shots, rendered alone (titles overridden and timed as in the film, no transitions). The file name follows what the
// shot shows, so --reuse stays right when shots are reordered.
const sections = (scene) => sceneSections(sceneList.find((x) => x.id === scene), cfg);
const last = timeline.shots.length - 1;
const credits = timeline.credits === "end" ? [filmCredits(timeline, sceneList, cfg), filmCreditFiles(timeline, sceneList).map((f) => new URL(`../public/${f}`, import.meta.url)).map((u) => existsSync(u) && readFileSync(u, "utf8"))] : null;
const media = timeline.shots.map((s) => {
  const { transition, ...shot } = s.shot;
  // The story fields only document the shot; changing them must not re-render it.
  const { task, beat, ...look } = shot;
  const what = [format, look, s.duration, s.transition.frames, cfg.theme, cfg.locale, timeline.credits, s.index === last && credits, ...("card" in shot ? [] : sections(shot.scene).map((k) => cfg[k]))];
  return `${label(s)}-${createHash("sha1").update(JSON.stringify(what)).digest("hex").slice(0, 10)}.mp4`;
});
// Near-lossless: HyperFrames encodes these shots a second time.
const bake = timeline.shots
  .filter((s) => !(args.includes("--reuse") && existsSync(`${root}/assets/geo/${media[s.index]}`)))
  .map((s) => ({ id: `FilmShot-${format.id}`, out: `${root}/assets/geo/${media[s.index]}`, frames: s.duration, fps: FPS, args: [`--props=${JSON.stringify({ index: s.index })}`, "--crf=10"], name: media[s.index] }));
await renderVideos(bake, (job, gl) => console.log(`assets/geo/${job.name} (gl=${gl})`));
for (const f of readdirSync(`${root}/assets/geo`)) if (f.endsWith(".mp4") && !media.includes(f)) rmSync(`${root}/assets/geo/${f}`);
for (const f of readdirSync(`${root}/assets/geo`)) if (f.startsWith("film-audio.") || f.startsWith("sfx-")) rmSync(`${root}/assets/geo/${f}`);
const audioFile = timeline.audio && `film-audio${extname(timeline.audio.file)}`;
if (audioFile) copyFileSync(new URL(`../public/${timeline.audio.file}`, import.meta.url), `${root}/assets/geo/${audioFile}`);
// Sound effects ride the HyperFrames audio tracks as timed clips, one <audio> per action point.
const sfxEvents = timeline.sfx ?? [];
const sfxFiles = [...new Set(sfxEvents.map((e) => e.file))];
for (const f of sfxFiles) {
  const src = new URL(`../public/${f}`, import.meta.url);
  if (!existsSync(src)) throw new Error(`film.json "sfx": public/${f} not found. Download it by name from the Remotion sound library (list: https://www.remotion.dev/sfx): curl -o public/${f} https://remotion.media/${f.split("/").pop()} — before exporting.`);
  copyFileSync(src, `${root}/assets/geo/sfx-${basename(f)}`);
}
const manifest = new URL("../public/geo/manifest.json", import.meta.url);
if (existsSync(manifest)) copyFileSync(manifest, `${root}/assets/geo/manifest.json`);

// 2. Transitions as GSAP tweens on each scene's frame. `t` = seconds into the scene, `d` = transition length.
const EASE = "power2.inOut";
const enter = (type, d, id) => {
  const f = `"#${id}-frame"`;
  switch (type) {
    case "fade":
      return [`tl.fromTo(${f}, { opacity: 0 }, { opacity: 1, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "dip":
      return [`tl.fromTo(${f}, { opacity: 0 }, { opacity: 1, duration: ${d / 2}, ease: "power1.out" }, ${d / 2});`];
    case "flash":
      return [
        `tl.fromTo(${f}, { opacity: 0 }, { opacity: 1, duration: 0.001 }, ${d / 2});`,
        `tl.fromTo("#${id}-flash", { opacity: 0 }, { opacity: 1, duration: ${d / 2}, ease: "power2.in" }, 0);`,
        `tl.fromTo("#${id}-flash", { opacity: 1 }, { opacity: 0, duration: ${d / 2}, ease: "power2.out", immediateRender: false }, ${d / 2});`,
      ];
    case "push-left":
      return [`tl.fromTo(${f}, { x: ${W} }, { x: 0, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "push-right":
      return [`tl.fromTo(${f}, { x: ${-W} }, { x: 0, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "push-up":
      return [`tl.fromTo(${f}, { y: ${H} }, { y: 0, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "zoom-in":
      return [`tl.fromTo(${f}, { opacity: 0, scale: 0.7 }, { opacity: 1, scale: 1, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "zoom-out":
      return [`tl.fromTo(${f}, { opacity: 0, scale: 1.4 }, { opacity: 1, scale: 1, duration: ${d}, ease: "${EASE}" }, 0);`];
    case "wipe":
      return [`tl.fromTo(${f}, { clipPath: "polygon(0% 0%, 0% 0%, -30% 100%, 0% 100%)" }, { clipPath: "polygon(0% 0%, 130% 0%, 100% 100%, 0% 100%)", duration: ${d}, ease: "${EASE}" }, 0);`];
    case "iris":
      return [`tl.fromTo(${f}, { clipPath: "circle(0% at 50% 50%)" }, { clipPath: "circle(72% at 50% 50%)", duration: ${d}, ease: "${EASE}" }, 0);`];
    default:
      return [];
  }
};
const leave = (type, d, t, id) => {
  const f = `"#${id}-frame"`;
  const o = `immediateRender: false`;
  switch (type) {
    case "dip":
      return [`tl.fromTo(${f}, { opacity: 1 }, { opacity: 0, duration: ${d / 2}, ease: "power1.in", ${o} }, ${t});`];
    case "push-left":
      return [`tl.fromTo(${f}, { x: 0 }, { x: ${-W}, duration: ${d}, ease: "${EASE}", ${o} }, ${t});`];
    case "push-right":
      return [`tl.fromTo(${f}, { x: 0 }, { x: ${W}, duration: ${d}, ease: "${EASE}", ${o} }, ${t});`];
    case "push-up":
      return [`tl.fromTo(${f}, { y: 0 }, { y: ${-H}, duration: ${d}, ease: "${EASE}", ${o} }, ${t});`];
    case "zoom-in":
      return [`tl.fromTo(${f}, { opacity: 1, scale: 1 }, { opacity: 0, scale: 1.6, duration: ${d}, ease: "${EASE}", ${o} }, ${t});`];
    case "zoom-out":
      return [`tl.fromTo(${f}, { opacity: 1, scale: 1 }, { opacity: 0, scale: 0.7, duration: ${d}, ease: "${EASE}", ${o} }, ${t});`];
    default:
      return [];
  }
};

// 3. One scene file per shot.
const hosts = timeline.shots.map((s, i) => {
  const id = `shot-${pad(i)}`;
  const next = timeline.shots[i + 1];
  const dur = sec(s.duration);
  const last = i === timeline.shots.length - 1;
  const flash = s.transition.type === "flash" && !s.transition.shader;
  const tweens = [
    ...(s.transition.shader ? [] : enter(s.transition.type, sec(s.transition.frames), id)),
    ...(next && !next.transition.shader ? leave(next.transition.type, sec(next.transition.frames), sec(next.from - s.from), id) : []),
    ...(last && timeline.fadeOut > 1 ? [`tl.fromTo("#${id}-fade", { opacity: 0 }, { opacity: 1, duration: ${sec(timeline.fadeOut - 1)}, ease: "none" }, ${sec(s.duration - timeline.fadeOut)});`] : []),
    `tl.set({}, {}, ${dur});`,
  ];
  const overlay = (name, color) => `    <div id="${id}-${name}" class="overlay" style="background: ${color}; opacity: 0" data-layout-ignore></div>\n`;
  writeFileSync(
    `${root}/compositions/${id}.html`,
    `<template>
  <style>
    #root { position: absolute; inset: 0; overflow: hidden; }
    #${id}-frame, #${id}-frame video, #root .overlay { position: absolute; left: 0; top: 0; width: ${W}px; height: ${H}px; }
    #${id}-frame video { object-fit: contain; }
  </style>
  <div id="root" data-composition-id="${id}" data-width="${W}" data-height="${H}">
    <div id="${id}-frame">
      <video id="${id}-video" class="clip" data-start="0" data-duration="${dur}" data-track-index="0" src="assets/geo/${media[i]}" muted playsinline></video>
    </div>
${flash ? overlay("flash", "#ffffff") : ""}${last && timeline.fadeOut > 1 ? overlay("fade", "#000000") : ""}  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
    ${tweens.join("\n    ")}
    window.__timelines["${id}"] = tl;
  </script>
</template>
`,
  );
  return `      <div id="${id}" data-composition-id="${id}" data-composition-src="compositions/${id}.html" data-start="${sec(s.from)}" data-duration="${dur}" data-track-index="${i + 1}" data-track-kind="graphics" data-width="${W}" data-height="${H}" style="z-index: ${i + 1}"></div>  <!-- ${label(s)} · ${s.transition.shader ?? s.transition.type} -->`;
});

let body = hosts.join("\n");
const sfxAudio = sfxEvents
  .map((e, k) => {
    const dur = audioSeconds(new URL(`../public/${e.file}`, import.meta.url), e.file);
    return `\n      <audio id="sfx-${k + 1}" class="clip" src="assets/geo/sfx-${basename(e.file)}" data-start="${sec(Math.round(e.at * FPS))}" data-duration="${dur.toFixed(2)}" data-track-index="${hosts.length + 1 + k + 1}" data-volume="${e.volume}"></audio>`;
  })
  .join("");
const audio = (audioFile
  ? `\n      <audio id="film-audio" class="clip" src="assets/geo/${audioFile}" data-start="0" data-duration="${sec(timeline.durationInFrames)}" data-track-index="${hosts.length + 1}" data-volume="${timeline.audio.volume}" data-fade-out="${sec(timeline.audioFadeOut)}"></audio>`
  : "") + sfxAudio;
let script = `window.__timelines["main"] = gsap.timeline({ paused: true });`;
if (shaded.length) {
  const groups = [[]];
  timeline.shots.forEach((s, i) => {
    if (s.transition.shader) groups.push([]);
    groups[groups.length - 1].push(`  ${hosts[i]}`);
  });
  body = groups.map((g, n) => `      <div id="scene-${n + 1}" class="scene">\n${g.join("\n")}\n      </div>`).join("\n");
  const transitions = shaded.map((s) => `{ time: ${sec(s.from)}, duration: ${sec(s.transition.frames)}, shader: "${s.transition.shader}", ease: "${EASE}" }`);
  script = `const tl = gsap.timeline({ paused: true });
      HyperShader.init({
        bgColor: "${ground}",
        accentColor: "${theme.accent}",
        compositionId: "main",
        timeline: tl,
        scenes: [${groups.map((_, n) => `"scene-${n + 1}"`).join(", ")}],
        transitions: [
          ${transitions.join(",\n          ")},
        ],
      });
      window.__timelines["main"] = tl;`;
}

const html = `<!doctype html>
<html lang="${cfg.locale ?? "zh-CN"}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${W}, height=${H}" />
    ${MARK}
    <script src="assets/gsap.min.js"></script>${shaded.length ? `\n    <script src="assets/hyper-shader.min.js"></script>` : ""}
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${W}px; height: ${H}px; overflow: hidden; background: ${ground}; }
      #ground${shaded.length ? ", .scene" : ""} { position: absolute; inset: 0; }
      #ground { background: ${ground}; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${sec(timeline.durationInFrames)}" data-width="${W}" data-height="${H}">
      <div id="ground"></div>
${body}${audio}
    </div>
    <script>
      ${script}
    </script>
  </body>
</html>
`;
writeFileSync(indexPath, html.replace(MARK, MARK.replace('data-hash=""', `data-hash="${digest(html)}"`)));
console.log(`${indexPath}: ${timeline.shots.length} shots, ${sec(timeline.durationInFrames)} s, ${W}×${H}`);
console.log(`Next: cd ${root} && npm run check -- --json && npm run render -- -q delivery`);
