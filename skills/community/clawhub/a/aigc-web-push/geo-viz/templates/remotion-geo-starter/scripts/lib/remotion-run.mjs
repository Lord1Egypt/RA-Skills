import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { availableParallelism, freemem } from "node:os";
import { resolve } from "node:path";

let bundled = null;
const explicitGl = process.env.REMOTION_GL ?? null;
// A system Chrome/Chromium instead of the downloaded headless shell (offline machines, containers).
const browser = process.env.REMOTION_BROWSER_EXECUTABLE ? [`--browser-executable=${process.env.REMOTION_BROWSER_EXECUTABLE}`] : [];
if (browser.length && !/headless[-_]shell/.test(process.env.REMOTION_BROWSER_EXECUTABLE)) {
  console.warn(`REMOTION_BROWSER_EXECUTABLE is a full Chrome: with software WebGL, map shots render many times slower than in chrome-headless-shell. Unset it unless Remotion cannot download its own browser.`);
}
let softwareOnly = false;
// Ctrl+C or a kill still runs the exit handlers that remove build/<pid> and out/.parts-<pid>.
for (const sig of ["SIGINT", "SIGTERM"]) process.once(sig, () => process.exit(130));

/**
 * Bundle once per process into build/<pid> (so a still run cannot overwrite the bundle a long render is
 * reading); every still/render then reuses it. Removed on exit.
 */
export const bundle = () => {
  if (bundled) return bundled;
  const dir = `build/${process.pid}`;
  process.on("exit", () => rmSync(dir, { recursive: true, force: true }));
  const r = spawnSync("npx", ["remotion", "bundle", "src/index.ts", `--out-dir=${dir}`, "--log=error"], { stdio: "inherit" });
  if (r.status !== 0) throw new Error("remotion bundle failed");
  return (bundled = dir);
};

const run = (args) =>
  new Promise((done) => {
    const p = spawn("npx", args);
    let out = "";
    p.stdout.on("data", (d) => (out += d));
    p.stderr.on("data", (d) => (out += d));
    p.on("close", (status) => done({ status, out }));
  });

/**
 * Run a Remotion CLI command against the bundle, without blocking so several can run side by side. Without
 * REMOTION_GL, try GPU ANGLE first and fall back to software WebGL (swangle) when the machine has no usable
 * WebGL2; remember the result.
 */
export const remotion = async (command, args) => {
  if (!explicitGl) await (glProbe ??= probeGl());
  return attempt(command, args);
};
let glProbe = null;

/** One 16×16 still with ANGLE: if it has no WebGL2, every render uses swangle (seconds, instead of a failed render per worker). */
const probeGl = async () => {
  const file = `${bundle()}/gl-probe.png`;
  const r = await run(["remotion", "still", bundle(), "GlProbe", file, ...browser, "--gl=angle", "--log=error"]);
  if (r.status === 0) return;
  if (!/WebGL2 is required|GPUInitializationError|Failed to create WebGL|webgl.*context/i.test(r.out)) {
    process.stderr.write(r.out);
    throw new Error("Remotion failed before rendering (see the output above: an error in film.json or scenes.config.json, or a browser that cannot start)");
  }
  console.warn("gl=angle: no usable WebGL2, using software rendering (swangle)");
  softwareOnly = true;
};

const attempt = async (command, args) => {
  const serve = bundle();
  for (;;) {
    const gl = explicitGl ?? (softwareOnly ? "swangle" : "angle");
    const r = await run(["remotion", command, serve, ...args, ...browser, `--gl=${gl}`, "--log=error"]);
    // Non-WebGL scenes succeed with ANGLE even without a GPU, so only a WebGL failure decides the fallback.
    if (r.status === 0) return gl;
    const noGl = /WebGL2 is required|GPUInitializationError|Failed to create WebGL|webgl.*context/i.test(r.out);
    if (!noGl || gl === "swangle" || explicitGl) {
      process.stderr.write(r.out);
      throw new Error(`remotion ${command} ${args[0]} failed (gl=${gl})`);
    }
    console.warn(`gl=${gl}: no usable WebGL2, switching to software rendering (swangle)`);
    softwareOnly = true;
  }
};

const memAvailable = () => {
  const m = existsSync("/proc/meminfo") && /MemAvailable:\s+(\d+) kB/.exec(readFileSync("/proc/meminfo", "utf8"));
  return m ? Number(m[1]) * 1024 : freemem();
};

/**
 * How many renders to run at once. Each is its own browser, because tabs of one browser share a single GPU
 * process (and, with software WebGL, its CPU time). Two cores and 2 GB of free memory per render;
 * RENDER_WORKERS overrides.
 */
export const workers = () => {
  const env = Number(process.env.RENDER_WORKERS);
  if (env >= 1) return Math.floor(env);
  return Math.max(1, Math.min(Math.floor(availableParallelism() / 2), Math.floor(memAvailable() / 2 ** 31)));
};

/** Run async tasks, at most n at a time. On the first failure no new task starts; the error is thrown once the running ones end. */
export const pool = async (tasks, n = workers()) => {
  let next = 0, failed = null;
  const lane = async () => {
    while (!failed && next < tasks.length) {
      const task = tasks[next++];
      try {
        await task();
      } catch (e) {
        failed ??= e;
      }
    }
  };
  await Promise.all(Array.from({ length: Math.min(n, tasks.length) }, lane));
  if (failed) throw failed;
};

const ffmpeg = async (args) => {
  const r = await run(["remotion", "ffmpeg", "-v", "error", "-y", ...args]);
  if (r.status !== 0) throw new Error(`ffmpeg ${args.join(" ")}: ${r.out.trim()}`);
};

/**
 * Render videos in parallel. Each { id, out, frames, args?, audio? } is cut into frame ranges rendered by separate
 * workers and joined without re-encoding. `audio` is { file, volume, fadeOut } (seconds), the same track and fade
 * the composition plays; it is mixed in with ffmpeg, since an audio-only Remotion render still steps every frame.
 * Calls onDone(job, gl) as each video is finished.
 */
export const renderVideos = async (jobs, onDone = () => {}) => {
  const n = workers();
  const total = jobs.reduce((a, j) => a + j.frames, 0);
  // Ranges long enough that a browser's start-up and data loading stay small next to the frames it draws.
  const len = Math.max(90, Math.ceil(total / n / 2));
  const tmp = resolve(`out/.parts-${process.pid}`);
  mkdirSync(tmp, { recursive: true });
  process.on("exit", () => rmSync(tmp, { recursive: true, force: true }));
  const state = jobs.map((job, j) => {
    const parts = [];
    for (let from = 0; from < job.frames; from += len) parts.push({ from, to: Math.min(job.frames, from + len) - 1, file: `${tmp}/${j}-${parts.length}.mp4` });
    return { job, parts, left: parts.length, gl: null };
  });
  const finish = async (s) => {
    if (--s.left > 0) return;
    const list = `${tmp}/${state.indexOf(s)}.txt`;
    writeFileSync(list, s.parts.map((p) => `file '${p.file}'`).join("\n"));
    // A video's ranges share one renderer: ranges drawn before a switch to software WebGL are drawn again.
    s.gl = explicitGl ?? (softwareOnly ? "swangle" : "angle");
    for (const p of s.parts) if (p.gl !== s.gl) p.gl = await remotion("render", [s.job.id, p.file, `--frames=${p.from}-${p.to}`, "--muted", ...(s.job.args ?? [])]);
    // Written beside the target and renamed, so an interrupted run never leaves a truncated video for --reuse.
    const part = `${s.job.out}.part.mp4`;
    const sfx = s.job.sfx ?? [];
    const hasAudio = s.job.audio || sfx.length;
    const video = hasAudio ? `${tmp}/${state.indexOf(s)}-video.mp4` : part;
    await ffmpeg(["-f", "concat", "-safe", "0", "-i", list, "-c", "copy", "-movflags", "+faststart", video]);
    const a = s.job.audio;
    if (hasAudio) {
      const seconds = s.job.frames / s.job.fps;
      const inputs = ["-i", video];
      const chains = [];
      const mixIns = [];
      if (a) {
        inputs.push("-i", a.file);
        const gain = `${a.volume ?? 1}*clip((${seconds}-t)/${Math.max(a.fadeOut, 1e-3)},0,1)`;
        chains.push(`[${mixIns.length + 1}:a]volume='${gain}':eval=frame[bg]`);
        mixIns.push("[bg]");
      }
      sfx.forEach((e, k) => {
        inputs.push("-i", e.file);
        const delay = Math.max(0, Math.round(e.at * 1000));
        chains.push(`[${mixIns.length + 1}:a]adelay=${delay}|${delay},volume=${e.volume}[sfx${k}]`);
        mixIns.push(`[sfx${k}]`);
      });
      const mix = mixIns.length === 1 ? `${mixIns[0]}anull[mix]` : `${mixIns.join("")}amix=inputs=${mixIns.length}:normalize=0[mix]`;
      await ffmpeg([...inputs, "-map", "0:v", "-map", "[mix]", "-t", String(seconds), "-filter_complex", [...chains, mix].join(";"), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", part]);
    }
    renameSync(part, s.job.out);
    onDone(s.job, s.gl);
  };
  const tasks = state.flatMap((s) =>
    s.parts.map((p) => async () => {
      p.gl = await remotion("render", [s.job.id, p.file, `--frames=${p.from}-${p.to}`, "--muted", ...(s.job.args ?? [])]);
      await finish(s);
    }),
  );
  await pool(tasks, n);
};

/** Throw unless the film's sound track exists in public/ and lasts the whole film. */
export const checkFilmAudio = (timeline, fps) => {
  if (timeline.audio) {
    const file = `public/${timeline.audio.file}`;
    if (!existsSync(file)) throw new Error(`film.json "audio": ${file} not found. Put the mixed track in public/audio/.`);
    const r = spawnSync("npx", ["remotion", "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file], { encoding: "utf8" });
    if (r.status !== 0) throw new Error(`film.json "audio": ffprobe could not read ${file}: ${r.stderr.trim()}`);
    const seconds = Number(r.stdout.trim());
    const film = timeline.durationInFrames / fps;
    if (!(seconds >= film - 0.05)) {
      throw new Error(`film.json "audio": ${file} lasts ${seconds.toFixed(1)} s, the film ${film.toFixed(1)} s. Mix a track that covers the whole film.`);
    }
  }
  const probed = {};
  for (const e of timeline.sfx ?? []) {
    if (!existsSync(`public/${e.file}`)) {
      throw new Error(`film.json "sfx": public/${e.file} not found. Download it by name from the Remotion sound library (list: https://www.remotion.dev/sfx): curl -o public/${e.file} https://remotion.media/${e.file.split("/").pop()} — before rendering.`);
    }
    if (!(e.file in probed)) {
      const r = spawnSync("npx", ["remotion", "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", `public/${e.file}`], { encoding: "utf8" });
      probed[e.file] = r.status === 0 ? Number(r.stdout.trim()) : 0;
    }
    const filmEnd = timeline.durationInFrames / fps;
    if (probed[e.file] > 0 && e.at + probed[e.file] > filmEnd + 0.05) {
      throw new Error(`film.json "sfx": ${e.file} starts at ${e.at}s and rings ${probed[e.file].toFixed(2)}s, past the film end (${filmEnd.toFixed(1)}s) — the tail is cut off. Move the action point earlier or pick a shorter effect.`);
    }
  }
};
