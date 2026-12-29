#!/usr/bin/env node
/**
 * ADR（架构决策记录）检查：确认决策有背景、备选、结论、后果和验证方式
 *
 * 用法:
 *   node adr-check.mjs                       # 自动发现 docs/adr 与 docs/decisions
 *   node adr-check.mjs --file docs/adr/0001-db.md
 *   node adr-check.mjs --strict
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, flag, hasFlag, valueFlag, readText, walkFiles, args, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('🧭 ADR 决策记录检查');

const fileArg = valueFlag('file', 'docs/adr/0001-db.md');
let targets = fileArg ? [path.resolve(cwd, fileArg)] : [];
if (targets.length === 0) {
  targets = args.positional.filter((item) => !item.startsWith('-')).map((item) => path.resolve(cwd, item));
}
if (targets.length === 0) {
  for (const dir of ['docs/adr', 'docs/decisions', 'docs/adr-decisions']) {
    const full = path.resolve(cwd, dir);
    if (!fs.existsSync(full)) continue;
    targets.push(...walkFiles(full, { exts: ['.md'], maxFiles: 50 }));
  }
  if (targets.length > 0) r.info(("" + "自动发现 " + (targets.length) + " 条决策记录"));
}
if (targets.length === 0) {
  r.warn('没有找到 ADR（重要决策应记到 docs/adr/NNNN-title.md）');
  r.done({ failExit: false, extra: ['', c.gray('模板: references/decision-playbook.md 第五节。')] });
  process.exit(0);
}

const MIN = Number(flag('min', 80));
const strict = hasFlag('strict');
const SECTIONS = [
  { key: 'status', label: '状态（Proposed/Accepted/Superseded）', weight: 6, re: /(状态|status|proposed|accepted|deprecated|superseded)/i },
  { key: 'context', label: '背景与问题', weight: 14, re: /(背景|context|问题陈述|problem)/i },
  { key: 'drivers', label: '决策驱动', weight: 8, re: /(决策驱动|drivers?|约束|指标)/i },
  { key: 'options', label: '备选方案', weight: 14, re: /(备选|considered options|选项|方案 A|方案 B)/i },
  { key: 'decision', label: '决策结论', weight: 16, re: /(决策结论|decision outcome|^## 决策$|我们选择|we will)/i },
  { key: 'consequences', label: '后果（正/负/中性）', weight: 14, re: /(后果|consequences|影响)/i },
  { key: 'confirmation', label: '验证方式', weight: 10, re: /(验证方式|confirmation|如何确认|验收)/i },
  { key: 'revisit', label: '重新评估触发', weight: 8, re: /(重新评估|revisit|何时重评|触发)/i },
  { key: 'refs', label: '参考与关联', weight: 4, re: /(参考|references?|关联|相关文档)/i },
  { key: 'date', label: '日期', weight: 2, re: /(日期|date|20\d\d-\d\d-\d\d)/i },
  { key: 'deciders', label: '决策人', weight: 2, re: /(决策人|deciders?|负责人|owner)/i },
  { key: 'risks', label: '风险与未决', weight: 2, re: /(风险|未决|uncertain|risks?)/i },
];
const CORE = new Set(['context', 'options', 'decision', 'consequences']);
const PLACEHOLDER = /\b(TBD|TODO|FIXME|XXX)\b|待定|待补|稍后补|\?\?\?/gi;
let worst = 100;

for (const file of targets) {
  const text = readText(file);
  r.section(path.relative(cwd, file));
  if (!text) {
    r.fail('文件不可读');
    worst = 0;
    continue;
  }
  const lines = text.split('\n');
  const headings = [];
  lines.forEach((line, index) => {
    const match = line.match(/^(#{1,6})\s+(.+?)\s*$/);
    if (match) headings.push({ level: match[1].length, title: match[2], index });
  });

  let earned = 0;
  let total = 0;
  const found = [];
  for (const section of SECTIONS) {
    total += section.weight;
    const hit = headings.find((heading) => section.re.test(heading.title))
      || (section.key === 'date' && /\b20\d\d-\d\d-\d\d\b/.test(text) ? { title: 'date', index: 0, level: 6 } : null);
    if (hit) {
      found.push({ section, heading: hit });
      earned += section.weight;
      r.ok(("" + "包含 " + (section.label)));
    } else if (CORE.has(section.key)) {
      r.fail(("" + "缺少 " + (section.label)));
    } else {
      r.warn(("" + "缺少 " + (section.label)));
    }
  }

  const bodyOf = (heading) => {
    if (!heading) return '';
    const next = headings.find((item) => item.index > heading.index && item.level <= heading.level);
    return lines.slice(heading.index + 1, next ? next.index : lines.length).join('\n');
  };
  const consequenceBody = bodyOf(found.find((item) => item.section.key === 'consequences')?.heading);
  const signs = (consequenceBody.match(/^\s*[-*+~]\s*\(\+|\(-\)|~\)/gm) || []).length;
  const confirmBody = bodyOf(found.find((item) => item.section.key === 'confirmation')?.heading);
  const hasConcrete = /(命令|测试|指标|阈值|\bnode\b|npm test|curl|断言)/i.test(confirmBody);
  const revisitBody = bodyOf(found.find((item) => item.section.key === 'revisit')?.heading);

  let score = Math.round((earned / total) * 80);
  if (signs >= 2) score += 5;
  if (hasConcrete) score += 5;
  if (revisitBody.trim().length > 10) score += 5;
  if (/(Accepted|Proposed|Superseded|accepted|proposed)/.test(text)) score += 5;
  const placeholders = [...text.matchAll(PLACEHOLDER)].map((match) => match[0]);
  score -= Math.min(15, placeholders.length * 5);
  score = Math.max(0, Math.min(100, score));

  if (placeholders.length) r.fail(("" + "未决占位符: " + ([...new Set(placeholders)].join(', '))));
  if (signs < 2) r.warn('后果没有按 (+)/(-)/(~) 分类');
  if (!hasConcrete) r.warn('验证方式不够具体（要有命令/指标/断言）');
  if (score < MIN) r.fail(("" + "得分 " + (score) + "/100（低于 " + (MIN) + "）"));
  else if (score < 90) r.warn(("" + "得分 " + (score) + "/100"));
  else r.ok(("" + "得分 " + (score) + "/100"));
  worst = Math.min(worst, score);
}

// strict 必须走 done()：done 会重算 process.exitCode，之前直接赋值等于没设
r.done({
  exitWhen: strict && r.counts.warn > 0,
  extra: ['', ("" + "最低分 " + (worst) + "/100（阈值 " + (MIN) + "）"), c.gray('模板: references/decision-playbook.md 第五节。')],
});
