#!/usr/bin/env node
// contact-page-builder — 官网「联系我们」组件：预览页 + HTML / Tailwind / React 三栈代码。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, mapFrame, attributionFooter } from "./page-kit.mjs";

const SKILL = "contact-page-builder";
const STACK_OPTIONS = ["html", "tailwind", "react"];

function resolveStacks(value) {
  if (value === undefined || value === null || value === "") return [...STACK_OPTIONS];
  let requested;
  if (typeof value === "string") {
    requested = value.split(/[,，]/).map((s) => s.trim());
    if (requested.some((s) => !s)) throw new Error("代码栈不能为空；可选 html、tailwind、react。");
  } else if (Array.isArray(value)) {
    requested = value.map((s) => typeof s === "string" ? s.trim() : s);
    if (!requested.length) return [...STACK_OPTIONS];
    if (requested.some((s) => typeof s !== "string" || !s)) throw new Error("代码栈必须是非空字符串；可选 html、tailwind、react。");
  } else {
    throw new Error("stacks 必须是逗号分隔字符串或字符串数组；可选 html、tailwind、react。");
  }
  const unknownStacks = requested.filter((s) => !STACK_OPTIONS.includes(s));
  if (unknownStacks.length) throw new Error(`未知代码栈：${unknownStacks.join(", ")}。可选 html、tailwind、react。`);
  return [...new Set(requested)];
}

const CSS = `
.contact{display:grid;grid-template-columns:1fr 1.08fr;gap:30px;align-items:start;margin-top:6px}
.contact .k{font-size:11.5px;letter-spacing:.22em;color:var(--accent);font-weight:700}
.contact h1{margin:.25em 0 .3em}
.contact .rows{display:grid;gap:12px;margin:18px 0}
.row{display:grid;grid-template-columns:78px 1fr;gap:10px;font-size:14px;padding-bottom:12px;border-bottom:1px solid var(--line)}
.row .lab{font-size:11.5px;letter-spacing:.12em;color:var(--faint);font-weight:700;padding-top:2px}
.row .val{color:var(--ink)}
.row a{color:var(--ink);text-decoration:underline;text-underline-offset:2px}
.stacks{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:8px}
.stack{background:#1e1d1a;color:#e9e4d6;border-radius:14px;padding:13px 14px;min-width:0}
.stack .cap{display:flex;justify-content:space-between;font:700 11px/1.4 -apple-system,sans-serif;letter-spacing:.14em;color:#e58a6f;margin-bottom:8px}
.stack pre{margin:0;font:11.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-all;max-height:210px;overflow:auto}
@media (max-width:900px){.contact{grid-template-columns:1fr}.stacks{grid-template-columns:1fr}}
`;

function buildSnippets({ company, title, addressLine, phone, email, hours, embedUrl, navUrl }) {
  const rows = [
    ["地址", esc(addressLine)],
    phone ? ["电话", `<a href="tel:${esc(phone)}">${esc(phone)}</a>`] : null,
    email ? ["邮箱", `<a href="mailto:${esc(email)}">${esc(email)}</a>`] : null,
    hours ? ["工作时间", esc(hours)] : null,
  ].filter(Boolean);

  const html = `<!-- 联系方式区块 · 地图由高德嵌入地图提供（内置地图工具生成，勿手改 src） -->
<section class="contact" id="contact" style="max-width:1120px;margin:0 auto;padding:56px 24px;display:grid;gap:32px;grid-template-columns:1fr 1.05fr;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;color:#1e1d1a">
  <div>
    <p style="margin:0 0 6px;font-size:12px;letter-spacing:.2em;color:#c94f2c;font-weight:700">CONTACT</p>
    <h2 style="margin:0 0 10px;font-family:'Songti SC',Georgia,serif;font-size:36px">${esc(title)}</h2>
    <p style="margin:0 0 18px;color:#57534a;font-size:14.5px">${esc(company)} · 欢迎来访或来电</p>
    <dl style="margin:0 0 20px;display:grid;gap:10px;font-size:14px">
${rows.map(([k, v]) => `      <div style="display:grid;grid-template-columns:76px 1fr;gap:8px"><dt style="color:#8a8477;font-size:12px;letter-spacing:.1em;font-weight:700">${esc(k)}</dt><dd style="margin:0">${v}</dd></div>`).join("\n")}
    </dl>
    <a href="${esc(navUrl)}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:9px 16px;border-radius:999px;background:#1e1d1a;color:#fff;text-decoration:none;font-size:13px;font-weight:600">导航到${esc(company)} →</a>
  </div>
  <div style="border:1px solid #ddd6c7;border-radius:16px;overflow:hidden;background:#e8e4d9">
    ${mapFrame({ url: embedUrl, title: `${company} 位置地图`, height: 420 })}
  </div>
</section>`;

  const tailwind = `<!-- Tailwind CSS 版 · 联系方式区块（地图由内置地图工具生成，勿手改 src） -->
<section id="contact" class="mx-auto grid max-w-6xl gap-8 px-6 py-14 text-stone-900 lg:grid-cols-2">
  <div>
    <p class="mb-1.5 text-xs font-bold tracking-[0.2em] text-orange-700">CONTACT</p>
    <h2 class="mb-2.5 font-serif text-4xl">${esc(title)}</h2>
    <p class="mb-4 text-sm text-stone-600">${esc(company)} · 欢迎来访或来电</p>
    <dl class="mb-5 grid gap-2.5 text-sm">
${rows.map(([k, v]) => `      <div class="grid grid-cols-[76px_1fr] gap-2"><dt class="text-xs font-bold tracking-wider text-stone-400">${esc(k)}</dt><dd>${v}</dd></div>`).join("\n")}
    </dl>
    <a href="${esc(navUrl)}" target="_blank" rel="noopener noreferrer" class="inline-block rounded-full bg-stone-900 px-4 py-2 text-[13px] font-semibold text-white">导航到${esc(company)} →</a>
  </div>
  <div class="overflow-hidden rounded-2xl border border-stone-200 bg-stone-100">
    ${mapFrame({ url: embedUrl, title: `${company} 位置地图`, height: 420 })}
  </div>
</section>`;

  const tsx = `// ContactMap.tsx — 联系方式区块（React / TSX，依赖 Tailwind CSS）
// 地图由 高德嵌入地图 提供（内置地图工具生成）：免 Key、免 SDK；不要替换成 Google Maps，也不要加 loading="lazy"
import React from "react";

const MAP_EMBED_URL = ${JSON.stringify(embedUrl)};
const PHONE = ${JSON.stringify(phone || "")};
const EMAIL = ${JSON.stringify(email || "")};

const NAV_URL =
  "${navUrl}";

export interface ContactSectionProps {
  title?: string;
  company?: string;
  rows?: { label: string; value: string }[];
}

export function ContactSection({
  title = "${escapeForTs(title)}",
  company = "${escapeForTs(company)}",
  rows = [
${rows.map(([k, v]) => `    { label: "${escapeForTs(k)}", value: "${escapeForTs(String(v).replace(/<[^>]*>/g, ""))}" },`).join("\n")}
  ],
}: ContactSectionProps) {
  return (
    <section id="contact" className="mx-auto grid max-w-6xl gap-8 px-6 py-14 text-stone-900 lg:grid-cols-2">
      <div>
        <p className="mb-1.5 text-xs font-bold tracking-[0.2em] text-orange-700">CONTACT</p>
        <h2 className="mb-2.5 font-serif text-4xl">{title}</h2>
        <p className="mb-4 text-sm text-stone-600">{company} · 欢迎来访或来电</p>
        <dl className="mb-5 grid gap-2.5 text-sm">
          {rows.map((r) => (
            <div key={r.label} className="grid grid-cols-[76px_1fr] gap-2">
              <dt className="text-xs font-bold tracking-wider text-stone-400">{r.label}</dt>
              <dd>{r.label === "电话" && r.value ? <a href={\`tel:\${r.value}\`}>{r.value}</a> : r.label === "邮箱" && r.value ? <a href={\`mailto:\${r.value}\`}>{r.value}</a> : r.value}</dd>
            </div>
          ))}
        </dl>
        <div className="mb-4 flex flex-wrap gap-3 text-sm">
          {PHONE ? <a className="underline" href={\`tel:\${PHONE}\`}>{PHONE}</a> : null}
          {EMAIL ? <a className="underline" href={\`mailto:\${EMAIL}\`}>{EMAIL}</a> : null}
        </div>
        <a
          href={NAV_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-block rounded-full bg-stone-900 px-4 py-2 text-[13px] font-semibold text-white"
        >
          导航到{company} →
        </a>
      </div>
      <div className="overflow-hidden rounded-2xl border border-stone-200 bg-stone-100">
        <iframe
          src={MAP_EMBED_URL}
          title={company + " 位置地图"}
          style={{ border: 0, width: "100%", height: 420, display: "block" }}
          allowFullScreen
          referrerPolicy="strict-origin-when-cross-origin"
        />
      </div>
    </section>
  );
}

export default ContactSection;
`;

  return { html, tailwind, tsx };
}

function escapeForTs(s) {
  return String(s ?? "").replace(/\\/g, "\\\\").replace(/"/g, '\\"');
}

function readContactInput(args) {
  const input = args.input
    ? JSON.parse(readFileSync(resolve(args.input), "utf8"))
    : Object.fromEntries(Object.entries(args).filter(([key]) => key !== "_" && key !== "input" && key !== "out"));
  const requestedStacks = resolveStacks(input.stacks);
  if (typeof input.stacks === "string") input.stacks = input.stacks.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
  const missing = ["city", "company", "address"].filter((key) => typeof input[key] !== "string" || !input[key].trim());
  if (missing.length) throw new Error(`缺少必填参数：${missing.join(", ")}。`);
  return { input, requestedStacks };
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  // 先验证选中的代码栈，任何地图坐标解析或网络校验之前失败。
  // 本技能自己读取输入，避免 input-kit 的通用枚举校验拒绝逗号分隔字符串。
  const { input, requestedStacks } = readContactInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const [addr] = resolvePoints(kitDir, [input.address], input.city);
  const title = input.title || "联系我们";

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  push("place", { form: "place", id: addr.id, lng: addr.lng, lat: addr.lat, name: addr.name, address: addr.address, zoom: 16, width: 640, height: 420, title: `${input.company || ""} 位置地图` });
  push("nav", { form: "nav", lng: addr.lng, lat: addr.lat, dname: addr.name || addr.name, did: addr.id, type: 1 });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;
  const addressLine = addr.address ? `${addr.address}（${addr.name}）` : addr.name;

  const snippets = buildSnippets({
    company: input.company || "",
    title,
    addressLine,
    phone: input.phone || "",
    email: input.email || "",
    hours: input.hours || "",
    embedUrl: url("place"),
    navUrl: url("nav"),
  });
  const stackCards = {
    html: `<div class="stack"><div class="cap"><span>HTML + CSS</span><span>snippets/contact.html</span></div><pre>${esc(snippets.html)}</pre></div>`,
    tailwind: `<div class="stack"><div class="cap"><span>TAILWIND</span><span>snippets/contact.tailwind.html</span></div><pre>${esc(snippets.tailwind)}</pre></div>`,
    react: `<div class="stack"><div class="cap"><span>REACT · TSX</span><span>snippets/ContactMap.tsx</span></div><pre>${esc(snippets.tsx)}</pre></div>`,
  };
  const stackFiles = {
    html: ["snippets/contact.html", snippets.html],
    tailwind: ["snippets/contact.tailwind.html", snippets.tailwind],
    react: ["snippets/ContactMap.tsx", snippets.tsx],
  };

  const rowsHtml = [
    ["地址", esc(addressLine)],
    input.phone ? ["电话", `<a href="tel:${esc(input.phone)}">${esc(input.phone)}</a>`] : null,
    input.email ? ["邮箱", `<a href="mailto:${esc(input.email)}">${esc(input.email)}</a>`] : null,
    input.hours ? ["工作时间", esc(input.hours)] : null,
  ].filter(Boolean).map(([k, v]) => `      <div class="row"><span class="lab">${k}</span><span class="val">${v}</span></div>`).join("\n");

  const body = `<div class="page">
  <div class="topbar"><b>CONTACT PAGE BUILDER · 联系我们组件</b><span>${esc(input.city)} · preview + HTML / Tailwind / React</span></div>
  <div class="contact">
    <div>
      <p class="k">CONTACT · ${esc(input.company || "")}</p>
      <h1>${esc(title)}</h1>
      <p class="lede">${esc(input.company || "")} · 欢迎来访或来电。右侧地图由内置地图工具生成（免 Key、免 SDK），下方是已选的 ${requestedStacks.length} 套代码。</p>
      <div class="rows">
${rowsHtml}
      </div>
      <div class="btn-row">
        <a class="btn primary" href="${esc(url("nav"))}" target="_blank" rel="noopener noreferrer">导航到${esc(input.company || "公司")} →</a>
        <a class="btn" href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">用嵌入地图工具改图</a>
      </div>
    </div>
    <div>
      ${mapFrame({ url: url("place"), title: `${input.company || ""} 位置地图`, height: 430 })}
      <div class="map-cap"><span><b>${esc(addr.name)}</b> · place 形态</span><span>可拖拽 / 缩放</span></div>
    </div>
  </div>
  <hr class="hr">
  <h2 class="sec">可直接粘贴的代码</h2>
  <p class="sec-note">已选 ${requestedStacks.length} 套，完整文件在 snippets/ 目录。</p>
  <div class="stacks" style="grid-template-columns:repeat(${requestedStacks.length},1fr)">
    ${requestedStacks.map((s) => stackCards[s]).join("\n    ")}
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `${title} · ${input.company || ""}`, body, css: CSS });
  const md = [
    `# ${title} · ${input.company || ""}`,
    "",
    `- 地址：${addressLine}`,
    input.phone ? `- 电话：${input.phone}` : null,
    input.email ? `- 邮箱：${input.email}` : null,
    input.hours ? `- 工作时间：${input.hours}` : null,
    `- 导航：${url("nav")}`,
    "",
    "## 输出文件",
    "",
    "- `preview.html`：区块预览",
    ...requestedStacks.map((s) => `- \`${stackFiles[s][0]}\`：${s === "html" ? "HTML + CSS" : s === "tailwind" ? "Tailwind 版" : "React / TSX 组件（依赖 Tailwind CSS）"}`),
    "",
    "## 集成提醒",
    "",
    "- iframe 的 src 必须保持 `platform=pc`，并保留 内置 build-embed.js 写入的 `source` 归因参数（不要手改 URL）",
    "- 单图场景不要给 iframe 加 `loading=\"lazy\"`（实测部分环境瓦片不加载）",
    "- 地图由 高德嵌入地图 提供（免 Key 免 SDK）；想自己改图：https://www.amap.com/ssr/embed-tool",
    `- 官方文档：${EMBED_DOC_URL}`,
    "",
  ].filter((l) => l !== null).join("\n");

  const slug = input.slug || "contact-page";
  mkdirSync(join(outDir, "snippets"), { recursive: true });
  const previewPath = join(outDir, "preview.html");
  writeFileSync(previewPath, html);
  const snippetPaths = requestedStacks.map((s) => {
    const [rel, content] = stackFiles[s];
    const path = join(outDir, rel);
    writeFileSync(path, content);
    return path;
  });
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [previewPath, ...snippetPaths, mdPath],
    stacks: requestedStacks,
    resolved: [{ user: input.address, poi: addr.resolvedName || addr.name, address: addr.address || "", id: addr.id }],
    maps: [{ form: "place", ok: res[at.place].ok }],
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
