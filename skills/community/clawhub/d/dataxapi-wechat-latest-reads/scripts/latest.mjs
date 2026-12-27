#!/usr/bin/env node
// 公众号最新文章和阅读数：一个或一批公众号，最近 N 天（或最新 N 篇）的文章，每篇的阅读、点赞、在看、转发、收藏、评论。
// The newest articles of one or more WeChat Official Accounts with each article's reads, likes, recommends, shares,
// saves and comments, as a table (printed as Markdown, saved as CSV).
//
//   node latest.mjs --ids gh_a:名字,gh_b [--names 36氪,虎嗅] [--urls <文章链接>,…] [--days 7] [--per-account 10] [--plan] [--max-spend 1] [--out reads.csv]
import { writeFileSync } from "node:fs";
import { connect, csvLine, usd } from "./dataxapi.mjs";

const SOURCE = "skill.wechat-latest-reads";
const args = process.argv.slice(2);
const flag = (name, fallback) => { const i = args.indexOf(`--${name}`); return i === -1 ? fallback : args[i + 1]; };
const list = (v) => (v ? v.split(/[,，]/).map((s) => s.trim()).filter(Boolean) : []);
const IDS = list(flag("ids"));
const NAMES = list(flag("names"));
const URLS = (flag("urls") ?? "").split(/[\s,，]+(?=https?:)/).map((s) => s.trim()).filter(Boolean);
const DAYS = Number(flag("days", "7"));
const PER = Number(flag("per-account", "10"));
const PLAN = args.includes("--plan");
const MAX_SPEND = Number(flag("max-spend", "1"));
const OUT = flag("out", `wechat-reads-${new Date().toISOString().slice(0, 10)}.csv`);
if (!IDS.length && !NAMES.length && !URLS.length) { console.error("给 --ids gh_…（原始 ID）、--names 公众号名字或 --urls 文章链接，几个用逗号隔开"); process.exit(2); }

const dx = connect(SOURCE);
const LIST = "wechat_mp.accounts.articles.list", METRICS = "wechat_mp.articles.metrics", SEARCH = "wechat.accounts.search", ARTICLE = "wechat_mp.articles.get";
const isLong = (url) => ["__biz", "mid", "idx", "sn"].every((name) => new RegExp(`[?&]${name}=`).test(url));
const short = URLS.filter((url) => !isLong(url)).length;
const count = IDS.length + NAMES.length;
let most = URLS.length * (await dx.priceOf(METRICS));
if (count) most += count * ((await dx.priceOf(LIST)) + PER * (await dx.priceOf(METRICS)));
if (NAMES.length) most += NAMES.length * (await dx.priceOf(SEARCH));
if (short) most += short * (await dx.priceOf(ARTICLE));
most = Number(most.toFixed(6));
console.log(`计划：${[
  count && `${count} 个公众号${NAMES.length ? `（其中 ${NAMES.length} 个先按名字查原始 ID）` : ""}，每号取最新一页文章，最近 ${DAYS} 天内最多 ${PER} 篇各取一次阅读数`,
  URLS.length && `${URLS.length} 篇指定的文章各取一次阅读数${short ? `（其中 ${short} 篇是短链接，先各取一次文章换成长链接）` : ""}`,
].filter(Boolean).join("；")}。最多花 $${most}（价格读自线上目录）。`);
dx.ready(PLAN, "wechat-latest-reads.csv");
if (most > MAX_SPEND) { console.error(`最多可能花 $${most}，超过 --max-spend ${MAX_SPEND}：告诉用户，他同意后用 --max-spend ${most} 再跑。`); process.exit(2); }

// --ids takes gh_xxx or gh_xxx:名字 (the list does not say the account's name).
const accounts = IDS.map((v) => { const [id, name] = v.split(":"); return { id, name: name || id }; });
const problems = [];
for (const name of NAMES) {
  const r = await dx.call(SEARCH, { query: name });
  if (!r.ok) { problems.push(`「${name}」查 ID 没成功：${r.message}`); if (r.fatal) break; continue; }
  const items = r.body.data?.items ?? [];
  const exact = items.filter((x) => x.name === name);
  if (exact.length === 1) accounts.push({ id: exact[0].id, name });
  else problems.push(`「${name}」${exact.length ? "有好几个同名号" : "没有名字完全一样的号"}，候选：${items.slice(0, 5).map((x) => `${x.name}（${x.id}）`).join("、") || "无"}。请用户选定后用 --ids 再跑`);
}

const since = new Date(Date.now() - DAYS * 864e5).toISOString();
const rows = [];
// One article's figures; false when there is no point in asking for the next one.
async function addRow(x) {
  const m = await dx.call(METRICS, { url: x.url, view: "full" });
  const got = m.ok ? (m.body.data?.item ?? m.body.data ?? {}) : {};
  const metrics = got.metrics ?? {};
  if (!m.ok) problems.push(`「${x.account ?? ""}」《${x.title ?? x.url}》阅读数没取到：${m.message}`);
  rows.push({ account: x.account ?? "", account_id: x.account_id ?? "", published_at: x.published_at ?? "", position: x.ext?.position ?? "", title: x.title ?? "",
    views: metrics.views ?? "", likes: metrics.likes ?? "", recommends: got.ext?.recommends ?? "", shares: metrics.shares ?? "", favorites: metrics.favorites ?? "",
    comments: metrics.comments ?? "", url: x.url.replace(/^http:/, "https:").replace(/&chksm=.*$/, "") });
  return !m.fatal;
}
outer: for (const a of accounts) {
  const r = await dx.call(LIST, { id: a.id, view: "full" });
  if (!r.ok) { problems.push(`「${a.name}」文章列表没取到：${r.message}`); if (r.fatal) break; continue; }
  const items = (r.body.data?.items ?? []).filter((x) => (x.published_at ?? "") >= since)
    .sort((x, y) => (y.published_at ?? "").localeCompare(x.published_at ?? "")).slice(0, PER);
  if (!items.length) problems.push(`「${a.name}」最近 ${DAYS} 天没有发文（列表最新一篇发于 ${(r.body.data?.items ?? [])[0]?.published_at ?? "未知"}）`);
  for (const x of items) if (!(await addRow({ ...x, account: a.name, account_id: a.id }))) break outer;
}
for (const url of URLS) {
  let article = { url };
  if (!isLong(url)) {
    const r = await dx.call(ARTICLE, { url, view: "full" });
    if (!r.ok) { problems.push(`${url} 没取到：${r.message}`); if (r.fatal) break; continue; }
    article = r.body.data?.item ?? r.body.data ?? {};
    if (!isLong(article.url ?? "")) {
      problems.push(`《${article.title ?? url}》没换到长链接，查不了阅读数。它是「${article.author?.name ?? "未知"}」的文章，可以用 --ids ${article.author?.id ?? "gh_…"} 从这个号最近的文章里查`);
      continue;
    }
  }
  if (!(await addRow({ ...article, account: article.author?.name, account_id: article.author?.id }))) break;
}

const cols = ["account", "account_id", "published_at", "position", "title", "views", "likes", "recommends", "shares", "favorites", "comments", "url"];
writeFileSync(OUT, "﻿" + [cols, ...rows.map((r) => cols.map((c) => r[c]))].map(csvLine).join("\n"));
const fetched = new Date().toISOString();
const cell = (s) => String(s ?? "").replace(/\|/g, "／");
const L = [count ? `# 公众号最新文章和阅读数（最近 ${DAYS} 天）` : "# 公众号文章阅读数", "", `${count ? `${accounts.length} 个号，` : ""}${rows.length} 篇文章。本次花费 ${usd(dx.spent)}。表格也存成了 ${OUT}（Excel 可直接打开）。`, "",
  "| 公众号 | 发布 (UTC) | 位置 | 标题 | 阅读 | 点赞 | 在看 | 转发 | 收藏 | 评论 |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|"];
for (const r of rows) L.push(`| ${cell(r.account)} | ${(r.published_at ?? "").slice(0, 16).replace("T", " ")} | ${r.position === 1 ? "头条" : r.position ? `第${r.position}条` : ""} | [${cell(r.title) || "打开文章"}](${r.url}) | ${r.views} | ${r.likes} | ${r.recommends} | ${r.shares} | ${r.favorites} | ${r.comments} |`);
L.push("", "阅读数到 10 万以上时平台只给“10万+”，表里 100000 及以上的数是下限。", "");
if (problems.length) L.push("## 没取到的", "", ...problems.map((p) => `- ${p}`), "");
L.push(`数据来源：DataXAPI，取数时间 ${fetched}`);
console.log(L.join("\n"));
