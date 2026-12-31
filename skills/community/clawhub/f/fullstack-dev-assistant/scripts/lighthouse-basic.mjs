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
  args,
  hasFlag,
  run,
  walkFiles,
  readText,
  c,
} from './_lib.mjs';

const cwd = targetDir();
// 执行类开关只认命令行，不读项目的 fda.config.json：
// 否则项目配置里写 "run"/"url" 就能让「静态扫描」悄悄变成真跑 Lighthouse（T09 复审发现）。
const cliFlag = (name, fallback = undefined) =>
  args.flags[name] !== undefined ? args.flags[name] : fallback;
const runFlag = args.flags.run;
const shouldRun = runFlag === true || (typeof runFlag === 'string' && runFlag.trim() !== '');
const target =
  cliFlag('url') ||
  (typeof runFlag === 'string' ? runFlag : null) ||
  args.positional.find((item) => /^https?:\/\//.test(item)) ||
  process.env.BASE_URL ||
  'http://localhost:3000';
const minRaw = cliFlag('min');
const minScore = minRaw !== undefined ? Number(minRaw) : null;
if (minScore !== null && (!Number.isFinite(minScore) || minScore < 0 || minScore > 100)) {
  console.error(("" + "❌ --min 需要 0-100 的数值，收到: " + (minRaw)));
  process.exit(2);
}

if (!shouldRun) {
  // 不跑浏览器也能抓最常见的 CLS / LCP / TBT 配置问题：
  // 图片缺尺寸、首屏图 lazy、外链脚本同步阻塞。跑分交给 --run。
  const r = report('🏎️  Lighthouse 静态反模式扫描（不跑浏览器）');
  const files = walkFiles(cwd, { exts: ['.html', '.htm'], maxFiles: 30 }).slice(0, 30);
  if (files.length === 0) {
    r.warn('没有找到 HTML，静态扫描未做任何检查，结论是「未验证」（exit 2）；服务起来后用 --run 跑分');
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
        r.warn(("" + (rel) + ": " + (imgs.length) + " 张图片中 " + (noSize.length) + " 张缺 width/height（CLS 风险）"));
      }
      const lazyImgs = imgs.filter((tag) => /\bloading\s*=\s*["']lazy["']/i.test(tag));
      if (lazyImgs.length > 0 && /<h1|<main|hero/i.test(html)) {
        issues++;
        r.warn(("" + (rel) + ": " + (lazyImgs.length) + " 张图片用了 loading=lazy，首屏 LCP 图不应懒加载"));
      }
      const scripts = html.match(/<script\b[^>]*\bsrc\s*=[^>]*>/gi) || [];
      const blocking = scripts.filter((tag) => !/\b(defer|async|type\s*=\s*["']module["'])/i.test(tag));
      if (blocking.length > 0) {
        issues++;
        r.warn(("" + (rel) + ": " + (scripts.length) + " 个外部脚本中 " + (blocking.length) + " 个同步阻塞（TBT 风险）"));
      }
    }
    if (issues === 0) r.ok('未发现 CLS/LCP/TBT 的常见静态反模式');
  }
  r.note(("" + "目标地址: " + (target)));
  r.note(("" + "真正跑分（首次会下载 lighthouse，约 1 分钟）: node lighthouse-basic.mjs --run " + (target)));
  r.note('指标参考: LCP < 2.5s ｜ INP < 200ms ｜ CLS < 0.1 ｜ FCP < 1.8s ｜ TBT < 200ms');
  r.note('优化优先级: TTFB → 首屏关键资源 → 长任务/第三方脚本 → 图片尺寸与格式');
  r.done({ failExit: false, toolError: files.length === 0 });
  process.exit(files.length === 0 ? 2 : 0);
}

const r = report('🏎️  Lighthouse 跑分');

// 目标地址与输出路径只以 argv 传给子进程，不经 shell 字符串拼接（防注入）。
let targetUrl;
try {
  targetUrl = new URL(String(target));
} catch {
  console.error(("" + "❌ 目标地址不是合法 URL: " + (target)));
  process.exit(2);
}
if (!/^https?:$/.test(targetUrl.protocol)) {
  console.error(("" + "❌ 目标地址只支持 http/https，收到: " + (targetUrl.protocol)));
  process.exit(2);
}

const outRaw = cliFlag('output', 'lighthouse-report');
if (outRaw === true || String(outRaw).trim() === '') {
  console.error('❌ --output 必须跟值，例如 --output lighthouse-report');
  process.exit(2);
}
const baseName = path.resolve(cwd, String(outRaw)).replace(/\.json$/i, '');
const outRel = path.relative(cwd, baseName);
if (outRel.startsWith('..') || path.isAbsolute(outRel)) {
  console.error(("" + "❌ --output 只能写到项目目录内，收到: " + (outRaw)));
  process.exit(2);
}
const jsonFile = ("" + (baseName) + ".report.json");
const htmlFile = ("" + (baseName) + ".report.html");

const desktop = Boolean(args.flags.desktop);
r.info(("" + "目标: " + (target)));
r.info(("" + "设备: " + (desktop ? 'desktop' : 'mobile')));
if (process.env.FDA_LH_NO_SANDBOX === '1') {
  r.warn('已显式禁用 Chrome 沙箱（FDA_LH_NO_SANDBOX=1）：被测页面脚本将以当前账户权限运行，仅用于受信任的本地目标');
}
r.info('正在运行（项目内未装 lighthouse 时首次会下载 lighthouse@12.2.1，请耐心等待）…');

// 优先用项目本地的 lighthouse；没有时用 Node 自带 npm 的 npx-cli.js（固定 12.2.1）。
const localCli = path.join(cwd, 'node_modules', 'lighthouse', 'cli', 'index.js');
const npxCli = [
  path.resolve(path.dirname(process.execPath), 'node_modules', 'npm', 'bin', 'npx-cli.js'),
  path.resolve(path.dirname(process.execPath), '..', 'lib', 'node_modules', 'npm', 'bin', 'npx-cli.js'),
].find((file) => fs.existsSync(file));
let launcher;
if (fs.existsSync(localCli)) launcher = [localCli];
else if (npxCli) launcher = [npxCli, '--yes', 'lighthouse@12.2.1'];
else {
  console.error('❌ 找不到本地 lighthouse 或 npm 的 npx-cli.js；请先安装: npm i -D lighthouse@12.2.1');
  process.exit(2);
}

const started = Date.now();
const cliArgs = [
  ...launcher,
  String(target),
  '--output=json',
  '--output=html',
  ("" + "--output-path=" + (baseName)),
  // 默认保留 Chrome 沙箱；仅在明确 opt-in 时禁用（禁用后页面脚本与本机账户同权限，风险自负）
  '--chrome-flags=--headless=new' + (process.env.FDA_LH_NO_SANDBOX === '1' ? ' --no-sandbox' : ''),
  ...(desktop ? ['--preset=desktop'] : []),
  '--quiet',
];
// 带上 cwd：报告路径虽已绝对化，但 npx 解析与缓存都跟着 cwd 走，不传会在别处解析
const result = run(process.execPath, cliArgs, { cwd, timeout: 240_000 });

const jsonPath = [jsonFile, ("" + (baseName) + ".json")].find((file) => fs.existsSync(file));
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
  r.fail(("" + "报告解析失败: " + (error.message)));
  r.done();
  process.exit(1);
}

for (const [, item] of Object.entries(lhr.categories || {})) {
  const score = Math.round((item.score || 0) * 100);
  if (minScore !== null && score < minScore) r.fail(("" + (item.title) + ": " + (score) + "（低于门槛 " + (minScore) + "）"));
  else if (score >= 90) r.ok(("" + (item.title) + ": " + (score)));
  else if (score >= 50) r.warn(("" + (item.title) + ": " + (score)));
  else r.fail(("" + (item.title) + ": " + (score)));
}

for (const key of ['largest-contentful-paint', 'first-contentful-paint', 'cumulative-layout-shift', 'total-blocking-time']) {
  const audit = (lhr.audits || {})[key];
  if (audit && audit.displayValue) r.note(("" + (audit.title) + ": " + (audit.displayValue)));
}

r.info(("" + "耗时 " + (((Date.now() - started) / 1000).toFixed(0)) + "s"));
r.note(("" + "JSON: " + (jsonPath)));
if (fs.existsSync(htmlFile)) r.note(("" + "HTML: " + (htmlFile)));

r.done({
  extra: ['', c.gray('CI 中加 --min 80 做门禁；本地优先看 opportunities 里收益最大的项。')],
});
