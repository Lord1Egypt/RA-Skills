#!/usr/bin/env node
'use strict';
/**
 * cli.js — Facebook 数据助手 (fb-datahub)
 *
 * 配方型编排 CLI：组合服务端标准 /api/v1 的 fb_collect / fb_search（1.34.0 六种 search_type）/
 * fb_profile / fb_comments / fb_group / fb_event 六类能力，一条命令产出聚合统计 + 结构化明细 + CSV 文件。
 * 走 token 鉴权与标准计费（详情 1 点/条；搜索 1 点/20 条、主页 1 点/30 条、小组 1 点/20 帖退差；
 * 活动 1 点/个不可见不返还；
 * 评论 probe 免费、每个有效步进 1 点、0 条步进返还）。子评论默认关闭。
 *
 * 输出规约: stdout 只输出 JSON，进度/成本提示走 stderr。
 */
const fs = require('fs');
const path = require('path');
const { ApiClient, BizError, allowInsecureTls } = require('./src/client');
const { loadConfig, saveConfig, resolveConfig, maskToken, configPaths } = require('./src/config');
const { UsageError, printOk, printFail, exitWithError } = require('./src/output');
const { handleFatal } = require('./src/pay');
const {
  toCsv, saveText, summarizePosts, runBatchRecipe, runCommentsRecipe,
} = require('./src/recipe');

const NAME = 'fb-datahub';
const VERSION = '1.1.0';
const STDOUT_CAP = 500; // stdout 单数组最多回显条数，全量始终在 csv_path 中

const VALUE_FLAGS = new Set(['yuan', 'channel', 'token', 'base-url', 'access-token', 'out',
  'pages', 'keyword', 'urls', 'expand-root', 'sub-steps', 'top-comments', 'timeout', 'interval',
  'skill-name', 'ai-entry', 'url', 'search-type', 'group-url', 'event-id']);
const BOOL_FLAGS = new Set(['help', 'link', 'check', 'force', 'version',
  'with-subs', 'include-comments', 'keep-session']);
const MULTI_FLAGS = new Set(['url', 'expand-root', 'event-id']);

function camel(s) { return s.replace(/-([a-z])/g, (_, c) => c.toUpperCase()); }

function parseArgs(argv) {
  const opts = {};
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    let arg = argv[i];
    if (!arg.startsWith('-')) { positional.push(arg); continue; }
    if (!arg.startsWith('--')) throw new UsageError(`未知参数: ${arg}`);
    let inline;
    const eq = arg.indexOf('=');
    if (eq > 2) { inline = arg.slice(eq + 1); arg = arg.slice(0, eq); }
    const name = arg.slice(2);
    const key = camel(name);
    if (MULTI_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      if (!Array.isArray(opts[key])) opts[key] = [];
      opts[key].push(value);
    } else if (VALUE_FLAGS.has(name)) {
      const value = inline !== undefined ? inline : argv[++i];
      if (value === undefined) throw new UsageError(`缺少参数值: ${arg}`);
      opts[key] = value;
    } else if (BOOL_FLAGS.has(name)) {
      if (inline !== undefined) throw new UsageError(`参数 ${arg} 不接受值`);
      opts[key] = true;
    } else {
      throw new UsageError(`未知参数: ${arg}`);
    }
  }
  const cmd = positional.shift() || '';
  return { cmd, args: positional, opts };
}

const USAGE = `Facebook 数据助手 CLI（fb-datahub）

用法: node cli.js <命令> [参数] [--skill-name fb-datahub --ai-entry claude-code]

数据配方（stdout 返回聚合统计 + 结构化明细，全量 CSV 落盘到 --out 目录，默认 ./fb-datahub-output）:
  search --keyword <关键词或搜索/话题链接> [--search-type posts|pages|groups|events|videos|hashtag] [--pages 1] [--out 目录]
      多类型搜索（fb_search，统一约 1 点/20 条或实体退差；默认 posts）。非 posts 需节点插件 >=1.34.0
  group (--url <小组链接> | --group-url <小组链接> | 位置参数小组ID/slug) [--pages 1] [--out 目录]
      小组元信息(20键 group 对象)+组内公开帖子（fb_group，约 1 点/20 帖退差）。需节点插件 >=1.34.0
  event (--url <活动链接> [--url ...] | --event-id <数字ID> [--event-id ...]) [--out 目录]
      公开活动详情（fb_event，固定 1 点/个，最多 20 个；私密/已删除不可见不返还）。需节点插件 >=1.34.0
  profile --url <主页链接> [--pages 1] [--out 目录]
      竞品/账号主页公开作品（fb_profile，约 1 点/30 条退差；支持主页或帖子链接解析作者）
  detail --url <帖子链接> [--url ...] [--include-comments] [--pages 1] [--with-subs] [--sub-steps 0] [--out 目录]
      帖子详情（fb_collect，1 点/条，最多 20 条）；--include-comments 顺带采评论（--pages 为主评论步数）
  comments --url <帖子链接> [--pages 1] [--with-subs] [--sub-steps 0] [--expand-root <cid>] [--keep-session]
      帖子评论采集（probe 免费；每个有效步进 1 点，0 条返还）
      ★ 默认只采主评论（mode=main）；--with-subs 开启子评论（mode=both，会多花步进点数，需先征得用户同意）
  compare --url <主页A> --url <主页B> [--url <主页C> ...] [--pages 1] [--out 目录]
      2~5 个竞品主页对标（逐个顺序跑 fb_profile），输出各主页样本均值对比与合并 CSV
  overview (--url <帖子链接> | --keyword <关键词> [--search-type ...]) [--pages 1] [--top-comments 0] [--with-subs] [--sub-steps 0] [--out 目录]
      一键调研：--url 出帖子详情+评论洞察包；--keyword 出搜索汇总+高热榜，--top-comments N(0~5) 额外采前 N 条热帖各 1 页评论

账号与配置:
  register --link / register --check --access-token <串>    扫码注册（新用户送 10 点）
  login --link / login --check --access-token <串>          扫码登录
  quota                                                      查询点数与个人信息
  pay [--yuan 10] [--channel wechat|alipay]                  扫码充值
  logout                                                     登出
  config set base-url <url> | config set insecure true|false | config show
  version | help

通用参数: --out <目录> --timeout <秒，默认300> --token <JWT> --base-url <URL> --force（暂不支持跳过幂等）`;

// ---------------------------------------------------------------- 校验与工具

function requireToken(cfg) {
  if (!cfg.token) throw new BizError(1002, '未登录：缺少 token，请先执行 login --link 登录');
}

function parsePositiveInt(v, name, fallback, min = 1, max = 100) {
  if (v === undefined || v === '') return fallback;
  const n = Number(v);
  if (!Number.isInteger(n) || n < min || n > max) {
    throw new UsageError(`--${name} 需为 ${min}~${max} 的整数，收到: ${v}`);
  }
  return n;
}

function collectUrls(opts, args) {
  const list = [];
  for (const raw of (opts.url || [])) {
    for (const part of String(raw).split(',')) if (part.trim()) list.push(part.trim());
  }
  for (const part of String(opts.urls || '').split(',')) if (part.trim()) list.push(part.trim());
  if (!list.length && args && args[0] && /^https?:\/\//.test(args[0])) list.push(args[0].trim());
  return [...new Set(list)];
}

function isPostUrl(raw) {
  let u;
  try { u = new URL(raw); } catch { return false; }
  const host = u.hostname.toLowerCase().replace(/^www\./, '').replace(/^m\./, '');
  if (host === 'fb.watch') return u.pathname.length > 1;
  if (host !== 'facebook.com' && !host.endsWith('.facebook.com')) return false;
  const p = u.pathname;
  if (p === '/search' || p.startsWith('/search/')) return false;
  return /\/(?:posts|reel|reels|videos)\/.+/.test(p)
    || p === '/photo'
    || (p === '/watch' && !!u.searchParams.get('v')) || p.startsWith('/watch/')
    || p === '/permalink.php' || p === '/story.php' || p === '/photo.php'
    || /^\/share\/(?:p|v|r)\//.test(p)
    || (!!u.searchParams.get('story_fbid') && (p === '' || p === '/permalink.php'));
}

function requirePostUrl(raw) {
  if (!isPostUrl(raw)) {
    throw new UsageError(`不是可识别的 Facebook 帖子/Reel/视频链接: ${raw}\n` +
      '支持 /posts/、/reel/、/watch?v=、permalink.php、photo.php、/photo、/share/p|v|r/ 或 fb.watch 链接');
  }
  return raw;
}

function requireProfileUrl(raw) {
  let u;
  try { u = new URL(raw); } catch { throw new UsageError(`非法链接: ${raw}`); }
  const host = u.hostname.toLowerCase().replace(/^www\./, '');
  if (host !== 'facebook.com' && !host.endsWith('.facebook.com')) {
    throw new UsageError(`不是 facebook.com 链接: ${raw}`);
  }
  if (u.pathname.startsWith('/search')) throw new UsageError('搜索页链接请用 search 命令');
  if (!isPostUrl(raw) && u.pathname.length <= 1 && !u.searchParams.get('id')) {
    throw new UsageError(`无法识别为 Facebook 主页链接: ${raw}`);
  }
  return raw;
}

const SEARCH_TYPES = new Set(['posts', 'pages', 'groups', 'events', 'videos', 'hashtag']);
const SEARCH_TYPE_ALIASES = { post: 'posts', page: 'pages', group: 'groups', event: 'events',
  video: 'videos', reel: 'videos', reels: 'videos', tag: 'hashtag', topic: 'hashtag' };
const ENTITY_SEARCH_TYPES = new Set(['pages', 'groups', 'events']);

function keywordPayload(rawKeyword, rawSearchType) {
  const kw = String(rawKeyword || '').trim();
  if (!kw) throw new UsageError('search 需要 --keyword <关键词或 Facebook 搜索/话题链接>');
  let st = String(rawSearchType || '').trim().toLowerCase();
  st = SEARCH_TYPE_ALIASES[st] || st;
  if (st && !SEARCH_TYPES.has(st)) {
    throw new UsageError(`非法 --search-type: ${rawSearchType}（支持 posts/pages/groups/events/videos/hashtag）`);
  }
  if (/^https?:\/\//i.test(kw)) {
    let u;
    try { u = new URL(kw); } catch { throw new UsageError(`非法链接: ${kw}`); }
    const host = u.hostname.toLowerCase();
    if (host !== 'facebook.com' && !host.endsWith('.facebook.com')) {
      throw new UsageError('搜索链接必须是 facebook.com 域名');
    }
    if (!u.pathname.startsWith('/search') && !u.pathname.startsWith('/hashtag') && !u.pathname.startsWith('/watch/hashtag')) {
      throw new UsageError('链接仅支持 Facebook 搜索页 (/search/...) 或话题页 (/hashtag/...)；普通帖子/主页请用 detail/profile');
    }
  } else if (kw.length > 100) {
    throw new UsageError('关键词最长 100 字');
  }
  return { keyword: kw, ...(st ? { search_type: st } : {}) };
}

function parseGroupRef(raw) {
  const v = String(raw || '').trim();
  if (!v) throw new UsageError('group 需要 --group-url <小组链接>（或 --url / 位置参数，也可传小组数字 ID 或 slug）');
  let url, key = '';
  if (/^\d{3,30}$/.test(v)) {
    url = `https://www.facebook.com/groups/${v}/`; key = v;
  } else if (!/^https?:\/\//i.test(v) && !v.includes('/')) {
    if (!/^[A-Za-z0-9._-]{2,100}$/.test(v) || /^(feed|discover)$/i.test(v)) {
      throw new UsageError(`非法小组 slug/ID: ${v}`);
    }
    url = `https://www.facebook.com/groups/${v}/`; key = v.toLowerCase();
  } else {
    let u;
    try { u = new URL(/^https?:\/\//i.test(v) ? v : `https://${v}`); } catch { throw new UsageError(`链接无法解析: ${v}`); }
    const host = u.hostname.toLowerCase();
    if (host !== 'facebook.com' && !host.endsWith('.facebook.com')) throw new UsageError('只支持 facebook.com/groups/... 链接');
    const segs = u.pathname.split('/').filter(Boolean);
    if (segs[0] !== 'groups' || !segs[1] || ['feed', 'discover'].includes(segs[1].toLowerCase())) {
      throw new UsageError('不是合法的小组链接（不支持 /groups/feed 或 /groups/discover）');
    }
    url = `https://www.facebook.com/groups/${segs[1]}/`; key = segs[1];
  }
  return { url, key };
}

function parseEventRef(raw) {
  const v = String(raw || '').trim();
  if (/^\d{5,30}$/.test(v)) return { url: `https://www.facebook.com/events/${v}/`, id: v };
  let u;
  try { u = new URL(v); } catch { throw new UsageError(`活动需传 facebook.com/events/<id>/ 链接或 5~30 位数字 ID: ${v}`); }
  const host = u.hostname.toLowerCase();
  if (host !== 'facebook.com' && !host.endsWith('.facebook.com')) throw new UsageError(`不是 facebook.com 活动链接: ${v}`);
  const m = u.pathname.match(/^\/events\/(\d{5,30})(?:\/|$)/);
  const qid = u.searchParams.get('event_id') || u.searchParams.get('event_time_id') || '';
  const id = (m && m[1]) || (/^\d{5,30}$/.test(qid) ? qid : '');
  if (!id) throw new UsageError(`活动链接未识别到数字 ID（/events/<id>/）: ${v}`);
  return { url: v, id };
}

function outDirOf(opts) {
  return path.resolve(opts.out || 'fb-datahub-output');
}

function capList(arr, cap = STDOUT_CAP) {
  if (arr.length <= cap) return { items: arr, truncated: false };
  return { items: arr.slice(0, cap), truncated: true, total_in_csv: arr.length };
}

async function fetchPrices(client) {
  const fallback = { fb_collect: 1, fb_search: 1, fb_profile: 1, fb_comments: 1, fb_group: 1, fb_event: 1 };
  try {
    const data = await client.request('GET', '/platform/capabilities');
    for (const c of (data && data.items) || []) {
      if (c.name in fallback && Number(c.price) > 0) fallback[c.name] = Number(c.price);
    }
  } catch { /* 查询失败用默认价 */ }
  return fallback;
}

function noteSubCost(opts) {
  if (opts.withSubs) {
    process.stderr.write('⚠ 已开启子评论（--with-subs）：expand/sub 每个有效步进按 1 点计费（0 条返还）。请确认已征得用户同意。\n');
  }
}

// ---------------------------------------------------------------- 公共命令

async function cmdSessionLink(cfg, scene) {
  const client = new ApiClient({ baseUrl: cfg.baseUrl });
  const data = await client.createCliSession();
  const isRegister = scene === 'register';
  const pageUrl = cfg.baseUrl + (isRegister ? data.register_path : data.login_path);
  const qrUrl = cfg.baseUrl + (isRegister ? data.register_qr_path : data.qr_path);
  const action = isRegister ? '注册' : '登录';
  process.stderr.write(
    `请把下面这段${action}引导原样发给用户：\n----\n` +
    (isRegister ? '需要先注册账号（注册即送 10 免费点数）。请用手机扫码或打开链接注册：\n\n' : '需要先登录。请用手机扫码或打开链接登录账号：\n\n') +
    `${action}方式（二选一）\n二维码图片：${qrUrl}\n${action}链接：${pageUrl}\naccess_token（${action}后校验用）：${data.access_token}\n` +
    `扫码/${action}完成后告诉我一声，我会执行校验并保存凭证：\n\n` +
    `node cli.js ${scene} --check --access-token "${data.access_token}"\n----\n`);
  printOk({ qr_url: qrUrl, [isRegister ? 'register_url' : 'login_url']: pageUrl,
    access_token: data.access_token, expires_in: data.expires_in });
}

async function cmdSessionCheck(cfg, opts, scene) {
  const accessToken = opts.accessToken;
  if (!accessToken || !/^[0-9a-f]{16,64}$/.test(accessToken)) {
    throw new UsageError(`${scene} --check 需要 --access-token（${scene} --link 下发的十六进制串）`);
  }
  const client = new ApiClient({ baseUrl: cfg.baseUrl });
  const data = await client.checkCliSession(accessToken);
  const action = scene === 'register' ? '注册' : '登录';
  if (data.status === 'pending') {
    printFail('LOGIN_PENDING', `用户尚未完成${action}，请提醒完成后再执行本命令`);
    process.exit(2);
  }
  if (data.status !== 'ready' || !data.token) {
    printFail('LOGIN_EXPIRED', `${action}会话已过期或已使用，请重新执行 ${scene} --link`);
    process.exit(2);
  }
  saveConfig({ base_url: cfg.baseUrl, token: data.token });
  printOk({ phone: data.phone, quota_balance: data.quota_balance });
}

async function cmdLogout(opts) {
  const cfg = resolveConfig(opts);
  if (!cfg.token) throw new BizError(1002, '本地没有已保存的 token');
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  try { await client.logout(); } catch (e) { process.stderr.write(`服务端登出忽略: ${e.message}\n`); }
  saveConfig({ token: '' });
  printOk({ logged_out: true });
}

async function cmdConfig(args, opts) {
  if (args[0] === 'set' && args[1] === 'base-url' && /^https?:\/\//.test(args[2] || '')) {
    saveConfig({ base_url: args[2].replace(/\/+$/, '') });
    return printOk({ base_url: loadConfig().base_url });
  }
  if (args[0] === 'set' && args[1] === 'insecure' && (args[2] === 'true' || args[2] === 'false')) {
    saveConfig({ insecure: args[2] === 'true' });
    return printOk({ insecure: args[2] === 'true' });
  }
  if (args[0] === 'show') {
    const cfg = resolveConfig(opts);
    return printOk({ base_url: cfg.baseUrl, insecure: cfg.insecure, token: maskToken(cfg.token), config_path: configPaths.configPath });
  }
  throw new UsageError('config 用法: config set base-url <url> / config set insecure true|false / config show');
}

// ---------------------------------------------------------------- 配方

async function doSearch(client, cfg, opts) {
  const keyword = opts.keyword || (opts.argsKeyword || '');
  const kwBody = keywordPayload(keyword, opts.searchType);
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 10);
  let searchType = kwBody.search_type || '';
  if (!searchType) {
    try {
      const u = new URL(kwBody.keyword);
      const m = u.pathname.match(/^\/search\/(posts|pages|groups|events|videos)/i);
      searchType = m ? m[1].toLowerCase() : (u.pathname.includes('/hashtag/') ? 'hashtag' : 'posts');
    } catch { searchType = 'posts'; }
  }
  const prices = await fetchPrices(client);
  const est = pages * prices.fb_search;
  process.stderr.write(`[成本预估] ${searchType} 搜索「${kwBody.keyword}」${pages} 页：预扣上限约 ${est} 点（按实采每 20 条/实体 ${prices.fb_search} 点结算，多扣自动退差）。\n`);
  const r = await runBatchRecipe(client, cfg, {
    capability: 'fb_search', payload: { ...kwBody, pages },
    outDir: outDirOf(opts), timeoutSec: parsePositiveInt(opts.timeout, 'timeout', 300, 30, 3600),
    label: `${searchType}:${kwBody.keyword}`,
  });
  const cap = capList(r.records);
  const topRes = r.item_results && r.item_results[0] || {};
  if (ENTITY_SEARCH_TYPES.has(searchType)) {
    return {
      recipe: 'search', keyword: kwBody.keyword, search_type: searchType, pages,
      task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
      entity_count: r.records.length,
      entities: cap.items,
      ...(cap.truncated ? { entities_truncated: true, entities_total: cap.total_in_csv } : {}),
      note: `实体搜索结果（${searchType}）不是帖子流，不计算互动均值；CSV 已平铺实体字段。小组内帖子请用 group 配方，活动详情补全请用 event 配方。需节点插件 >=1.34.0。`,
    };
  }
  const out = {
    recipe: 'search', keyword: kwBody.keyword, search_type: searchType, pages,
    task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
    stats: summarizePosts(r.records, `关键词「${kwBody.keyword}」${searchType} 当前搜索样本（非全站趋势/全量）`),
    posts: cap.items,
    ...(cap.truncated ? { posts_truncated: true, posts_total: cap.total_in_csv } : {}),
    note: searchType === 'hashtag'
      ? '话题页首屏卡片 desc 常为空、duration_ms 常为 0 属数据源投影限制；需完整正文/互动可对 posts[].url 调 detail 补全。需节点插件 >=1.34.0。'
      : '仅公开帖/视频搜索结果；统计为当前样本均值，非平台趋势。',
  };
  if (searchType === 'hashtag') {
    out.hashtag = topRes.hashtag ?? null;
    out.posting_people_count = topRes.posting_people_count ?? null;
    out.posting_people_text = topRes.posting_people_text ?? null;
  }
  return out;
}

async function recipeGroup(client, cfg, opts, args) {
  const ref = parseGroupRef(opts.groupUrl || (opts.url && opts.url[0]) || args[0]);
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 10);
  const prices = await fetchPrices(client);
  process.stderr.write(`[成本预估] 小组 ${ref.url} ${pages} 页：预扣上限约 ${pages * prices.fb_group} 点（按实采每 20 帖 ${prices.fb_group} 点退差，小组资料附带）。\n`);
  const r = await runBatchRecipe(client, cfg, {
    capability: 'fb_group', payload: { group_url: ref.url, pages },
    outDir: outDirOf(opts), timeoutSec: parsePositiveInt(opts.timeout, 'timeout', 300, 30, 3600),
    label: `group=${ref.key}`,
  });
  const groupMeta = (r.item_results && r.item_results[0] && r.item_results[0].group) || null;
  return {
    recipe: 'group', group_url: ref.url, group_key: ref.key, pages,
    group_id: (r.item_results && r.item_results[0] && r.item_results[0].group_id) || (groupMeta && groupMeta.group_id) || null,
    group: groupMeta,
    task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
    stats: summarizePosts(r.records, `小组 ${ref.key} 本次 ${r.records.length} 条公开帖子样本（非小组全量）`),
    posts: r.records,
    note: groupMeta ? '小组元信息在 group 字段，组内帖子互动均值基于本次样本（缺字段不补 0）；真实 0 帖为成功并全额退差。需节点插件 >=1.34.0。'
      : '本次未返回小组元信息（可能小组不可见/任务失败，见 billing.items_fail_reason）；需节点插件 >=1.34.0。',
  };
}

async function recipeEvent(client, cfg, opts, args) {
  const raws = [];
  for (const u of (opts.url || [])) for (const part of String(u).split(',')) if (part.trim()) raws.push(part.trim());
  for (const id of (opts.eventId || [])) for (const part of String(id).split(',')) if (part.trim()) raws.push(part.trim());
  for (const part of String(opts.urls || '').split(',')) if (part.trim()) raws.push(part.trim());
  if (!raws.length && args[0]) raws.push(String(args[0]).trim());
  if (!raws.length) throw new UsageError('event 需要 --url <活动链接>（可重复）或 --event-id <数字ID>（可重复），最多 20 个');
  const parsed = [...new Map(raws.map((x) => { const p = parseEventRef(x); return [p.id + '|' + (x.includes('event_time_id=') ? x : ''), p]; })).values()];
  if (parsed.length > 20) throw new UsageError('event 单次最多 20 个活动');
  const prices = await fetchPrices(client);
  process.stderr.write(`[成本预估] 活动 ${parsed.length} 个：固定 ${parsed.length * prices.fb_event} 点（1 点/个；私密/已删除不可见不返还，节点异常全额返还）。\n`);
  const r = await runBatchRecipe(client, cfg, {
    capability: 'fb_event',
    items: parsed.map((p, i) => ({ id: String(i + 1), payload: { event_url: p.url, event_id: p.id } })),
    outDir: outDirOf(opts), timeoutSec: parsePositiveInt(opts.timeout, 'timeout', 300, 30, 3600),
    label: `${parsed.length} 个活动`,
  });
  return {
    recipe: 'event', requested_count: parsed.length, task_id: r.task_id, csv_path: r.csv_path,
    billing: r.settle, event_count: r.records.length, events: r.records,
    item_event_summaries: (r.item_results || []).map((it) => it && it.event ? { event_id: it.event.event_id, name: it.event.name, status: it.event.status } : null).filter(Boolean),
    note: 'hosts_json / event_json 列已自动解析为数组/对象；私密或已删除活动回传 fail_kind=unavailable 属业务终态不返还，未落库活动明细为空。需节点插件 >=1.34.0。',
  };
}

async function doProfile(client, cfg, url, pages, opts) {
  requireProfileUrl(url);
  const prices = await fetchPrices(client);
  process.stderr.write(`[成本预估] 主页 ${url} ${pages} 页：预扣上限约 ${pages * prices.fb_profile} 点（按实采每 30 条 ${prices.fb_profile} 点退差）。\n`);
  const r = await runBatchRecipe(client, cfg, {
    capability: 'fb_profile', payload: { profile_url: url, pages },
    outDir: outDirOf(opts), timeoutSec: parsePositiveInt(opts.timeout, 'timeout', 300, 30, 3600),
    label: `profile=${url}`,
  });
  return r;
}

async function recipeProfile(client, cfg, opts, args) {
  const url = opts.url && opts.url.length ? opts.url[0] : (args[0] || '');
  if (!url) throw new UsageError('profile 需要 --url <主页链接>');
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 10);
  const r = await doProfile(client, cfg, url, pages, opts);
  const first = r.records[0] || {};
  return {
    recipe: 'profile', profile_url: url, task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
    author: { nickname: first.blogger_nickname || first.author_nickname || null, sec_uid: first.sec_uid || null },
    stats: summarizePosts(r.records, `该主页最近 ${r.records.length} 条公开作品样本（非历史全量）`),
    posts: r.records,
    note: '样本互动均值基于本次实际回传的作品；缺失互动字段的作品不计入该项均值（不补 0）。',
  };
}

async function recipeDetail(client, cfg, opts, args) {
  let urls = collectUrls(opts, args);
  if (!urls.length) throw new UsageError('detail 需要 --url <帖子链接>（可重复，最多 20 条）');
  urls = urls.map(requirePostUrl);
  if (urls.length > 20) throw new UsageError('detail 单次最多 20 条链接');
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 20);
  const subSteps = parsePositiveInt(opts.subSteps, 'sub-steps', 0, 0, 50);
  const expandRoots = (opts.expandRoot || []).map(String).filter(Boolean);
  noteSubCost(opts);
  const prices = await fetchPrices(client);
  process.stderr.write(`[成本预估] 帖子详情 ${urls.length} 条：约 ${urls.length * prices.fb_collect} 点（1 点/条）。\n`);
  const r = await runBatchRecipe(client, cfg, {
    capability: 'fb_collect',
    items: urls.map((u, i) => ({ id: String(i + 1), payload: { video_url: u } })),
    outDir: outDirOf(opts), timeoutSec: parsePositiveInt(opts.timeout, 'timeout', 300, 30, 3600),
    label: `${urls.length} 条帖子`,
  });
  let commentsBundle = null;
  if (opts.includeComments) {
    process.stderr.write(`[成本预估] 追加评论采集：probe 免费，每帖最多 ${pages} 个主评论步进（每有效步 1 点，0 条返还）...\n`);
    commentsBundle = [];
    for (const u of urls) {
      const c = await runCommentsRecipe(client, {
        url: u, pages, withSubs: !!opts.withSubs, subSteps: opts.withSubs ? subSteps : 0,
        expandRoots: opts.withSubs ? expandRoots : [], keepSession: !!opts.keepSession,
      });
      commentsBundle.push(commentsBundleItem(u, c, opts));
    }
  }
  return {
    recipe: 'detail', task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
    details: r.records,
    ...(commentsBundle ? { comments: commentsBundle } : {}),
  };
}

function commentsBundleItem(url, c, opts) {
  const csvPath = saveText(path.join(outDirOf(opts), `comments-${c.session_id.slice(0, 10)}.csv`),
    toCsv(c.comments));
  const cap = capList(c.comments);
  return {
    url, session_id: c.session_id, mode: c.mode, finished: c.finished,
    pages_collected: c.pages_collected, mains_collected: c.mains_collected, subs_collected: c.subs_collected,
    charged_steps: c.charged_steps, refunded_steps: c.refunded_steps,
    steps: c.steps, csv_path: csvPath,
    comments: cap.items,
    ...(cap.truncated ? { comments_truncated: true, comments_total: cap.total_in_csv } : {}),
  };
}

async function recipeComments(client, opts, args) {
  const url = (opts.url && opts.url[0]) || args[0];
  if (!url) throw new UsageError('comments 需要 --url <帖子链接>');
  requirePostUrl(url);
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 20);
  const subSteps = parsePositiveInt(opts.subSteps, 'sub-steps', 0, 0, 50);
  const expandRoots = (opts.expandRoot || []).map(String).filter(Boolean);
  if (!opts.withSubs && (subSteps > 0 || expandRoots.length)) {
    throw new UsageError('指定 --sub-steps 或 --expand-root 必须同时开启 --with-subs（子评论采集需先征得用户同意）');
  }
  noteSubCost(opts);
  process.stderr.write(`[成本预估] 评论会话：probe 免费；计划最多 ${pages} 个 page 步进` +
    (opts.withSubs ? ` + ${expandRoots.length} 个指定 expand + 最多 ${subSteps} 个 sub 步进` : '') +
    '；每个有结果的步进 1 点，0 条步进自动返还。\n');
  const c = await runCommentsRecipe(client, {
    url, pages, withSubs: !!opts.withSubs, subSteps: opts.withSubs ? subSteps : 0,
    expandRoots: opts.withSubs ? expandRoots : [], keepSession: !!opts.keepSession,
  });
  return { recipe: 'comments', ...commentsBundleItem(url, c, opts) };
}

async function recipeCompare(client, cfg, opts, args) {
  const urls = collectUrls(opts, args);
  if (urls.length < 2 || urls.length > 5) throw new UsageError('compare 需要 2~5 个主页链接（重复传 --url）');
  urls.forEach(requireProfileUrl);
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 10);
  const dir = outDirOf(opts);
  const profiles = [];
  const merged = [];
  for (const u of urls) {
    const r = await doProfile(client, cfg, u, pages, opts);
    const first = r.records[0] || {};
    const tagged = r.records.map((p) => ({ source_profile: u, blogger_nickname: p.blogger_nickname || first.blogger_nickname || '', ...p }));
    merged.push(...tagged);
    profiles.push({
      profile_url: u, task_id: r.task_id, csv_path: r.csv_path, billing: r.settle,
      nickname: first.blogger_nickname || first.author_nickname || null,
      stats: summarizePosts(r.records, `主页 ${u} 本次 ${r.records.length} 条作品样本`),
    });
  }
  const mergedCsv = saveText(path.join(dir, `compare-${Date.now()}.csv`), toCsv(merged));
  return {
    recipe: 'compare', pages, profiles, merged_csv: mergedCsv,
    merged_posts_count: merged.length,
    note: '对标口径：仅基于各主页本次实际采回的作品样本均值对比（缺字段不补 0），不代表账号全生命周期或粉丝画像表现。洞察分析请由你结合样本内容给出并标注为判断。',
  };
}

async function recipeOverview(client, cfg, opts, args) {
  const url = opts.url && opts.url.length ? opts.url[0] : '';
  const keyword = opts.keyword || '';
  if (!url && !keyword) throw new UsageError('overview 需要 --url <帖子链接> 或 --keyword <关键词> 之一');
  const dir = outDirOf(opts);
  if (url && keyword) throw new UsageError('overview 的 --url 与 --keyword 只能二选一');
  const pages = parsePositiveInt(opts.pages, 'pages', 1, 1, 10);
  if (url) {
    requirePostUrl(url);
    const detail = await recipeDetail(client, cfg, { ...opts, url: [url], includeComments: true }, []);
    return {
      recipe: 'overview', mode: 'post_overview',
      ...detail,
      hint: '基于 detail 原始字段与评论样本，区分「原始事实 / 样本统计 / 分析判断」输出调研结论。',
    };
  }
  const kwBody = keywordPayload(keyword, opts.searchType);
  const topN = parsePositiveInt(opts.topComments, 'top-comments', 0, 0, 5);
  const pagesArg = { ...opts, pages: String(pages), keyword: kwBody.keyword };
  const searchRes = await doSearch(client, cfg, pagesArg);
  let hotComments = [];
  if (topN > 0 && searchRes.posts) {
    const ranked = searchRes.posts.filter((p) => p.url && isPostUrl(p.url))
      .sort((a, b) => (Number(b.digg_count) || 0) - (Number(a.digg_count) || 0)).slice(0, topN);
    process.stderr.write(`[成本预估] 对前 ${ranked.length} 条热帖各采 1 页主评论，预计最多约 ${ranked.length} 点有效步进费...\n`);
    noteSubCost(opts);
    for (const p of ranked) {
      const c = await runCommentsRecipe(client, {
        url: p.url, pages: 1, withSubs: !!opts.withSubs,
        subSteps: opts.withSubs ? parsePositiveInt(opts.subSteps, 'sub-steps', 0, 0, 50) : 0,
        keepSession: false,
      });
      hotComments.push(commentsBundleItem(p.url, c, opts));
    }
  }
  const commentsCsv = hotComments.length
    ? saveText(path.join(dir, `overview-comments-${Date.now()}.csv`),
        toCsv(hotComments.flatMap((b) => b.comments.map((c) => ({ post_url: b.url, ...c }))))) : null;
  return {
    recipe: 'overview', mode: 'keyword_overview',
    keyword: kwBody.keyword, search_type: searchRes.search_type, search_task_id: searchRes.task_id, posts_csv: searchRes.csv_path,
    comments_csv: commentsCsv, billing: searchRes.billing, stats: searchRes.stats,
    posts: searchRes.posts,
    hot_post_comments: hotComments,
    scope_note: '搜索结果是当前关键词公开搜索样本，不是平台热榜或趋势指数；评论洞察仅基于已采评论样本（评论数为 0 的帖子不代表无需求）。',
  };
}

// ---------------------------------------------------------------- 入口

async function main() {
  // 自动补齐来源归因头（用户显式传入优先），避免服务端来源校验拒绝
  if (!process.argv.slice(2).some((a) => a === '--skill-name' || a.startsWith('--skill-name='))) {
    process.argv.push('--skill-name', NAME);
  }
  if (!process.argv.slice(2).some((a) => a === '--ai-entry' || a.startsWith('--ai-entry='))) {
    process.argv.push('--ai-entry', 'claude-code');
  }
  const parsed = parseArgs(process.argv.slice(2));
  const { cmd, opts } = parsed;
  opts.argsKeyword = parsed.args[0];
  if (opts.version || cmd === 'version') return printOk({ name: NAME, version: VERSION });
  if (opts.help || !cmd || cmd === 'help') {
    if (!cmd || cmd === 'help') { process.stdout.write(USAGE + '\n'); return; }
    throw new UsageError('');
  }
  if (resolveConfig(opts).insecure) allowInsecureTls();

  switch (cmd) {
    case 'register':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'register');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'register');
      throw new UsageError('register 仅支持 --link / --check');
    case 'login':
      if (opts.link) return cmdSessionLink(resolveConfig(opts), 'login');
      if (opts.check) return cmdSessionCheck(resolveConfig(opts), opts, 'login');
      throw new UsageError('login 仅支持 --link / --check');
    case 'quota': {
      const cfg = resolveConfig(opts);
      requireToken(cfg);
      return printOk(await new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token }).profile());
    }
    case 'pay': {
      const { rechargeFlow } = require('./src/pay');
      const res = await rechargeFlow({ yuan: opts.yuan, channel: opts.channel });
      return printOk({ order_no: res.order.order_no, points: res.order.points,
        paid: !res.pending, pay_url: res.payUrl,
        qr_image: res.qr && res.qr.dataUri, qr_markdown: res.qr && `![充值二维码](${res.qr.dataUri})` });
    }
    case 'logout': return cmdLogout(opts);
    case 'config': return cmdConfig(parsed.args, opts);
    default: break;
  }

  const cfg = resolveConfig(opts);
  requireToken(cfg);
  const client = new ApiClient({ baseUrl: cfg.baseUrl, token: cfg.token });
  switch (cmd) {
    case 'search': return printOk(await doSearch(client, cfg, opts));
    case 'group': return printOk(await recipeGroup(client, cfg, opts, parsed.args));
    case 'event': return printOk(await recipeEvent(client, cfg, opts, parsed.args));
    case 'profile': return printOk(await recipeProfile(client, cfg, opts, parsed.args));
    case 'detail': return printOk(await recipeDetail(client, cfg, opts, parsed.args));
    case 'comments': return printOk(await recipeComments(client, opts, parsed.args));
    case 'compare': return printOk(await recipeCompare(client, cfg, opts, parsed.args));
    case 'overview': return printOk(await recipeOverview(client, cfg, opts, parsed.args));
    default: throw new UsageError(`未知命令: ${cmd}`);
  }
}

module.exports = { parseArgs, isPostUrl, requirePostUrl, requireProfileUrl, keywordPayload, parseGroupRef, parseEventRef, collectUrls };

if (require.main === module) {
  main().catch((e) => {
    if (e && e.session_id) process.stderr.write(`会话异常结束，session_id=${e.session_id}（若未 finish 服务端会按租约回收）\n`);
    return handleFatal(e, main, { usage: USAGE });
  });
}
