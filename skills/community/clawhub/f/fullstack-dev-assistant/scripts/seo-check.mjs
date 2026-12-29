#!/usr/bin/env node
/**
 * SEO 检查：优先检查线上页面，服务未启动时回退到构建产物里的 HTML
 *
 * 用法:
 *   node seo-check.mjs                       # http://localhost:3000
 *   node seo-check.mjs https://example.com
 *   node seo-check.mjs --base http://localhost:3000 --dir dist
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  args,
  httpRequest,
  readText,
  c,
} from './_lib.mjs';

const cwd = targetDir();
// 显式目标只认命令行：--base / 位置参数优先于项目 fda.config.json
const cliTarget =
  (typeof args.flags.base === 'string' && args.flags.base) ||
  args.positional.find((item) => item && !item.startsWith('-'));
const withScheme = (t) => (t ? (/^https?:\/\//i.test(t) ? t : ("" + "http://" + (t))) : null);
const base = (
  withScheme(cliTarget) ||
  flag('base') ||
  process.env.BASE_URL ||
  'http://localhost:3000'
).replace(/\/$/, '');
const r = report(("" + "🔍 SEO 检查: " + (base)));

/* 1. 取 HTML ---------------------------------------------------------- */
r.section('页面来源');
let html = null;
// 一个页面都没拿到（服务不通 + 无本地 HTML）时记 true：这是“未验证”，不是“通过”
let noTarget = false;
// SPA 空壳：body 里几乎没有可读文本，内容靠运行时注入。
// 这类页面报出的每一处 Meta 缺失其实是同一个原因（没做 SSR/预渲染），不该列成 N 个独立缺陷。
let emptyShell = false;
const live = await httpRequest(base, { timeout: 10_000 });
if (live.ok && live.status < 500 && /<html/i.test(live.body)) {
  html = live.body;
  r.ok(("" + "线上页面（HTTP " + (live.status) + "）"));
} else {
  // --dir 优先（允许直接指向构建目录），其余按常见产物目录回退
  const localDir = flag('dir');
  const candidates = [
    ...(localDir ? [path.join(String(localDir), 'index.html')] : []),
    'dist/index.html',
    'build/index.html',
    'public/index.html',
    'index.html',
    '.output/public/index.html',
  ];
  const found = candidates.map((f) => path.resolve(cwd, f)).find((f) => fs.existsSync(f));
  if (found) {
    html = readText(found);
    r.info(("" + "服务不可访问（" + (live.error || ("" + "HTTP " + (live.status))) + "），改用本地文件 " + (path.relative(cwd, found))));
  } else {
    // 没拿到页面就没有证据：不能标“通过”，按未验证处理（doctor 里属可选检查，不阻塞）
    noTarget = true;
    r.warn('既访问不到页面，也没有本地 index.html，本次未做 SEO 检查');
  }
}

/* 2. 检查 ------------------------------------------------------------- */
const checks = [];
const add = (ok, passMsg, failMsg, level = 'warn') => checks.push({ ok, passMsg, failMsg, level });

if (html) {
  const bodyHtml = (html.match(/<body[^>]*>([\s\S]*)<\/body>/i) || [])[1] || '';
  const bodyText = bodyHtml
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<[^>]+>/g, '')
    .replace(/\s+/g, '');
  const hasMountPoint = /<div[^>]+id=["'](root|app|__next|__nuxt|main)["'][^>]*>\s*<\/div>/i.test(html);
  emptyShell = hasMountPoint && bodyText.length < 100;
  if (emptyShell) {
    r.warn(
      ("" + "检测到 SPA 空壳：<body> 可见文本仅 " + (bodyText.length) + " 字，内容由前端运行时注入。") +
        '下面报的 Meta/内容缺失是同一个原因（未做 SSR/预渲染），不是多个独立缺陷。',
    );
  }

  const title = (html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1] || '';
  const description = (html.match(/<meta[^>]+name=["']description["'][^>]*content=["']([^"']*)["']/i) || [])[1] || '';
  const canonical = (html.match(/<link[^>]+rel=["']canonical["'][^>]*href=["']([^"']+)["']/i) || [])[1] || '';

  r.section('Meta 标签');
  add(
    title.trim().length >= 10 && title.trim().length <= 60,
    ("" + "title 长度 " + (title.trim().length) + "（10-60）"),
    title.trim().length === 0 ? '缺少 <title>' : ("" + "title 长度 " + (title.trim().length) + "（建议 10-60）"),
  );
  add(
    description.length >= 50 && description.length <= 160,
    ("" + "description 长度 " + (description.length) + "（50-160）"),
    description.length === 0 ? '缺少 meta description' : ("" + "description 长度 " + (description.length) + "（建议 50-160）"),
  );
  add(Boolean(canonical), ("" + "canonical: " + (canonical)), '缺少 canonical（多域名/多参数时权重分散）');
  add(/<meta[^>]+name=["']viewport["']/i.test(html), 'viewport 存在（移动端必需）', '缺少 viewport，移动端会按桌面宽度渲染');
  add(/<html[^>]+lang=/i.test(html), '<html lang> 已声明', '<html> 缺少 lang 属性');

  for (const property of ['og:title', 'og:description', 'og:image']) {
    add(
      new RegExp(("" + "<meta[^>]+property=[\"']" + (property) + "[\"']"), 'i').test(html),
      ("" + (property) + " 存在"),
      ("" + "缺少 " + (property) + "（社交分享卡片会降级）"),
    );
  }
  add(/<meta[^>]+name=["']twitter:card["']/i.test(html), 'twitter:card 存在', '缺少 twitter:card（可选）');

  r.section('内容结构');
  const h1 = (html.match(/<h1[^>]*>/gi) || []).length;
  add(h1 === 1, ("" + "h1 数量 " + (h1) + "（正确）"), ("" + "h1 数量 " + (h1) + "（应恰好 1 个）"));

  const headings = [...html.matchAll(/<h([1-6])[^>]*>/gi)].map((m) => Number(m[1]));
  let skipped = false;
  for (let i = 1; i < headings.length; i++) {
    if (headings[i] - headings[i - 1] > 1) skipped = true;
  }
  add(!skipped, '标题层级没有跳级', '标题层级有跳级（如 h1→h3）');

  const images = html.match(/<img[^>]*>/gi) || [];
  const noAlt = images.filter((tag) => !/\balt\s*=/i.test(tag)).length;
  add(noAlt === 0, ("" + (images.length) + " 张图片都有 alt"), ("" + (images.length) + " 张图片中 " + (noAlt) + " 张缺少 alt"));

  add(/application\/ld\+json/i.test(html), '有结构化数据 JSON-LD', '没有 JSON-LD 结构化数据（富摘要，可选）');

  r.section('抓取配置');
  const publicDir = ['public', 'static', 'dist', 'build'].map((d) => path.join(cwd, d)).find((d) => fs.existsSync(d));
  if (publicDir) {
    add(fs.existsSync(path.join(publicDir, 'robots.txt')), 'robots.txt 存在', '缺少 robots.txt');
    add(fs.existsSync(path.join(publicDir, 'sitemap.xml')), 'sitemap.xml 存在', '缺少 sitemap.xml');
  } else {
    r.info('未找到静态目录，跳过 robots/sitemap 检查');
  }

  for (const item of checks) {
    if (item.ok) r.ok(item.passMsg);
    else if (item.level === 'warn') r.warn(item.failMsg);
    else r.fail(item.failMsg);
  }
}

r.done({
  failExit: false,
  toolError: noTarget,
  extra: [
    '',
    '进阶建议:',
    ...(emptyShell ? ['  - 先解决 SSR/预渲染：当前页面对爬虫是空壳，Meta 补了也不进索引'] : []),
    '  - 每个可索引页面有独立 title/description/canonical',
    '  - 图片用 WebP/AVIF，并配 srcset',
    '',
    c.gray('说明：SEO 为建议性检查，默认不阻塞交付。'),
  ],
});
