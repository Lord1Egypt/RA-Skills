#!/usr/bin/env node
/**
 * 可访问性(a11y)检查：静态 HTML + 线上页面
 *
 * 用法:
 *   node accessibility-check.mjs                 # http://localhost:3000 + 本地 HTML
 *   node accessibility-check.mjs https://example.com
 *   node accessibility-check.mjs --dir dist --no-live
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  args,
  hasFlag,
  httpRequest,
  walkFiles,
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
const r = report('♿ 可访问性(a11y)检查');

const audit = (html, source) => {
  const checks = [];
  const label = ("" + "[" + (source) + "]");
  const add = (ok, passMsg, failMsg, level = 'warn') => checks.push({ ok, passMsg, failMsg, level });

  add(
    /<html[^>]+lang\s*=\s*["']?[A-Za-z-]+/i.test(html),
    ("" + (label) + " <html> 标签设置了 lang 属性"),
    ("" + (label) + " <html> 标签缺少 lang 属性（屏幕阅读器不知道页面语言）"),
  );
  add(
    /<title[^>]*>[^<]{3}<\/title>/i.test(html),
    ("" + (label) + " <title> 有内容"),
    ("" + (label) + " <title> 缺失或为空"),
  );

  // alt="" 是合法的「装饰性图片」，但 src 有内容却空 alt 常是漏填，单独统计
  const images = html.match(/<img[^>]*>/gi) || [];
  const noAlt = images.filter((tag) => !/\balt\s*=/i.test(tag)).length;
  add(
    noAlt === 0,
    ("" + (label) + " " + (images.length) + " 张图片都有 alt"),
    ("" + (label) + " " + (images.length) + " 张图片中 " + (noAlt) + " 张缺少 alt 属性（装饰性图片用 alt=\"\"）"),
  );

  const inputs = (html.match(/<input(?![^>]*type=["']hidden["'])[^>]*>/gi) || []).filter(
    (tag) => !/type=["'](?:submit|button|reset|image)["']/i.test(tag),
  );
  const ids = inputs.map((tag) => (tag.match(/\bid=["']([^"']+)["']/i) || [])[1]).filter(Boolean);
  const labelled = ids.filter((id) => new RegExp(("" + "<label[^>]+for=[\"']" + (id) + "[\"']"), 'i').test(html));
  const ariaLabel = inputs.filter((tag) => /aria-label=|aria-labelledby=/.test(tag)).length;
  add(
    inputs.length === 0 || labelled.length + ariaLabel >= inputs.length,
    ("" + (label) + " " + (inputs.length) + " 个表单控件都有可访问名称"),
    ("" + (label) + " " + (inputs.length) + " 个表单控件，只有 " + (labelled.length + ariaLabel) + " 个有 label/aria-label"),
  );

  const buttons = html.match(/<button[^>]*>([\s\S]*?)<\/button>/gi) || [];
  const emptyButtons = buttons.filter((tag) => {
    const inner = tag.replace(/<[^>]+>/g, '').trim();
    return inner.length === 0 && !/aria-label=|aria-labelledby=/i.test(tag);
  }).length;
  add(
    emptyButtons === 0,
    ("" + (label) + " " + (buttons.length) + " 个按钮都有可访问名称"),
    ("" + (label) + " " + (buttons.length) + " 个按钮中 " + (emptyButtons) + " 个没有可访问名称"),
  );

  const anchors = html.match(/<a[^>]*>([\s\S]*?)<\/a>/gi) || [];
  const emptyAnchors = anchors.filter((tag) => {
    const inner = tag.replace(/<[^>]+>/g, '').trim();
    return inner.length === 0 && !/aria-label=|aria-labelledby=/i.test(tag);
  }).length;
  add(
    emptyAnchors === 0,
    ("" + (label) + " " + (anchors.length) + " 个链接都有可访问名称"),
    ("" + (label) + " " + (anchors.length) + " 个链接中 " + (emptyAnchors) + " 个没有可访问名称"),
  );

  const h1 = (html.match(/<h1[^>]*>/gi) || []).length;
  add(h1 === 1, ("" + (label) + " 恰好 1 个 h1"), ("" + (label) + " h1 数量 " + (h1) + "（应为 1）"));

  const positiveTabindex = (html.match(/tabindex=["']?[1-9]\d*/gi) || []).length;
  add(
    positiveTabindex === 0,
    ("" + (label) + " 没有正数 tabindex"),
    ("" + (label) + " 正数 tabindex " + (positiveTabindex) + " 处（打乱键盘顺序，改用 DOM 顺序）"),
  );

  const divClick = (html.match(/<div[^>]+onclick=/gi) || []).length;
  add(
    divClick === 0,
    ("" + (label) + " 没有用 div+onclick 冒充按钮"),
    ("" + (label) + " " + (divClick) + " 处 div+onclick，键盘无法触发（改用 <button>）"),
  );

  const focusNone = /outline\s*:\s*none/i.test(html);
  add(
    !focusNone,
    ("" + (label) + " 没有全局去掉焦点样式"),
    ("" + (label) + " 发现 outline:none，键盘用户看不到焦点位置"),
  );

  return checks;
};

/* SPA 空壳：body 里没有可读文本、内容靠前端运行时注入。
 * 对空壳跑 a11y 规则会得到一串"没有图片缺 alt / 没有表单缺 label"式的假通过——
 * 那是"没东西可查"，不是"查过没问题"。这里显式识别并跳过，结论记未验证。 */
const isShellPage = (html) => {
  const body = (html.match(/<body[^>]*>([\s\S]*)<\/body>/i) || [])[1] || '';
  const text = body
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<[^>]+>/g, '')
    .replace(/\s+/g, '');
  const hasMount = /<div[^>]+id=["'](root|app|__next|__nuxt|main)["'][^>]*>\s*<\/div>/i.test(html);
  return hasMount && text.length < 100;
};

const emit = (checks) => {
  for (const item of checks) {
    if (item.ok) r.ok(item.passMsg);
    else if (item.level === 'warn') r.warn(item.failMsg);
    else r.fail(item.failMsg);
  }
};

/* 1. 本地 HTML -------------------------------------------------------- */
r.section('静态 HTML');
const explicitDir = flag('dir');
const candidates = explicitDir ? [explicitDir] : ['.', 'public', 'dist', 'build', 'out', 'src'];
const htmlFiles = [];
const shellFiles = [];
let auditedCount = 0; // 真正跑过规则的文件数：只要有 SPA 空壳或超过上限，未跑的不算已验证
for (const dir of candidates) {
  const abs = path.resolve(cwd, dir);
  if (!fs.existsSync(abs)) continue;
  if (dir === '.') {
    // 根目录只取顶层 *.html：再往下走容易把 dist/build 里的产物重复算一遍
    for (const name of fs.readdirSync(abs)) {
      if (/\.html?$/i.test(name) && htmlFiles.length < 200) htmlFiles.push(path.join(abs, name));
    }
    continue;
  }
  htmlFiles.push(...walkFiles(abs, { exts: ['.html'], maxFiles: 200 }));
}
if (htmlFiles.length === 0) {
  r.info('未找到本地 HTML 文件（SPA 项目常见，可加 --dir=<目录> 指定）');
} else {
  r.info(("" + "扫描 " + (Math.min(htmlFiles.length, 10)) + " / " + (htmlFiles.length) + " 个 HTML 文件"));
  for (const file of htmlFiles.slice(0, 10)) {
    const content = readText(file) || '';
    if (isShellPage(content)) {
      shellFiles.push(path.relative(cwd, file) || path.basename(file));
      continue;
    }
    emit(audit(content, path.relative(cwd, file) || path.basename(file)));
    auditedCount++;
  }
  if (htmlFiles.length > 10) {
    r.warn(("" + "共 " + (htmlFiles.length) + " 个 HTML，只检查了前 10 个；其余 " + (htmlFiles.length - 10) + " 个未检查（不等于已验证）"));
  }
  if (shellFiles.length > 0) {
    r.warn(
      ("" + (shellFiles.length) + " 个 HTML 是 SPA 空壳（body 无可读内容，靠运行时注入），") +
        ("" + "已跳过：对空壳报“通过”等于没检查。") +
        ("" + "涉及 " + (shellFiles.slice(0, 3).join('、')) + (shellFiles.length > 3 ? ' …' : '')),
    );
  }
}

/* 2. 线上页面 --------------------------------------------------------- */
let liveChecked = false;
let liveShell = false;
if (!hasFlag('no-live')) {
  r.section('线上页面');
  const page = await httpRequest(base, { timeout: 10_000 });
  if (!page.ok || !/<html/i.test(page.body)) {
    r.info(("" + "无法访问 " + (base) + "（" + (page.error || ("" + "HTTP " + (page.status))) + "），跳过线上检查"));
  } else if (isShellPage(page.body)) {
    liveShell = true;
    r.warn(("" + "线上页面是 SPA 空壳（body 无可读内容），运行时渲染的内容无法静态检查，结论记「未验证」"));
  } else {
    liveChecked = true;
    emit(audit(page.body, base));
  }
}

/* 3. 一条都没检查到 = 未验证 ------------------------------------------ */
const verified = auditedCount > 0 || liveChecked;
if (!verified) {
  const why =
    shellFiles.length > 0 || liveShell
      ? '没有可静态检查的页面内容（只有 SPA 空壳，需跑真实浏览器或先预渲染）'
      : '没有任何可检查的页面（无本地 HTML 且线上不可达）';
  r.warn(("" + "本次" + (why) + "，结论是「未验证」，不等于通过"));
}

r.done({
  exitWhen: hasFlag('strict') && (r.counts.fail > 0 || r.counts.warn > 0),
  toolError: !verified,
  extra: [
    '',
    '人工必查（脚本查不到）:',
    '  - 键盘 Tab 能走完所有交互，Enter/Space 能触发',
    '  - 文本对比度 ≥ 4.5:1（大文本 3:1）',
    '  - 弹窗打开时焦点锁在弹窗内，关闭后焦点回到触发元素',
    '  - 尊重 prefers-reduced-motion',
    '',
    c.gray('如需严格门禁，接入 axe-core / pa11y CI，本脚本只做低成本初筛。'),
  ],
});
