#!/usr/bin/env node
/**
 * 国际化检查：扫描源码里硬编码的中文字符串（跳过注释、日志、i18n 调用）
 *
 * 用法:
 *   node i18n-check.mjs            # 只报告，不阻塞
 *   node i18n-check.mjs --strict   # 有硬编码中文时退出码 1
 *   node i18n-check.mjs --changed --report artifacts/i18n.json
 *   node i18n-check.mjs --limit 100 --json
 */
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
else if (hasFlag('changed')) r.info(`--changed：只扫描 ${selected.files.length} 个变更文件（全量 ${allFiles.length}）`);
const files = selected.files;
r.info(`扫描文件数: ${files.length}`);

const chinese = /[\u4e00-\u9fa5]/;

const stripComments = (content) =>
  content
    .replace(/\/\*[\s\S]*?\*\//g, (block) => block.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:])\/\/[^\n]*/g, (line) => line.replace(/[^\n]/g, ' '))
    .replace(/<!--[\s\S]*?-->/g, (block) => block.replace(/[^\n]/g, ' '));

const parts = await runPool(
  files,
  async (file) => {
    const raw = await readTextAsync(file);
    if (!raw) return [];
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
    return local;
  },
  IO_CONCURRENCY,
);
const hits = parts.flat().sort((a, b) => a.file.localeCompare(b.file) || a.line - b.line);

// 0 个文件时报“未发现硬编码中文”是假绿灯：什么都没看，不能说没有
const noSource = files.length === 0;
if (noSource) {
  r.warn('不适用：未扫描到源码文件 —— 本次未做检查，不能据此判断没有硬编码文案（确认目录是否正确）');
} else if (hits.length === 0) {
  r.ok('未发现硬编码中文（或项目未配置国际化需求）');
} else {
  r.warn(`发现 ${hits.length} 处疑似硬编码中文`);
  hits.slice(0, limit).forEach((hit) => r.note(`${hit.file}:${hit.line}  ${hit.text}`));
  if (hits.length > limit) r.note(`... 另有 ${hits.length - limit} 处（--limit 调整显示数量）`);
  r.note('如果这些是面向中文用户的固定文案，可以忽略；多语言项目才需要抽到语言包。');
}

const summary = { title: '国际化检查', scope: hasFlag('changed') ? 'changed' : 'all', scanned: files.length, count: hits.length, hits };
jsonOut(summary);
if (flag('report')) {
  const file = writeReport(flag('report'), summary);
  r.info(`报告已写入 ${file}`);
}

r.done({
  toolError: noSource,
  exitWhen: strict && hits.length > 0,
  extra: ['', c.gray('提取工具：i18next-scanner（React/i18next 项目）。')],
});
