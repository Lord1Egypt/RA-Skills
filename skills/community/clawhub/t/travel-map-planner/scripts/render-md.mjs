// Markdown 区块渲染：与 render.mjs 的 8 个 HTML 函数一一对应、同口径。
// 缺数据一律返回空串（与 HTML 一致），绝不输出 undefined/NaN。
// 抽出共享是为了 trip 与 citywalk 不各写一套——兄弟文件漏同步已实测发生多次。
import { fmtDistance, fmtDuration } from "./amap.mjs";
import { KIND_LABEL } from "./render.mjs";

// 来源与核验日期：Markdown 用行内链接，飞书/Notion/Obsidian 都能点
const srcMd = (sources, checkedAt) => {
  const list = (sources || []).filter((s) => s && (s.url || s.title));
  if (!list.length && !checkedAt) return "";
  const links = list.map((s) => (s.url ? `[${s.title || s.url}](${s.url})` : (s.title || ""))).filter(Boolean).join(" ｜ ");
  return ` — ${[links, checkedAt ? `核验 ${checkedAt}` : ""].filter(Boolean).join(" · ")}`;
};
const one = (x) => srcMd(x.source ? [x.source] : x.sources, x.checkedAt);
const cell = (v) => String(v ?? "").replace(/\|/g, "\\|").replace(/\n/g, " ");

export function timelineMd(tl, load, dayLabel = "") {
  if (!tl || !tl.rows || !tl.rows.length) return "";
  const lines = [`## 时间轴与体力${dayLabel ? ` · ${dayLabel}` : ""}`, "", "| 时段 | 站点 / 用餐 | 建议停留 |", "| --- | --- | --- |"];
  for (const r of tl.rows) {
    const cf = (r.conflicts || []).length ? ` ⚠ ${(r.conflicts || []).join("；")}` : "";
    lines.push(`| ${cell(r.arrive)}–${cell(r.leave)} | ${r.kind === "meal" ? "🍜 " : ""}${cell(r.label)}${cell(cf)} | ${cell(fmtDuration(r.stayMinutes))} |`);
  }
  const out = [lines.join("\n"), ""];
  if (load) {
    const parts = [`步行段 ${fmtDistance(load.walkLegMeters)}`];
    if (load.insideEstimated) parts.push(`景区内部约 ${fmtDistance(load.insideMeters)}`);
    const other = [];
    if (load.rideMeters) other.push(`骑行 ${fmtDistance(load.rideMeters)}`);
    if (load.transitMeters) other.push(`公交/地铁 ${fmtDistance(load.transitMeters)}`);
    if (load.driveMeters) other.push(`驾车 ${fmtDistance(load.driveMeters)}`);
    const steps = load.insideEstimated
      ? `约 ${(Math.round(load.steps * 0.88 / 1000) * 1000).toLocaleString("en-US")}–${(Math.round(load.steps * 1.12 / 1000) * 1000).toLocaleString("en-US")} 步`
      : `段间至少约 ${(Math.floor(load.steps / 1000) * 1000).toLocaleString("en-US")} 步（未计景区内部，实际会明显更多）`;
    out.push(`**当日体力**：${parts.join(" ＋ ")} ＝ 步行 **${fmtDistance(load.walkTotal)}**，${steps}。${other.length ? `另有不产生步行的 ${other.join(" · ")}。` : ""}含游览${load.mealMinutes ? "与用餐" : ""}共约 ${fmtDuration(load.totalMinutes)}${tl.endClock ? `，预计 ${tl.endClock} 收尾` : ""}${load.estimated ? "（含估算通行段）" : ""}。`, "");
  }
  if (tl.overloaded) out.push(`> 节奏提示：本日含游览与用餐累计约 **${tl.overloaded.hours} 小时**（${tl.overloaded.capHours} 小时以上偏满），建议按体力精简 1 站。`, "");
  return out.join("\n");
}

const listMd = (title, items, render) => {
  if (!items || !items.length) return "";
  return `## ${title}\n\n${items.map(render).join("\n")}\n`;
};

export function mealsMd(meals) {
  return listMd("吃在当地", meals, (m) => `- **${m.slot || "正餐"}** · ${m.text || ""}${m.area ? `（${m.area}）` : ""}${one(m)}`);
}

export function lodgingMd(lodging) {
  return listMd("住哪个片区", lodging, (l) => `- **${l.area || ""}** · ${l.why || ""}${one(l)}`);
}

export function returnMd(ret) {
  return listMd("返程怎么留时间", ret, (r) => `- **${r.to || ""}** · ${r.mode || ""} 约 ${r.minutes ? fmtDuration(Number(r.minutes)) : "—"}${r.note ? ` · ${r.note}` : ""}${one(r)}`);
}

export function checklistMd(items) {
  if (!items || !items.length) return "";
  // 标准任务列表语法：导入飞书/Notion/Obsidian 可直接勾选
  return `## 行前清单\n\n${items.map((c) => `- [ ] ${c.text || ""}${one(c)}`).join("\n")}\n`;
}

export function planBMd(items) {
  return listMd("弹性 B 计划", items, (b) => `- **${b.when || ""}** → ${b.swap || ""}${b.why ? `（${b.why}）` : ""}`);
}

export function budgetMd(rows) {
  if (!rows || !rows.length) return "";
  const total = rows.reduce((s, r) => ({ low: s.low + (Number(r.low) || 0), high: s.high + (Number(r.high) || 0) }), { low: 0, high: 0 });
  const lines = ["## 预算参考（人均）", "", "| 项目 | 区间 | 口径 |", "| --- | --- | --- |"];
  for (const r of rows) {
    const lo = Number(r.low) || 0, hi = Number(r.high) || 0;
    const note = `${r.note || ""}${one(r)}`;
    lines.push(`| ${cell(r.item)} | ${lo}–${hi} ${cell(r.unit || "元")} | ${cell(note)} |`);
  }
  lines.push(`| **合计** | **${total.low}–${total.high} 元** | 不含大交通与住宿 |`, "");
  return lines.join("\n");
}

export function cityTransitMd(t) {
  if (!t || !t.lines || !t.lines.length) return "";
  const items = t.lines.map((l) => `- **${l.line || ""}** · ${l.use || ""}${l.exit ? `（出站口 ${l.exit}）` : ""}${one(l)}`);
  if (t.note) items.push(`- ${t.note}`);
  return `## 地铁与接驳\n\n${items.join("\n")}\n`;
}
// 约束行：类型用中文标签，与 HTML 芯片条同口径
export const constraintMd = (c) => `- **${KIND_LABEL[c.kind] || c.kind || "约束"}**：${c.text || ""}${c.source ? ` — [${c.source.title || c.source.url}](${c.source.url})` : ""}${c.checkedAt ? ` · 核验 ${c.checkedAt}` : ""}`;
