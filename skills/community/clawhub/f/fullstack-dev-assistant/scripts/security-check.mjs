#!/usr/bin/env node
/**
 * 敏感信息粗筛：硬编码密钥、危险 API、不安全配置、.env 是否被提交
 *
 * ⚠️ 定位说明：这是**正则启发式粗筛**，不是安全审计。
 *    它只能发现「写在明面上、形状符合模式」的问题，以下场景**必然漏报**：
 *      · 拼接/分段构造的密钥（'sk-' + 'abc...'）
 *      · base64 / hex / 自定义编码后再解码使用的密钥
 *      · 通过环境变量或配置中心间接引用、但源头写死在别处的密钥
 *      · 高熵随机串（本工具不计算熵，只匹配已知前缀与变量名）
 *      · 业务逻辑漏洞、越权、注入、SSRF、依赖链投毒
 *    需要这些能力时用专用引擎（gitleaks / semgrep / 语言级 SAST），不要拿本脚本当审计结论。
 *
 * 用法: node security-check.mjs [--offline] [--changed] [--report file] [--json]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  walkFilesAsync,
  readText,
  readTextAsync,
  isGitRepo,
  gitTrackedFiles,
  envFileHasRealSecret,
  envLineIsRealSecret,
  looksLikePlaceholder,
  applyChangedFilter,
  runPool,
  IO_CONCURRENCY,
  jsonOut,
  writeReport,
  c,
  cliRawFlag,
} from './_lib.mjs';

const cwd = flag('dir') ? path.resolve(String(flag('dir'))) : targetDir();
const r = report('🔒 敏感信息粗筛');

const SOURCE_EXTS = [
  '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.vue', '.svelte',
  '.py', '.go', '.rb', '.php', '.java', '.kt', '.cs', '.rs',
  '.yml', '.yaml', '.toml', '.ini', '.conf', '.properties', '.html',
  // 脚本与基础设施配置：部署脚本是硬编码密钥最高发的地方（deploy.sh 里 export KEY=...）
  '.sh', '.bash', '.zsh', '.ps1', '.bat', '.cmd', '.sql',
  '.tf', '.tfvars', '.gradle', '.xml', '.json',
];
const SKIP_FILES = /(^|[\\/])(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|package\.json|tsconfig[^\\/]*\.json|jsconfig\.json|\.env(?!\.example)(\..*)?|.*\.min\.(js|css)|.*\.map)$/i;

const RULES = [
  {
    name: '私钥',
    level: 'high',
    re: /-----BEGIN (RSA|EC|OPENSSH|DSA|PGP) PRIVATE KEY-----/,
    msg: '检测到私钥内容',
  },
  {
    name: 'AWS Access Key',
    level: 'high',
    re: /\bAKIA[0-9A-Z]{16}\b/,
    msg: '疑似 AWS Access Key',
  },
  {
    name: '阿里云 AccessKey',
    level: 'high',
    re: /\bLTAI[0-9A-Za-z]{12,}\b/,
    msg: '疑似阿里云 AccessKey',
  },
  {
    name: '腾讯云 SecretId',
    level: 'high',
    re: /\bAKID[0-9A-Za-z]{32,}\b/,
    msg: '疑似腾讯云 SecretId',
  },
  {
    name: 'OpenAI/Anthropic Key',
    level: 'high',
    re: /\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}\b/,
    msg: '疑似 LLM API Key',
  },
  {
    name: 'Google Key',
    level: 'high',
    re: /\bAIza[0-9A-Za-z_-]{35}\b/,
    msg: '疑似 Google API Key',
  },
  {
    name: 'GitHub Token',
    level: 'high',
    re: /\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b/,
    msg: '疑似 GitHub Token',
  },
  {
    name: 'Slack Token',
    level: 'high',
    re: /\bxox[baprs]-[A-Za-z0-9-]{10,}\b/,
    msg: '疑似 Slack Token',
  },
  {
    name: 'Stripe Key',
    level: 'high',
    re: /\bsk_live_[A-Za-z0-9]{16,}\b/,
    msg: '疑似 Stripe 生产密钥',
  },
  {
    name: '硬编码密码',
    level: 'high',
    // YAML/INI 最常见的写法是 password: hunter2secret（无引号）；
    // 旧规则要求带引号，导致这类全部漏报。同时必须排除 ${VAR} / os.environ / process.env 这类引用。
    re: /\b(password|passwd|pwd|db_?pass)\s*[:=]\s*(?!['"]?\$|os\.environ|process\.env|ENV\[|env\()(?:['"][^'"\s$]{4,}['"]|[A-Za-z0-9!@#$%^&*._+-]{6,})/i,
    msg: '疑似硬编码密码',
  },
  {
    name: '硬编码密钥',
    level: 'high',
    re: /\b(secret|api[_-]?key|access[_-]?key|private[_-]?key|token)\s*[:=]\s*['"][A-Za-z0-9/_+=-]{16,}['"]/i,
    msg: '疑似硬编码密钥',
  },
  {
    name: '带密码的连接串',
    level: 'high',
    re: /\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp):\/\/[^:\s/@]+:[^@\s/]+@/i,
    msg: '连接串里包含明文密码',
  },
  {
    name: 'CORS 通配符',
    level: 'medium',
    re: /(origin\s*:\s*['"]\*['"]|Access-Control-Allow-Origin['"]?\s*[,:]\s*['"]\*['"])/i,
    msg: 'CORS 允许任意来源（带凭证时尤其危险）',
  },
  {
    name: '关闭 TLS 校验',
    level: 'medium',
    re: /(rejectUnauthorized\s*:\s*false|verify\s*=\s*False|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0)/,
    msg: '关闭了 TLS 证书校验',
  },
  {
    name: 'eval',
    level: 'medium',
    re: /\beval\s*\(/,
    msg: '使用 eval()，存在代码注入风险',
  },
  {
    name: '动态 Function',
    level: 'medium',
    re: /\bnew\s+Function\s*\(/,
    msg: '使用 new Function()，存在代码注入风险',
  },
  {
    name: 'innerHTML',
    level: 'medium',
    re: /\.innerHTML\s*=|dangerouslySetInnerHTML/,
    msg: '直接写入 HTML，确认内容已转义',
  },
  {
    name: 'shell 拼接',
    level: 'medium',
    re: /(execSync|exec|spawn)\s*\(\s*\x60[^\x60]*\$\{/,
    msg: 'shell 命令拼接变量，存在命令注入风险',
  },
  {
    name: 'Java Runtime.exec',
    level: 'medium',
    re: /Runtime\s*\.\s*getRuntime\s*\(\s*\)\s*\.\s*exec\s*\(/,
    msg: 'Runtime.exec 执行外部命令，确认输入不可控',
  },
  {
    name: 'ProcessBuilder',
    level: 'medium',
    re: /new\s+ProcessBuilder\s*\(/,
    msg: 'ProcessBuilder 执行外部命令，确认输入不可控',
  },
  {
    name: 'Rust Command',
    level: 'medium',
    re: /Command::new\s*\(\s*["'\x60]/,
    msg: 'Command::new 执行外部命令，确认输入不可控',
  },
];

// 每条规则的低成本前置词：行里没有这些片段就完全跳过正则（大幅减少大项目扫描时间）
// 按规则名映射，不用数组下标——下标绑定在插入新规则时会整体错位，
// 导致规则永远匹配不到（阿里云 LTAI 曾因拿到 'akia' 这个前置词而全部漏报）。
const RULE_HINTS = {
  私钥: ['-----begin'],
  'AWS Access Key': ['akia'],
  '阿里云 AccessKey': ['ltai'],
  '腾讯云 SecretId': ['akid'],
  'OpenAI/Anthropic Key': ['sk-'],
  'Google Key': ['aiza'],
  'GitHub Token': ['ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_'],
  'Slack Token': ['xox'],
  'Stripe Key': ['sk_live_'],
  硬编码密码: ['password', 'passwd', 'pwd', 'db_pass'],
  硬编码密钥: ['secret', 'api_key', 'apikey', 'api-key', 'access_key', 'accesskey', 'private_key', 'privatekey', 'token'],
  带密码的连接串: ['://'],
  'CORS 通配符': ['access-control-allow-origin', 'origin'],
  '关闭 TLS 校验': ['rejectunauthorized', 'node_tls_reject', 'verify'],
  eval: ['eval('],
  '动态 Function': ['new function'],
  innerHTML: ['innerhtml'],
  'shell 拼接': ['execsync', 'exec(', 'spawn(', '${'],
  'Java Runtime.exec': ['runtime', 'getruntime'],
  ProcessBuilder: ['processbuilder'],
  'Rust Command': ['command::new'],
};
RULES.forEach((rule) => {
  rule.hints = RULE_HINTS[rule.name] || [];
});

// 把所有前置词合成一个正则：绝大多数代码行不含任何关键词，一次测试即可跳过
const escapeRe = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const HINT_RE = new RegExp([...new Set(Object.values(RULE_HINTS).flat())].map(escapeRe).join('|'));

/** 依据文件与内容上下文调整严重级别，减少真实项目里的误报 */
function classify(rule, line, snippetText, relFile) {
  let level = rule.level;
  const reasons = [];
  const inTest = /(^|[\\/])(test|tests|__tests__|spec|specs|fixtures?|mocks?|e2e)([\\/]|$)/i.test(relFile)
    || /\.test\.|\.spec\./i.test(path.basename(relFile));
  if (inTest) {
    level = 'low';
    reasons.push('测试文件');
  } else if (/(^|[\\/])(docs|archive|backup|bak|_temp|tmp|history|examples?|samples?|tutorial|demo)([\\/]|$)/i.test(relFile)) {
    level = 'low';
    reasons.push('归档/临时文件');
  }
  if (/\$\{[^}]*:-[^}]*\}/.test(snippetText)) {
    level = 'medium';
    reasons.push('插值含默认值，确认非生产');
  } else if (snippetText.includes('${')) {
    level = 'low';
    reasons.push('环境变量插值');
  }
  if (level === 'high' && /(localhost|127\.0\.0\.1)/i.test(line)) {
    level = 'medium';
    reasons.push('本地地址');
  }
  // 连接串单独判：只看“密码段”，否则 scheme 里的 postgres/mysql 会把所有连接串
  // 都打成“常见开发默认值”，真正的生产密码反而漏掉。
  let defaultProbe = snippetText;
  if (rule.name === '带密码的连接串') {
    const userinfo = (snippetText.split('://')[1] || '').split('@')[0];
    const secretPart = userinfo.includes(':') ? userinfo.split(':').slice(1).join(':') : '';
    defaultProbe = secretPart;
    const placeholderCred = !secretPart
      || /^(password|passwd|pass|pwd|secret|user|username|root|guest|admin|changeme|example|xxxx+)$/i.test(secretPart)
      || looksLikePlaceholder(secretPart);
    if (placeholderCred) {
      level = 'low';
      reasons.push('占位密码');
    }
  }
  if (level === 'high' && /(motormind|postgres|admin|123456|test)/i.test(defaultProbe)) {
    level = 'medium';
    reasons.push('常见开发默认值');
  }
  // 纯字母占位值（如 wx.setBackgroundFetchToken 的 token 名、示例密钥）通常是 API/字段名而非真实密钥
  const valueInSnippet = snippetText.match(/['"]([A-Za-z][A-Za-z0-9/_+=-]{3,})['"]/);
  if (level === 'high' && valueInSnippet) {
    const candidate = valueInSnippet[1];
    if (/^(pass(word)?|demo|admin|test|secret|123456|changethis|example|dummy)$/i.test(candidate)) {
      level = 'low';
      reasons.push('弱演示口令');
    } else if (/^[A-Za-z]+$/.test(candidate) && candidate.length < 40) {
      level = 'low';
      reasons.push('纯字母占位值，疑似示例/API 名');
    }
  }
  return { level, reasons };
}

/* 只脱敏「值」，不脱敏代码结构。
 * 原来对整段 match 调 mask()，把 dangerouslySetInnerHTML 打成 dang***ML、
 * 把 eval(（≤8 字符）打成 *** —— 用户看到报告也不知道报的是什么。
 * 实测在 vercel/commerce 与 pallets/flask 上都是这个显示。 */
function maskSnippet(snippet, relFile) {
  const isConfig = /\.(ya?ml|ini|toml|properties|env|conf|cfg)$/i.test(relFile)
    || /(^|[\\/])\.env(\.[^\\/]*)?$/i.test(relFile);
  // 引号内的值整体替换成 ***（不保留任何前缀字符），引号与标识符原样保留
  let out = snippet.replace(/(['"])([^'"]{4,})\1/g, (m, q) => ("" + (q) + "***" + (q)));
  // 配置文件里的裸值（password: hunter2secret）
  if (isConfig) out = out.replace(/^([^:=\n]{1,40}[:=]\s*)([^\s'"]{4,})/, (m, pre) => ("" + (pre) + "***"));
  // 不带引号的独立凭据 token（AKIA… / ghp_… / sk-… 等）整段打码，一个前缀都不留
  out = out.replace(/\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})\b/g, '***');
  out = out.replace(/\b[A-Za-z0-9_\-/+=]{24,}\b/g, (m) => (/[0-9]/.test(m) && /[A-Za-z]/.test(m) ? '***' : m));
  return out;
}

/* 1. 源码扫描 -------------------------------------------------------- */
r.section('硬编码敏感信息 / 危险 API');
const allFiles = (await walkFilesAsync(cwd, { exts: SOURCE_EXTS, maxFiles: 3000 })).filter(
  (file) => !SKIP_FILES.test(file),
);
const selected = applyChangedFilter(allFiles, cwd, hasFlag('changed'));
if (selected.notRepo) r.info('--changed：当前目录不是 Git 仓库，改为全量扫描');
else if (hasFlag('changed')) r.info(("" + "--changed：只扫描 " + (selected.files.length) + " 个变更文件（全量 " + (allFiles.length) + "）"));
const files = selected.files;
r.info(("" + "扫描 " + (files.length) + " 个文件"));
// 0 个文件时打 "✅ 未发现硬编码密钥" 是假绿灯——一个文件都没看，不能说没有。
// 与 code-quality / i18n-check 口径统一：记为"不适用"（不阻塞），但文案必须点明没检查。
const noSource = files.length === 0;
if (noSource) {
  r.warn('不适用：未扫描到源码/配置/脚本文件 —— 本次未做检查，不代表项目安全（确认目录或扩展名是否匹配）');
}

const scanParts = await runPool(
  files,
  async (file) => {
    const content = await readTextAsync(file);
    if (!content) return [];
    const found = [];
    const lines = content.split('\n');
    for (let index = 0; index < lines.length; index++) {
      const line = lines[index];
      if (line.length > 500) continue;
      const lower = line.toLowerCase();
      // 注释里的示例/被注释掉的代码不算有效命中（真实项目常见）
      if (/^\s*(?:\/\/|\/\*|\*|#|<!--)/.test(line)) continue;
      if (!HINT_RE.test(lower)) continue;
      let lineHasHigh = false;
      for (const rule of RULES) {
        if (lineHasHigh) break;
        if (rule.hints.length > 0 && !rule.hints.some((hint) => lower.includes(hint))) continue;
        const match = line.match(rule.re);
        if (!match) continue;
        const relFile = path.relative(cwd, file);
        const snippetText = match[0];
        /* 硬编码密码规则最易误报：flask 教程代码 password = request.form["password"]
         * 是「读取表单」不是「写死密码」，实测被判 2 条高危。
         * 判据：源码文件右值必须是引号字符串才算硬编码；配置文件允许裸值（YAML/INI 写法）。 */
        if (rule.name === '硬编码密码') {
          const rhs = snippetText.replace(/^[\s\S]*?[:=]\s*/, '');
          const isConfig = /\.(ya?ml|ini|toml|properties|env|conf|cfg)$/i.test(relFile);
          if (!isConfig && !/^['"]/.test(rhs)) continue;
        }
        const { level, reasons } = classify(rule, line, snippetText, relFile);
        found.push({
          file: relFile,
          line: index + 1,
          level,
          name: rule.name,
          msg: reasons.length > 0 ? ("" + (rule.msg) + "（" + (reasons.join('、')) + "）") : rule.msg,
          snippet: maskSnippet(snippetText, relFile),
        });
        if (rule.level === 'high') lineHasHigh = true;
      }
    }
    return found;
  },
  IO_CONCURRENCY,
);
const findings = scanParts.flat().sort((a, b) => a.file.localeCompare(b.file) || a.line - b.line);

const high = findings.filter((f) => f.level === 'high');
const medium = findings.filter((f) => f.level === 'medium');
for (const item of findings.slice(0, 40)) {
  if (item.level === 'low') continue;
  const text = ("" + (item.file) + ":" + (item.line) + " " + (item.msg) + "  " + (c.gray(item.snippet)));
  if (item.level === 'high') r.fail(text);
  else r.warn(text);
}
if (findings.length > 40) r.info(("" + "... 另有 " + (findings.length - 40) + " 条，建议先处理高危项"));
// 汇总行固定输出：CI 与人读都需要一个可核对的数量证据，不能只有“未发现”三个字
r.info(("" + "密钥/危险 API 汇总：高危: " + (high.length) + "，建议: " + (medium.length)));
// 措辞必须落在「本轮未命中已知模式」而不是「项目没有密钥泄露」：
// 正则粗筛的阴性结果不构成安全结论（漏报场景见文件头）。
if (findings.length === 0 && !noSource) {
  r.ok('本轮未命中已知的硬编码模式（不等于没有泄露，见下方漏报说明）');
}

/* 2. .env 处理 -------------------------------------------------------- */
r.section('.env 文件');
const envFile = path.join(cwd, '.env');
if (!fs.existsSync(envFile)) {
  r.info('未找到 .env（如项目不需要可忽略）');
} else {
  const envText = readText(envFile) || '';
  const filled = envText.split(/\r?\n/).filter((line) => envLineIsRealSecret(line));
  r.info('.env 存在（本身允许保存密钥，关键是不能提交到 Git）');
  if (filled.length > 0) {
    r.info(("" + ".env - 本地配置文件含 " + (filled.length) + " 个已填写的值"));
    r.info(("" + "含 .env 系列 " + (filled.length) + " 个已填写的值（本地文件，别提交）"));
  }
  if (isGitRepo(cwd)) {
    const tracked = gitTrackedFiles(cwd);
    const trackedEnv = tracked.filter((f) => /(^|\/)\.env(\.|$)/.test(f) && !/\.(example|sample|template)$/.test(f));
    const realSecretEnv = trackedEnv.filter((file) => envFileHasRealSecret(readText(path.join(cwd, file)) || ''));
    if (trackedEnv.length > 0 && realSecretEnv.length > 0) {
      r.fail(("" + ".env 已被 Git 跟踪且疑似含真实密钥: " + (trackedEnv.join(', ')) + "（立即从 Git 索引移除该文件并轮换密钥）"));
    } else if (trackedEnv.length > 0) {
      r.warn(("" + ".env 已被 Git 跟踪，但只发现占位/默认值（作为默认值模板可接受，发布前再确认）: " + (trackedEnv.join(', '))));
    } else {
      r.ok('.env 未被 Git 跟踪');
    }
  }
}

const exampleNames = ['.env.example', '.env.sample', '.env.template'];
const example = exampleNames.map((f) => path.join(cwd, f)).find((f) => fs.existsSync(f));
if (example) {
  const content = readText(example) || '';
  const exampleLines = content.split('\n');
  const leaks = [];
  for (const rule of RULES) {
    if (rule.level !== 'high') continue;
    for (const line of exampleLines) {
      if (line.length > 500) continue;
      const lower = line.toLowerCase();
      if (rule.hints.length > 0 && !rule.hints.some((hint) => lower.includes(hint))) continue;
      const match = line.match(rule.re);
      if (!match) continue;
      const { level } = classify(rule, line, match[0], path.relative(cwd, example));
      if (level === 'high') leaks.push(rule.name);
    }
  }
  // 模板里出现“填好的真实值”是最常见的误提交：按 .env 同一套判定逐行检查
  const exampleReal = exampleLines.filter((line) => envLineIsRealSecret(line));
  if (exampleReal.length > 0) leaks.push(("" + "模板残留真实值 " + (exampleReal.length) + " 处"));
  if (leaks.length > 0) r.fail(("" + (path.basename(example)) + " 模板文件残留真实值: " + ([...new Set(leaks)].join(', ')) + "（清空并轮换密钥）"));
  else r.ok(("" + (path.basename(example)) + " 未发现真实密钥（或均为本地/插值示例）"));
} else if (fs.existsSync(envFile)) {
  r.warn('缺少 .env.example，交付时协作者不知道需要哪些变量');
}

/* 3. 依赖漏洞 —— 不在这里重复检查 -------------------------------------
 * 实测 vercel/commerce 上同一批 15 个漏洞被 dep-doctor 与 security-check
 * 各报一次、各自阻塞，汇总里出现两个「阻塞」，用户会以为有两个问题。
 * 依赖审计归 dep-doctor 单一负责（它按 pnpm/yarn/npm 选对应 audit 命令）。 */

const summary = {
  title: '安全扫描',
  scope: hasFlag('changed') ? 'changed' : 'all',
  scanned: files.length,
  findings,
  counts: { high: high.length, medium: medium.length },
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({
  /* 能力边界必须说清楚（阴性≠安全结论），但不必每次刷 4 行：
   * 压缩成一行后关键警示仍在，要看完整界定加 --verbose。 */
  extra: hasFlag('verbose')
    ? [
        '',
        '这个脚本能做什么 / 不能做什么:',
        '  ✅ 能: 找写在明面上的密钥、调试开关、危险 API、被提交的 .env',
        '  ❌ 不能: 拼接密钥、base64/编码后的密钥、间接引用、高熵随机串、业务逻辑漏洞',
        '  ⚠️ 阴性结果（0 命中）不构成安全结论；要审计请上 gitleaks / semgrep / 语言级 SAST',
      ]
    : ['', c.gray('⚠️ 只查明文密钥/危险 API；阴性≠安全结论，深度审计用 gitleaks / semgrep / 语言级 SAST')],
});
