#!/usr/bin/env node
/**
 * 浏览器兼容性检查：browserslist、polyfill 方案、源码中的新语法/新 API
 *
 * 用法: node cross-browser-check.mjs [--strict]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  readJson,
  readText,
  walkFiles,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🌍 浏览器兼容性检查');

/* 1. browserslist ----------------------------------------------------- */
r.section('目标浏览器');
const parsed = readJson(path.join(cwd, 'package.json'));
const pkg = parsed.ok ? parsed.data : {};
const rcFile = path.join(cwd, '.browserslistrc');
let browserslist = pkg.browserslist;
if (!browserslist && fs.existsSync(rcFile)) {
  browserslist = (readText(rcFile) || '').split('\n').map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
}
if (!browserslist) {
  browserslist = ['> 0.5%', 'last 2 versions', 'not dead'];
  r.warn('未配置 browserslist，使用默认值（建议显式声明）');
}
const list = Array.isArray(browserslist) ? browserslist : [browserslist];
list.forEach((item) => r.note(("" + "- " + (item))));
const legacy = list.some((item) => /ie\s*1[01]|ios\s*(?:9|10|11|12)|safari\s*(?:9|10|11|12)|android\s*[0-4]/i.test(item));
if (legacy) r.warn('目标浏览器包含较老版本，需要 polyfill/legacy 构建');
else r.ok('目标浏览器均为现代浏览器');

/* 2. polyfill 方案 ---------------------------------------------------- */
r.section('Polyfill 方案');
const deps = { ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) };
const polyfills = ['core-js', '@vitejs/plugin-legacy', '@babel/preset-env', 'polyfill.io'].filter((dep) => deps[dep]);
if (polyfills.length > 0) r.ok(("" + "已配置: " + (polyfills.join(', '))));
else if (legacy) r.warn('目标是老浏览器但没找到 polyfill 依赖（建议加 core-js / @vitejs/plugin-legacy）');
else r.info('无 polyfill 依赖（现代浏览器目标下可接受）');

/* 3. 源码扫描 --------------------------------------------------------- */
r.section('新语法 / 新 API 使用情况');
const files = walkFiles(cwd, {
  exts: ['.js', '.jsx', '.ts', '.tsx', '.vue', '.svelte', '.css', '.scss'],
  maxFiles: 2000,
});
const FEATURES = [
  { name: '可选链 ?.', re: /\?\./, hint: 'Chrome 80+ / Safari 13.1+' },
  { name: '空值合并 ??', re: /\?\?/, hint: 'Chrome 80+ / Safari 13.1+' },
  { name: 'structuredClone', re: /structuredClone\s*\(/, hint: 'Chrome 98+ / Safari 15.4+' },
  { name: 'Array.prototype.at', re: /\.at\(\s*-?\d/, hint: 'Chrome 92+ / Safari 15.4+' },
  { name: 'Object.hasOwn', re: /Object\.hasOwn\s*\(/, hint: 'Chrome 93+ / Safari 15.4+' },
  { name: 'String.replaceAll', re: /\.replaceAll\s*\(/, hint: 'Chrome 85+ / Safari 13.1+' },
  { name: 'crypto.randomUUID', re: /randomUUID\s*\(/, hint: 'Chrome 92+ / Safari 15.4+' },
  { name: 'CSS :has()', re: /:has\s*\(/, hint: 'Chrome 105+ / Safari 15.4+' },
  { name: 'CSS 嵌套', re: /^\s*&[\s:.[#]/m, hint: 'Chrome 112+ / Safari 16.5+' },
  { name: 'dvh/svh 单位', re: /\b\d+(?:\.\d+)?(?:dvh|svh|lvh)\b/, hint: 'Chrome 108+ / Safari 15.4+' },
];
const hits = [];
for (const file of files) {
  const content = readText(file) || '';
  for (const feature of FEATURES) {
    if (feature.re.test(content)) hits.push({ feature: feature.name, file: path.relative(cwd, file) });
  }
}
const noSource = files.length === 0;
if (noSource) {
  // 一个文件都没扫到就说“未发现”等于凭空作证
  r.warn('不适用：未扫描到源码文件 —— 本次未做新语法检查，不代表兼容性没问题（确认目录是否正确）');
} else if (hits.length === 0) {
  r.ok(("" + "未发现需要留意的现代语法/API（已扫 " + (files.length) + " 个文件）"));
} else if (legacy) {
  for (const item of hits.slice(0, 15)) r.warn(("" + (item.feature) + "（" + (item.file) + "）需要转译/polyfill：" + (FEATURES.find((f) => f.name === item.feature)?.hint)));
} else {
  r.info(("" + "使用了 " + (hits.length) + " 处现代语法/API，现代浏览器目标下无需处理"));
}

r.done({
  failExit: false,
  toolError: noSource,
  extra: [
    '',
    '常用做法:',
    '  - Vite: @vitejs/plugin-legacy（生成 legacy bundle + polyfill）',
    '  - Babel: @babel/preset-env + core-js，按 browserslist 注入',
    '  - 更新基线数据: npx update-browserslist-db@1.1.1',
    '',
    c.gray('说明：这是静态启发式扫描，真实兼容性请用 Playwright 在多浏览器跑关键路径。'),
  ],
});
