#!/usr/bin/env node
/**
 * 编码标准化检查：BOM、行尾、缩进、尾随空白、行长、严格比较、JSON 格式
 *
 * 与 code-quality.mjs 的分工：
 *   lint-check  = 文件字节层面（怎么写的格式）
 *   code-quality = 代码内容层面（写了什么：console/TODO/any）
 * 两者不重叠，doctor 里同时跑。
 *
 * 用法:
 *   node lint-check.mjs                 # 检查，只报告
 *   node lint-check.mjs --fix           # 自动修无损项（BOM/CRLF/尾随空白/EOF）
 *   node lint-check.mjs --max-width 100 # 自定义行长上限（按显示宽度，中文算 2）
 *   node lint-check.mjs --only eol,indent
 *   node lint-check.mjs --strict        # 建议项也算失败
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  walkFiles,
  applyChangedFilter,
  jsonOut,
  writeReport,
  DEFAULT_SKIP_DIRS,
  git,
  isGitRepo,
  c,
  cliRawFlag,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('📐 编码标准化检查');
const maxWidth = Number(flag('max-width', 120));
const strict = hasFlag('strict');
const fixMode = hasFlag('fix');
const only = String(flag('only', '')).split(',').map((s) => s.trim()).filter(Boolean);
const want = (group) => only.length === 0 || only.includes(group);

/**
 * 工作区行尾是否由 git 转换而来。
 * Windows 上 core.autocrlf=true 会把仓库内的 LF 检出成 CRLF——这时工作区 CRLF
 * 不是代码缺陷。把它判失败，等于给每个 Windows 用户报 162 个假红（express 实测）。
 * 返回 true 表示"工作区行尾由 git 决定，不该判错、也不该 --fix 改"。
 */
function workTreeEolFromGit(dir) {
  if (!isGitRepo(dir)) return false;
  // .gitattributes 的 eol 设置优先级高于 core.autocrlf，必须先看它
  const attrFile = path.join(dir, '.gitattributes');
  if (fs.existsSync(attrFile)) {
    try {
      const attr = fs.readFileSync(attrFile, 'utf8');
      if (/eol=lf/.test(attr)) return false;
      if (/(^|\n)\*[^\n]*\btext\b/.test(attr)) return true;
    } catch {
      /* 读不到就继续看 config */
    }
  }
  const conf = git(['config', '--get', 'core.autocrlf'], { cwd: dir });
  const auto = conf.ok ? conf.stdout.trim().toLowerCase() : '';
  return auto === 'true' || auto === 'input';
}

const eolFromGit = workTreeEolFromGit(cwd);
if (eolFromGit) {
  r.info('检测到 Git 行尾转换（core.autocrlf 或 .gitattributes text）：工作区 CRLF 不计为问题，--fix 也不改行尾');
}

const TEXT_EXTS = ['.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.vue', '.svelte',
  '.json', '.md', '.yml', '.yaml', '.toml', '.html', '.css', '.scss', '.sh'];
const STRICT_EXTS = new Set(['.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.vue', '.svelte']);

const all = walkFiles(cwd, {
  exts: TEXT_EXTS,
  maxFiles: 6000,
  maxSize: 2 * 1024 * 1024,
  skipDirs: [...DEFAULT_SKIP_DIRS, '.mutation-tmp'],
});
const sel = applyChangedFilter(all, cwd, hasFlag('changed'));
if (sel.notRepo) r.info('--changed：当前目录不是 Git 仓库，改为全量扫描');
const files = sel.files;
r.info(("" + "扫描 " + (files.length) + " 个文本文件"));

/** 显示宽度：CJK 与全角标点按 2 计，用于行长判断（中文一行 80 字看起来就很长） */
const CJK = /[\u1100-\u115F\u2E80-\uA4CF\uAC00-\uD7A3\uF900-\uFAFF\uFE30-\uFE4F\uFF00-\uFF60\uFFE0-\uFFE6]/;
const widthOf = (s) => {
  let n = 0;
  for (const ch of s) n += CJK.test(ch) ? 2 : 1;
  return n;
};

/** 剥掉字符串、注释、正则字面量，只留可执行代码骨架。
 *  顺序有讲究：先剥正则（它可能含引号），再剥字符串，最后剥注释。
 *  只用于"== 是否真的在比较"这类判断，不追求完备解析。 */
function stripLiterals(line) {
  let out = line.replace(/(^|[=(,:!&|?{}[\];\s])\/(?![*/])[^\n/]*?\/[gimsuy]*/g, '$1 ');
  out = out.replace(/'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|\x60(?:\\.|[^\x60\\])*\x60/g, ' ');
  out = out.replace(/\/\/.*$/, '');
  return out;
}

const hit = {
  bom: [], broken: [], crlf: [], loneCr: [], tab: [],
  tailWs: [], eof: [], blank3: [], width: [], widthHard: [], strictEq: [], json: [], jsonIndent: [],
  crlfGit: [],
};
const fixable = new Map(); // file -> 修正后的内容

// 单行豁免：URL / data URI / base64 长串 / 表格 / 代码围栏里的对齐注释 / 长正则字面量。
// 正则字面量折不开——写成 new RegExp([...].join('|')) 更长也更易错，所以整行放过。
// 多行 fixture 字符串同理：内容本身是 YAML/JSON 样本，折行就改了样本内容。
const LONG_EXEMPT = /https?:\/\/|data:|\/\/\s*[=*\-]{4,}|^\s*\||\/[^/\n]{30,}\/[gimsuy]*|\\n[^\n]{0,60}\\n/;

for (const file of files) {
  const ext = path.extname(file).toLowerCase();
  const rel = path.relative(cwd, file).replace(/\\/g, '/');
  let buf;
  try {
    buf = fs.readFileSync(file);
  } catch {
    continue;
  }
  let changed = false;

  // 1) BOM：UTF-8 BOM 会让第一个字符变成不可见字符，shell/git hook 到处出问题
  if (buf.length >= 3 && buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) {
    hit.bom.push(rel);
    buf = buf.subarray(3);
    changed = true;
  }

  const decoded = buf.toString('utf8');
  // 非法 UTF-8 字节在解码时会变成 U+FFFD，再按 utf8 写回就永久丢字节。
  // --fix 只写能无损往返的文件：字节级比较不相等就只报不修，绝不毁原文件。
  const lossyUtf8 = !Buffer.from(decoded, 'utf8').equals(buf);
  let text = decoded;
  // 2) 非法 UTF-8 会在解码后留下 U+FFFD，说明文件里混了别的编码
  if (lossyUtf8 || text.includes('\uFFFD')) hit.broken.push(rel);

  // 3) 行尾：CRLF 与裸 CR 分别统计（混合行尾是 diff 整片变红的根因）
  const crlfCount = (text.match(/\r\n/g) || []).length;
  const loneCr = (text.match(/\r(?!\n)/g) || []).length;
  if (crlfCount) {
    if (eolFromGit) {
      hit.crlfGit.push({ file: rel, count: crlfCount });
    } else {
      hit.crlf.push({ file: rel, count: crlfCount });
      text = text.replace(/\r\n/g, '\n');
      changed = true;
    }
  }
  if (loneCr) {
    // 裸 CR 不是 git 转换产物（git 只做 CRLF），任何情况下都要修
    hit.loneCr.push({ file: rel, count: loneCr });
    text = text.replace(/\r(?!\n)/g, '\n');
    changed = true;
  }

  // 4) TAB 缩进：与空格混用后缩进层级不可读
  if (/\t/.test(text)) {
    const lines = [];
    text.split('\n').forEach((line, i) => {
      if (line.includes('\t')) lines.push(i + 1);
    });
    hit.tab.push({ file: rel, lines: lines.slice(0, 5), total: lines.length });
  }

  // 5) 尾随空白：无意义字符，会让 git diff 出现假改动
  //    例外：Markdown 行尾两个及以上空格是硬换行（<br>），属于有意义的空白，既不报也不修。
  const isMarkdown = /^\.(md|mdx|markdown)$/i.test(ext);
  const hardBreak = (line) => isMarkdown && / {2,}$/.test(line);
  // YAML 块标量（| / >）与 Shell heredoc 会原样保留行尾空白，那属于字面内容：
  // 这些文件只报告不自动修，避免 --fix 悄悄改写数据。
  const LITERAL_WS_EXTS = new Set(['.yml', '.yaml', '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat', '.cmd']);
  const tail = [];
  const tailFix = [];
  const lines = text.split('\n');
  // JS 模板字符串 / 多行字面量里的行尾空白是内容本身：删掉就改了字符串字面值。
  // 逐行记录该行是否位于未闭合的反引号模板字面量内（转义的反引号不算），
  // 这些行只报告不自动修，避免 --fix 悄悄改写原始数据。
  const inTemplate = new Array(lines.length).fill(false);
  {
    let open = false;
    for (let i = 0; i < lines.length; i++) {
      let ticks = 0;
      const line = lines[i];
      for (let j = 0; j < line.length; j++) {
        if (line[j] === '\x60' && line[j - 1] !== '\\') ticks++;
      }
      // 本行起始处于模板内，或本行开启了模板（含行尾空白的那行）都受保护
      inTemplate[i] = open || ticks % 2 === 1;
      if (ticks % 2 === 1) open = !open;
    }
  }
  for (let i = 0; i < lines.length; i++) {
    if (/[ \t]+$/.test(lines[i]) && !hardBreak(lines[i]) && !inTemplate[i]) {
      tail.push(i + 1);
      if (!LITERAL_WS_EXTS.has(ext)) tailFix.push(i + 1);
    }
  }
  if (tail.length) {
    hit.tailWs.push({ file: rel, total: tail.length, lines: tail.slice(0, 3) });
    if (tailFix.length) {
      const tailSet = new Set(tailFix);
      text = lines
        .map((line, i) => (tailSet.has(i + 1) ? line.replace(/[ \t]+$/, '') : line))
        .join('\n');
      changed = true;
    }
  }

  // 6) 文件末尾：必须正好一个换行（POSIX，否则 diff 会提示 \ No newline）
  if (text !== '') {
    const fixed = ("" + (text.replace(/\n+$/, '')) + "\n");
    if (text !== fixed) {
      const n = text.length - text.replace(/\n+$/, '').length;
      hit.eof.push({ file: rel, actual: n === 0 ? '无换行' : ("" + (n) + " 个") });
      text = fixed;
      changed = true;
    }
  }

  // 7) 连续 3 个以上空行：通常是删代码没删干净
  const blank3 = [];
  let run = 0;
  text.split('\n').forEach((line, i) => {
    if (line.trim() === '') {
      run++;
      if (run === 3) blank3.push(i + 1);
    } else run = 0;
  });
  if (blank3.length) hit.blank3.push({ file: rel, lines: blank3.slice(0, 5) });

  // 8) 行长：按显示宽度算，中文注释更容易超。
  // 两档判据：>120 是风格建议，>160 必须处理（终端与编辑器都要横向滚动）。
  // 豁免"含不可折片段"的行：正则字面量、内联脚本、fixture 字符串里一个 token 就超宽，
  // 强行折行只会破坏内容；判据是"最长连续非空白 token 显示宽度 >100"。
  if (STRICT_EXTS.has(ext)) {
    const soft = [];
    const hard = [];
    text.split('\n').forEach((line, i) => {
      if (line.length > 400) return;
      if (LONG_EXEMPT.test(line)) return;
      const w = widthOf(line);
      if (w <= maxWidth) return;
      const longest = line.split(/\s+/).reduce((m, tok) => Math.max(m, widthOf(tok)), 0);
      const entry = { line: i + 1, width: w };
      if (w > maxWidth * 1.33 && longest <= 100) hard.push(entry);
      else soft.push(entry);
    });
    if (soft.length) hit.width.push({ file: rel, total: soft.length, sample: soft.slice(0, 4) });
    if (hard.length) hit.widthHard.push({ file: rel, total: hard.length, sample: hard.slice(0, 4) });
  }

  // 9) 严格比较：== / != 除 null 判断外都应该用 ===。
  // 必须先剥掉字符串、注释、正则字面量，否则 /[^=]!=(?!=)/ 与文案里的 "==" 全是误报。
  if (STRICT_EXTS.has(ext)) {
    const eq = [];
    lines.forEach((line, i) => {
      const code = stripLiterals(line);
      if (!/[^=!<>]==(?!=)|!=(?!=)/.test(code)) return;
      if (/[!=]==?\s*null\b|\bnull\s*[!=]==?/.test(code)) return;
      if (/\btypeof\b/.test(code)) return;
      eq.push(i + 1);
    });
    if (eq.length) hit.strictEq.push({ file: rel, total: eq.length, lines: eq.slice(0, 4) });
  }

  // 10) JSON：必须能解析，且统一 2 空格缩进
  if (ext === '.json') {
    try {
      const data = JSON.parse(text);
      const pretty = JSON.stringify(data, null, 2);
      // 行尾已单独归因（git 转换下的 CRLF 不算格式问题），比较缩进时先归一化
      const plain = text.replace(/\r\n/g, '\n').trim();
      if (plain !== pretty.trim()) {
        // 单行 minified package-lock 属于工具产物，只提示不判失败
        const isLock = /lock/.test(path.basename(file));
        hit.jsonIndent.push({ file: rel, lock: isLock });
      }
    } catch (err) {
      hit.json.push({ file: rel, error: String(err.message).slice(0, 80) });
    }
  }

  if ((changed || fixMode) && !lossyUtf8) fixable.set(file, { text, changed });
}

// ---- 落盘（--fix 才写） ----
const written = new Set();
if (fixMode) {
  for (const [file, info] of fixable) {
    if (!info.changed) continue;
    try {
      fs.writeFileSync(file, info.text, 'utf8');
      written.add(path.relative(cwd, file).replace(/\\/g, '/'));
    } catch {
      /* 只读文件跳过，不让整个检查挂掉 */
    }
  }
}
// 已修正的项不再计失败：否则跑完 --fix 仍退出 1，等于告诉用户"没修好"
if (written.size > 0) {
  const fixedRel = written;
  for (const key of ['bom', 'crlf', 'loneCr', 'tailWs', 'eof']) {
    hit[key] = hit[key].filter((x) => !fixedRel.has(typeof x === 'string' ? x : x.file));
  }
}

const show = (list, fmt, limit = 4) => {
  list.slice(0, limit).forEach((item) => r.note(("" + "  " + (fmt(item)))));
  if (list.length > limit) r.note(("" + "  ... 另有 " + (list.length - limit) + " 处"));
};

if (want('encoding')) {
  r.section('编码');
  r.check(hit.bom.length === 0, ("" + "UTF-8 BOM " + (hit.bom.length) + " 个"));
  if (hit.bom.length) show(hit.bom, (x) => x);
  r.check(hit.broken.length === 0, ("" + "非法 UTF-8（出现替换字符）" + (hit.broken.length) + " 个"));
  if (hit.broken.length) show(hit.broken, (x) => x);
}

if (want('eol')) {
  r.section('行尾');
  r.check(hit.crlf.length === 0, ("" + "CRLF 行尾 " + (hit.crlf.length) + " 个文件"));
  if (hit.crlf.length) show(hit.crlf, (x) => ("" + (x.file) + "  " + (x.count) + " 行"));
  r.check(hit.loneCr.length === 0, ("" + "裸 CR 行尾 " + (hit.loneCr.length) + " 个文件"));
  if (hit.loneCr.length) show(hit.loneCr, (x) => ("" + (x.file) + "  " + (x.count) + " 处"));
  if (hit.crlfGit.length) {
    r.info(("" + (hit.crlfGit.length) + " 个文件在 git 行尾转换下为 CRLF（不算问题；仓库内仍是 LF）"));
  }
}

if (want('indent')) {
  r.section('缩进与空白');
  r.check(hit.tab.length === 0, ("" + "含 TAB 的文件 " + (hit.tab.length) + " 个"));
  if (hit.tab.length) show(hit.tab, (x) => ("" + (x.file) + "  " + (x.total) + " 行 (L" + (x.lines.join(',')) + ")"));
  r.check(hit.tailWs.length === 0, ("" + "行尾空白 " + (hit.tailWs.length) + " 个文件"), 'warn');
  if (hit.tailWs.length) show(hit.tailWs, (x) => ("" + (x.file) + "  " + (x.total) + " 行 (L" + (x.lines.join(',')) + ")"));
  r.check(hit.eof.length === 0, ("" + "文件末尾换行不规范 " + (hit.eof.length) + " 个"), 'warn');
  if (hit.eof.length) show(hit.eof, (x) => ("" + (x.file) + "  实际" + (x.actual)));
  r.check(hit.blank3.length === 0, ("" + "连续 3 个以上空行 " + (hit.blank3.length) + " 个文件"), 'warn');
  if (hit.blank3.length) show(hit.blank3, (x) => ("" + (x.file) + "  L" + (x.lines.join(','))));
}

if (want('width')) {
  r.section('行长');
  const hardLimit = Math.round(maxWidth * 1.33);
  r.check(hit.widthHard.length === 0, ("" + "超过 " + (hardLimit) + " 显示宽度的行 " + (hit.widthHard.length) + " 个文件"));
  hit.widthHard.forEach((x) => {
    r.note(("" + "  " + (x.file) + "  " + (x.total) + " 行: " + (x.sample.map((s) => ("" + "L" + (s.line) + "(" + (s.width) + ")")).join(' '))));
  });
  r.check(hit.width.length === 0, ("" + "超过 " + (maxWidth) + " 显示宽度的行 " + (hit.width.length) + " 个文件（中文算 2）"),
    'warn');
  if (hit.width.length) {
    show(hit.width, 6, (x) => ("" + (x.file) + "  " + (x.total) + " 行: " + (x.sample.map((s) => ("" + "L" + (s.line))).join(' '))));
  }
}

if (want('strict')) {
  r.section('语法习惯');
  r.check(hit.strictEq.length === 0, ("" + "松散相等 == / != " + (hit.strictEq.length) + " 个文件"), 'warn');
  if (hit.strictEq.length) show(hit.strictEq, (x) => ("" + (x.file) + "  " + (x.total) + " 处 (L" + (x.lines.join(',')) + ")"));
}

if (want('json')) {
  r.section('JSON');
  r.check(hit.json.length === 0, ("" + "JSON 解析失败 " + (hit.json.length) + " 个"));
  if (hit.json.length) show(hit.json, (x) => ("" + (x.file) + "  " + (x.error)));
  const indentIssue = hit.jsonIndent.filter((x) => !x.lock);
  r.check(indentIssue.length === 0, ("" + "JSON 缩进不是 2 空格 " + (indentIssue.length) + " 个"), 'warn');
  if (indentIssue.length) show(indentIssue, (x) => x.file);
}

const fixableCount = [...fixable.values()].filter((x) => x.changed).length - written.size;
if (written.size > 0 || fixableCount > 0) {
  if (fixMode) {
    r.info(("" + "已修正 " + (written.size) + " 个文件（BOM/CRLF/尾随空白/末尾换行）"));
    if (fixableCount > 0) r.warn(("" + "还有 " + (fixableCount) + " 个文件无法写入（只读或权限不足）"), 'warn');
  } else {
    r.info(("" + "有 " + (fixableCount) + " 个文件可用 --fix 无损修正（BOM/CRLF/尾随空白/末尾换行）"));
  }
}

const summary = {
  title: '编码标准化检查',
  scanned: files.length,
  maxWidth,
  fixed: written.size,
  counts: Object.fromEntries(Object.entries(hit).map(([k, v]) => [k, v.length])),
  details: {
    bom: hit.bom,
    broken: hit.broken,
    crlf: hit.crlf,
    crlfGit: hit.crlfGit.length,
    tab: hit.tab,
    width: hit.width,
    strictEq: hit.strictEq,
    json: hit.json,
  },
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({
  exitWhen: strict && r.counts.warn > 0,
  extra: [
    '',
    '判据说明:',
    ("" + "  - 行长按显示宽度算（中文 2 宽），源码上限 " + (maxWidth) + "；URL、data URI、表格行豁免"),
    '  - 松散相等只查 != === 的差异，== null 惯用写法豁免',
    '  - package-lock 等工具生成的单行 JSON 只提示、不判失败',
    '',
    c.gray('说明：只管文件格式，不判断代码逻辑；内容层面的问题走 code-quality.mjs。'),
  ],
});
