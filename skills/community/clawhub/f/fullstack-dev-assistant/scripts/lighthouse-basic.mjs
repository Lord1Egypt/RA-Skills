#!/usr/bin/env node
/**
 * Lighthouse 性能跑分：默认只输出指标说明；加 --run 才会真正跑分
 *
 * 用法:
 *   node lighthouse-basic.mjs                      # 查看指标与运行方式
 *   node lighthouse-basic.mjs --run http://localhost:3000
 *   node lighthouse-basic.mjs --run --min 85       # 低于 85 分退出码 1
 *   node lighthouse-basic.mjs --run --desktop
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  args,
  hasFlag,
  runShell,
  hasCommand,
  walkFiles,
  readText,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const runFlag = flag('run');
const shouldRun = Boolean(runFlag);
const target =
  flag('url') ||
  (typeof runFlag === 'string' ? runFlag : null) ||
  args.positional.find((item) => /^https?:\/\//.test(item)) ||
  process.env.BASE_URL ||
  'http://localhost:3000';
const minScore = flag('min') ? Number(flag('min')) : null;

if (!shouldRun) {
  // 不跑浏览器也能抓最常见的 CLS / LCP / TBT 配置问题：
  // 图片缺尺寸、首屏图 lazy、外链脚本同步阻塞。跑分交给 --run。
  const r = report('🏎️  Lighthouse 静态反模式扫描（不跑浏览器）');
  const files = walkFiles(cwd, { exts: ['.html', '.htm'], maxFiles: 30 }).slice(0, 30);
  if (files.length === 0) {
    r.info('没有找到 HTML，静态扫描跳过；服务起来后用 --run 跑分');
  } else {
    let issues = 0;
    for (const file of files) {
      const html = readText(file) || '';
      if (!html) continue;
      const rel = path.relative(cwd, file);
      const imgs = html.match(/<img\b[^>]*>/gi) || [];
      const noSize = imgs.filter((tag) => !/\bwidth\s*=/.test(tag) || !/\bheight\s*=/.test(tag));
      if (noSize.length > 0) {
        issues++;
        r.warn(`${rel}: ${imgs.length} 张图片中 ${noSize.length} 张缺 width/height（CLS 风险）`);
      }
      const lazyImgs = imgs.filter((tag) => /\bloading\s*=\s*["']lazy["']/i.test(tag));
      if (lazyImgs.length > 0 && /<h1|<main|hero/i.test(html)) {
        issues++;
        r.warn(`${rel}: ${lazyImgs.length} 张图片用了 loading=lazy，首屏 LCP 图不应懒加载`);
      }
      const scripts = html.match(/<script\b[^>]*\bsrc\s*=[^>]*>/gi) || [];
      const blocking = scripts.filter((tag) => !/\b(defer|async|type\s*=\s*["']module["'])/i.test(tag));
      if (blocking.length > 0) {
        issues++;
        r.warn(`${rel}: ${scripts.length} 个外部脚本中 ${blocking.length} 个同步阻塞（TBT 风险）`);
      }
    }
    if (issues === 0) r.ok('未发现 CLS/LCP/TBT 的常见静态反模式');
  }
  r.note(`目标地址: ${target}`);
  r.note(`真正跑分（首次会下载 lighthouse，约 1 分钟）: node lighthouse-basic.mjs --run ${target}`);
  r.note('指标参考: LCP < 2.5s ｜ INP < 200ms ｜ CLS < 0.1 ｜ FCP < 1.8s ｜ TBT < 200ms');
  r.note('优化优先级: TTFB → 首屏关键资源 → 长任务/第三方脚本 → 图片尺寸与格式');
  r.done({ failExit: false });
  process.exit(0);
}

const r = report('🏎️  Lighthouse 跑分');
const baseName = path.resolve(cwd, flag('output', 'lighthouse-report')).replace(/\.json$/i, '');
const jsonFile = `${baseName}.report.json`;
const htmlFile = `${baseName}.report.html`;

if (!hasCommand('npx')) {
  r.fail('未找到 npx，请先安装 Node.js');
  r.done();
  process.exit(1);
}

const desktop = hasFlag('desktop');
r.info(`目标: ${target}`);
r.info(`设备: ${desktop ? 'desktop' : 'mobile'}`);
r.info('正在运行（首次会下载 lighthouse，请耐心等待）…');

const started = Date.now();
const command = [
  'npx --yes lighthouse',
  `"${target}"`,
  '--output=json --output=html',
  `--output-path="${baseName}"`,
  '--chrome-flags="--headless=new --no-sandbox"',
  desktop ? '--preset=desktop' : '',
  '--quiet',
]
  .filter(Boolean)
  .join(' ');
// 带上 cwd：报告路径虽已绝对化，但 npx 解析与缓存都跟着 cwd 走，不传会在别处解析
const result = runShell(command, { cwd, timeout: 240_000 });

const jsonPath = [jsonFile, `${baseName}.json`].find((file) => fs.existsSync(file));
if (!result.ok || !jsonPath) {
  r.fail('Lighthouse 运行失败');
  r.note((result.stderr || result.stdout || '').split('\n').slice(-6).join('\n   '));
  r.note('常见原因：本机没有 Chrome/Chromium，或目标地址不可访问');
  r.done();
  process.exit(1);
}

let lhr;
try {
  lhr = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
} catch (error) {
  r.fail(`报告解析失败: ${error.message}`);
  r.done();
  process.exit(1);
}

for (const [, item] of Object.entries(lhr.categories || {})) {
  const score = Math.round((item.score || 0) * 100);
  if (minScore !== null && score < minScore) r.fail(`${item.title}: ${score}（低于门槛 ${minScore}）`);
  else if (score >= 90) r.ok(`${item.title}: ${score}`);
  else if (score >= 50) r.warn(`${item.title}: ${score}`);
  else r.fail(`${item.title}: ${score}`);
}

for (const key of ['largest-contentful-paint', 'first-contentful-paint', 'cumulative-layout-shift', 'total-blocking-time']) {
  const audit = (lhr.audits || {})[key];
  if (audit && audit.displayValue) r.note(`${audit.title}: ${audit.displayValue}`);
}

r.info(`耗时 ${((Date.now() - started) / 1000).toFixed(0)}s`);
r.note(`JSON: ${jsonPath}`);
if (fs.existsSync(htmlFile)) r.note(`HTML: ${htmlFile}`);

r.done({
  extra: ['', c.gray('CI 中加 --min 80 做门禁；本地优先看 opportunities 里收益最大的项。')],
});
