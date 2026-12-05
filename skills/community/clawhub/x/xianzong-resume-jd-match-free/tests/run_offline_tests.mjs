#!/usr/bin/env node

import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const script = path.resolve(dir, '..', 'scripts', 'score_match.mjs');
const dimensions = {
  core_skills: { name: '核心技能匹配', score: 8, evidence: ['简历使用 Python'], risks: [] },
  experience_relevance: { name: '经验相关性', score: 7, evidence: ['后端项目相关'], risks: [] },
  level_scope: { name: '层级与规模匹配', score: 6, evidence: ['带过三人团队'], risks: ['未提供更大规模证据'] },
  achievement_fit: { name: '成果与职责匹配', score: 8, evidence: ['延迟降低30%'], risks: [] },
  soft_skills: { name: '软技能与文化匹配', score: 6, evidence: ['跨团队协作'], risks: [] },
  potential: { name: '潜力与可迁移性', score: 7, evidence: ['跨产品迁移经验'], risks: [] },
};

function run(evaluation) {
  return spawnSync(process.execPath, [script, '--evaluation-json', JSON.stringify(evaluation)], { encoding: 'utf8' });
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

check('正常评价按权重合成百分制分数', () => {
  const r = run({ dimensions, knockout: { enabled: false, passed: true, failed: [] }, gate: { passed: true, failed_reasons: [], penalty: 0 }, ats_format: { enabled: false, penalty: 0, risks: [] } });
  assert(r.status === 0, `退出码 ${r.status}: ${r.stderr}`);
  const data = JSON.parse(r.stdout);
  assert(data.score === 72, `分数应为 72，实际 ${data.score}`);
  assert(data.level === '中', `分档应为中，实际 ${data.level}`);
});

check('硬性淘汰优先将分数归零', () => {
  const r = run({ dimensions, knockout: { enabled: true, passed: false, failed: [{ question: '必须硕士及以上' }] }, gate: { passed: false, failed_reasons: ['学历不达标'], penalty: 0.5 }, ats_format: { enabled: false, penalty: 0, risks: [] } });
  const data = JSON.parse(r.stdout);
  assert(data.rejected === true, '未标记硬淘汰');
  assert(data.score === 0, '淘汰分数应为 0');
  assert(data.level.includes('硬性淘汰'), '分档未说明硬性淘汰');
});

check('gate 与 ATS 格式惩罚参与最终合成', () => {
  const r = run({ dimensions, knockout: { enabled: false, passed: true, failed: [] }, gate: { passed: false, failed_reasons: ['工作年限不足'], penalty: 0.2 }, ats_format: { enabled: true, penalty: 0.15, risks: ['双栏'] } });
  const data = JSON.parse(r.stdout);
  assert(data.score === 48.96, `惩罚后分数应为 48.96，实际 ${data.score}`);
});

check('维度分数越界退出码为 2', () => {
  const bad = structuredClone(dimensions);
  bad.core_skills.score = 11;
  const r = run({ dimensions: bad });
  assert(r.status === 2, `退出码 ${r.status}`);
  assert(r.stderr.includes('1-10'), '错误信息未说明分数范围');
});

check('缺少维度退出码为 2', () => {
  const r = run({ dimensions: { core_skills: dimensions.core_skills } });
  assert(r.status === 2, `退出码 ${r.status}`);
  assert(r.stderr.includes('缺少维度评价'), '错误信息未说明缺失维度');
});

check('无参数显示用法', () => {
  const r = spawnSync(process.execPath, [script], { encoding: 'utf8' });
  assert(r.status === 0, `退出码 ${r.status}`);
  assert(r.stdout.includes('score_match.mjs'), '缺少用法说明');
});
