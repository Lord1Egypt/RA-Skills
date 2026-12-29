#!/usr/bin/env node
/**
 * 国际化检查：源码里硬编码中文 + 语言包之间 key 一致性（某语言漏翻 / 多出 key）
 *
 * 用法:
 *   node i18n-check.mjs            # 只报告，不阻塞
 *   node i18n-check.mjs --strict   # 有硬编码中文或语言包缺 key 时退出码 1
 *   node i18n-check.mjs --changed --report artifacts/i18n.json
 *   node i18n-check.mjs --limit 100 --json
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  walkFilesAsync,
  readTextAsync,
  truncate,
  applyChangedFilter,
  runPool,
  IO_CONCURRENCY,
  jsonOut,
  writeReport,
  c,
  cliRawFlag,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🌐 国际化硬编码中文检查');
const limit = Number(flag('limit', 30));
const strict = hasFlag('strict');

const allFiles = await walkFilesAsync(cwd, {
  exts: ['.js', '.jsx', '.mjs', '.ts', '.tsx', '.vue', '.svelte', '.html'],
  skipDirs: ['node_modules', '.git', 'dist', 'build', 'out', '.next', 'coverage', 'locales', 'locale', 'i18n', 'lang', 'public'],
  maxFiles: 3000,
});
const selected = applyChangedFilter(allFiles, cwd, hasFlag('changed'));
if (selected.notRepo) r.info('--changed：当前目录不是 Git 仓库，改为全量扫描');
else if (hasFlag('changed')) r.info(("" + "--changed：只扫描 " + (selected.files.length) + " 个变更文件（全量 " + (allFiles.length) + "）"));
const files = selected.files;
r.info(("" + "扫描文件数: " + (files.length)));

const chinese = /[\u4e00-\u9fa5]/;

const stripComments = (content) =>
  content
    .replace(/\/\*[\s\S]*?\*\//g, (block) => block.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:])\/\/[^\n]*/g, (line) => line.replace(/[^\n]/g, ' '))
    .replace(/<!--[\s\S]*?-->/g, (block) => block.replace(/[^\n]/g, ' '));

// 代码里用到的 t('key') / i18n.t('key') 字面量，用于与语言包 key 对照（动态 key 不判）
const USED_KEY_RE = /\b(?:\$?t|i18n\.t|i18next\.t|trans)\s*\(\s*['"]([^'"\n]+)['"]/g;

const parts = await runPool(
  files,
  async (file) => {
    const raw = await readTextAsync(file);
    if (!raw) return { hits: [], keys: [] };
    const content = stripComments(raw);
    const lines = content.split('\n');
    const local = [];
    for (let index = 0; index < lines.length; index++) {
      const line = lines[index];
      if (!chinese.test(line)) continue;
      if (/console\.(log|warn|error|info|debug)/.test(line)) continue;
      if (/\b(?:t|i18n\.t|trans)\s*\(/.test(line)) continue;
      if (/^\s*(?:\/\/|\*|<!--)/.test(line)) continue;
      const matches = line.match(/[\u4e00-\u9fa5][\u4e00-\u9fa5\s，。！？、；：“”‘’（）《》…—-]{1,}/g) || [];
      const meaningful = matches.filter((item) => item.trim().length >= 2);
      if (meaningful.length === 0) continue;
      local.push({
        file: path.relative(cwd, file),
        line: index + 1,
        text: truncate(line.trim(), 100),
      });
    }
    const keys = [];
    for (const match of content.matchAll(USED_KEY_RE)) {
      const key = match[1].trim();
      // 过滤不像 key 的字面量（带空格的是句子、URL、模板片段），避免把普通调用当 key 报
      if (!key || key.length < 2 || /\s/.test(key) || /^https?:/i.test(key)) continue;
      keys.push(key);
    }
    return { hits: local, keys };
  },
  IO_CONCURRENCY,
);
const hits = parts.flatMap((part) => part.hits).sort((a, b) => a.file.localeCompare(b.file) || a.line - b.line);
const usedKeys = new Set(parts.flatMap((part) => part.keys));

// 0 个文件时报“未发现硬编码中文”是假绿灯：什么都没看，不能说没有
const noSource = files.length === 0;
if (noSource) {
  r.warn('不适用：未扫描到源码文件 —— 本次未做检查，不能据此判断没有硬编码文案（确认目录是否正确）');
} else if (hits.length === 0) {
  r.ok('未发现硬编码中文（或项目未配置国际化需求）');
} else {
  r.warn(("" + "发现 " + (hits.length) + " 处疑似硬编码中文"));
  hits.slice(0, limit).forEach((hit) => r.note(("" + (hit.file) + ":" + (hit.line) + "  " + (hit.text))));
  if (hits.length > limit) r.note(("" + "... 另有 " + (hits.length - limit) + " 处（--limit 调整显示数量）"));
  r.note('如果这些是面向中文用户的固定文案，可以忽略；多语言项目才需要抽到语言包。');
}

/* ------------------------------------------------------------------ *
 * 语言包 key 一致性：en.json 有、zh.json 漏掉的 key，运行时直接把 key 名显示给用户。
 * 只在成对的语言包之间比对（locales/en.json + zh.json，或 locales/<lang>/*.json），
 * 单个语言包没有可比对象就跳过，不臆测。
 * ------------------------------------------------------------------ */
const LOCALE_DIRS = [
  'locales', 'locale', 'i18n', 'lang', 'messages',
  'src/locales', 'src/locale', 'src/i18n', 'src/lang', 'src/messages',
];
const LANG_RE = /^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$/;
const localeRoots = LOCALE_DIRS.map((dir) => path.join(cwd, dir)).filter((dir) => fs.existsSync(dir));

const flattenKeys = (obj, prefix, out) => {
  if (obj === null || typeof obj !== 'object' || Array.isArray(obj)) {
    out.add(prefix);
    return out;
  }
  for (const key of Object.keys(obj)) {
    flattenKeys(obj[key], prefix ? ("" + (prefix) + "." + (key)) : key, out);
  }
  return out;
};

const localeGroups = new Map();
for (const dir of localeRoots) {
  const jsonFiles = (await walkFilesAsync(dir, { exts: ['.json'], maxFiles: 500, maxSize: 2 * 1024 * 1024 })).sort();
  for (const file of jsonFiles) {
    const relDir = path.relative(cwd, dir).split(path.sep).join('/');
    const parts = path.relative(dir, file).split(path.sep).join('/').split('/');
    let lang = null;
    let groupId = null;
    if (parts.length === 1) {
      const stem = parts[0].replace(/\.json$/i, '');
      if (!LANG_RE.test(stem)) continue;
      lang = stem;
      groupId = relDir;
    } else {
      const parent = parts[parts.length - 2];
      if (!LANG_RE.test(parent)) continue;
      lang = parent;
      const scope = parts.slice(0, -2).join('/');
      groupId = ("" + (relDir) + "/" + (scope ? ("" + (scope) + "/") : '') + (parts[parts.length - 1]));
    }
    if (!localeGroups.has(groupId)) localeGroups.set(groupId, new Map());
    const content = await readTextAsync(file);
    let keys = null;
    let parseError = null;
    try {
      keys = flattenKeys(JSON.parse(content), '', new Set());
    } catch (error) {
      parseError = error.message;
    }
    localeGroups.get(groupId).set(lang, { file: path.relative(cwd, file).split(path.sep).join('/'), keys, parseError });
  }
}

let localeGroupsChecked = 0;
const localeProblems = [];
for (const [groupId, langs] of localeGroups) {
  if (langs.size < 2) continue;
  const entries = [...langs.entries()].sort(([a], [b]) => a.localeCompare(b));
  for (const [, value] of entries) {
    if (value.parseError) localeProblems.push(("" + "语言包 JSON 解析失败: " + (value.file) + "（" + (value.parseError) + "）"));
  }
  const parsed = entries.filter(([, value]) => value.keys);
  if (parsed.length < 2) continue;
  localeGroupsChecked += 1;
  // 基准 = key 最多的语言（并列取字典序最前），其余与它对比：少的是漏翻，多的是残留
  const [baseLang, baseValue] = [...parsed].sort(([, a], [, b]) => b.keys.size - a.keys.size)[0];
  for (const [lang, value] of parsed) {
    if (lang === baseLang) continue;
    const missing = [...baseValue.keys].filter((key) => !value.keys.has(key));
    const extra = [...value.keys].filter((key) => !baseValue.keys.has(key));
    if (missing.length > 0) {
      localeProblems.push(("" + (groupId) + "：" + (lang) + " 比基准 " + (baseLang) + " 少 " + (missing.length) + " 个 key（如 " + (missing.slice(0, 3).join('、')) + "）"));
    }
    if (extra.length > 0) {
      localeProblems.push(("" + (groupId) + "：" + (lang) + " 比基准 " + (baseLang) + " 多 " + (extra.length) + " 个 key（如 " + (extra.slice(0, 3).join('、')) + "）"));
    }
  }
}

/* 代码 t('key') ↔ 语言包：用到但语言包没有的 key，界面上会直接显示 key 名 */
const allLocaleKeys = new Set();
const namespaceKeys = new Map();
for (const [groupId, langs] of localeGroups) {
  const isNamespaceFile = /\.json$/i.test(groupId);
  const namespace = isNamespaceFile ? path.basename(groupId).replace(/\.json$/i, '') : null;
  for (const [, value] of langs) {
    if (!value.keys) continue;
    for (const key of value.keys) {
      allLocaleKeys.add(key);
      if (namespace) {
        if (!namespaceKeys.has(namespace)) namespaceKeys.set(namespace, new Set());
        namespaceKeys.get(namespace).add(key);
      }
    }
  }
}
const usedMissing = [];
if (allLocaleKeys.size > 0 && usedKeys.size > 0) {
  for (const used of usedKeys) {
    const colon = used.indexOf(':');
    let found;
    if (colon > 0) {
      const ns = used.slice(0, colon);
      const key = used.slice(colon + 1);
      found = namespaceKeys.has(ns) ? namespaceKeys.get(ns).has(key) : allLocaleKeys.has(key);
    } else {
      found = allLocaleKeys.has(used);
    }
    if (!found) usedMissing.push(used);
  }
  usedMissing.sort((a, b) => a.localeCompare(b));
}

r.section('语言包 key 一致性');
if (localeGroupsChecked === 0 && allLocaleKeys.size === 0) {
  r.info('未发现成对的多语言 JSON 语言包（locales/en.json + zh.json，或 locales/<lang>/*.json），跳过 key 对比');
} else {
  if (localeGroupsChecked === 0) {
    r.info('只有单个语言包，跳过语言之间的 key 差异对比');
  } else if (localeProblems.length === 0) {
    r.ok(("" + "语言包 key 一致（" + (localeGroupsChecked) + " 组）"));
  } else {
    r.warn(("" + "语言包 key 不一致 " + (localeProblems.length) + " 处（漏翻的 key 会在界面直接显示 key 名）"));
    localeProblems.slice(0, limit).forEach((item) => r.note(item));
    if (localeProblems.length > limit) r.note(("" + "... 另有 " + (localeProblems.length - limit) + " 处（--limit 调整显示数量）"));
  }
  if (usedKeys.size === 0) {
    r.info('未发现 t()/i18n.t() 的字面量 key，跳过代码-语言包对照');
  } else if (usedMissing.length === 0) {
    r.ok(("" + "代码里 " + (usedKeys.size) + " 个字面量 key 都能在语言包找到"));
  } else {
    r.warn(("" + "代码用到但语言包没有的 key " + (usedMissing.length) + " 个（界面会直接显示 key 名，可能漏同步语言包）"));
    usedMissing.slice(0, limit).forEach((key) => r.note(key));
    if (usedMissing.length > limit) r.note(("" + "... 另有 " + (usedMissing.length - limit) + " 个（--limit 调整显示数量）"));
  }
}

const summary = {
  title: '国际化检查',
  scope: hasFlag('changed') ? 'changed' : 'all',
  scanned: files.length,
  count: hits.length,
  hits,
  localeGroups: localeGroupsChecked,
  localeProblems,
  usedKeys: usedKeys.size,
  usedMissing,
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({
  toolError: noSource,
  exitWhen: strict && (hits.length > 0 || localeProblems.length > 0 || usedMissing.length > 0),
  extra: ['', c.gray('提取工具：i18next-scanner（React/i18next 项目）。')],
});
