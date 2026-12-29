#!/usr/bin/env node
/**
 * 设计文档检查：确认需求/设计说明是否足够完整，能在写代码前暴露歧义。
 *
 * 用法:
 *   node design-check.mjs                       # 自动发现 docs/design、docs/specs、.specs
 *   node design-check.mjs docs/design/feature.md
 *   node design-check.mjs --file design.md --min 80
 *   node design-check.mjs docs/design/*.md --strict
 *
 * 说明：检查的是"设计是否可执行"，不是文笔。模板见 references/design-brief.md。
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, flag, hasFlag, valueFlag, readText, walkFiles, args, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('📋 设计文档检查');

const positional = args.positional.filter((item) => !item.startsWith('-'));
const fileArg = valueFlag('file', 'docs/design/login.md');
let targets = (fileArg ? [fileArg] : positional).map((file) => path.resolve(cwd, file));

// 不传参数时自动发现常见位置的设计文档
if (targets.length === 0) {
  const files = [];
  for (const dir of ['docs/design', 'docs/specs', '.specs']) {
    const full = path.resolve(cwd, dir);
    if (fs.existsSync(full)) files.push(...walkFiles(full, { exts: ['.md'], maxFiles: 50 }));
  }
  const docsRoot = path.resolve(cwd, 'docs');
  if (fs.existsSync(docsRoot)) {
    files.push(
      ...walkFiles(docsRoot, { exts: ['.md'], maxFiles: 100 }).filter((file) => /(design|prd|spec|方案|设计)/i.test(path.basename(file))),
    );
  }
  targets = [...new Set(files)].filter((file) => !/detail|详细/i.test(path.basename(file)));
  if (targets.length === 0) {
    const fallback = [...new Set(files)].find((file) => !/detail|详细/i.test(path.basename(file)));
    if (fallback) targets = [fallback];
  }
  const MAX_AUTO = 10;
  if (targets.length > MAX_AUTO && !hasFlag('all')) {
    const total = targets.length;
    targets.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs);
    targets = targets.slice(0, MAX_AUTO);
    r.info(("" + "自动发现 " + (total) + " 个设计文档，只检查最近 " + (MAX_AUTO) + " 份（--all 全量）"));
  } else if (targets.length > 0) {
    r.info(("" + "自动发现 " + (targets.length) + " 个设计文档"));
  }
}

if (targets.length === 0) {
  r.fail('请指定设计文档路径，例如: node design-check.mjs docs/design/feature.md');
  r.done();
  process.exit(1);
}


const MIN = Number(flag('min', 80));
const strict = hasFlag('strict');

const SECTIONS = [
  { key: 'background', label: '背景 / 要解决的问题', weight: 8, re: /(背景|问题|现状|problem|context|overview)/i },
  { key: 'goals', label: '目标（可衡量）', weight: 10, re: /(目标|goals?|objectives?)/i },
  { key: 'nonGoals', label: '非目标 / 明确不做什么', weight: 10, re: /(非目标|不做什么|不做|out\s*of\s*scope|non-?goals?)/i },
  { key: 'decisions', label: '方案与决策（推荐/备选/假设）', weight: 8, re: /(方案与决策|推荐方案|备选方案|关键假设|决策记录|recommendation)/i },
  { key: 'users', label: '用户与角色', weight: 8, re: /(用户|角色|persona|users?|roles?)/i },
  { key: 'stories', label: '用户故事 / 使用场景', weight: 10, re: /(用户故事|场景|流程|user\s*stor|scenario|journey)/i },
  { key: 'ui', label: '界面与状态（空/加载/错误/无权限/移动端）', weight: 6, re: /(界面与状态|界面|页面状态|空状态|交互|ui\s*states?|ux)/i },
  { key: 'acceptance', label: '验收标准（可测试）', weight: 14, re: /(验收|acceptance|definition\s*of\s*done|完成标准)/i },
  { key: 'data', label: '数据模型 / 字段', weight: 10, re: /(数据模型|实体|字段|表结构|data\s*model|entit|schema)/i },
  { key: 'api', label: '接口 / API 契约', weight: 8, re: /(接口|api|endpoint|契约)/i },
  { key: 'permissions', label: '权限与角色矩阵', weight: 6, re: /(权限|授权|角色矩阵|permission|rbac|access\s*control)/i },
  { key: 'edges', label: '边界与异常（空/失败/并发）', weight: 8, re: /(边界|异常|错误|失败|edge|error|corner)/i },
  { key: 'nfr', label: '非功能要求（性能/安全/可用性）', weight: 5, re: /(非功能|性能|安全|可用性|性能要求|non-?functional|performance|security)/i },
  { key: 'metrics', label: '成功指标', weight: 4, re: /(指标|成功标准|metrics?|kpi|success)/i },
  { key: 'rollout', label: '发布与回滚', weight: 4, re: /(上线|发布|回滚|灰度|rollout|release|rollback)/i },
  { key: 'risks', label: '风险 / 未决问题', weight: 5, re: /(风险|未决|假设|open\s*questions?|risks?|assumption)/i },
];

const PLACEHOLDER = /\b(TBD|TODO|FIXME|XXX)\b|待定|待补|待确认|稍后补|以后再说|待完善|\?\?\?/gi;
const VAGUE = /(适当|尽量|合理|若干|友好|快速|高效|等等|之类的|差不多|大概)/g;

function analyze(file) {
  const text = readText(file);
  if (!text) return { file, error: '文件不存在或不可读' };
  const lines = text.split('\n');
  const headings = [];
  lines.forEach((line, index) => {
    const match = line.match(/^(#{1,6})\s+(.+?)\s*$/);
    if (match) headings.push({ level: match[1].length, title: match[2], index });
  });

  const found = [];
  const missing = [];
  let baseScore = 0;
  let totalWeight = 0;

  for (const section of SECTIONS) {
    totalWeight += section.weight;
    const hit = headings.find((heading) => section.re.test(heading.title));
    if (hit) {
      found.push({ ...section, heading: hit.title, offset: hit.index, level: hit.level });
      baseScore += section.weight;
    } else {
      missing.push(section);
    }
  }

  // 每个章节的内容体：到下一个同级/更高级标题为止
  const bodyOf = (heading) => {
    if (!heading) return '';
    const next = headings.find((item) => item.index > heading.offset && item.level <= heading.level);
    return lines.slice(heading.offset + 1, next ? next.index : lines.length).join('\n');
  };

  const acceptance = found.find((item) => item.key === 'acceptance');
  const acceptanceBody = bodyOf(acceptance);
  const acceptanceCount = acceptanceBody
    .split('\n')
    .filter((line) => /^\s*(?:[-*]|\d+[.)])\s+/.test(line)).length;

  const dataSection = found.find((item) => item.key === 'data');
  const dataBody = bodyOf(dataSection);
  const entityCount = dataBody.split('\n').filter((line) => /^\s{0,3}(?:[-*]|\d+[.)])\s+.+[:：]/.test(line)).length;

  const apiBody = bodyOf(found.find((item) => item.key === 'api'));
  const endpointCount = (apiBody.match(/\b(GET|POST|PUT|PATCH|DELETE)\s+\//gi) || []).length;

  const placeholders = [...text.matchAll(PLACEHOLDER)].map((match) => match[0]);
  const vague = [...text.matchAll(VAGUE)].map((match) => match[0]);

  let score = Math.round((baseScore / totalWeight) * 80);
  if (acceptanceCount >= 3) score += 8;
  if (entityCount >= 2) score += 5;
  if (endpointCount >= 2) score += 5;
  if (found.some((item) => item.key === 'nonGoals')) score += 2;
  score -= Math.min(15, placeholders.length * 5);
  score -= Math.min(8, vague.length * 2);
  score = Math.max(0, Math.min(100, score));

  return {
    file,
    score,
    headings,
    found,
    missing,
    acceptanceCount,
    entityCount,
    endpointCount,
    placeholders,
    vague,
    length: text.length,
  };
}

const results = targets.map(analyze);
let worst = 100;

for (const result of results) {
  const label = path.relative(cwd, result.file);
  r.section(label);
  if (result.error) {
    r.fail(result.error);
    worst = 0;
    continue;
  }

  r.info(("" + "长度 " + (result.length) + " 字符，识别章节 " + (result.headings.length) + " 个"));
  for (const section of result.found) r.ok(("" + "包含 " + (section.label) + "  →  " + (section.heading)));
  for (const section of result.missing) {
    const critical = ['goals', 'nonGoals', 'decisions', 'acceptance', 'data', 'api', 'edges'].includes(section.key);
    if (critical) r.fail(("" + "缺少 " + (section.label)));
    else r.warn(("" + "缺少 " + (section.label)));
  }

  if (result.acceptanceCount < 3) {
    r.warn(("" + "验收标准只有 " + (result.acceptanceCount) + " 条（建议至少 3 条可测试语句）"));
  } else {
    r.ok(("" + "验收标准 " + (result.acceptanceCount) + " 条"));
  }
  if (result.entityCount < 2) r.warn(("" + "数据模型只识别到 " + (result.entityCount) + " 个实体/字段组"));
  if (result.endpointCount < 2) r.warn(("" + "接口契约只识别到 " + (result.endpointCount) + " 个端点"));

  if (result.placeholders.length > 0) {
    r.fail(("" + "存在未决占位符: " + ([...new Set(result.placeholders)].join(', ')) + "（" + (result.placeholders.length) + " 处）"));
  }
  if (result.vague.length > 0) {
    r.warn(("" + "存在模糊表述: " + ([...new Set(result.vague)].slice(0, 8).join(', ')) + "（改成可验证的条件）"));
  }

  if (result.score < MIN) r.fail(("" + "得分 " + (result.score) + "/100（低于 " + (MIN) + "）"));
  else if (result.score < 90) r.warn(("" + "得分 " + (result.score) + "/100（可用，但建议补到 90+）"));
  else r.ok(("" + "得分 " + (result.score) + "/100"));
  worst = Math.min(worst, result.score);
}

const failed = results.some((result) => result.error) || results.some((result) => result.score < MIN);
r.done({
  failExit: failed,
  exitWhen: strict && (failed || results.some((result) => result.score < 90)),
  extra: [
    '',
    ("" + "最低分: " + (worst) + "/100（阈值 " + (MIN) + "）"),
    c.gray('模板: references/design-brief.md；核心是“非目标、验收标准、边界异常、数据与接口”四项。'),
  ],
});
