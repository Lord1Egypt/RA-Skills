#!/usr/bin/env node
/**
 * 在线底片录制（锁定）：Chrome + CDP
 * 每帧 window.__renderAt(t) → Page.captureScreenshot → ffmpeg → ../raw/map-live.mp4
 * 用法：先 npm run serve，再另开终端 npm run record
 * CLI: --url= --out= --port= --serve= --fps= --w= --h= --smoke
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const rawDir = path.resolve(root, "..", "raw");
const qaDir = path.resolve(root, "qa");

function arg(name, fallback) {
  const flag = process.argv.find((a) => a.startsWith(`--${name}=`));
  return flag ? flag.slice(name.length + 3) : fallback;
}

function findChrome() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) return process.env.CHROME;
  const cands = [
    "C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe",
    "C:\\\\Program Files (x86)\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ];
  for (const c of cands) if (fs.existsSync(c)) return c;
  throw new Error("找不到 Chrome");
}

function readDurationFallback() {
  try {
    const js = fs.readFileSync(path.join(root, "runtime", "config.js"), "utf8");
    const m = js.match(/durationSec\s*[:=]\s*(\d+)/);
    if (m) return Number(m[1]);
  } catch (_) {}
  return 90;
}

async function waitPort(port, ms = 25000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (r.ok) return await r.json();
    } catch (_) {}
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error("CDP 端口未就绪");
}

async function cdpConnect(wsUrl) {
  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = (e) => rej(e);
  });
  let nextId = 1;
  const pending = new Map();
  const events = [];
  ws.onmessage = (ev) => {
    const msg = JSON.parse(String(ev.data));
    if (msg.id != null && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    } else if (msg.method) {
      events.push(msg);
    }
  };
  function send(method, params = {}) {
    const id = nextId++;
    ws.send(JSON.stringify({ id, method, params }));
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      setTimeout(() => {
        if (pending.has(id)) {
          pending.delete(id);
          reject(new Error("CDP timeout: " + method));
        }
      }, 180000);
    });
  }
  return { ws, send };
}

async function evalAwait(send, expression) {
  let last;
  for (let i = 0; i < 3; i++) {
    try {
      return await send("Runtime.evaluate", {
        expression,
        awaitPromise: true,
        returnByValue: true,
      });
    } catch (e) {
      last = e;
      await new Promise((r) => setTimeout(r, 800));
    }
  }
  throw last || new Error("eval failed");
}

function sha1(buf) {
  return crypto.createHash("sha1").update(buf).digest("hex");
}

/** 读 prepare 写出的 clarity，使 brief.recWidth/recHeight 自动进录制视口 */
function readClarityFromRuntime() {
  const p = path.join(root, "runtime/config.js");
  if (!fs.existsSync(p)) return null;
  try {
    const s = fs.readFileSync(p, "utf8");
    const m = s.match(/window\.__MAP_LIVE__\s*=\s*(\{[\s\S]*\})\s*;?\s*$/);
    if (!m) return null;
    const cfg = JSON.parse(m[1]);
    return cfg.clarity || null;
  } catch {
    return null;
  }
}

async function main() {
  const PORT = Number(arg("port", process.env.CDP_PORT || "9333"));
  const SERVE_PORT = Number(arg("serve", process.env.PORT || process.env.SERVE_PORT || "8765"));
  const FPS = Math.max(12, Math.min(60, Number(arg("fps", process.env.FPS || "30"))));
  const clarityRt = readClarityFromRuntime();
  const W = Number(
    arg("w", process.env.W || (clarityRt?.width != null ? String(clarityRt.width) : "1920"))
  );
  const H = Number(
    arg("h", process.env.H || (clarityRt?.height != null ? String(clarityRt.height) : "1080"))
  );
  const SMOKE = process.argv.includes("--smoke");
  const SOFT_RETRY = Number(process.env.SOFT_RETRY || 1);
  const SOFT_EXTRA_MS = Number(process.env.SOFT_EXTRA_MS || 280);
  // nopreview=1：交片截帧不跑预览 rAF，避免与 __renderAt 抢镜头
  const MAP_URL = arg(
    "url",
    process.env.MAP_URL || `http://127.0.0.1:${SERVE_PORT}/?clean=1&nopreview=1`
  );
  const OUT_DIR = arg("out", rawDir);
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.mkdirSync(qaDir, { recursive: true });

  try {
    const ping = await fetch(`http://127.0.0.1:${SERVE_PORT}/`);
    if (!ping.ok) throw new Error(String(ping.status));
  } catch {
    throw new Error(`请先在本目录 npm run serve（http://127.0.0.1:${SERVE_PORT}）`);
  }

  const chrome = findChrome();
  const userData = arg(
    "profile",
    process.env.CHROME_USER_DATA ||
      (process.platform === "win32"
        ? path.join(process.env.TEMP || "C:\\\\Temp", "map-live-record-profile")
        : path.join(OUT_DIR, ".chrome-record-profile"))
  );
  fs.mkdirSync(userData, { recursive: true });

  console.log("[record] chrome", chrome);
  console.log("[record] url", MAP_URL);
  console.log("[record] viewport", `${W}x${H}@${FPS}`);

  const child = spawn(
    chrome,
    [
      `--remote-debugging-port=${PORT}`,
      `--user-data-dir=${userData}`,
      `--window-size=${W},${H}`,
      "--no-first-run",
      "--no-default-browser-check",
      "--autoplay-policy=no-user-gesture-required",
      "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding",
      "--hide-scrollbars",
      "--use-gl=angle",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
      MAP_URL,
    ],
    { stdio: "ignore", detached: true }
  );
  child.unref();

  const ver = await waitPort(PORT);
  console.log("[record] browser", ver.Browser || ver);

  const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
  const page =
    list.find(
      (t) =>
        t.type === "page" &&
        (String(t.url || "").includes(`:${SERVE_PORT}`) ||
          String(t.url || "").includes(`127.0.0.1:${SERVE_PORT}`))
    ) || list.find((t) => t.type === "page");
  if (!page?.webSocketDebuggerUrl) throw new Error("无页面 target");

  const { ws, send } = await cdpConnect(page.webSocketDebuggerUrl);
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width: W,
    height: H,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await new Promise((r) => setTimeout(r, 1500));

  const waitReady = `
    (async () => {
      const t0 = Date.now();
      while (Date.now() - t0 < 180000) {
        if (window.__pushError) return { ready: false, err: window.__pushError };
        if (window.__pushReady && typeof window.__renderAt === 'function') {
          return {
            ready: true,
            baseRender: window.__baseRender || document.body.dataset.baseRender || null,
            zoomEnable: window.__amap && window.__amap.getStatus && window.__amap.getStatus().zoomEnable,
            duration: typeof window.__getDuration === 'function' ? window.__getDuration() : null,
            timeline: window.__mapLive && window.__mapLive.getTimeline ? window.__mapLive.getTimeline() : null,
            meta: window.__nativeMeta || null,
            ms: Date.now() - t0,
          };
        }
        await new Promise(r => setTimeout(r, 400));
      }
      return {
        ready: false,
        st: window.__mapLive && window.__mapLive.getState && window.__mapLive.getState(),
        err: window.__pushError || 'timeout',
      };
    })()
  `;
  const readyRes = await evalAwait(send, waitReady);
  const rv = readyRes.result?.value;
  if (!rv?.ready) {
    console.error("[record] map not ready", rv);
    throw new Error("地图未就绪或缺少 __renderAt：" + JSON.stringify(rv));
  }
  if (rv.baseRender === "d") {
    throw new Error("ABORT baseRender=d（DOM 渲染器）— 浮点 zoom 会吸成整数来回跳");
  }
  if (rv.zoomEnable === false) {
    throw new Error("ABORT zoomEnable=false — 程序化 setZoom 会被忽略");
  }

  const duration = Number(rv.duration) > 0 ? Number(rv.duration) : readDurationFallback();
  const totalFrames = Math.max(1, Math.round(duration * FPS));
  const endFrame = SMOKE ? Math.min(totalFrames, 90) : totalFrames;
  console.log("[record] ready", {
    baseRender: rv.baseRender,
    duration,
    frames: endFrame,
    meta: rv.meta,
  });

  // 冒烟：确认浮点 zoom 能跟上时间轴
  const primeT = Math.min(duration * 0.2, 8);
  const primes = [];
  for (const tt of [primeT, primeT + 0.4, primeT + 0.8]) {
    if (tt > duration) break;
    const pr = await evalAwait(
      send,
      `(async () => window.__renderAt(${tt}))()`
    );
    primes.push(pr.result?.value);
  }
  const badPrime = primes.filter(
    (r) => r && Math.abs(Number(r.zoom) - Number(r.zoomWant)) > 0.05
  );
  if (badPrime.length >= 2) {
    throw new Error("ABORT zoom 跟不上时间轴: " + JSON.stringify(badPrime));
  }
  const snapish =
    primes.length >= 2 &&
    primes.every((r) => {
      if (!r) return false;
      const g = Number(r.zoom);
      const w = Number(r.zoomWant);
      return Math.abs(g - Math.round(g)) < 0.02 && Math.abs(w - Math.round(w)) > 0.08;
    });
  if (snapish) {
    throw new Error("ABORT 疑似整数级吸附: " + JSON.stringify(primes.map((r) => r && r.zoom)));
  }

  const mp4 = path.join(OUT_DIR, "map-live.mp4");
  const ff = spawn(
    "ffmpeg",
    [
      "-y",
      "-f",
      "image2pipe",
      "-framerate",
      String(FPS),
      "-i",
      "pipe:0",
      "-an",
      "-c:v",
      "libx264",
      "-preset",
      "veryfast",
      "-crf",
      "20",
      "-pix_fmt",
      "yuv420p",
      "-r",
      String(FPS),
      "-movflags",
      "+faststart",
      mp4,
    ],
    { stdio: ["pipe", "pipe", "pipe"] }
  );
  let ffErr = "";
  ff.stderr.on("data", (d) => {
    ffErr += String(d);
  });

  let zoomMismatch = 0;
  let consecutiveMismatch = 0;
  let dupWhileMoving = 0;
  let prevSha = null;
  let lastDir = 0;
  let actualReversals = 0;
  const report = [];
  const t0 = Date.now();

  try {
    for (let f = 0; f < endFrame; f++) {
      const t = f / FPS;
      const openOpt = f === 0 ? ",{open:true}" : "";
      let st = (
        await evalAwait(send, `(async () => window.__renderAt(${t}${openOpt}))()`)
      ).result?.value;
      if (!st) throw new Error("空 __renderAt 返回 @f=" + f);

      let shot = await send("Page.captureScreenshot", {
        format: "jpeg",
        quality: 90,
        fromSurface: true,
      });
      let buf = Buffer.from(shot.data, "base64");

      for (let attempt = 0; attempt < SOFT_RETRY; attempt++) {
        if ((st.incomplete || 0) <= 8) break;
        await evalAwait(send, `(async () => window.__extraSettle(${SOFT_EXTRA_MS}))()`);
        shot = await send("Page.captureScreenshot", {
          format: "jpeg",
          quality: 90,
          fromSurface: true,
        });
        buf = Buffer.from(shot.data, "base64");
        st = {
          ...st,
          incomplete: (
            await evalAwait(
              send,
              `Number(document.body.dataset.tileIncomplete || 0)`
            )
          ).result?.value,
        };
      }

      const zErr = Math.abs(Number(st.zoom) - Number(st.zoomWant));
      if (zErr > 0.02) {
        zoomMismatch++;
        consecutiveMismatch++;
      } else {
        consecutiveMismatch = 0;
      }
      if (consecutiveMismatch >= 12) {
        throw new Error(
          `ABORT zoom stuck: ${consecutiveMismatch} 帧 |z-zWant|>0.02 @f=${f} want=${st.zoomWant} got=${st.zoom}`
        );
      }

      const sha = sha1(buf);
      if (prevSha && sha === prevSha && (st.moved || st.zChanged)) dupWhileMoving++;
      prevSha = sha;

      const d = Number(st.zoom) - (report.length ? report[report.length - 1].zoom : Number(st.zoom));
      const dir = Math.abs(d) < 1e-3 ? 0 : Math.sign(d);
      if (dir !== 0 && lastDir !== 0 && dir !== lastDir) actualReversals++;
      if (dir !== 0) lastDir = dir;

      report.push({
        f,
        t: +t.toFixed(3),
        zoom: +Number(st.zoom).toFixed(3),
        zoomWant: +Number(st.zoomWant).toFixed(3),
        zoomErr: +zErr.toFixed(3),
        kind: st.kind,
        settleMs: st.waitedMs,
        incomplete: st.incomplete,
      });

      if (!ff.stdin.write(buf)) {
        await new Promise((r) => ff.stdin.once("drain", r));
      }

      if (f % 30 === 0 || f === endFrame - 1) {
        const elapsed = (Date.now() - t0) / 1000;
        const rate = (f + 1) / Math.max(0.001, elapsed);
        console.log(
          `[record] f=${f}/${endFrame} t=${t.toFixed(2)} z=${Number(st.zoom).toFixed(3)} want=${Number(st.zoomWant).toFixed(3)} err=${zErr.toFixed(3)} rate=${rate.toFixed(1)}fps mm=${zoomMismatch}`
        );
      }
    }
  } finally {
    try {
      ff.stdin.end();
    } catch (_) {}
    await new Promise((r) => {
      ff.on("close", r);
      setTimeout(r, 60000);
    });
  }

  if (ff.exitCode && ff.exitCode !== 0) {
    console.error(ffErr.slice(-2000));
    throw new Error("ffmpeg 失败 exit=" + ff.exitCode);
  }
  if (!fs.existsSync(mp4) || fs.statSync(mp4).size < 1000) {
    throw new Error("mp4 未生成或过小");
  }

  const summary = {
    zoomMode: "nativeLive",
    interp: "linear",
    baseRender: rv.baseRender,
    frames: endFrame,
    fps: FPS,
    width: W,
    height: H,
    durationSec: duration,
    out: mp4,
    zoomMismatchFrames: zoomMismatch,
    actualZoomDirectionReversals: actualReversals,
    duplicateFramesWhileCameraMoving: dupWhileMoving,
    // 交片不得用「冻帧」顶替运镜；叙事停顿用 brief holdSec / 同机位关键帧（与本字段无关）
    freezeFrameUsed: false,
    smoke: SMOKE,
  };
  const reportPath = path.join(qaDir, "report-native.json");
  fs.writeFileSync(
    reportPath,
    JSON.stringify({ summary, sample: report.filter((_, i) => i % 30 === 0) }, null, 2)
  );
  fs.writeFileSync(
    path.join(OUT_DIR, "map-live-record.json"),
    JSON.stringify({ at: new Date().toISOString(), url: MAP_URL, summary, timeline: rv.timeline || null }, null, 2)
  );

  try {
    await send("Browser.close");
  } catch (_) {}
  try {
    ws.close();
  } catch (_) {}
  try {
    process.kill(child.pid);
  } catch (_) {}

  console.log("[record] SUMMARY", JSON.stringify(summary));
  if (zoomMismatch > 0) {
    console.warn("[record] WARN zoomMismatchFrames=", zoomMismatch);
  }
  if (dupWhileMoving > 0) {
    console.warn("[record] WARN duplicateFramesWhileCameraMoving=", dupWhileMoving);
  }
  console.log("[record] OK", mp4);
}

main().catch((e) => {
  console.error("[record] FAIL", e.message || e);
  process.exit(1);
});
