#!/usr/bin/env node
/**
 * 构建产物泄漏检查：源码扫干净了，产物里未必
 *
 * 为什么单独做一个脚本：security-check 只扫源码。真实事故里更常见的是源码完全正常、
 * 产物里有问题——
 * 1) VITE_* / NEXT_PUBLIC_* 前缀把服务端密钥打进前端包（前缀在编译期决定可见性）；
 * 2) .js.map 随生产产物一起发布，sourcesContent 里就是完整源码；
 * 3) 构建时没替换环境变量，process.env.X 与 http://localhost:8000 一起上线，
 *    浏览器里直接 ReferenceError 或连到开发者本机。
 * 这三类在源码层面都看不出来，只有产物能看见。
 *
 * 用法:
 *   node bundle-leak-check.mjs                  # 自动识别 dist/build/.next 等
 *   node bundle-leak-check.mjs --dir dist       # 指定产物目录
 *   node bundle-leak-check.mjs --max-bytes 80MB # 提高扫描总量上限
 *   node bundle-leak-check.mjs --allow-sourcemap # 项目明确要公开 source map
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  readText,
  walkFiles,
  jsonOut,
  c,
} from './_lib.mjs';

const root = targetDir();
const r = report('📦 构建产物泄漏检查');
const allowSourcemap = hasFlag('allow-sourcemap');

/* 常见产物目录，只收「会送到浏览器」的那一层。
 * Next 的服务端 bundle 在 .next/server，SvelteKit 在 output/server，都不在射程内。 */
const OUT_CANDIDATES = [
  'dist',
  'build',
  'out',
  'public/build',
  'public/assets',
  '.next/static',
  '.nuxt/dist/client',
  '.output/public',
  '.svelte-kit/output/client',
];

const hasFile = (dir) => {
  try {
    return fs.readdirSync(dir, { withFileTypes: true }).some((e) => e.isFile() || e.isDirectory());
  } catch {
    return false;
  }
};

let outDir = null;
if (flag('dir')) {
  const given = path.resolve(root, flag('dir'));
  if (fs.existsSync(given)) outDir = given;
} else {
  for (const rel of OUT_CANDIDATES) {
    const full = path.join(root, rel);
    if (fs.existsSync(full) && hasFile(full)) {
      outDir = full;
      break;
    }
  }
}

/* ---------------- 一、客户端环境变量：不依赖产物，先查 ---------------- */

/* 这些前缀的变量会被打包器静态内联进浏览器代码。
 * 服务端密钥一旦戴上这些前缀，等于主动发给每一个访客。 */
const PUBLIC_PREFIX = /^(?:VITE_|NEXT_PUBLIC_|REACT_APP_|NUXT_PUBLIC_|PUBLIC_|EXPO_PUBLIC_|GATSBY_|VUE_APP_)/;
const SENSITIVE_NAME = /(?:SECRET|PRIVATE|PASSWORD|PASSWD|TOKEN|API_?KEY|ACCESS_?KEY|CREDENTIAL|SERVICE_ROLE|DATABASE_URL)/;

const ENV_FILES = [
  '.env',
  '.env.local',
  '.env.production',
  '.env.production.local',
  '.env.prod',
  '.env.development',
];

r.section('客户端可见环境变量');
const leakedEnv = [];
const seenEnvFile = [];
for (const name of ENV_FILES) {
  const full = path.join(root, name);
  const text = readText(full);
  if (text === null) continue;
  seenEnvFile.push(name);
  for (const rawLine of text.split('\n')) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const m = line.match(/^([A-Za-z_][\w]*)\s*=/);
    if (!m) continue;
    const key = m[1];
    if (PUBLIC_PREFIX.test(key) && SENSITIVE_NAME.test(key)) {
      leakedEnv.push({ file: name, key });
    }
  }
}
if (seenEnvFile.length === 0) {
  r.info('没有找到 .env 文件，跳过前缀检查');
} else {
  r.assert(
    leakedEnv.length === 0,
    ("" + (seenEnvFile.length) + " 个 .env 文件里没有「公开前缀 + 敏感名」的组合"),
    ("" + (leakedEnv.length) + " 个变量会打进前端包：") +
      leakedEnv.slice(0, 3).map((x) => ("" + (x.file) + ":" + (x.key))).join('，') +
      '（公开前缀变量在编译期被内联，等于发给每个访客）',
  );
  if (leakedEnv.length > 3) r.note(("" + "  ... 另有 " + (leakedEnv.length - 3) + " 个"));
  if (leakedEnv.length) {
    r.note('  修法：去掉公开前缀，改由服务端读取；密钥不该出现在任何前端可见的变量里。');
  }
}

/* ---------------- 二、产物扫描 ---------------- */

if (!outDir) {
  r.warn('没有找到构建产物（dist / build / out / .next/static 等都没有文件）');
  r.done({
    toolError: true,
    extra: [
      '',
      '产物未构建时无法判断泄漏，本次按「未验证」处理（退出码 2，不是通过）。',
      c.gray('先跑一次生产构建，再用 --dir 指定输出目录。'),
    ],
  });
  process.exit(2);
}

const outRel = path.relative(root, outDir).replace(/\\/g, '/') || '.';
r.info(("" + "产物目录: " + (outRel)));

/* 只扫文本类，图片字体二进制跳过。单文件上限 2MB：压缩后的 chunk 一般远低于此，
 * 超限的多是内嵌 base64 的资源，扫它既慢又没有判据价值。 */
const TEXT_EXTS = ['.js', '.mjs', '.cjs', '.css', '.html', '.json', '.map', '.txt', '.xml'];

const parseBytes = (input, fallback) => {
  if (!input) return fallback;
  const m = String(input).match(/^(\d+(?:\.\d+)?)\s*(kb|mb|gb)?$/i);
  if (!m) return fallback;
  const n = Number(m[1]);
  const unit = (m[2] || 'b').toLowerCase();
  return Math.round(n * { b: 1, kb: 1024, mb: 1024 ** 2, gb: 1024 ** 3 }[unit]);
};
const maxTotal = parseBytes(flag('max-bytes'), 60 * 1024 * 1024);

const files = walkFiles(outDir, {
  exts: TEXT_EXTS,
  // .env 没有扩展名，exts 永远匹配不到；被打进产物是最直接的泄露形式。
  includeNames: ['.env', '.env.local', '.env.production', '.env.prod'],
  // 产物目录里不该有 node_modules，但 --dir . 时可能踩到，skipDirs 必须自己给。
  skipDirs: ['node_modules', '.git'],
  maxFiles: 8000,
  maxSize: 2 * 1024 * 1024,
});

/* 高置信前缀：误报率近乎零，命中即失败。
 * sk- 单独收紧到 32 位以上，避免把压缩代码里的变量名当密钥。 */
const SECRET_RES = [
  { name: 'OpenAI 密钥', re: /\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}/g },
  { name: 'AWS Access Key', re: /\bAKIA[0-9A-Z]{16}\b/g },
  { name: 'GitHub 令牌', re: /\bgh[pousr]_[A-Za-z0-9]{36,}\b/g },
  { name: 'Slack 令牌', re: /\bxox[baprs]-[0-9A-Za-z-]{10,}/g },
  { name: 'Google API 密钥', re: /\bAIza[0-9A-Za-z_-]{35}\b/g },
  { name: 'Stripe 正式密钥', re: /\bsk_live_[0-9A-Za-z]{20,}/g },
  { name: '私钥块', re: /-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----/g },
];

/* 报告里绝不回显密钥原文：只给前 6 位与长度，日志本身也会被贴到工单和聊天里。 */
const mask = (s) => (s.length <= 10 ? ("" + (s.slice(0, 3)) + "***") : ("" + (s.slice(0, 6)) + "***（" + (s.length) + " 字符）"));

const found = { secret: [], sourcemap: [], localhost: [], envInline: [], debugger: [], envFile: [] };
const stats = { bytes: 0, scanned: 0, skippedByBudget: 0 };
const localhostRe = /https?:\/\/(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d+)?/g;
const intranetRe = /https?:\/\/(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})(?::\d+)?/g;
const envInlineRe = /(?<![\w.$])process\.env\.([A-Za-z_]\w*)/g;
const SAFE_ENV = new Set(['NODE_ENV', 'NODE_DEBUG', 'PUBLIC_URL', 'BASE_URL']);

for (const file of files) {
  if (stats.bytes > maxTotal) {
    stats.skippedByBudget++;
    continue;
  }
  const rel = path.relative(outDir, file).replace(/\\/g, '/');
  const size = (() => {
    try {
      return fs.statSync(file).size;
    } catch {
      return 0;
    }
  })();
  stats.bytes += size;

  // .env 被打进产物是最直接的泄露形式，不必读内容。
  if (/(?:^|\/)\.env(?:\.|$)/.test(rel)) {
    found.envFile.push({ file: rel });
    continue;
  }

  const text = readText(file);
  if (text === null) continue;
  stats.scanned++;

  for (const { name, re } of SECRET_RES) {
    re.lastIndex = 0;
    const m = re.exec(text);
    if (m) found.secret.push({ file: rel, name, sample: mask(m[0]) });
  }

  localhostRe.lastIndex = 0;
  const local = text.match(localhostRe);
  if (local) found.localhost.push({ file: rel, sample: local[0], n: local.length });

  intranetRe.lastIndex = 0;
  const intra = text.match(intranetRe);
  if (intra) found.localhost.push({ file: rel, sample: intra[0], n: intra.length, intranet: true });

  envInlineRe.lastIndex = 0;
  const envHits = [];
  for (let m = envInlineRe.exec(text); m; m = envInlineRe.exec(text)) {
    if (!SAFE_ENV.has(m[1])) envHits.push(m[1]);
  }
  if (envHits.length) {
    found.envInline.push({ file: rel, keys: [...new Set(envHits)].slice(0, 4), n: envHits.length });
  }

  if (/\bdebugger\b/.test(text)) found.debugger.push({ file: rel });
}

// source map：单独一轮，需要看同名 .js 是否存在才判断是否泄漏。
const mapFiles = files.filter((f) => f.endsWith('.map'));
for (const mapFile of mapFiles) {
  const base = mapFile.slice(0, -4);
  let content = '';
  try {
    content = fs.readFileSync(mapFile, 'utf8');
  } catch {
    continue;
  }
  /* 两个条件同时成立才算泄漏：同名 .js 存在（浏览器会自动加载 map），
   * 且 map 里带 sourcesContent（没有它还原不出源码，只是一张符号表）。 */
  const jsExists = fs.existsSync(base);
  const hasSources = content.includes('"sourcesContent"');
  if (jsExists && hasSources) {
    found.sourcemap.push({ file: path.relative(outDir, mapFile).replace(/\\/g, '/') });
  }
}

/* ---------------- 三、报告 ---------------- */

const listCap = hasFlag('verbose') ? 50 : 3;
const showList = (items, fmt) => {
  items.slice(0, listCap).forEach((x) => r.note(("" + "  " + (fmt(x)))));
  if (items.length > listCap) r.note(("" + "  ... 另有 " + (items.length - listCap) + " 个文件"));
};

r.section('密钥');
r.assert(
  found.secret.length === 0,
  '产物里没有命中高置信密钥模式',
  ("" + (found.secret.length) + " 处产物命中密钥模式：") +
    found.secret.slice(0, 3).map((x) => ("" + (x.file) + " " + (x.name))).join('，'),
);
if (found.secret.length) {
  showList(found.secret, (x) => ("" + (x.file) + "  " + (x.name) + "  " + (x.sample)));
  r.note('  修法：密钥改由服务端代理，前端只拿短期票据；已泄漏的立即吊销。');
}
r.assert(found.envFile.length === 0, '.env 未被拷进产物', ("" + (found.envFile.length) + " 个 .env 文件被打进了产物"));
if (found.envFile.length) showList(found.envFile, (x) => x.file);

r.section('源码泄漏');
r.assert(
  allowSourcemap || found.sourcemap.length === 0,
  allowSourcemap ? 'source map 已按 --allow-sourcemap 放过' : '没有随产物发布的 source map',
  ("" + (found.sourcemap.length) + " 个 .js.map 与同名 .js 一起发布，且含 sourcesContent（源码原文可还原）"),
);
if (found.sourcemap.length && !allowSourcemap) {
  showList(found.sourcemap, (x) => ("" + (x.file)));
  r.note('  修法：生产构建关掉 sourcemap，或只上传到错误监控平台不外发。');
}

r.section('运行时配置');
r.assert(
  found.envInline.length === 0,
  '产物里没有被漏替换的 process.env 引用',
  ("" + (found.envInline.length) + " 个产物文件里 process.env 未被构建替换"),
  'warn',
);
if (found.envInline.length) {
  showList(found.envInline, (x) => ("" + (x.file) + "  " + (x.keys.join(', ')) + "（" + (x.n) + " 处）"));
  r.note('  浏览器里没有 process 对象，这些引用会抛 ReferenceError 导致白屏。');
}

r.assert(
  found.localhost.length === 0,
  '产物里没有写死的本地或内网地址',
  ("" + (found.localhost.length) + " 处写死的本地或内网地址"),
  'warn',
);
if (found.localhost.length) {
  showList(found.localhost, (x) => ("" + (x.file) + "  " + (x.sample) + (x.intranet ? '（内网）' : '') + " ×" + (x.n)));
  r.note('  构建时未注入生产 API 地址，用户浏览器会去连开发机或内网主机。');
}

r.assert(
  found.debugger.length === 0,
  '产物里没有 debugger 语句',
  ("" + (found.debugger.length) + " 个产物文件残留 debugger"),
  'warn',
);
if (found.debugger.length) showList(found.debugger, (x) => x.file);

const summary = {
  outDir: outRel,
  scannedFiles: stats.scanned,
  scannedMB: Number((stats.bytes / 1024 / 1024).toFixed(1)),
  secrets: found.secret.length,
  sourcemaps: found.sourcemap.length,
  envInline: found.envInline.length,
  localhostRefs: found.localhost.length,
  debugger: found.debugger.length,
  envFileCopied: found.envFile.length,
  skippedByBudget: stats.skippedByBudget,
};
jsonOut(summary);

r.done({
  extra: [
    '',
    c.gray(
      ("" + "范围：扫描 " + (stats.scanned) + " 个产物文件（" + (summary.scannedMB) + " MB）。") +
        (stats.skippedByBudget ? ("" + " 另有 " + (stats.skippedByBudget) + " 个超出总量上限未扫。") : ''),
    ),
    c.gray('未命中不等于没有泄露：密钥可能被加密、分片或拼装，源码层面的密钥筛查见 security-check。'),
  ],
});
