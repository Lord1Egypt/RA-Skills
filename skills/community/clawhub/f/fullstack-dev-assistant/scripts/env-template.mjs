#!/usr/bin/env node
/**
 * 从 .env 生成 .env.example 模板（敏感值清空，公开默认值保留），或校验两者是否同步
 *
 * 用法:
 *   node env-template.mjs                 # 生成/更新 .env.example（已存在时不覆盖）
 *   node env-template.mjs --force         # 覆盖已有 .env.example
 *   node env-template.mjs --check         # 只检查 .env.example 是否覆盖 .env 的 key
 *   node env-template.mjs --in .env.local --out .env.example
 *
 * 退出码: 0=已生成/已存在/校验通过  1=自检发现泄漏拒绝写入 / --check 缺 key  2=没有 .env（不适用）
 *
 * 实测教训（旧实现会把真实密钥原样抄进 .env.example，还提示“已自动清空敏感值”）：
 *   - Windows 记事本存的 .env 是 CRLF，行尾 \r 让 (.*)$ 整行失配，每行都走“原样保留” → 密钥逐字泄漏
 *   - export KEY=...、行首缩进、跨行引号值同样失配后原样保留
 *   - 已有的 .env.example 被静默覆盖
 * 现在：解析不了的行整体清空；写盘前做泄漏自检，命中则拒写并 exit 1。
 */
import fs from 'node:fs';
import path from 'node:path';
import { targetDir, report, cliRawFlag, hasFlag, jsonOut, c } from './_lib.mjs';

const cwd = targetDir();
// --in/--out 只认命令行，不读项目 fda.config.json：否则仓库里配置一个 ../ 路径，
// 就能把生成结果写到项目外（扫描器关注：配置可把模板写出项目目录）。
const inFile = path.resolve(cwd, cliRawFlag('in', '.env'));
const outFile = path.resolve(cwd, cliRawFlag('out', '.env.example'));
for (const [label, file] of [['--in', inFile], ['--out', outFile]]) {
  const rel = path.relative(cwd, file);
  if (rel.startsWith('..') || path.isAbsolute(rel)) {
    console.error(("" + "❌ " + (label) + " 必须位于目标项目目录内，拒绝: " + (file)));
    process.exit(2);
  }
}
try {
  if (fs.lstatSync(outFile).isSymbolicLink()) {
    console.error(("" + "❌ --out 目标不能是符号链接，拒绝写入: " + (outFile)));
    process.exit(2);
  }
} catch {
  /* 不存在则正常新建 */
}
try {
  const realCwd = fs.realpathSync(cwd);
  const realParent = fs.realpathSync(path.dirname(outFile));
  const relReal = path.relative(realCwd, realParent);
  if (relReal.startsWith('..') || path.isAbsolute(relReal)) {
    console.error(("" + "❌ --out 目录解析后位于目标项目外，拒绝: " + (outFile)));
    process.exit(2);
  }
} catch {
  /* 父目录尚不存在时按原判定 */
}
const checkOnly = hasFlag('check');
const force = hasFlag('force');

const r = report('🔐 .env.example 生成 / 校验');

if (!fs.existsSync(inFile)) {
  // "没有 .env" 是“不适用”，不是失败：记 info 并 toolError 让退出码为 2。
  // 旧版用 r.fail()（counts.fail=1 → done() 算出 1）再 process.exit(2)，
  // 导致 --json 里 exitCode=1 而实际退 2，CI 读 JSON 会误判。
  r.info(("" + "未找到 " + (path.basename(inFile)) + "：没有可生成的内容（不适用）"));
  jsonOut({ ok: false, reason: 'no-env', file: path.basename(inFile) });
  r.done({ failExit: false, toolError: true });
  process.exit(2);
}

const SECRETISH = /(KEY|SECRET|PASSWORD|PASSWD|PWD|TOKEN|CREDENTIAL|PRIVATE|CERT|SALT|DSN)/i;
const URLISH = /(URL|HOST|DSN|ENDPOINT|SERVER|ADDR)/i;
// 值本身就是公开默认值（端口、日志级别、超时秒数），保留下来模板才有用
const SAFE_DEFAULT = /^(\w*PORT|NODE_ENV|APP_ENV|ENV|LOG_LEVEL|LOG_FORMAT|DEBUG|TZ|TIMEOUT\w*|\w*_TIMEOUT\w*|\w*_TTL\w*|\w*_RETR\w*|\w*_INTERVAL\w*|\w*_(DAYS|HOURS|MINUTES|SECONDS)|MAX_\w+|\w+_LIMIT\w*)$/i;
const SAFE_VALUE = /^[A-Za-z0-9_.:-]{1,32}$/;
// URL 类按原始协议生成模板：postgres:// 不能写成 http://localhost:3000，否则照着填必然连不上
const KNOWN_PROTO = {
  postgresql: 'postgresql://user:password@localhost:5432/app',
  postgres: 'postgresql://user:password@localhost:5432/app',
  mysql: 'mysql://root:password@localhost:3306/app',
  mongodb: 'mongodb://localhost:27017/app',
  'mongodb+srv': 'mongodb+srv://user:password@cluster.example.com/app',
  redis: 'redis://localhost:6379',
  rediss: 'rediss://localhost:6379',
  amqp: 'amqp://guest:guest@localhost:5672',
  amqps: 'amqps://guest:guest@localhost:5671',
  http: 'http://localhost:3000',
  https: 'https://example.com',
};

const rawText = fs.readFileSync(inFile, 'utf8').replace(/^\uFEFF/, '');
const lines = rawText.split(/\r?\n/);

/* --check：只对比 key 覆盖关系，不改文件 ------------------------------ */
const parseKeys = (text) => {
  const keys = [];
  for (const raw of text.split(/\r?\n/)) {
    const m = raw.trim().match(/^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=/);
    if (m) keys.push(m[1]);
  }
  return keys;
};

if (checkOnly) {
  if (!fs.existsSync(outFile)) {
    r.fail(("" + "未找到 " + (path.basename(outFile)) + "，先运行 node env-template.mjs"));
    jsonOut({ ok: false, reason: 'no-example', missing: parseKeys(rawText) });
    r.done();
    process.exit(1);
  }
  const envKeys = parseKeys(rawText);
  const exampleKeys = new Set(parseKeys(fs.readFileSync(outFile, 'utf8')));
  const missing = envKeys.filter((key) => !exampleKeys.has(key));
  const extra = [...exampleKeys].filter((key) => !envKeys.includes(key));
  if (missing.length > 0) r.fail(("" + (path.basename(outFile)) + " 缺少 key: " + (missing.join(', '))));
  else r.ok(("" + (path.basename(outFile)) + " 覆盖了 .env 的全部 " + (envKeys.length) + " 个 key"));
  if (extra.length > 0) r.warn(("" + (path.basename(outFile)) + " 有 .env 中不存在的 key: " + (extra.join(', '))));
  jsonOut({ ok: missing.length === 0, missing, extra, total: envKeys.length });
  r.done();
  process.exit(r.counts.fail > 0 ? 1 : 0);
}

/* 生成 ---------------------------------------------------------------- */
if (fs.existsSync(outFile) && !force) {
  r.ok(("" + (path.basename(outFile)) + " 已存在，未覆盖（确需重新生成加 --force）"));
  jsonOut({ ok: true, skipped: true, file: path.basename(outFile) });
  r.done({ failExit: false });
  process.exit(0);
}

const output = [];
const secrets = []; // 原始值，写盘前自检
const emitted = new Set(); // 由我们写出的值（占位符/保留的公开默认值），不算泄漏
let count = 0;
let redacted = 0;
let multilineSkipped = 0;
let openQuote = null;

for (const raw of lines) {
  const line = raw.replace(/\s+$/, '');
  const trimmed = line.trim();

  // 上一行开启了跨行引号值：后续每一行都属于值，整行丢弃
  if (openQuote) {
    const n = (line.match(new RegExp(openQuote, 'g')) || []).length;
    secrets.push(trimmed);
    multilineSkipped++;
    if (n % 2 === 1) openQuote = null;
    continue;
  }

  if (!trimmed) continue;
  if (trimmed.startsWith('#')) {
    // 注释不复制：.env 注释里常写着真实密码、内网地址、账号等（ClawScan 复审指出泄漏风险）
    continue;
  }

  const m = trimmed.match(/^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$/);
  if (!m) {
    // 认不出的配置行可能含真实值：整体清空，绝不原样带走
    redacted++;
    output.push('# [已清空] 无法解析的配置行，请按需手工补回');
    continue;
  }
  const key = m[1];
  let value = m[2].trim();
  secrets.push(value.replace(/^["']|["']$/g, ''));

  // 多行值：以引号开头且该引号在本行出现奇数次 → 未闭合
  const q = value[0] === '"' || value[0] === "'" ? value[0] : null;
  if (q && (value.match(new RegExp(q, 'g')) || []).length % 2 === 1) openQuote = q;

  // 行尾注释（仅未加引号的值会有）：只从值里剥掉，不写进模板——注释可能含敏感信息
  const cm = !q && value.match(/^(.*?)\s+(#.*)$/);
  if (cm) {
    value = cm[1].trim();
  }

  let out;
  if (SECRETISH.test(key)) {
    out = ("" + "your_" + (key.toLowerCase()) + "_here");
  } else if (URLISH.test(key)) {
    const proto = (value.match(/^([a-z][a-z0-9+.-]*):\/\//i) || [])[1];
    out = (proto && KNOWN_PROTO[proto.toLowerCase()]) || (/:\/\//.test(value) ? 'http://localhost:xxxx' : 'localhost');
  } else if (SAFE_DEFAULT.test(key) && SAFE_VALUE.test(value)) {
    out = value; // 公开默认值，保留
  } else {
    out = '';
  }
  emitted.add(out);
  output.push(("" + (key) + "=" + (out)));
  count++;
}

// 泄漏自检：任何原始值（≥6 字符）出现在成品里就是泄漏
const text = output.join('\n');
const leaked = [...new Set(secrets)].filter((v) => v.length >= 6 && !emitted.has(v) && text.includes(v));
if (leaked.length > 0) {
  r.fail(("" + "自检失败：有 " + (leaked.length) + " 个原始值会泄漏进 " + (path.basename(outFile)) + "，已拒绝写入"));
  // 不打印任何原文片段（连前 4 个字符也不打），只报序号与长度，避免二次泄漏
  leaked.slice(0, 5).forEach((v, i) => r.note(("" + "   - 第 " + (i + 1) + " 个原始值（长度 " + (v.length) + "，内容不显示）")));
  r.note('   请手工整理 .env.example，不要从 .env 直接复制。');
  r.done();
  process.exit(1);
}

const finalText = text.endsWith('\n') ? text : ("" + (text) + "\n");
fs.writeFileSync(outFile, finalText, 'utf8');
// 回读校验：确认落盘内容与预期一致
if (fs.readFileSync(outFile, 'utf8') !== finalText) {
  r.fail('回读校验失败：落盘内容与预期不一致');
  r.done();
  process.exit(1);
}

const detail = [
  redacted ? ("" + "，清空 " + (redacted) + " 个无法解析的行") : '',
  multilineSkipped ? ("" + "，丢弃 " + (multilineSkipped) + " 行跨行值") : '',
].join('');
r.ok(("" + "已生成 " + (path.basename(outFile)) + "（" + (count) + " 个变量" + (detail) + "）"));
jsonOut({ ok: true, file: path.basename(outFile), count, redacted, multilineSkipped, secretsCleared: true });

r.done({
  failExit: false,
  extra: ['', c.gray('提示：.env 不要提交到 Git；.env.example 可作为模板提交。')],
});
