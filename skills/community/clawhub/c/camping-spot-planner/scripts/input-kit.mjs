import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { parseArgs } from "./mapkit.mjs";

const SPECS = {
  "citywalk-route-planner": { required: ["city", "points"], list: { point: "points" }, text: ["theme", "slug"] },
  "weekend-kids-trip": { required: ["city", "destination"], text: ["kid_age", "nearby_searches", "nearby_radius"] },
  "camping-spot-planner": { required: ["city", "camp"], text: ["travel_mode", "start", "nearby_searches", "nearby_radius", "checklist", "tips"] },
  "food-tour-checklist": { required: ["city", "stops"], list: { stop: "stops" }, text: ["theme", "slug"] },
  "concert-survival-guide": { required: ["city", "venue"], text: ["event_name", "date", "start_time", "end_time", "nearby_searches", "nearby_radius", "timeline", "tips"] },
  "house-hunting-commute": { required: ["city", "workplace", "communities"], list: { community: "communities" }, text: ["mode", "nearby_search", "nearby_radius"] },
  "event-invitation-builder": { required: ["city", "date", "venue"], text: ["title", "event_type", "time", "subtitle", "note", "modes"] },
  "store-locator-generator": { required: ["city"], text: ["store", "hours", "tags", "transit", "nearby_search", "nearby_radius", "stores"] },
  "china-vibe-coding-map": { required: ["city", "place"], text: ["keyword", "stack", "before", "project"] },
  "contact-page-builder": { required: ["city", "company", "address"], text: ["phone", "email", "hours", "stacks"] },
  "blog-travel-map": { required: ["city", "points"], list: { point: "points" }, text: ["mode", "excerpt", "platforms"] },
};

const LIST_TEXT = new Set(["nearby_searches", "checklist", "tips", "timeline", "modes", "platforms", "stacks", "tags", "stores"]);
const ENUMS = {
  "citywalk-route-planner": { mode: ["walk", "ride", "bus"] },
  "camping-spot-planner": { travel_mode: ["walk", "ride", "bus", "car"] },
  "food-tour-checklist": { mode: ["walk", "ride", "bus", "car"] },
  "house-hunting-commute": { mode: ["walk", "ride", "bus", "car"] },
  "blog-travel-map": { mode: ["walk", "ride", "bus", "car"], platforms: ["astro", "hugo", "hexo", "vitepress", "notion", "obsidian"] },
  "event-invitation-builder": { modes: ["walk", "bus", "car", "ride"] },
  "china-vibe-coding-map": { stack: ["html", "react", "next", "vue"] },
  "contact-page-builder": { stacks: ["html", "tailwind", "react"] },
};

function skillName() {
  const root = dirname(dirname(process.argv[1]));
  return JSON.parse(readFileSync(join(root, "package.json"), "utf8")).name;
}

function splitList(value) {
  return String(value).split(/[,，]/).map((s) => s.trim()).filter(Boolean);
}

function makeItem(flag, value) {
  const parts = String(value).split("|").map((s) => s.trim());
  const item = { name: parts.shift() };
  if (flag === "stop") item.eat = parts.join("、");
  if (flag === "community") item.highlights = splitList(parts.join("、"));
  if (flag === "point" && parts.length) item.note = parts.join(" ");
  return item;
}

export function readInput(args) {
  const name = skillName();
  const spec = SPECS[name];
  if (!spec) throw new Error(`未配置 ${name} 的命令行输入契约`);
  if (args.input) {
    const path = resolve(args.input);
    if (!existsSync(path)) throw new Error(`输入文件不存在：${path}`);
    const input = JSON.parse(readFileSync(path, "utf8"));
    validateInput(name, input);
    return input;
  }
  const input = {};
  const listFields = Object.values(spec.list || {});
  for (const key of spec.required.filter((key) => !listFields.includes(key))) {
    if (args[key]) input[key] = String(args[key]);
  }
  for (const key of ["city", "title", "theme", "slug", "phone", "email", "hours", "before", "project"]) if (args[key]) input[key] = String(args[key]);
  for (const key of spec.text || []) {
    if (!args[key]) continue;
    const raw = String(args[key]);
    if (["nearby_radius"].includes(key)) {
      input[key] = Number(raw);
      if (!Number.isFinite(input[key]) || input[key] <= 0) throw new Error(`${key} 必须是正数`);
    } else if (LIST_TEXT.has(key)) {
      if (key === "stores" && !raw.trim().startsWith("[")) {
        input[key] = [{ name: raw.trim() }];
      } else {
        input[key] = raw.trim().startsWith("[") ? JSON.parse(raw) : splitList(raw);
      }
    } else {
      input[key] = raw;
    }
  }
  for (const key of ["mode", "travel_mode", "stack"]) if (args[key]) input[key] = String(args[key]);
  for (const key of ["apply", "optimize", "loop"]) if (args[key] === true || args[key] === "true") input[key] = true;
  for (const key of ["apply", "optimize", "loop"]) if (args[key] === "false") input[key] = false;
  for (const [flag, field] of Object.entries(spec.list || {})) {
    const values = Array.isArray(args[flag]) ? args[flag] : args[flag] ? [args[flag]] : [];
    if (values.length) input[field] = values.map((v) => makeItem(flag, v));
  }
  const missing = spec.required.filter((key) => !input[key] || (Array.isArray(input[key]) && !input[key].length));
  if (missing.length) {
    throw new Error(`缺少必填参数：${missing.join(", ")}。可传 --input input.json，或按 HOW_TO_USE.md 使用命令行参数。`);
  }
  validateInput(name, input);
  return input;
}

export function validateInput(name, input) {
  const spec = SPECS[name];
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("输入必须是 JSON 对象");
  const missing = spec.required.filter((key) => {
    const value = input[key];
    return value === undefined || value === null || (typeof value === "string" && !value.trim()) || (Array.isArray(value) && !value.length);
  });
  if (missing.length) throw new Error(`缺少必填参数：${missing.join(", ")}。可传 --input input.json，或按 HOW_TO_USE.md 使用命令行参数。`);
  if (name === "store-locator-generator" && input.store === undefined && input.stores === undefined) {
    throw new Error("必须提供 store 或 stores");
  }
  if (name === "store-locator-generator" && input.store !== undefined && (typeof input.store !== "string" || !input.store.trim())) {
    throw new Error("store 必须是非空字符串");
  }
  if (name === "store-locator-generator" && input.stores !== undefined &&
      (!Array.isArray(input.stores) || !input.stores.length || input.stores.some((store) => typeof store === "string" ? !store.trim() : !store || typeof store.name !== "string" || !store.name.trim()))) {
    throw new Error("stores 必须是非空数组，门店对象需包含有效 name");
  }
  const enums = ENUMS[name] || {};
  for (const [key, allowed] of Object.entries(enums)) {
    if (input[key] === undefined) continue;
    const values = Array.isArray(input[key]) ? input[key] : [input[key]];
    const invalid = values.filter((v) => !allowed.includes(v));
    if (invalid.length) throw new Error(`${key} 含未知值：${invalid.join(", ")}。可选 ${allowed.join("、")}。`);
    if (Array.isArray(input[key]) && !values.length) throw new Error(`${key} 至少需要一个值`);
  }
  if (name === "weekend-kids-trip" && input.kid_age !== undefined && String(input.kid_age).trim()) {
    const years = Number(String(input.kid_age).match(/\d+(?:\.\d+)?/)?.[0]);
    if (!Number.isFinite(years) || years < 0 || years > 18) throw new Error("kid_age 年龄必须在 0-18 岁之间");
  }
  if (input.nearby_radius !== undefined && (!Number.isFinite(Number(input.nearby_radius)) || Number(input.nearby_radius) <= 0)) {
    throw new Error("nearby_radius 必须是正数");
  }
  if (name === "citywalk-route-planner" && (input.points.length < 2 || input.points.length > 8)) {
    throw new Error("citywalk 需要 2-8 个站点");
  }
  if (name === "house-hunting-commute" && (input.communities.length < 2 || input.communities.length > 4)) {
    throw new Error("小区对比需要 2-4 个小区");
  }
  if (name === "event-invitation-builder") {
    const dateText = String(input.date).trim();
    const dateMatch = dateText.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/) || dateText.match(/^(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日$/);
    if (!dateMatch) throw new Error("date 必须使用 YYYY-MM-DD 或 YYYY 年 M 月 D 日 格式");
    const [, y, m, d] = dateMatch.map(Number);
    const date = new Date(Date.UTC(y, m - 1, d));
    if (date.getUTCFullYear() !== y || date.getUTCMonth() !== m - 1 || date.getUTCDate() !== d) throw new Error("date 不是真实日历日期");
    if (input.time) {
      const timeText = String(input.time).trim();
      const times = timeText.match(/(?<!\d)(?:[01]\d|2[0-3]):[0-5]\d(?!\d)/g) || [];
      const rest = timeText.replace(/(?<!\d)(?:[01]\d|2[0-3]):[0-5]\d(?!\d)/g, "");
      if (!times.length || /[A-Za-z0-9:：]/.test(rest)) throw new Error("time 必须包含合法的 HH:MM 时间，可附中文说明");
    }
  }
}

export function usageFor(name) {
  const spec = SPECS[name];
  if (!spec) return "node scripts/render.mjs --input sample_input.json --out out/";
  const flags = spec.required.map((key) => {
    const list = Object.entries(spec.list || {}).find(([, field]) => field === key);
    return list ? `--${list[0]} "地点1|可选说明" --${list[0]} "地点2"` : `--${key} "${key === "city" ? "杭州" : "填写值"}"`;
  });
  return `node scripts/render.mjs ${flags.join(" ")} --title "可选标题" --out out/`;
}
