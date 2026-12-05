#!/usr/bin/env node

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const script = path.resolve(dir, '..', 'scripts', 'score_quality.mjs');

const dimensions = {
  impact: { name: '成果量化', score: 8, evidence: ['业绩增长30%'], risks: [], suggestions: ['补充个人贡献'] },
  completeness: { name: '内容完整性与结构', score: 7, evidence: ['教育和工作齐全'], risks: [], suggestions: [] },
  clarity: { name: '语言清晰度与专业度', score: 7, evidence: ['动作动词清晰'], risks: ['有冗余句'], suggestions: ['精简描述'] },
  authenticity: { name: '真实性与可信度', score: 7, evidence: ['公司和岗位具体'], risks: [], suggestions: [] },
  skills: { name: '技能呈现质量', score: 6, evidence: ['技能与项目关联'], risks: ['熟练度不足'], suggestions: ['补充使用场景'] },
  progression: { name: '职业发展连贯性', score: 7, evidence: ['晋升轨迹清晰'], risks: [], suggestions: [] },
  format: { name: '格式与 ATS 友好度', score: 8, evidence: ['标题一致'], risks: [], suggestions: [] },
};

function run(evaluation, extraArgs = []) {
  return spawnSync(process.execPath, [script, '--evaluation-json', JSON.stringify(evaluation), ...extraArgs], { encoding: 'utf8' });
}

function check(name, fn) {
  try {
    fn();
    console.log(`✅ ${name}`);
  } catch (error) {
    console.log(`❌ ${name}: ${error.message}`);
    process.exitCode = 1;
  }
}

function assert(value, message) {
  if (!value) throw new Error(message);
}

check('正常评价按七维权重合成', () => {
  const r = run({ dimensions, ats_format: { enabled: false, penalty: 0, risks: [] } });
  assert(r.status === 0, `退出码 ${r.status}: ${r.stderr}`);
  const data = JSON.parse(r.stdout);
  assert(data.score === 72.5, `分数应为 72.5，实际 ${data.score}`);
  assert(data.level === '中', `分档应为中，实际 ${data.level}`);
  assert(data.report_markdown.includes('仙踪问道 · 简历质量体检报告'), '缺少 Markdown 报告');
});

check('ATS 格式惩罚参与最终合成', () => {
  const r = run({ dimensions, ats_format: { enabled: true, penalty: 0.15, risks: ['双栏', '表格'] } });
  const data = JSON.parse(r.stdout);
  assert(data.score === 61.63, `惩罚后分数应为 61.63，实际 ${data.score}`);
  assert(data.ats_format.risks.includes('双栏'), '未保留版式风险');
});

check('可生成外部 Markdown 报告文件', () => {
  const reportFile = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'resume-quality-')), 'report.md');
  const r = run({ dimensions, priority_actions: ['量化成果', '优化版式'] }, ['--report-file', reportFile]);
  assert(r.status === 0, `退出码 ${r.status}: ${r.stderr}`);
  assert(fs.existsSync(reportFile), '报告文件未生成');
  assert(fs.readFileSync(reportFile, 'utf8').includes('优先优化动作'), '报告缺少优化动作');
});

check('维度分数越界退出码为 2', () => {
  const bad = structuredClone(dimensions);
  bad.impact.score = 11;
  const r = run({ dimensions: bad });
  assert(r.status === 2, `退出码 ${r.status}`);
  assert(r.stderr.includes('1-10'), '错误信息未说明分数范围');
});

check('缺少维度退出码为 2', () => {
  const r = run({ dimensions: { impact: dimensions.impact } });
  assert(r.status === 2, `退出码 ${r.status}`);
  assert(r.stderr.includes('缺少维度评价'), '错误信息未说明缺失维度');
});

check('无参数显示用法', () => {
  const r = spawnSync(process.execPath, [script], { encoding: 'utf8' });
  assert(r.status === 0, `退出码 ${r.status}`);
  assert(r.stdout.includes('score_quality.mjs'), '缺少用法说明');
});
