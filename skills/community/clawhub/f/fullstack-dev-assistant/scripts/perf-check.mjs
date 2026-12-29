#!/usr/bin/env node
/**
 * 性能基线：接口响应时间、构建产物大小、大依赖
 *
 * 用法:
 *   node perf-check.mjs                                   # 默认 http://localhost:3000
 *   node perf-check.mjs http://localhost:5173
 *   node perf-check.mjs --base http://localhost:3000 --paths /,/api/health
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  args,
  httpRequest,
  httpProbe,
  walkFiles,
  humanSize,
  readJson,
  dependencySizes,
  c,
} from './_lib.mjs';

const cwd = targetDir();
// 显式目标只认命令行：--base / 位置参数优先于项目 fda.config.json（配置里的 base 不能盖掉用户给的目标）
const cliTarget =
  (typeof args.flags.base === 'string' && args.flags.base) ||
  (typeof args.flags['base-url'] === 'string' && args.flags['base-url']) ||
  args.positional.find((item) => item && !item.startsWith('-'));
const withScheme = (t) => (t ? (/^https?:\/\//i.test(t) ? t : ("" + "http://" + (t))) : null);
const base = (
  withScheme(cliTarget) ||
  flag('base') ||
  flag('base-url') ||
  process.env.BASE_URL ||
  'http://localhost:3000'
).replace(/\/$/, '');
const paths = (flag('paths') || '/,/health,/api/health')
  .split(',')
  .map((p) => p.trim())
  .filter(Boolean);
const r = report(("" + "⚡ 性能基线: " + (base)));

/* 1. 接口响应时间 ----------------------------------------------------- */
r.section('接口响应时间');
let reachable = 0;
for (const route of paths) {
  const result = await httpRequest(("" + (base) + (route)), { timeout: 10_000 });
  if (!result.ok) {
    r.info(("" + (route.padEnd(18)) + " 无法访问（" + (result.error) + "）"));
    continue;
  }
  reachable++;
  if (result.status >= 500) {
    r.fail(("" + (route.padEnd(18)) + " HTTP " + (result.status)));
  } else if (result.time > 1000) {
    r.fail(("" + (route.padEnd(18)) + " " + (result.time) + "ms（>1000ms，明显偏慢）"));
  } else if (result.time > 300) {
    r.warn(("" + (route.padEnd(18)) + " " + (result.time) + "ms（>300ms，建议排查慢查询/冷启动）"));
  } else {
    r.ok(("" + (route.padEnd(18)) + " " + (result.time) + "ms"));
  }
}
if (reachable === 0) r.warn('接口耗时未能验证：服务未启动或地址不可达（构建产物与依赖检查仍然有效）');

/* 2. 构建产物 --------------------------------------------------------- */
r.section('构建产物');
const distDirs = ['dist', 'build', 'out', '.next/static', '.output/public'].filter((dir) =>
  fs.existsSync(path.join(cwd, dir)),
);
if (distDirs.length === 0) {
  r.info('未找到构建产物目录，先运行 build 再检查');
} else {
  for (const dir of distDirs) {
    const full = path.join(cwd, dir);
    const files = walkFiles(full, { maxFiles: 5000, maxSize: 50 * 1024 * 1024 });
    let total = 0;
    const js = [];
    for (const file of files) {
      let size = 0;
      try {
        size = fs.statSync(file).size;
      } catch {
        continue;
      }
      total += size;
      if (/\.(js|mjs)$/i.test(file) && !/\.map$/i.test(file)) {
        js.push({ file: path.relative(cwd, file), size });
      }
    }
    r.info(("" + (dir) + "/ 共 " + (files.length) + " 个文件，" + (humanSize(total))));
    if (total > 10 * 1024 * 1024) r.warn(("" + (dir) + "/ 体积 " + (humanSize(total)) + "，超过 10MB，检查是否含大资源"));
    js.sort((a, b) => b.size - a.size);
    for (const item of js.slice(0, 5)) {
      if (item.size > 500 * 1024) r.warn(("" + "单个 JS > 500KB: " + (item.file) + " " + (humanSize(item.size))));
      else r.note(("" + "  " + (item.file) + "  " + (humanSize(item.size))));
    }
    const maps = files.filter((file) => file.endsWith('.map'));
    if (maps.length > 0) r.warn(("" + (dir) + "/ 存在 " + (maps.length) + " 个 sourcemap（生产环境可考虑关闭）"));
  }
}

/* 3. 大依赖 ----------------------------------------------------------- */
r.section('依赖体积 Top 10');
const pkgPath = path.join(cwd, 'package.json');
const parsed = readJson(pkgPath);
if (!parsed.ok || !fs.existsSync(path.join(cwd, 'node_modules'))) {
  r.info('缺少 package.json 或 node_modules，跳过');
} else {
  const deps = {
    ...(parsed.data.dependencies || {}),
    ...(parsed.data.devDependencies || {}),
  };
  const sizes = dependencySizes(cwd, deps);
  sizes
    .slice(0, 10)
    .forEach((item, index) =>
      r.note(("" + (String(index + 1).padStart(2)) + ". " + (item.dep.padEnd(30)) + " " + (humanSize(item.bytes)))),
    );
}

/* 4. 首屏资源预算 ------------------------------------------------------ *
 * 之前的缺口：只测了接口耗时和产物体积，说不出“打开首页要下载多少东西”。
 * 这里不装浏览器、不跑 Lighthouse，而是直接抓首页 HTML 解析初始资源，
 * 再逐个取真实传输字节（服务端 gzip/brotli 之后的大小）——这是可复核的线上体积口径。
 */
r.section('首屏资源预算');
let serviceUp = reachable > 0;
const homeRes = await httpRequest(("" + (base) + "/"), { timeout: 10_000 });
if (!homeRes.ok || typeof homeRes.body !== 'string' || homeRes.body.length === 0) {
  r.info('首页 HTML 未取到（服务不可达或无响应），跳过首屏预算');
} else {
  serviceUp = true;
  const html = homeRes.body;
  const headEnd = html.search(/<\/head\s*>/i);
  const headHtml = headEnd >= 0 ? html.slice(0, headEnd) : '';

  const attrOf = (tag, name) => {
    const m = tag.match(new RegExp(("" + "\\" + "b" + (name) + "\\" + "s*=" + "\\" + "s*(?:\"([^\"]*)\"|'([^']*)'|([^" + "\\" + "s>]+))"), 'i'));
    return m ? (m[1] ?? m[2] ?? m[3] ?? '') : null;
  };
  const abs = (ref) => {
    try {
      return new URL(ref, ("" + (base) + "/")).toString();
    } catch {
      return null;
    }
  };

  const refs = new Map(); // url -> { kind, blocking }
  const blockingNames = [];
  for (const tag of html.match(/<script\b[^>]*>/gi) || []) {
    const src = attrOf(tag, 'src');
    if (!src) continue;
    const url = abs(src);
    if (!url) continue;
    // module 脚本天然 defer；async/defer 不阻塞解析
    const isModule = /\btype\s*=\s*["']?module/i.test(tag);
    const nonBlocking = isModule || /\basync\b/i.test(tag) || /\bdefer\b/i.test(tag);
    const blocking = !nonBlocking && headHtml.includes(tag);
    refs.set(url, { kind: 'js', blocking });
    if (blocking) blockingNames.push(src);
  }
  for (const tag of html.match(/<link\b[^>]*>/gi) || []) {
    const rel = (attrOf(tag, 'rel') || '').toLowerCase();
    if (!/\bstylesheet\b/.test(rel)) continue;
    const href = attrOf(tag, 'href');
    if (!href) continue;
    const url = abs(href);
    if (!url) continue;
    const media = (attrOf(tag, 'media') || '').trim().toLowerCase();
    // media="print" 不阻塞首屏；其余 media 条件也会阻塞
    const blocking = media !== 'print';
    refs.set(url, { kind: 'css', blocking });
    if (blocking) blockingNames.push(href);
  }

  const budget = { js: 0, css: 0 };
  const big = [];
  const targets = [...refs.entries()].slice(0, 40);
  // 限并发 6：首页挂几十个资源时一次性全打出去，会把被测服务当成压测
  const CONCURRENCY = 6;
  const probed = [];
  for (let i = 0; i < targets.length; i += CONCURRENCY) {
    const batch = targets.slice(i, i + CONCURRENCY);
    probed.push(
      ...(await Promise.all(
        batch.map(async ([url, meta]) => ({ url, meta, res: await httpProbe(url) })),
      )),
    );
  }
  for (const { url, meta, res } of probed) {
    if (!res.ok) continue;
    budget[meta.kind] += res.bytes;
    if (res.bytes > 200 * 1024) big.push({ url, bytes: res.bytes, kind: meta.kind });
  }

  const htmlBytes = Buffer.byteLength(html, 'utf8');
  const domNodes = (html.match(/<[a-zA-Z][^>]*>/g) || []).length;
  r.info(("" + "首页 HTML ≈ " + (humanSize(htmlBytes)) + "，DOM 节点 ≈ " + (domNodes) + " 个，初始资源 " + (targets.length) + " 个"));
  if (refs.size > targets.length) {
    r.note(("" + "首页共 " + (refs.size) + " 个初始资源，只统计前 " + (targets.length) + " 个（避免把首页当压测目标）"));
  }

  if (targets.length === 0) {
    r.note('首页未引用任何外链 JS/CSS（可能全内联，或由前端框架运行时注入）');
  } else {
    const jsLabel = ("" + "初始 JS " + (humanSize(budget.js)) + "（gzip）");
    const cssLabel = ("" + "初始 CSS " + (humanSize(budget.css)) + "（gzip）");
    if (budget.js > 400 * 1024) r.fail(("" + (jsLabel) + "，超过 400KB 硬预算，首屏必然偏慢"));
    else if (budget.js > 200 * 1024) r.warn(("" + (jsLabel) + "，超过 200KB 常见预算，考虑拆包/按需加载"));
    else r.ok(jsLabel);
    if (budget.css > 100 * 1024) r.warn(("" + (cssLabel) + "，超过 100KB，检查是否引入整套 UI 库"));
    else r.ok(cssLabel);
  }

  if (htmlBytes > 200 * 1024) r.warn(("" + "首页 HTML " + (humanSize(htmlBytes)) + "，超过 200KB，内联内容过多"));
  if (domNodes > 1500) r.warn(("" + "DOM 节点 ≈ " + (domNodes) + " 个，超过 1500（Lighthouse excessive DOM 口径），渲染与内存成本偏高"));

  if (blockingNames.length > 0) {
    r.warn(
      ("" + (blockingNames.length) + " 个阻塞首屏的关键资源（无 async/defer 的 script 或非 print 的 stylesheet）：" + (blockingNames
        .slice(0, 3)
        .join('、')) + (blockingNames.length > 3 ? ' …' : '')),
    );
  } else if (targets.length > 0) {
    r.ok('无阻塞首屏的关键资源（script 均 async/defer/module，stylesheet 无阻塞项）');
  }

  for (const item of big.slice(0, 5)) {
    r.warn(("" + "单个" + (item.kind === 'js' ? ' JS' : ' CSS') + " > 200KB(gzip): " + (item.url.replace(base, '')) + " " + (humanSize(item.bytes))));
  }

  const fonts = (html.match(/<link\b[^>]*>/gi) || []).filter((tag) =>
    /\bas\s*=\s*["']?font/i.test(tag),
  );
  const fontPreload = fonts.filter((tag) => /\bpreload\b/i.test(attrOf(tag, 'rel') || ''));
  if (fonts.length === 0) {
    r.note('未发现字体预加载声明（若首屏用了自定义字体，缺 preload 会拖慢文字渲染）');
  } else if (fontPreload.length === 0) {
    r.note(("" + (fonts.length) + " 处字体引用但无 preload，首屏文字可能延迟渲染"));
  } else {
    r.ok(("" + (fontPreload.length) + " 个字体 preload"));
  }
}

r.done({
  // 接口和首页都连不上 → 性能结论是“未验证”（2），不能报成“通过”
  toolError: !serviceUp,
  extra: [
    '',
    c.gray('量化目标参考：API P95 < 200ms，初始 JS < 200KB(gzip)，初始 CSS < 100KB，LCP < 2.5s。'),
    c.gray('说明：首屏预算统计的是服务端压缩后的真实传输字节；LCP/TBT 需真实浏览器，本脚本不伪造该数字。'),
  ],
});
