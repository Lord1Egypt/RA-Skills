// mapkit.mjs — 技能内置的高德嵌入地图工具层（自包含，随技能分发）。
// 能力：批量取真实 GCJ-02 坐标与 POI id / 生成嵌入 iframe URL 与导航跳转链接并 HTTP 实测 / 多图池调度。
// 规则：所有坐标与地图 URL 一律由内置 scripts/mapkit/*.js 产出，不自造 URL、不手拼参数、不编造坐标。
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
export const MAPKIT_DIR = join(HERE, "mapkit");

export const EMBED_TOOL_URL = "https://www.amap.com/ssr/embed-tool";
export const EMBED_DOC_URL = "https://lbs.amap.com/api/uri-api/guide/embedded-map/summarize";

export function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const v = argv[i + 1];
      if (v === undefined || v.startsWith("--")) out[k] = true;
      else {
        if (Object.hasOwn(out, k)) out[k] = Array.isArray(out[k]) ? [...out[k], v] : [out[k], v];
        else out[k] = v;
        i++;
      }
    } else out._.push(a);
  }
  return out;
}

export function requireMapKit() {
  const dir = MAPKIT_DIR;
  if (!existsSync(join(dir, "get-poi.js")) || !existsSync(join(dir, "build-embed.js"))) {
    console.error(
      "内置地图工具缺失（需要 scripts/mapkit/get-poi.js 与 scripts/mapkit/build-embed.js）：请重新解压技能压缩包恢复。"
    );
    process.exit(2);
  }
  console.error(`内置地图工具：scripts/mapkit（高德嵌入地图，自包含，无需安装其他技能或 API Key）`);
  return dir;
}

// 调内置 get-poi.js --batch：一次浏览器会话拾完全部点位，返回真实 GCJ-02 坐标与 POI id。
export function getPois(kitDir, names, city) {
  const args = [join(kitDir, "get-poi.js"), "--batch", ...names, "--city", String(city), "--json"];
  let out;
  try {
    out = execFileSync(process.execPath, args, { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] });
  } catch (e) {
    console.error("内置 get-poi.js 运行失败：\n" + ((e.stderr && e.stderr.toString()) || e.message));
    process.exit(1);
  }
  return JSON.parse(out).map((p) => ({
    query: p.query,
    id: p.id || "",
    name: p.name || p.query,
    lng: String(p.longitude ?? p.lng ?? ""),
    lat: String(p.latitude ?? p.lat ?? ""),
    address: p.address || "",
    cityname: p.cityname || "",
  }));
}

// 调内置 build-embed.js --batch ... --check --iframe --html：生成并当场实测（HTTP 200、无 X-Frame-Options）。
export function buildBatch(kitDir, items) {
  const dir = mkdtempSync(join(tmpdir(), "amap-embed-batch-"));
  const file = join(dir, "batch.json");
  writeFileSync(file, JSON.stringify(items, null, 2));
  let stdout = "";
  let stderr = "";
  try {
    stdout = execFileSync(
      process.execPath,
      [join(kitDir, "build-embed.js"), "--batch", file, "--check", "--iframe", "--html"],
      { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] }
    );
  } catch (e) {
    stdout = (e.stdout || "").toString();
    stderr = (e.stderr || "").toString();
    if (!stdout.trim().startsWith("[")) {
      console.error("内置 build-embed.js 运行失败：\n" + (stderr || e.message));
      process.exit(1);
    }
  }
  const results = JSON.parse(stdout);
  const srcLine = stderr.split("\n").find((l) => l.includes("source"));
  if (srcLine) console.error(srcLine.trim());
  const bad = results.filter((r) => !r.ok);
  if (bad.length) {
    for (const b of bad) console.error(`[地图 URL 校验失败] ${b.form} ${b.label || ""}: ${(b.problems || []).join("；")}`);
    process.exit(1);
  }
  return results;
}

// 把「名字或带坐标的点」统一解析成带真实坐标、POI id、地址的点。
export function resolvePoints(kitDir, points, city) {
  const list = points.map((p) => (typeof p === "string" ? { name: p } : { ...p }));
  const missing = list.filter((p) => !(p.lng && p.lat));
  if (missing.length) {
    const got = getPois(kitDir, missing.map((p) => p.name), city);
    const byQuery = new Map(got.map((g) => [g.query, g]));
    for (const p of list) {
      if (p.lng && p.lat) continue;
      const g = byQuery.get(p.name);
      if (!g || !g.lng || !g.lat) {
        console.error(`取不到「${p.name}」的坐标：换个更具体的名字重试，不要编造坐标。`);
        process.exit(1);
      }
      Object.assign(p, { id: g.id, lng: g.lng, lat: g.lat, resolvedName: g.name, address: p.address || g.address, cityname: g.cityname });
    }
  }
  return list.map((p) => ({ ...p, title: p.title || p.name }));
}

export function coordOf(p) {
  return `${p.lng},${p.lat},${p.title || p.name}`;
}
