#!/usr/bin/env node
/**
 * 一句话接手：把「体检 → 分诊 → 修复 → 验收」串成闭环，推进到交付或明确阻塞。
 *
 * 用法:
 *   node scripts/deliver.mjs [项目目录] [--json] [--no-fix] [--dry-run]
 *
 * 终止状态（四态，必有其一）:
 *   SHIPPED    全绿，可交付
 *   PARTIAL    必改项已清零但仍有建议项，可交付但需人工确认
 *   BLOCKED    必改项未清零，或需要高风险人工操作，明确阻塞点
 *   NEEDS_INFO 项目类型无法探测 / 无可执行检查，需要用户补充信息
 *
 * 退出码: 0=SHIPPED/PARTIAL  1=BLOCKED  2=NEEDS_INFO/工具错误
 *
 * 边界（硬）:
 *   - 默认只读；仅在显式 --fix 时才自动修低风险项（.env.example 生成等）
 *   - 绝不自动 commit/push/PR、生产操作、装依赖、删文件
 *   - 高风险项只报告，不修
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const scriptDir = path.dirname(__filename);

const args = process.argv.slice(2);

// deliver 不走 _lib 的参数层，--help 得自己接：否则会被当成“没有目录参数”，直接开跑全流程。
if (args.includes('--help') || args.includes('-h')) {
  let usage = '';
  try {
    const block = fs.readFileSync(__filename, 'utf8').match(/^#![^\n]*\n\s*\/\*\*([\s\S]*?)\*\//);
    if (block) {
      usage = block[1]
        .split(/\r?\n/)
        .map((line) => line.replace(/^\s*\*[ ]?/, ''))
        .join('\n')
        .trim();
    }
  } catch {
    /* 读不到就只给路径 */
  }
  process.stdout.write(("" + (usage || '（该脚本没有写文件头用法说明）') + "\n" + "\n" + "---" + "\n"));
  process.stdout.write('通用参数: --json（纯 JSON）  --no-fix  --dry-run  --help\n');
  process.exit(0);
}

const jsonMode = args.includes('--json');
// --json 的约定是“stdout 只有一个 JSON 对象”（与其它脚本一致）：
// 人读日志全部静默，否则 CI 拿到的是日志 + JSON 混排，JSON.parse 直接失败。
const say = jsonMode ? () => {} : (...parts) => process.stdout.write(("" + (parts.map(String).join(' ')) + "\n"));
const emitJson = () => process.stdout.write(("" + (JSON.stringify(report, null, 2)) + "\n"));
const fix = args.includes('--fix');
const noFix = args.includes('--no-fix');
const dryRun = args.includes('--dry-run');

// deliver 以“要目录参数”为主，拼错的 flag（--jsn / --dryrun）会被无声丢掉：
// 用户以为拿到了 JSON 或预演结果，实际跑的是真实全流程 —— 必须挡在入口。
// 规则与 _lib 一致：只拦“与已知 flag 编辑距离 ≤2”的近似拼写，不误伤别的参数。
{
  const known = ['json', 'no-fix', 'dry-run', 'help', 'h'];
  const dist = (a, b) => {
    const prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      let diag = prev[0];
      prev[0] = i;
      for (let j = 1; j <= b.length; j++) {
        const tmp = prev[j];
        prev[j] = Math.min(prev[j] + 1, prev[j - 1] + 1, diag + (a[i - 1] === b[j - 1] ? 0 : 1));
        diag = tmp;
      }
    }
    return prev[b.length];
  };
  for (const token of args) {
    if (!token.startsWith('--')) continue;
    const body = token.slice(2).split('=')[0];
    if (!body || known.includes(body)) continue;
    let near = null;
    let best = 3;
    for (const k of known) {
      if (Math.abs(k.length - body.length) > 2) continue;
      const d = dist(k, body);
      if (d > 0 && d < best) { best = d; near = k; }
    }
    if (near) {
      process.stderr.write(("" + "❌ 未知参数 --" + (body) + "，你是不是想写 --" + (near) + "？" + "\n"));
      process.stderr.write('   用 --help 查看支持的参数\n');
      process.exit(2);
    }
  }
}
const dirArg = args.find(a => !a.startsWith('--'));
const cwd = path.resolve(dirArg || process.cwd());

const DOCTOR = path.join(scriptDir, 'doctor.mjs');
const has = (...names) => names.some(n => fs.existsSync(path.join(cwd, n)));

function run(script, extra = []) {
  const cmd = process.execPath;
  const argv = [script, cwd, ...extra];
  try {
    // doctor --json 会把每个子脚本的完整输出嵌进 results[].output（含内嵌 JSON），
    // 实测单项目可超 1MB，默认 maxBuffer 会截断导致解析失败——必须调大。
    // cwd 落在脚本目录：目标项目 package.json 语法坏掉时，Node 加载阶段就会拒绝启动，
    // 子进程直接用项目目录当 cwd 会让体检永远拿不到报告。目标目录走 FDA_TARGET_DIR。
    const stdout = execFileSync(cmd, argv, {
      cwd: scriptDir,
      encoding: 'utf8',
      stdio: 'pipe',
      timeout: 120000,
      maxBuffer: 16 * 1024 * 1024,
      env: { ...process.env, FDA_TARGET_DIR: cwd },
    });
    return { code: 0, stdout, stderr: '', ok: true };
  } catch (e) {
    // 同样：失败时 stdout 也要用大 buffer 收集，否则截断了错误报告也无法诊断
    return { code: e.status ?? -1, stdout: e.stdout || '', stderr: e.stderr || '', ok: false };
  }
}

/** 从 doctor 的 stdout 提取顶层 JSON。
 *  主路径：doctor --json 输出即纯 JSON，整段解析。
 *  回退 1：防御性支持独占一行的 ---JSON--- 标记（历史格式）。
 *  回退 2：从「独占一行的 {」开始尝试解析到末尾（容忍前面混入日志）。
 *  全部失败返回 null，调用方 fail-closed（绝不判 SHIPPED）。 */
function parseDoctorJson(stdout) {
  const text = String(stdout || '').trim();
  if (!text) return null;
  try {
    const direct = JSON.parse(text);
    if (direct && typeof direct === 'object') return direct;
  } catch { /* 继续回退 */ }

  const lines = text.split('\n');
  const marker = '---JSON---';
  for (let i = lines.length - 1; i >= 0; i--) {
    if (lines[i].trim() !== marker) continue;
    if (lines[i + 1]?.trim() !== '{') continue;
    try { return JSON.parse(lines.slice(i + 1).join('\n').trim()); } catch { return null; }
  }
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].trim() !== '{') continue;
    try {
      const parsed = JSON.parse(lines.slice(i).join('\n').trim());
      if (parsed && typeof parsed === 'object') return parsed;
    } catch { /* 换下一个 { 行 */ }
  }
  return null;
}

const report = {
  tool: 'deliver',
  project: cwd,
  started: new Date().toISOString(),
  stages: [],
  fixes: [],
  final: null,
};

function stage(name, detail) {
  const s = { stage: name, ...detail };
  report.stages.push(s);
  return s;
}

say('🚀 一句话接手：交付闭环\n' + '='.repeat(70));
say(("" + "项目目录: " + (cwd)));
say(("" + "模式: " + (dryRun ? '🔍 预演' : (fix && !noFix) ? '🔧 允许低风险修复（--fix）' : '👀 只读报告（需 --fix 才写文件）') + "\n"));

// ── 阶段 1：接手（探测项目画像）─────────────────────────────
say('[1/4] 🎯 接手：探测项目画像');
say('-'.repeat(70));
const profile = {
  node: has('package.json'),
  python: has('pyproject.toml', 'requirements.txt'),
  go: has('go.mod'),
  docker: has('Dockerfile', 'docker-compose.yml', 'docker-compose.yaml'),
  miniapp: has('project.config.json', 'app.json'),
  frontend: has('public/index.html', 'index.html', 'src', 'app', 'pages'),
  git: fs.existsSync(path.join(cwd, '.git')),
  env: has('.env'),
  readme: has('README.md', 'README_安装说明.md', 'readme.md'),
  // 技能/工具型目录：有可执行脚本也算可处理（doctor 能跑 env/安全/质量/readme）
  scripts: has('scripts', 'tools', 'lib'),
};
const kinds = Object.keys(profile).filter(k => profile[k]);
say(("" + "  探测到: " + (kinds.join('、') || '（无）')));
stage('intake', { profile, kinds });

if (!profile.node && !profile.python && !profile.go && !profile.miniapp && !profile.scripts) {
  report.final = 'NEEDS_INFO';
  say('\nℹ️  未识别到可处理的项目类型，需要补充信息（技术栈/入口文件）。');
} else {
  // ── 阶段 2：体检（doctor 全量）────────────────────────────
  say('\n[2/4] 🩺 体检：运行 doctor 全量调度');
  say('-'.repeat(70));
  const base = run(DOCTOR, ['--json']);
  const summary = parseDoctorJson(base.stdout);
  if (!summary) {
    // fail-closed：拿不到结构化证据就绝不能判通过（否则必改项会被漏掉）
    report.final = 'BLOCKED';
    report.blockers = ['doctor JSON 报告解析失败（体检未拿到证据）'];
    say('  ❌ doctor JSON 报告解析失败 — 无法验收，终止为 BLOCKED');
    stage('diagnose', { command: 'node scripts/doctor.mjs --json', exitCode: base.code, parseFailed: true, stdoutBytes: base.stdout.length });
    say('\n' + '='.repeat(70));
    say('\n🛑 BLOCKED: 体检报告无法解析，证据缺失，不判通过');
    if (jsonMode) emitJson();
    process.exitCode = 1;
    process.exit(1);
  }
  const before = summary.summary;
  const beforeLine =
    ("" + "  体检结果: " + (before.passed) + "/" + (before.total) + " 通过，必改失败 " + (before.requiredFailed)) +
    ("" + "，建议失败 " + (before.optionalFailed ?? 0) + "，建议项 " + (before.advisory ?? 0)) +
    ("" + "，必改未验证 " + (before.requiredUnverified ?? 0));
  say(beforeLine);
  stage('diagnose', {
    command: 'node scripts/doctor.mjs --json',
    exitCode: base.code,
    summary: before,
    failed: (summary?.results || [])
      .filter((r) => !r.pass && r.status !== 'unverified' && r.status !== 'na')
      .map((r) => ({ name: r.name, required: r.required, exitCode: r.exitCode })),
    unverified: (summary?.results || []).filter(r => r.status === 'unverified').map(r => ({ name: r.name, required: r.required })),
  });

  // ── 阶段 3：分诊 + 低风险修复 ─────────────────────────────
  say('\n[3/4] 🩹 分诊与低风险修复');
  say('-'.repeat(70));
  const failed = (summary?.results || []).filter(r => r.status === 'fail');
  const required = failed.filter(r => r.required);
  const optional = failed.filter(r => !r.required);
  const unverifiedRequired = (summary?.results || []).filter(r => r.status === 'unverified' && r.required);

  for (const f of required) say(("" + "  ❌ 必改: " + (f.name)));
  for (const f of optional) say(("" + "  ⚠️  建议: " + (f.name)));
  for (const f of unverifiedRequired) say(("" + "  ❓ 必改但未能验证: " + (f.name)));

  const fixable = [];
  if (fix && !dryRun && !noFix) {
    // 只自动修两类低风险项，且必须限定在项目目录内
    if (profile.env && !has('.env.example')) {
      const r = run(path.join(scriptDir, 'env-template.mjs'));
      fixable.push({ item: '.env.example', action: '生成模板（敏感值已清空）', exitCode: r.code, ok: r.code === 0 && has('.env.example') });
      say(("" + "  " + (fixable.at(-1).ok ? '✅' : '❌') + " .env.example " + (fixable.at(-1).ok ? '已生成' : '生成失败')));
    }
    if (profile.node && !has('README.md', 'README_安装说明.md', 'readme.md')) {
      // README 属必改，但内容需人来写，不自动生成——明确标为阻塞，不假装修好
      fixable.push({ item: 'README', action: '未自动修复（内容需人工撰写）', exitCode: null, ok: false, blocked: true });
      say('  ❌ README 缺失：内容需人工撰写，不自动生成');
    }
  } else {
    say('  （按模式跳过自动修复）');
  }
  stage('triage', {
    required: required.map(r => r.name),
    optional: optional.map(r => r.name),
    unverified: unverifiedRequired.map(r => r.name),
    fixes: fixable,
  });
  report.fixes = fixable;

  // ── 阶段 4：验收（重跑对比）───────────────────────────────
  say('\n[4/4] ✅ 验收：重跑对比');
  say('-'.repeat(70));
  const afterRun = run(DOCTOR, ['--json']);
  const after = parseDoctorJson(afterRun.stdout);
  if (!after) {
    // fail-closed：验收报告解析失败同样不能判通过
    report.final = 'BLOCKED';
    report.blockers = ['验收报告解析失败（无法确认必改项已清零）'];
    say('  ❌ 验收报告解析失败 — 无法确认修复结果，终止为 BLOCKED');
    stage('verify', { parseFailed: true });
    say('\n' + '='.repeat(70));
    say('\n🛑 BLOCKED: 验收报告无法解析，不判通过');
    if (jsonMode) emitJson();
    process.exitCode = 1;
    process.exit(1);
  }
  const afterSummary = after.summary;
  const unverified = afterSummary.requiredUnverified ?
    ("" + "，必改未验证 " + (afterSummary.requiredUnverified)) : '';
  say(("" + "  验收结果: " + (afterSummary.passed) + "/" + (afterSummary.total) + " 通过，") +
    ("" + "必改 " + (afterSummary.requiredFailed) + (unverified)));
  stage('verify', {
    command: 'node scripts/doctor.mjs --json',
    before,
    after: afterSummary,
    improved: afterSummary.requiredFailed < before.requiredFailed,
  });

  // ── 终止判定（四态，必须有明确结论）─────────────────────
  if (afterSummary.requiredFailed > 0) {
    report.final = 'BLOCKED';
    const blockers = (after?.results || []).filter(r => r.status === 'fail' && r.required).map(r => r.name);
    report.blockers = blockers;
    say(("" + "\n" + "🛑 BLOCKED: 必改项 " + (blockers.join('、')) + " 未清零"));
    say('   （这些项需人工处理，本工具不擅自修改或提交）');
  } else if ((afterSummary.requiredUnverified ?? 0) > 0) {
    // fail-closed：必改项"没能验证"不等于"通过"，不能判 SHIPPED/PARTIAL
    report.final = 'BLOCKED';
    const blockers = (after?.results || []).filter(r => r.status === 'unverified' && r.required).map(r => r.name);
    report.blockers = blockers;
    report.blockReason = 'unverified';
    say(("" + "\n" + "🛑 BLOCKED: 必改项 " + (blockers.join('、')) + " 未能验证，不能视为通过"));
    for (const r of (after?.results || []).filter(r => r.status === 'unverified' && r.required)) {
      const hint = (r.keyLines || []).find(l => /未验证/.test(l));
      if (hint) say(("" + "   - " + (r.name) + ": " + (hint.trim())));
    }
    say('   （通常是离线 / npm 不可用 / 缺少文件；补齐环境后重跑）');
  } else if ((afterSummary.optionalFailed ?? 0) > 0) {
    report.final = 'PARTIAL';
    say(("" + "\n" + "⚠️  PARTIAL: 必改项已清零，仍有 " + (afterSummary.optionalFailed) + " 个建议项，交付前请人工确认"));
  } else {
    report.final = 'SHIPPED';
    say('\n🎉 SHIPPED: 全绿，可交付');
  }
}

report.finished = new Date().toISOString();
say('\n' + '='.repeat(70));
say(("" + "\n" + "📊 终止状态: " + (report.final)));
say(("" + "📋 完整报告: node scripts/deliver.mjs " + (cwd) + " --json"));
say('🔴 红线: 本工具从不自动 commit/push/PR、装依赖、删文件或做生产操作');

// 退出码先定，再写进 JSON：与其它脚本一样，--json 里必须能直接读到 exitCode，
// 否则 CI 拿到 BLOCKED 的 JSON 还得猜它对应几号退出码。
const exitCode = report.final === 'BLOCKED' ? 1 : report.final === 'NEEDS_INFO' ? 2 : 0;
report.exitCode = exitCode;
report.ok = exitCode === 0;

if (jsonMode) emitJson();

process.exitCode = exitCode;
