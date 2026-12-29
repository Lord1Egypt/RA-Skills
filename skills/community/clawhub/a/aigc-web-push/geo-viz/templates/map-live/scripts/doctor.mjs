#!/usr/bin/env node
/**
 * 一键体检：brief/runtime/清晰度 URL/作品 raw·audio·wrap 目录是否就绪。
 * 用法：node scripts/doctor.mjs [brief路径] [km]
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const workRoot = path.resolve(root, "..");
const briefArg = process.argv[2];
const kmArg = process.argv[3];

console.log("=== map-live doctor ===");
console.log("map-live:", root);
console.log("work:", workRoot);

const check = spawnSync(
  process.execPath,
  [path.join(root, "scripts/check.mjs"), briefArg, kmArg].filter(Boolean),
  { encoding: "utf8", cwd: root }
);
process.stdout.write(check.stdout || "");
process.stderr.write(check.stderr || "");
if (check.status !== 0) {
  console.error("doctor: check 未通过");
  process.exit(check.status || 1);
}

const runtime = path.join(root, "runtime/config.js");
if (!fs.existsSync(runtime)) {
  console.warn("doctor warn: 尚无 runtime/config.js，请先 npm run prepare-runtime / serve");
} else {
  const s = fs.readFileSync(runtime, "utf8");
  const need = ["headingMode", "smooth", "clarity", "mapStyle", "durationSec"];
  for (const k of need) {
    if (!s.includes(k)) console.warn("doctor warn: runtime 缺少字段", k);
  }
  const hasTimeline = /"timeline"\s*:\s*\[/.test(s);
  const hasShots = /"shots"\s*:\s*\[/.test(s);
  if (!hasTimeline && !hasShots) {
    console.warn("doctor warn: runtime 既无 timeline 也无 shots（路线模式应有 shots，关键帧模式应有 timeline）");
  }
  if (hasTimeline) console.log("runtime mode: timeline");
  else if (hasShots) console.log("runtime mode: route/shots");
  if (/amapWebServiceKey/.test(s)) {
    console.error("doctor failed: runtime/config.js 含 amapWebServiceKey（仅允许 Node prepare，禁止下发浏览器）");
    process.exit(1);
  }
  console.log("runtime: ok");
}

const cred = path.join(root, "credentials.json");
if (!fs.existsSync(cred)) {
  console.warn("doctor warn: 无 credentials.json（在线渲染出片前必填）");
} else {
  const j = JSON.parse(fs.readFileSync(cred, "utf8"));
  if (!j.amapWebKey || String(j.amapWebKey).includes("你的")) {
    console.warn("doctor warn: amapWebKey 未配置");
  } else console.log("credentials: web key present");
  if (!j.amapSecurityJsCode || String(j.amapSecurityJsCode).includes("你的")) {
    console.warn("doctor warn: amapSecurityJsCode 未配置");
  }
  if (!j.amapWebServiceKey) {
    console.warn("doctor warn: 无 amapWebServiceKey（仍可浏览器规划，建议配置以便 prepare 预取）");
  }
}

const raw = path.join(workRoot, "raw/map-live.mp4");
const audio = path.join(workRoot, "audio");
const wrapDir = path.join(workRoot, "map-live-wrap");
const outDir = path.join(workRoot, "out");

console.log("--- pipeline ---");
console.log(fs.existsSync(raw) ? "raw/map-live.mp4: 已有" : "raw/map-live.mp4: 缺失（npm run record）");
console.log(fs.existsSync(audio) ? `audio/: ${fs.readdirSync(audio).join(", ") || "空"}` : "audio/: 缺失");
console.log(fs.existsSync(wrapDir) ? "map-live-wrap/: 已有" : "map-live-wrap/: 缺失（从 templates 拷贝）");
console.log(fs.existsSync(outDir) ? "out/: 已有" : "out/: 缺失");

console.log("--- hard limits ---");
console.log("- 交片：关键帧时间轴 + forceWebGL + setZoomAndCenter + __renderAt 逐帧截图");
console.log("- 预览与交片同一时间轴；路线只是 timeline 生成器之一");
console.log("- QA：baseRender=w、zoomEnable=true、zoomMismatch=0");
console.log("- 楼块三维需硬件加速；无加速常掉平面（仍可出片）");
console.log("- 高德 JS API 无开发者全景街景");
console.log("- 三维验收须在有硬件加速的桌面浏览器");

if (check.status === 0) {
  console.log("doctor ok（参数与质量报告已通过；成片仍取决于底片与 wrap）");
}
