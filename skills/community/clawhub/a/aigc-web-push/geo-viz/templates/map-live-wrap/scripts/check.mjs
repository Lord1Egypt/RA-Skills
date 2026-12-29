#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const wrapPath = fs.existsSync(path.join(root, "wrap.json"))
  ? path.join(root, "wrap.json")
  : path.join(root, "wrap.example.json");

function fail(msg) {
  console.error("check failed:", msg);
  process.exit(1);
}

function warn(msg) {
  console.warn("check warn:", msg);
}

const wrap = JSON.parse(fs.readFileSync(wrapPath, "utf8"));
if (!wrap.video) fail("需要 video");
if (!(Number(wrap.videoDurationSec) > 0)) fail("需要 videoDurationSec > 0");

const width = Number(wrap.width) || 1920;
const height = Number(wrap.height) || 1080;
if (width < 1280 || height < 720) {
  fail(`画幅 ${width}×${height} 过低，易糊（建议 ≥1280×720，默认 1920×1080）`);
}

if (wrap.grade != null) {
  const baseAllowed = ["saturate", "brightness", "contrast", "hueRotateDeg", "tintColor", "tintOpacity", "tintBlendMode", "applyToSkins"];
  const blends = ["normal", "multiply", "screen", "overlay", "soft-light"];
  const skins = ["plane", "satellite", "satellite3d", "building3d", "street"];
  const validateFields = (grade, label, timed) => {
    if (!grade || typeof grade !== "object" || Array.isArray(grade)) fail(`${label} 须为对象`);
    const allowed = timed ? [...baseAllowed, "startSec", "endSec"] : baseAllowed;
    for (const k of Object.keys(grade)) {
      if (!allowed.includes(k)) fail(`${label}.${k}: 未知字段（${allowed.join("|")}）`);
    }
    if (!baseAllowed.filter((k) => k !== "applyToSkins").some((k) => grade[k] != null)) {
      fail(`${label} 至少填写一个调色字段`);
    }
    for (const k of ["saturate", "brightness", "contrast"]) {
      if (grade[k] != null && (typeof grade[k] !== "number" || !Number.isFinite(grade[k]) || grade[k] < 0)) {
        fail(`${label}.${k} 须为 ≥0 的数字`);
      }
    }
    if (grade.hueRotateDeg != null && (typeof grade.hueRotateDeg !== "number" || !Number.isFinite(grade.hueRotateDeg))) {
      fail(`${label}.hueRotateDeg 须为数字`);
    }
    if ((grade.tintColor == null) !== (grade.tintOpacity == null)) {
      fail(`${label}.tintColor 与 tintOpacity 必须同时填写`);
    }
    if (grade.tintColor != null && (typeof grade.tintColor !== "string" || !grade.tintColor.trim())) {
      fail(`${label}.tintColor 须为非空 CSS 颜色字符串`);
    }
    if (grade.tintOpacity != null && (typeof grade.tintOpacity !== "number" || !Number.isFinite(grade.tintOpacity) || grade.tintOpacity < 0 || grade.tintOpacity > 1)) {
      fail(`${label}.tintOpacity 须为 0–1 的数字`);
    }
    if (grade.tintBlendMode != null && !blends.includes(grade.tintBlendMode)) {
      fail(`${label}.tintBlendMode 须为 ${blends.join("|")}`);
    }
    if (grade.tintBlendMode != null && grade.tintColor == null) {
      fail(`${label}.tintBlendMode 只在填写 tintColor/tintOpacity 时有效`);
    }
    if (timed && grade.applyToSkins != null) {
      fail(`${label}.applyToSkins 只能用于整段 grade 对象；时间段数组本身已限定范围`);
    }
    if (grade.applyToSkins != null && (!Array.isArray(grade.applyToSkins) || !grade.applyToSkins.length || grade.applyToSkins.some((skin) => !skins.includes(skin)))) {
      fail(`${label}.applyToSkins 须为非空数组：${skins.join("|")}`);
    }
  };

  if (Array.isArray(wrap.grade)) {
    if (!wrap.grade.length) fail("grade 数组不能为空；整段调色请使用对象");
    const segments = wrap.grade.map((grade, i) => {
      const label = `grade[${i}]`;
      validateFields(grade, label, true);
      if (typeof grade.startSec !== "number" || typeof grade.endSec !== "number" || !Number.isFinite(grade.startSec) || !Number.isFinite(grade.endSec)) {
        fail(`${label} 须填写数字 startSec/endSec`);
      }
      if (!(grade.startSec >= 0) || !(grade.endSec > grade.startSec)) {
        fail(`${label} 时间区间无效`);
      }
      if (grade.endSec > Number(wrap.videoDurationSec) + 0.05) {
        fail(`${label} 超出底片时长`);
      }
      return grade;
    }).sort((a, b) => a.startSec - b.startSec);
    for (let i = 1; i < segments.length; i++) {
      if (segments[i].startSec < segments[i - 1].endSec) fail("grade 时间区间不得重叠");
    }
  } else {
    validateFields(wrap.grade, "grade", false);
  }
}

const videoAbs = path.resolve(root, wrap.video);
const usingReal = path.basename(wrapPath) === "wrap.json";
if (usingReal && !fs.existsSync(videoAbs)) {
  fail(`找不到底片: ${videoAbs}`);
}

const needsSkinTimeline = wrap.grade && !Array.isArray(wrap.grade) && Array.isArray(wrap.grade?.applyToSkins);
if (usingReal && needsSkinTimeline) {
  const recordPath = path.join(path.dirname(videoAbs), "map-live-record.json");
  let ok = false;
  try {
    const record = JSON.parse(fs.readFileSync(recordPath, "utf8"));
    ok = Array.isArray(record.timeline) && record.timeline.some((k) => k && Number.isFinite(Number(k.t)));
    const recordDuration = Number(record.summary?.durationSec);
    if (ok && Number.isFinite(recordDuration) && Math.abs(recordDuration - Number(wrap.videoDurationSec)) > 0.6) {
      fail(`map-live-record.json 时长 ${recordDuration.toFixed(2)}s 与 videoDurationSec=${wrap.videoDurationSec} 不一致；请重录或改用手工时间段`);
    }
  } catch {}
  if (!ok) fail("grade.applyToSkins 需要底片旁的 map-live-record.json（由 map-live npm run record 生成）");
}

if (fs.existsSync(videoAbs)) {
  try {
    const out = execFileSync(
      "ffprobe",
      [
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height:format=duration",
        "-of",
        "json",
        videoAbs,
      ],
      { encoding: "utf8" }
    );
    const j = JSON.parse(out);
    const stream = (j.streams && j.streams[0]) || {};
    const vw = Number(stream.width);
    const vh = Number(stream.height);
    const dur = Number(j.format?.duration);
    if (vw > 0 && vh > 0) {
      console.log(`底片 ${vw}×${vh}` + (dur > 0 ? ` · ${dur.toFixed(2)}s` : ""));
      if (vw < width * 0.92 || vh < height * 0.92) {
        warn(
          `底片 ${vw}×${vh} 小于 wrap ${width}×${height}，包装会放大变糊；请用 W/H≥${width}×${height} 重跑 map-live npm run record`
        );
      }
      if (dur > 0) {
        const drift = Math.abs(dur - Number(wrap.videoDurationSec));
        if (drift > 0.6) {
          warn(
            `videoDurationSec=${wrap.videoDurationSec} 与底片时长 ${dur.toFixed(2)}s 相差 ${drift.toFixed(2)}s，请改 wrap.json`
          );
        }
      }
    }
  } catch {
    warn("无 ffprobe 或探测失败，跳过底片分辨率/时长核对");
  }
}

for (const c of wrap.captions || []) {
  if (!(c.endSec > c.startSec)) fail(`字幕区间无效: ${JSON.stringify(c)}`);
  if (c.startSec < 0 || c.endSec > wrap.videoDurationSec + 0.05) {
    fail(`字幕超出底片时长: ${JSON.stringify(c)}`);
  }
}
for (const m of wrap.markers || []) {
  if (!(m.atSec >= 0) || m.atSec > wrap.videoDurationSec) {
    fail(`marker 时间无效: ${JSON.stringify(m)}`);
  }
}

if (wrap.narration) {
  const p = path.resolve(root, wrap.narration);
  if (usingReal && !fs.existsSync(p)) {
    fail(`找不到旁白: ${p}`);
  }
}

console.log("check ok", path.relative(process.cwd(), wrapPath), `${width}×${height}`);
