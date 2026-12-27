#!/usr/bin/env node
// 导出某公众号全部历史文章到表格：一页一页往回翻文章列表，边翻边写进 CSV，到最早一篇、到 --since 那天、到页数或花费上限为止。
// Export a WeChat Official Account's article history to CSV, page by page, newest first, until the first article,
// the --since day, or the page or money cap. Within the hour a page cursor lasts, --continue goes on from where it stopped.
//
//   node export.mjs --id gh_xxx | --name 36氪 | --article <它任意一篇文章的链接> [--since 2025-01-01] [--max-pages 20] [--max-spend 1] [--tab articles]
//                   [--out 36kr.csv] [--continue] [--plan]
import { appendFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { connect, csvLine, usd } from "./dataxapi.mjs";

const SOURCE = "skill.wechat-history-export";
const CAP = "wechat_mp.accounts.articles.list";
const args = process.argv.slice(2);
const flag = (name, fallback) => { const i = args.indexOf(`--${name}`); return i === -1 ? fallback : args[i + 1]; };
let ID = flag("id");
let NAME = flag("name", ID);
const ARTICLE = flag("article");
const SINCE = flag("since", "");
const MAX_PAGES = Number(flag("max-pages", "20"));
const MAX_SPEND = Number(flag("max-spend", "1"));
const TAB = flag("tab", "articles");
const OUT = flag("out", `${(NAME ?? "wechat").replace(/[\\/:*?"<>|\s]/g, "_")}-articles.csv`);
const STATE = `${OUT}.state.json`;
const CONTINUE = args.includes("--continue");
const PLAN = args.includes("--plan");
if (!ID && !NAME && !ARTICLE) { console.error("给 --id 原始 ID（gh_ 开头居多）、--name 公众号名字，或 --article 它任意一篇文章的链接"); process.exit(2); }

const dx = connect(SOURCE);
const state = CONTINUE && existsSync(STATE) ? JSON.parse(readFileSync(STATE, "utf8")) : null;
if (CONTINUE && !state) { console.error(`没有 ${STATE}：上次没留下翻页位置，去掉 --continue 从头导出`); process.exit(2); }
if (state && ((ID && state.id !== ID) || (state.tab ?? TAB) !== TAB)) { console.error(`${STATE} 是 ${state.id} 的 ${state.tab ?? TAB}，不是 ${ID ?? state.id} 的 ${TAB}`); process.exit(2); }
if (state) { ID = state.id; NAME = flag("name", state.name ?? ID); }
const FIND = ID ? null : ARTICLE ? "wechat_mp.articles.get" : "wechat.accounts.search";
const price = await dx.priceOf(CAP);
const find = FIND ? await dx.priceOf(FIND) : 0;
const pages = Math.max(0, Math.min(MAX_PAGES, Math.floor((MAX_SPEND - find) / price + 1e-9)));
console.log(`计划：${FIND ? `先查这个号的原始 ID，${usd(find)}；` : ""}最多翻 ${pages} 页（每页约 30 篇），每页 ${usd(price)}，最多花 ${usd(find + pages * price)}（价格读自线上目录）。${SINCE ? `翻到 ${SINCE} 之前的文章就停。` : "翻到最早一篇就停。"}`);
dx.ready(PLAN, "wechat-history-export.csv");
if (!pages) { console.error(`--max-spend ${MAX_SPEND} 不够翻一页：告诉用户，他同意后调高再跑。`); process.exit(2); }

if (FIND) {
  const r = await dx.call(FIND, ARTICLE ? { url: ARTICLE, view: "full" } : { query: NAME });
  if (!r.ok) { console.error(`没查到这个号：${r.message}`); process.exit(1); }
  const items = r.body.data?.items ?? [];
  const found = ARTICLE ? [(r.body.data?.item ?? r.body.data)?.author].filter((x) => x?.id) : items.filter((x) => x.name === NAME);
  if (found.length !== 1) {
    console.error(`${ARTICLE ? "这篇文章里没读到公众号的编号" : `「${NAME}」${found.length ? "有好几个同名号" : "没有名字完全一样的号"}，候选：${(found.length ? found : items).slice(0, 5).map((x) => `${x.name}（${x.id}）`).join("、") || "无"}。请用户选定后用 --id 再跑`}。这次花了 ${usd(dx.spent)}。`);
    process.exit(1);
  }
  ID = found[0].id;
  NAME = flag("name", found[0].name ?? ID);
  console.log(`查到了：${NAME}，原始 ID ${ID}。`);
}

const save = (place) => writeFileSync(STATE, JSON.stringify({ id: ID, name: NAME, tab: TAB, ...place }, null, 2));
let place = { cursor: null, cursor_expires_at: null, pages_done: 0, oldest: "" };
let token; // 上次发出去、没等到回答的那一页的编号：用它再问一次，不会扣第二次
let cursor = null;
let seen = new Set();
const cols = ["account", "account_id", "published_at", "position", "content_type", "title", "digest", "url", "cover_url"];
if (state) {
  const { id, name, tab, asked, ...last } = state;
  if (!state.cursor && !asked && state.pages_done) { console.log("上次已经翻到头了，不用继续。"); process.exit(0); }
  if (state.cursor && Date.parse(state.cursor_expires_at) < Date.now()) { console.error(`翻页位置 ${state.cursor_expires_at} 已过期（一小时有效）：只能去掉 --continue 从头再导一次，已有的行会按编号去重`); process.exit(2); }
  [place, token, cursor] = [last, asked, state.cursor];
}
if (existsSync(OUT)) for (const line of readFileSync(OUT, "utf8").split("\n").slice(1)) { const id = line.match(/__biz=[^&]+&mid=\d+&idx=\d+/)?.[0]; if (id) seen.add(id); }
else writeFileSync(OUT, "\ufeff" + cols.join(",") + "\n");

let done = 0, added = 0, oldest = "", stop = "";
while (done < pages) {
  const r = await dx.call(CAP, { id: ID, tab: TAB, view: "full", ...(cursor ? { cursor } : {}) }, { token, begin: (asked) => save({ ...place, asked }) });
  if (!r.ok) { save({ ...place, asked: r.unsettled }); stop = `第 ${done + 1} 页没取到：${r.message}。一小时内用同样的参数加 --continue 接着翻。`; break; }
  const body = r.body;
  token = undefined; done += 1;
  let reachedSince = false;
  for (const x of body.data?.items ?? []) {
    if (SINCE && (x.published_at ?? "") < SINCE) { reachedSince = true; continue; }
    const url = (x.url ?? "").replace(/^http:/, "https:").replace(/&chksm=.*$/, "");
    const key = url.match(/__biz=[^&]+&mid=\d+&idx=\d+/)?.[0] ?? x.id;
    if (seen.has(key)) continue;
    seen.add(key); added += 1;
    oldest = x.published_at ?? oldest;
    appendFileSync(OUT, csvLine([NAME, ID, x.published_at, x.ext?.position ?? "", x.ext?.content_type ?? "", x.title, x.text, url, x.ext?.cover_url ?? ""]) + "\n");
  }
  cursor = body.page?.has_more && !reachedSince ? body.page.next_cursor : null;
  place = { cursor, cursor_expires_at: body.page?.cursor_expires_at ?? null, pages_done: done, oldest };
  save(place);
  if (reachedSince) { stop = `已经翻到 ${SINCE} 之前。`; break; }
  if (!cursor) { stop = "已经翻到这个号最早的一篇。"; break; }
}
if (!stop) stop = `到了页数或花费上限（${done} 页）。还有更早的：一小时内用同样的参数加 --continue 接着翻。`;
const total = existsSync(OUT) ? readFileSync(OUT, "utf8").replace(/"[^"]*"/g, "").trim().split("\n").length - 1 : 0; // a line break inside a cell is not a new row
console.log([
  `# 公众号「${NAME}」历史文章导出`, "",
  `- 这次翻了 ${done} 页，新写入 ${added} 篇，表里共 ${total} 篇；最早一篇发于 ${oldest || "—"}。`,
  `- 停下的原因：${stop}`,
  `- 本次花费 ${usd(dx.spent)}。表格：${OUT}（Excel 可直接打开；列：账号、发布时间、头条/次条位置、类型、标题、摘要、链接、封面）。`,
  "", `数据来源：DataXAPI，取数时间 ${new Date().toISOString()}`,
].join("\n"));
