#!/usr/bin/env node
// Shake, back-and-forth jumps and repeated frames in any rendered video. Node built-ins only, so it also runs
// outside this project:
//   node motion.mjs out/video.mp4 [more.mp4 …] [--skip=12.0-13.2,30-31]   # --skip: seconds to ignore (deliberate glitch effects)
// Uses ffmpeg/ffprobe from PATH, else the ones bundled with Remotion (npx remotion ffmpeg).
import { spawn, spawnSync } from "node:child_process";
import { basename } from "node:path";
import { fileURLToPath } from "node:url";

// Frames are analysed at 480 px on the long side, keeping the video's shape (landscape 480×270, portrait 270×480).
export let W = 480;
export let H = 270;
export const useShape = (w, h) => ([W, H] = h > w ? [270, 480] : [480, 270]);

let tools = null;
/** [command, leading args] for ffmpeg and ffprobe. */
const tool = (name) => {
  tools ??= spawnSync("ffprobe", ["-version"], { stdio: "ignore" }).status === 0 ? "path" : "remotion";
  return tools === "path" ? [name, []] : ["npx", ["--no-install", "remotion", name]];
};

export const probe = (file) => {
  const [cmd, pre] = tool("ffprobe");
  const r = spawnSync(cmd, [...pre, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", file], { encoding: "utf8" });
  if (r.status !== 0 && tools === "remotion" && /could not determine executable|not found/i.test(r.stderr ?? "")) {
    throw new Error("No ffmpeg: install ffmpeg (ffmpeg and ffprobe on PATH), or run this inside a Remotion project.");
  }
  if (r.status !== 0 || !r.stdout.trim()) throw new Error(`cannot read ${file}: ${r.stderr?.trim() || "no video stream"}`);
  const [w, h, rate] = r.stdout.trim().split(",");
  const [a, b] = rate.split("/").map(Number);
  return { width: Number(w), height: Number(h), fps: a / (b || 1) };
};

/** Decode a video to W×H grey frames, calling onFrame(index, pixels) in order. `every` keeps one frame in N. */
export const decode = (file, onFrame, every = 1) =>
  new Promise((resolve, reject) => {
    const size = W * H;
    const [cmd, pre] = tool("ffmpeg");
    const p = spawn(cmd, [...pre, "-v", "error", "-i", file, "-vf", `scale=${W}:${H}`, "-pix_fmt", "gray", "-c:v", "rawvideo", "-f", "image2pipe", "-"]);
    let buf = Buffer.alloc(0);
    let n = 0;
    p.stdout.on("data", (chunk) => {
      buf = Buffer.concat([buf, chunk]);
      while (buf.length >= size) {
        if (n % every === 0) onFrame(n, new Uint8Array(buf.subarray(0, size)));
        buf = buf.subarray(size);
        n++;
      }
    });
    let err = "";
    p.stderr.on("data", (d) => (err += d));
    p.on("error", reject);
    p.on("close", (code) => (code === 0 ? resolve(n) : reject(new Error(`ffmpeg could not read ${file}: ${err.trim()}`))));
  });

/** Block offsets from a to b (w×h gray). Each block is searched ±r around guess(x, y); blocks that are flat,
 * leave the frame, or hit the edge of their search window are dropped. Positions are relative to the centre. */
function matchBlocks(a, b, w, h, bw, bh, r, guess) {
  const out = [];
  for (let by = 0; by + bh <= h; by += bh + (bh >> 2)) {
    for (let bx = 0; bx + bw <= w; bx += bw + (bw >> 2)) {
      const cx = bx + bw / 2 - w / 2, cy = by + bh / 2 - h / 2;
      const [gx, gy] = guess(cx, cy).map(Math.round);
      if (bx + gx - r < 0 || by + gy - r < 0 || bx + gx + r + bw > w || by + gy + r + bh > h) continue;
      let mean = 0;
      for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) mean += a[(by + y) * w + bx + x];
      mean /= bw * bh;
      let tex = 0;
      for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) tex += Math.abs(a[(by + y) * w + bx + x] - mean);
      if (tex / (bw * bh) < 4) continue;
      const n = 2 * r + 1, cost = new Float64Array(n * n);
      let best = Infinity, bdx = 0, bdy = 0;
      for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
        let s = 0;
        for (let y = 0; y < bh; y += 2) {
          const ra = (by + y) * w + bx, rb = (by + y + gy + dy) * w + bx + gx + dx;
          for (let x = 0; x < bw; x += 2) s += Math.abs(a[ra + x] - b[rb + x]);
        }
        cost[(dy + r) * n + dx + r] = s;
        if (s < best) { best = s; bdx = dx; bdy = dy; }
      }
      if (Math.abs(bdx) === r || Math.abs(bdy) === r) continue;
      // Sub-pixel: parabola through the best cost and its neighbours.
      const c = (dx, dy) => cost[(dy + r) * n + dx + r];
      const sub = (m, z, p) => (m + p - 2 * z > 0 ? (m - p) / (2 * (m + p - 2 * z)) : 0);
      out.push([cx, cy, gx + bdx + sub(c(bdx - 1, bdy), best, c(bdx + 1, bdy)), gy + bdy + sub(c(bdx, bdy - 1), best, c(bdx, bdy + 1))]);
    }
  }
  return out;
}

/** Pan + zoom + turn fitted to block offsets, dropping blocks that disagree (captions, overlays, parallax). */
function robustFit(blocks) {
  let keep = blocks, fit = null;
  for (let pass = 0; pass < 4 && keep.length >= 6; pass++) {
    fit = fitSimilarity(keep);
    if (!fit) return null;
    const res = keep.map(([x, y, dx, dy]) => Math.hypot(fit.tx + fit.s * x - fit.r * y - dx, fit.ty + fit.s * y + fit.r * x - dy));
    const cut = Math.max(0.3, 2.5 * [...res].sort((p, q) => p - q)[res.length >> 1]);
    const next = keep.filter((_, j) => res[j] <= cut);
    if (next.length === keep.length) break;
    keep = next;
  }
  return keep.length >= 6 ? fit : null;
}

/** Least-squares dx = tx + s·x − r·y, dy = ty + s·y + r·x over [x, y, dx, dy] samples. */
function fitSimilarity(p) {
  // Unknowns [tx, ty, s, r]; accumulate the normal equations.
  const A = Array.from({ length: 4 }, () => new Float64Array(5));
  const add = (row, v) => { for (let i = 0; i < 4; i++) { for (let j = 0; j < 4; j++) A[i][j] += row[i] * row[j]; A[i][4] += row[i] * v; } };
  for (const [x, y, dx, dy] of p) { add([1, 0, x, -y], dx); add([0, 1, y, x], dy); }
  for (let c = 0; c < 4; c++) {
    let piv = c;
    for (let r = c + 1; r < 4; r++) if (Math.abs(A[r][c]) > Math.abs(A[piv][c])) piv = r;
    if (Math.abs(A[piv][c]) < 1e-9) return null;
    [A[c], A[piv]] = [A[piv], A[c]];
    for (let r = 0; r < 4; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k < 5; k++) A[r][k] -= f * A[c][k]; }
  }
  const [tx, ty, s, r] = A.map((row, i) => row[4] / row[i]);
  return { tx, ty, s, r };
}

const half = (a) => {
  const o = new Float32Array((W / 2) * (H / 2));
  for (let y = 0; y < H / 2; y++) for (let x = 0; x < W / 2; x++) {
    const i = 2 * y * W + 2 * x;
    o[y * (W / 2) + x] = (a[i] + a[i + 1] + a[i + W] + a[i + W + 1]) / 4;
  }
  return o;
};

/**
 * Camera motion between two W×H frames: pan at the centre (dx, dy) and how far the frame edge moves from
 * zooming (dz), all in W×H pixels; null where there is too little texture. Zooms and turns move each part
 * of the frame differently, so this fits a model rather than averaging, and it searches a half-size copy
 * first so fast moves stay inside the search window.
 */
function shift(a, b) {
  const coarse = robustFit(matchBlocks(half(a), half(b), W / 2, H / 2, 20, 16, 6, () => [0, 0]));
  const g = coarse ?? { tx: 0, ty: 0, s: 0, r: 0 };
  const fit = robustFit(matchBlocks(a, b, W, H, 40, 30, 3, (x, y) => [2 * g.tx + g.s * x - g.r * y, 2 * g.ty + g.s * y + g.r * x]));
  return fit && { dx: fit.tx, dy: fit.ty, dz: (fit.s * W) / 2 };
}

/**
 * Throws with the shaking stretches and repeated frames of a video. `skip` holds frame numbers that move
 * everything on purpose (transitions, a fade-out); cuts are skipped on their own.
 * @param {string} file
 * @param {{ skip?: Set<number> }} [options]
 */
export async function checkMotion(file, { skip = new Set() } = {}) {
  const { width, height, fps } = probe(file);
  useShape(width, height);
  const px = width / W;
  const motion = [], diff = [];
  let prev = null;
  const n = await decode(file, (i, cur) => {
    if (prev) {
      let d = 0;
      for (let k = 0; k < cur.length; k += 7) d += Math.abs(cur[k] - prev[k]);
      diff[i] = d / (cur.length / 7);
      motion[i] = skip.has(i) || diff[i] > 25 ? null : shift(prev, cur);
    }
    prev = cur;
  });
  // Real shaking and hitches put the picture back within a few frames (the camera follows the frame number), so
  // the steps around them balance out against the trend; a mismeasured frame pair (little texture, overlays
  // changing) leaves an offset that never comes back, and is not a shake.
  /** Sum of steps i−1…i+2 minus the local trend (mean of the 12 steps around them, so shaking with a period of
   * 2 or 4 frames averages out exactly); null when a step there could not be measured. */
  const leftover = (i, k) => {
    let trend = 0, d = 0;
    for (let j = i - 5; j <= i + 6; j++) {
      if (!motion[j]) return null;
      trend += motion[j][k] / 12;
    }
    for (let j = i - 1; j <= i + 2; j++) d += motion[j][k] - trend;
    return d;
  };
  const shakes = [], repeats = [];
  for (let i = 2; i < n - 1; i++) {
    const [a, b, c] = [motion[i - 1], motion[i], motion[i + 1]];
    if (a && b && c) {
      // Shake: the frame-to-frame step reverses and comes back (more than 2 px at the video's size).
      for (const k of ["dx", "dy", "dz"]) {
        const r = b[k] - (a[k] + c[k]) / 2;
        if (Math.abs(r) * px <= 2 || Math.sign(b[k] - a[k]) === Math.sign(c[k] - b[k])) continue;
        const d = leftover(i, k);
        if (d === null || Math.abs(d) < Math.abs(r) / 2) shakes.push({ i, k, r: r * px });
      }
    }
    // Repeated frame: no change between two frames while the frames around them move.
    if (a && c && diff[i] < 0.05 && Math.hypot(a.dx, a.dy) * px > 1 && Math.hypot(c.dx, c.dy) * px > 1) repeats.push(i);
  }
  // Report shaking where it recurs (3+ frames reversing within a second); a single reversal is often a real direction change.
  const windows = [];
  for (const s of shakes) {
    const near = shakes.filter((o) => o.i >= s.i && o.i < s.i + fps);
    const frames = new Set(near.map((o) => o.i)).size;
    if (frames >= 3 && !windows.some((w) => s.i < w.to)) windows.push({ from: s.i, to: s.i + fps, n: frames, axis: [...new Set(near.map((o) => ({ dx: "左右", dy: "上下", dz: "推拉" })[o.k]))].join("/"), amp: Math.max(...near.map((o) => Math.abs(o.r))) });
  }
  const at = (f) => `${(f / fps).toFixed(1)} s`;
  const problems = [
    ...windows.map((w) => `shake ${at(w.from)}–${at(w.to)}: ${w.n} frames reverse (${w.axis}), up to ${w.amp.toFixed(1)} px`),
    ...(repeats.length ? [`repeated frames at ${repeats.slice(0, 12).map(at).join(", ")}${repeats.length > 12 ? ` (+${repeats.length - 12})` : ""}: a clip's frame rate does not match the video's, or a frame was rendered twice`] : []),
  ];
  if (problems.length) throw new Error(`motion: ${basename(file)}\n  ${problems.join("\n  ")}`);
  console.log(`motion: OK (${basename(file)}, ${n} frames at ${fps} fps)`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const args = process.argv.slice(2);
  const files = args.filter((a) => !a.startsWith("--"));
  const ranges = (args.find((a) => a.startsWith("--skip="))?.slice(7) ?? "").split(",").filter(Boolean).map((r) => r.split("-").map(Number));
  try {
    if (!files.length) throw new Error("Usage: node motion.mjs <video.mp4>… [--skip=12.0-13.2,30-31]");
    for (const f of files) {
      const { fps } = probe(f);
      const skip = new Set();
      for (const [a, b] of ranges) for (let i = Math.floor(a * fps); i <= Math.ceil(b * fps); i++) skip.add(i);
      await checkMotion(f, { skip });
    }
  } catch (e) {
    console.error(String(e.message ?? e));
    process.exit(1);
  }
}
