#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const wrapPath = fs.existsSync(path.join(root, "wrap.json"))
  ? path.join(root, "wrap.json")
  : path.join(root, "wrap.example.json");
const wrap = JSON.parse(fs.readFileSync(wrapPath, "utf8"));
const pub = path.join(root, "public");
fs.mkdirSync(pub, { recursive: true });

function warnVideoResolution(srcAbs) {
  const wantW = Number(wrap.width) || 1920;
  const wantH = Number(wrap.height) || 1080;
  try {
    const out = execFileSync(
      "ffprobe",
      [
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "csv=p=0",
        srcAbs,
      ],
      { encoding: "utf8" }
    ).trim();
    const [w, h] = out.split(",").map(Number);
    if (!(w > 0 && h > 0)) return;
    console.log(`底片实际 ${w}×${h} / wrap 合成画布 ${wantW}×${wantH}`);
    if (w < wantW * 0.92 || h < wantH * 0.92) {
      console.warn(
        `prepare-public warn: 底片偏小（${w}×${h}），包装会放大变糊。请用 W/H≥${wantW}×${wantH} 重跑 map-live npm run record`
      );
    }
  } catch {
    // ffprobe 可选；无则跳过
  }
}

function readSkinTimeline(videoAbs) {
  const recordPath = path.join(path.dirname(videoAbs), "map-live-record.json");
  if (!fs.existsSync(recordPath)) return null;
  try {
    const record = JSON.parse(fs.readFileSync(recordPath, "utf8"));
    if (!Array.isArray(record.timeline)) return null;
    const timeline = record.timeline
      .filter((k) => k && Number.isFinite(Number(k.t)))
      .map((k) => ({ t: Number(k.t), skin: typeof k.skin === "string" ? k.skin : "plane" }))
      .sort((a, b) => a.t - b.t);
    return timeline.length ? timeline : null;
  } catch {
    return null;
  }
}

function copyAs(srcRel, destName) {
  if (!srcRel) return false;
  const src = path.resolve(root, srcRel);
  if (!fs.existsSync(src)) {
    console.warn("跳过（文件尚无）:", path.relative(root, src));
    return false;
  }
  fs.copyFileSync(src, path.join(pub, destName));
  console.log("public ←", path.relative(root, src), "→", destName);
  if (destName === "map-live.mp4") warnVideoResolution(src);
  return true;
}

const narrExt = (path.extname(wrap.narration || "") || ".mp3").toLowerCase();
const musicExt = (path.extname(wrap.music || "") || ".mp3").toLowerCase();

const usingRealWrap = path.basename(wrapPath) === "wrap.json";
if (usingRealWrap) {
  if (!copyAs(wrap.video, "map-live.mp4")) {
    console.error("prepare-public failed: 缺少底片", wrap.video);
    process.exit(1);
  }
  if (wrap.narration && !copyAs(wrap.narration, "narration" + narrExt)) {
    console.error("prepare-public failed: 缺少旁白", wrap.narration);
    process.exit(1);
  }
  if (wrap.music) copyAs(wrap.music, "music" + musicExt);
} else {
  copyAs(wrap.video, "map-live.mp4");
  if (wrap.narration) copyAs(wrap.narration, "narration" + narrExt);
  if (wrap.music) copyAs(wrap.music, "music" + musicExt);
}

const runtime = { ...wrap };
const videoAbs = path.resolve(root, wrap.video);
const skinTimeline = readSkinTimeline(videoAbs);
const needsSkinTimeline = wrap.grade && !Array.isArray(wrap.grade) && Array.isArray(wrap.grade.applyToSkins);
if (skinTimeline) runtime.skinTimeline = skinTimeline;
else delete runtime.skinTimeline;
if (usingRealWrap && needsSkinTimeline && !skinTimeline) {
  console.error("prepare-public failed: grade.applyToSkins 需要底片旁的 map-live-record.json（由 map-live npm run record 生成）");
  process.exit(1);
}

fs.writeFileSync(
  path.join(root, "src/wrap.runtime.json"),
  JSON.stringify(runtime, null, 2) + "\n",
  "utf8"
);
console.log("wrote src/wrap.runtime.json");
console.log("prepare-public ok");
