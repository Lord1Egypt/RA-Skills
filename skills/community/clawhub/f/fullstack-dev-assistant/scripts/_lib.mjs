/**
 * fullstack-dev-assistant 共享工具库
 *
 * 目标：零依赖、Node 18+、Windows/macOS/Linux 行为一致。
 * 所有检查脚本都只通过本文件做 IO / 进程 / HTTP / 报告，
 * 避免各脚本重复实现 shell 管道（Windows 上会直接失效）。
 */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import https from 'node:https';
import net from 'node:net';
import os from 'node:os';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import {
  parseLsofListening,
  parseNetstatListening,
  parsePsComm,
  parseSsListening,
  parseTasklistCsv,
} from './_port-parse.mjs';

/* ------------------------------------------------------------------ *
 * 运行环境
 * ------------------------------------------------------------------ */
export const isWin = process.platform === 'win32';
export const isTTY = Boolean(process.stdout.isTTY);

/* --help 统一兜底：40 个脚本各自都写了文件头「用法」块，没必要再维护一份帮助文本。
 * 之前没有任何脚本认 --help：传进去会被当成目录参数，报“目录不存在”，
 * selftest --help 甚至会直接开始跑全量自测。 */
if (process.argv.includes('--help') || process.argv.includes('-h')) {
  const entry = process.argv[1] || '';
  let usage = '';
  try {
    const source = fs.readFileSync(entry, 'utf8');
    const block = source.match(/^#![^\n]*\n\s*\/\*\*([\s\S]*?)\*\//);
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
  process.stdout.write(("" + "通用参数: --json（纯 JSON）  --json-only  --offline  --no-color  --no-emoji  --help" + "\n"));
  process.stdout.write(("" + "脚本: " + (entry) + "\n"));
  process.exit(0);
}

export const argv = process.argv.slice(2);

export function parseArgs(list = argv) {
  const flags = {};
  const positional = [];
  for (let i = 0; i < list.length; i++) {
    const token = list[i];
    if (token === '--') {
      positional.push(...list.slice(i + 1));
      break;
    }
    if (!token.startsWith('--')) {
      positional.push(token);
      continue;
    }
    const body = token.slice(2);
    const eq = body.indexOf('=');
    if (eq >= 0) {
      flags[body.slice(0, eq)] = body.slice(eq + 1);
      continue;
    }
    const next = list[i + 1];
    if (next !== undefined && !next.startsWith('--')) {
      flags[body] = next;
      i++;
    } else {
      flags[body] = true;
    }
  }
  return { flags, positional };
}

export const args = parseArgs();

/* 未知参数拦截（只拦“近似拼写”）
 * 背景：--jsn / --timeuot 这类拼错会被静默当成未知 flag 忽略，脚本照常跑完还判“通过”，
 * 用户以为拿到了 --json 结果，实际是人读日志——CI 里解析失败却看不到原因，是最隐蔽的假绿灯。
 * 做法：读脚本自身源码静态提取它声明的 flag（全部都是字面量，实测无动态拼接），
 * 只有当拼错的名字与某个已知 flag 编辑距离 ≤2 时才 exit 2 并给出正确写法；
 * 完全不接近的名字不动（避免误伤外部转发参数与未来新增参数）。
 * 需要绕过时设 FDA_ALLOW_UNKNOWN_FLAGS=1。 */
const COMMON_FLAGS = ['json', 'json-only', 'offline', 'no-color', 'no-emoji', 'help', 'h'];

function editDistance(a, b) {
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
}

function guardUnknownFlags(list) {
  if (process.env.FDA_ALLOW_UNKNOWN_FLAGS === '1') return;
  let source = '';
  try {
    source = fs.readFileSync(process.argv[1] || '', 'utf8');
  } catch {
    return; // 读不到就不猜
  }
  const known = new Set(COMMON_FLAGS);
  for (const m of source.matchAll(/(?:flag|hasFlag|cliRawFlag)\(\s*'([a-z0-9-]+)'/g)) known.add(m[1]);
  for (const m of source.matchAll(/args\.flags\.([a-z0-9-]+)/g)) known.add(m[1]);
  for (const m of source.matchAll(/args\.flags\[\s*'([a-z0-9-]+)'\s*\]/g)) known.add(m[1]);
  for (const m of source.matchAll(/argv\.includes\(\s*'--([a-z0-9-]+)'/g)) known.add(m[1]);
  // 一个业务 flag 都没声明 → 这个脚本不按本套解析（如纯解析函数），不检查
  if (known.size === COMMON_FLAGS.length) return;

  const typos = [];
  for (const token of list) {
    if (token === '--') break;
    if (!token.startsWith('--') || token.length < 5) continue;
    const body = token.slice(2).split('=')[0];
    if (!body || known.has(body)) continue;
    let near = null;
    let best = 3;
    for (const k of known) {
      if (Math.abs(k.length - body.length) > 2) continue;
      const d = editDistance(k, body);
      if (d > 0 && d < best) {
        best = d;
        near = k;
      }
    }
    if (near) typos.push([body, near]);
  }
  if (typos.length === 0) return;
  for (const [bad, near] of typos) {
    process.stderr.write(("" + "❌ 未知参数 --" + (bad) + "，你是不是想写 --" + (near) + "？" + "\n"));
  }
  process.stderr.write(("" + "   用 --help 查看本脚本支持的参数（确属外部参数可设 FDA_ALLOW_UNKNOWN_FLAGS=1 跳过本检查）" + "\n"));
  process.exit(2);
}

guardUnknownFlags(argv);

/** 目标项目目录：取第一个「不是 flag / 不是 URL / 不是端口」的位置参数。
 *  - 未给参数 → cwd（CI 常规用法）
 *  - 给了参数且是目录 → 用该目录（多项目巡检、report/sub 这类相对名都算）
 *  - 给了参数但不存在/不是目录 → 直接 exit 2，绝不悄悄回落到 cwd
 *    （否则会扫错项目还判“通过”，这是最典型的假绿灯）
 *  只有端口号（3000）和 host:port（localhost:3000）不当作目录，
 *  避免 port-check / api-smoke 的位置参数被误判。 */
export function targetDir() {
  // 父进程（doctor / deliver）用 FDA_TARGET_DIR 指定目标目录，子脚本的 cwd 会落在 skill 目录：
  // 这样目标项目的 package.json 语法坏掉时，Node 不会在启动阶段就拒绝加载本脚本。
  const fromEnv = process.env.FDA_TARGET_DIR;
  if (fromEnv) {
    const abs = path.resolve(fromEnv);
    try {
      if (fs.statSync(abs).isDirectory()) return abs;
    } catch {
      console.error(("" + "❌ FDA_TARGET_DIR 指向的目录不存在: " + (fromEnv)));
      process.exit(2);
    }
  }
  const looksPort = (item) => /^\d{1,5}$/.test(item);
  const looksEndpoint = (item) => /^[\w.-]+:\d{1,5}$/.test(item);
  for (const item of args.positional) {
    if (typeof item !== 'string' || item.startsWith('-')) continue;
    if (/^(https?:)?\/\//i.test(item)) continue;
    if (looksPort(item) || looksEndpoint(item)) continue;
    const abs = path.resolve(item);
    try {
      if (fs.statSync(abs).isDirectory()) return abs;
    } catch {
      /* 落到下面的判定 */
    }
    // 带扩展名的位置参数是“文件名”（如 design-check 的 bad.md、openapi.yaml），交给脚本自己处理
    if (!/^[A-Za-z]:/.test(item) && path.extname(path.basename(item))) continue;
    console.error(("" + "❌ 目标目录不存在或不是目录: " + (item)));
    console.error('   检查路径；如要检查当前目录，直接不加参数运行。');
    process.exit(2);
  }
  return process.cwd();
}

/** 项目级配置：<project>/fda.config.json（CLI 参数优先） */
export const projectConfig = (() => {
  try {
    const file = path.join(process.cwd(), 'fda.config.json');
    if (!fs.existsSync(file)) return {};
    const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
    const data = JSON.parse(text);
    return data && typeof data === 'object' && !Array.isArray(data) ? data : {};
  } catch {
    return {};
  }
})();

export const flag = (name, fallback = undefined) => {
  if (args.flags[name] !== undefined) return args.flags[name];
  if (projectConfig[name] !== undefined) return projectConfig[name];
  return fallback;
};
export const hasFlag = (name) => Boolean(args.flags[name]);
/** 只读命令行、不读项目 fda.config.json —— 用于会触发执行/写盘的开关 */
export const cliRawFlag = (name, fallback = undefined) =>
  args.flags[name] !== undefined ? args.flags[name] : fallback;

/** 取值型参数（路径/文件名）：--file / --spec / --dir / --openapi 后面不跟值会被解析成 true，
 *  直接进 path.resolve 就是 TypeError 崩栈。这类参数缺值属于用法错误，明确报错 exit 2。
 *  返回原始字符串（未提供时 null），由调用方按自己的基准目录 resolve——各脚本的
 *  基准不同（targetDir / FDA_TARGET_DIR），库层统一 resolve 会解析错位置。 */
export function valueFlag(name, example = '') {
  const value = args.flags[name];
  if (value === undefined) return null;
  if (value === true || String(value).trim() === '') {
    console.error(("" + "❌ --" + (name) + " 必须跟值" + (example ? ("" + "，例如 --" + (name) + " " + (example)) : '')));
    process.exit(2);
  }
  return String(value);
}

/** 离线模式：CLI / 环境变量 / 项目配置 */
export const OFFLINE =
  Boolean(args.flags.offline) || process.env.FDA_OFFLINE === '1' || projectConfig.offline === true;
/** 关闭 emoji，适配老版本 Windows 控制台 */
export const NO_EMOJI =
  Boolean(args.flags['no-emoji']) || process.env.FDA_NO_EMOJI === '1' || projectConfig.noEmoji === true;
/** 关闭颜色 */
export const NO_COLOR =
  Boolean(args.flags['no-color']) || Boolean(process.env.NO_COLOR) || projectConfig.noColor === true;

/** 去掉字符串里的 emoji（--no-emoji 时对整段输出生效，不只是图标前缀） */
export function stripEmoji(text) {
  const raw = String(text);
  if (!NO_EMOJI) return raw;
  // emoji 连同紧随的空格一起删；不动行首缩进（note 靠缩进对齐）
  return raw.replace(/[\p{Extended_Pictographic}\uFE0F\u200D]+[ \t]*/gu, '');
}
/** 只输出 JSON：报告与进度全部静默，便于 CI 解析 */
export const JSON_ONLY = Boolean(args.flags['json-only']);
/** --json 与 --json-only 都要求 stdout 只有 JSON：人读日志必须静默，否则无法 JSON.parse */
export const JSON_OUT = JSON_ONLY || Boolean(args.flags.json);

// 记录本进程是否已经输出过 JSON：显式 jsonOut 与 done() 兜底只能有一个生效，
// 否则 stdout 会出现两个 JSON 对象，JSON.parse 直接失败。
let jsonEmitted = false;

/* ------------------------------------------------------------------ *
 * 输出
 * ------------------------------------------------------------------ */
const EMOJI = {
  ok: '✅',
  // 不带尾随空格：模板里已经有一个空格，多一个会让 ⚠️ xxx 匹配不上，也会让输出对齐乱掉
  warn: '⚠️',
  fail: '❌',
  info: 'ℹ️ ',
  arrow: '→',
  bullet: '·',
};
const ASCII = {
  ok: '[OK]',
  warn: '[WARN]',
  fail: '[FAIL]',
  info: '[INFO]',
  arrow: '->',
  bullet: '-',
};
export function icon(name) {
  return (NO_EMOJI ? ASCII : EMOJI)[name] || '';
}

const paint = (code) => (text) =>
  NO_COLOR || !isTTY ? String(text) : ("" + "\u001b" + "[" + (code) + "m" + (text) + "\u001b" + "[0m");

export const c = {
  red: paint(31),
  green: paint(32),
  yellow: paint(33),
  cyan: paint(36),
  gray: paint(90),
  bold: paint(1),
};

/**
 * 统一的检查报告：自带计数、失败清单、退出码。
 * 用法：
 *   const r = report('安全检查');
 *   r.ok('xxx'); r.warn('xxx'); r.fail('xxx'); r.info('xxx');
 *   r.done();
 */
export function report(title) {
  const counts = { pass: 0, warn: 0, fail: 0, info: 0 };
  const failures = [];
  const warns = [];
  // 结构化流水：只要脚本没自己 jsonOut，done() 就用它兜底输出统一 JSON。
  // 这样 --json 才真的“全库通用”，而不是只有 20 个脚本认这个参数。
  const records = [];
  const rec = (level, msg) => records.push({ level, msg });
  const log = (...parts) => {
    if (JSON_OUT) return;
    // --no-emoji 只管图标是不够的：标题/提示里硬编码的 emoji 也要一起剥掉，
    // 否则 CI 日志里仍是“🔍 代码质量扫描”，承诺落空。
    console.log(...parts.map((part) => (typeof part === 'string' ? stripEmoji(part) : part)));
  };
  log(c.bold(title));
  log('='.repeat(64));

  return {
    counts,
    failures,
    warns,
    ok(msg) {
      counts.pass++;
      rec('ok', msg);
      log(("" + (icon('ok')) + " " + (msg)));
    },
    warn(msg) {
      counts.warn++;
      warns.push(msg);
      rec('warn', msg);
      log(("" + (icon('warn')) + " " + (msg)));
    },
    fail(msg) {
      counts.fail++;
      failures.push(msg);
      rec('fail', msg);
      log(("" + (icon('fail')) + " " + (msg)));
    },
    info(msg) {
      counts.info++;
      rec('info', msg);
      log(("" + (icon('info')) + " " + (msg)));
    },
    note(msg) {
      rec('note', String(msg).trim());
      log(("" + "   " + (msg)));
    },
    /** 语义化断言：cond 为真记通过，否则按 level 记 warn/fail（两者共用同一句文案） */
    check(cond, msg, level = 'fail') {
      if (cond) this.ok(msg);
      else if (level === 'warn') this.warn(msg);
      else this.fail(msg);
      return Boolean(cond);
    },
    /** 双向文案断言：通过说“做到了什么”，失败说“缺了什么/有什么问题”。
     *  凡是用 check() 但文案本身是肯定句的，都应该换成这个，否则失败时会打印
     *  “⚠️ 配置了 HEALTHCHECK”这类自我否定的证据。 */
    assert(cond, okMsg, badMsg, level = 'fail') {
      if (cond) this.ok(okMsg);
      else if (level === 'warn') this.warn(badMsg);
      else this.fail(badMsg);
      return Boolean(cond);
    },
    section(msg) {
      log(("" + "\n" + (c.bold(msg))));
    },
    done({ failExit = true, exitWhen = false, toolError = false, extra = [] } = {}) {
      log('\n' + '-'.repeat(64));
      log(
        ("" + (icon('ok')) + " 通过 " + (counts.pass) + "   " + (icon('warn')) + " 建议 " + (counts.warn) + "   " + (icon('fail')) + " 问题 " + (counts.fail)),
      );
      if (failures.length > 0) {
        log('\n必须处理:');
        failures.forEach((f, i) => log(("" + "  " + (i + 1) + ". " + (f))));
      }
      /* 建议项默认不再二次罗列：正文已逐行打印过 "⚠️ 原文"，
       * 这里再编号列一遍是纯重复（实测 git-check 一份输出里 5 条建议出现两次）。
       * 逐行版还带着上下文顺序，比末尾清单更好用。--verbose 想核对时再列。 */
      if (warns.length > 0 && hasFlag('verbose')) {
        log('\n建议改进:');
        warns.slice(0, 10).forEach((w, i) => log(("" + "  " + (i + 1) + ". " + (w))));
        if (warns.length > 10) log(("" + "  ... 另有 " + (warns.length - 10) + " 条"));
      }
      for (const line of extra) log(line);
      // 退出码三态：2=未验证/工具错误（缺服务、缺文件、参数错），优先级高于 1。
      // failExit 只管“有问题才失败”；exitWhen 是调用方明确的强制失败条件（如 --strict）。
      const code = toolError ? 2 : exitWhen || (failExit && counts.fail > 0) ? 1 : 0;
      process.exitCode = code;
      // 兜底 JSON：脚本没显式 jsonOut 时按统一 schema 补一份，保证 --json 全库可用。
      if (JSON_OUT && !jsonEmitted) {
        jsonEmitted = true;
        pendingJson = {
          title,
          ok: code === 0,
          exitCode: code,
          counts: { ...counts },
          failed: [...failures],
          warned: [...warns],
          records,
        };
      }
      return counts.fail === 0 && !exitWhen && !toolError;
    },
  };
}

/* --json 统一出口：全部推迟到进程 exit 事件再输出。
 * 两个原因：
 * 1) 脚本常在 done() 之前就 jsonOut，此时退出码还没算出来，立即打印只能缺 exitCode
 *    （实测 11 个脚本因此没有该字段，CI 读 JSON 无法判断结果）。
 * 2) 有些分支是 r.done(); process.exit(2)，done() 算的码与真正退出码可能不一致
 *    （env-template 曾因此 JSON 说 1、实际退 2）。统一在 exit 事件写，取的就是最终码。
 * 仍然只有“一个 JSON 对象”，业务 schema 的原有字段不受影响。 */
let pendingJson = null;
let pendingPrinted = false;

function flushPendingJson() {
  if (!pendingJson || pendingPrinted) return;
  pendingPrinted = true;
  const code = typeof process.exitCode === 'number' ? process.exitCode : 0;
  const data = pendingJson;
  const payload =
    data && typeof data === 'object' && !Array.isArray(data)
      ? {
          ...data,
          // 退出码是唯一事实源：JSON 里的 ok / exitCode 必须与最终进程结果一致，
          // 否则先 jsonOut({ok:true}) 后 done() 判失败时，CI 读到的却是“成功”。
          ok: code === 0,
          exitCode: code,
        }
      : data;
  // exit 事件里只能用同步写：fs.writeSync 比 console.log 可靠（后者在管道下可能丢字节）
  fs.writeSync(1, ("" + (JSON.stringify(payload, null, 2)) + "\n"));
}

process.on('exit', flushPendingJson);

export function jsonOut(data) {
  if (hasFlag('json') || JSON_ONLY) {
    jsonEmitted = true;
    pendingJson = data;
  }
}

/* ------------------------------------------------------------------ *
 * 文件 IO
 * ------------------------------------------------------------------ */
export function stripBom(text) {
  return typeof text === 'string' && text.charCodeAt(0) === 0xfeff
    ? text.slice(1)
    : text;
}

/** 读取文本，失败返回 null（永不抛异常） */
export function readText(file) {
  try {
    return stripBom(fs.readFileSync(file, 'utf8'));
  } catch {
    return null;
  }
}

/** 异步读取（并行扫描用，Windows 上可显著降低逐个文件的 I/O 等待） */
export async function readTextAsync(file) {
  try {
    return stripBom(await fs.promises.readFile(file, 'utf8'));
  } catch {
    return null;
  }
}

/** 扫描并发度：I/O 密集，默认 16 */
export const IO_CONCURRENCY = Number(process.env.FDA_IO_CONCURRENCY || 16);

/** 读取 JSON，返回 { ok, data, error }，自动去 BOM */
export function readJson(file) {
  const text = readText(file);
  if (text === null) return { ok: false, data: null, error: '文件不存在或不可读' };
  try {
    return { ok: true, data: JSON.parse(text), error: null };
  } catch (e) {
    return { ok: false, data: null, error: ("" + "JSON 解析失败 (" + (e.message) + ")") };
  }
}

export function writeFileIfChanged(file, content) {
  const old = readText(file);
  if (old === content) return false;
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content, 'utf8');
  return true;
}

export function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

export const DEFAULT_SKIP_DIRS = [
  'node_modules',
  '.git',
  '.svn',
  '.hg',
  'dist',
  'build',
  'out',
  '.next',
  '.nuxt',
  '.output',
  '.svelte-kit',
  'coverage',
  'vendor',
  'target',
  '.turbo',
  '.cache',
  '.parcel-cache',
  'miniprogram_npm',
  '.venv',
  'venv',
  '__pycache__',
  '.idea',
];

/**
 * 遍历文件（同步、有上限，避免大仓库扫爆）。
 * @param {string} dir
 * @param {{exts?: string[], includeNames?: string[], skipDirs?: string[], maxFiles?: number, maxSize?: number}} opts
 */
export function walkFiles(dir, opts = {}) {
  const {
    exts = [],
    includeNames = [],
    skipDirs = DEFAULT_SKIP_DIRS,
    maxFiles = 4000,
    maxSize = 1024 * 1024,
  } = opts;
  const found = [];
  const extSet = new Set(exts.map((e) => e.toLowerCase()));
  const nameSet = new Set(includeNames);
  const skipSet = new Set(skipDirs);

  const visit = (current) => {
    if (found.length >= maxFiles) return;
    let entries;
    try {
      entries = fs.readdirSync(current, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (found.length >= maxFiles) return;
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) {
        if (!skipSet.has(entry.name)) visit(full);
        continue;
      }
      if (!entry.isFile()) continue;
      if (nameSet.size > 0 && nameSet.has(entry.name)) {
        found.push(full);
        continue;
      }
      if (extSet.size > 0 && !extSet.has(path.extname(entry.name).toLowerCase())) {
        continue;
      }
      if (entry.name.includes('.min.')) continue;
      try {
        if (fs.statSync(full).size > maxSize) continue;
      } catch {
        continue;
      }
      found.push(full);
    }
  };

  visit(dir);
  return found;
}

/**
 * 异步遍历：目录内 stat 并发执行。
 * Windows 上 stat 单个文件约 0.15ms，同步 1200 个约 180ms，并发后约 16ms。
 */
export async function walkFilesAsync(dir, opts = {}) {
  const {
    exts = [],
    includeNames = [],
    skipDirs = DEFAULT_SKIP_DIRS,
    maxFiles = 4000,
    maxSize = 1024 * 1024,
  } = opts;
  const found = [];
  const extSet = new Set(exts.map((e) => e.toLowerCase()));
  const nameSet = new Set(includeNames);
  const skipSet = new Set(skipDirs);

  const visit = async (current) => {
    if (found.length >= maxFiles) return;
    let entries;
    try {
      entries = await fs.promises.readdir(current, { withFileTypes: true });
    } catch {
      return;
    }
    const subdirs = [];
    const candidates = [];
    for (const entry of entries) {
      if (found.length >= maxFiles) break;
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) {
        if (!skipSet.has(entry.name)) subdirs.push(full);
        continue;
      }
      if (!entry.isFile()) continue;
      if (nameSet.size > 0 && nameSet.has(entry.name)) {
        found.push(full);
        continue;
      }
      if (extSet.size > 0 && !extSet.has(path.extname(entry.name).toLowerCase())) {
        continue;
      }
      if (entry.name.includes('.min.')) continue;
      candidates.push(full);
    }

    const checked = await Promise.all(
      candidates.map(async (file) => {
        try {
          const stat = await fs.promises.stat(file);
          return stat.size <= maxSize ? file : null;
        } catch {
          return null;
        }
      }),
    );
    for (const file of checked) {
      if (!file) continue;
      if (found.length >= maxFiles) return;
      found.push(file);
    }

    for (let i = 0; i < subdirs.length; i += 8) {
      await Promise.all(subdirs.slice(i, i + 8).map((sub) => visit(sub)));
    }
  };

  await visit(dir);
  return found;
}

export function humanSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit++;
  }
  return ("" + (value.toFixed(value >= 10 || unit === 0 ? 0 : 1)) + " " + (units[unit]));
}

/** 统计依赖目录体积（带文件预算，避免在超大 node_modules 里卡住） */
export function dependencySizes(dir, deps, { budget = 200000 } = {}) {
  const result = [];
  let remaining = budget;
  for (const dep of Object.keys(deps)) {
    if (remaining <= 0) break;
    const depDir = path.join(dir, 'node_modules', dep);
    if (!fs.existsSync(depDir)) continue;
    const { bytes, files } = dirSize(depDir, { maxFiles: Math.min(remaining, 30000) });
    remaining -= files;
    result.push({ dep, bytes, files });
  }
  return result.sort((a, b) => b.bytes - a.bytes);
}

/**
 * 零依赖 YAML 子集解析：缩进映射/序列、引号、布尔/数字、行内数组/对象。
 * 目标是覆盖 OpenAPI YAML 这类结构化配置，不追求完整 YAML 规范（锚点/多文档不支持）。
 */
export function parseYaml(text) {
  const lines = stripBom(String(text)).split(/\r?\n/);
  const root = {};
  const stack = [{ indent: -1, value: root }];

  const stripComment = (line) => {
    let quote = null;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quote) {
        if (ch === quote && line[i - 1] !== '\\') quote = null;
        continue;
      }
      if (ch === '"' || ch === "'") {
        quote = ch;
        continue;
      }
      if (ch === '#' && (i === 0 || /\s/.test(line[i - 1]))) return line.slice(0, i);
    }
    return line;
  };

  const findColon = (line) => {
    let quote = null;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quote) {
        if (ch === quote && line[i - 1] !== '\\') quote = null;
        continue;
      }
      if (ch === '"' || ch === "'") {
        quote = ch;
        continue;
      }
      if (ch === ':' && (i + 1 === line.length || /\s/.test(line[i + 1]))) return i;
    }
    return -1;
  };

  const scalar = (raw) => {
    const value = String(raw).trim();
    if (value === '' || value === 'null' || value === '~') return null;
    if (value === 'true') return true;
    if (value === 'false') return false;
    if (/^-?\d+$/.test(value)) return Number(value);
    if (value.startsWith('"')) {
      try {
        return JSON.parse(value);
      } catch {
        return value.slice(1, -1);
      }
    }
    if (value.startsWith("'")) return value.slice(1, -1).replace(/''/g, "'");
    if (value.startsWith('{') || value.startsWith('[')) {
      try {
        return JSON.parse(value);
      } catch {
        if (value.startsWith('[')) {
          return value
            .slice(1, -1)
            .split(',')
            .map((item) => scalar(item))
            .filter((item) => item !== null);
        }
        return value;
      }
    }
    return value;
  };

  const nextMeaningful = (from) => {
    for (let i = from; i < lines.length; i++) {
      const candidate = stripComment(lines[i].trim());
      if (candidate.trim()) return { indent: lines[i].match(/^ */)[0].length, text: candidate.trim() };
    }
    return null;
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim() || line.trim().startsWith('#')) continue;
    const indent = line.match(/^ */)[0].length;
    const content = stripComment(line.slice(indent)).trim();
    if (!content) continue;

    while (stack.length > 1 && indent <= stack[stack.length - 1].indent) stack.pop();
    const parent = stack[stack.length - 1].value;

    const isSequence = content === '-' || content.startsWith('- ');
    if (isSequence) {
      if (!Array.isArray(parent)) continue;
      const rest = content === '-' ? '' : content.slice(2).trim();
      if (!rest) {
        const upcoming = nextMeaningful(i + 1);
        const child = upcoming && upcoming.indent > indent
          ? upcoming.text.startsWith('- ') ? [] : {}
          : null;
        parent.push(child);
        if (child && typeof child === 'object') stack.push({ indent, value: child });
        continue;
      }
      const colon = findColon(rest);
      if (colon > 0) {
        const key = scalar(rest.slice(0, colon));
        const raw = rest.slice(colon + 1);
        const item = {};
        parent.push(item);
        if (raw.trim() === '') {
          const upcoming = nextMeaningful(i + 1);
          const child = upcoming && upcoming.indent > indent + 1
            ? upcoming.text.startsWith('- ') ? [] : {}
            : null;
          item[key] = child;
          if (child && typeof child === 'object') stack.push({ indent: indent + 1, value: child });
        } else {
          item[key] = scalar(raw);
        }
        // 序列里的映射项：后续同层键（缩进更深）都归入这个对象
        stack.push({ indent, value: item });
      } else {
        parent.push(scalar(rest));
      }
      continue;
    }

    const colon = findColon(content);
    if (colon < 0) continue;
    const key = scalar(content.slice(0, colon));
    const raw = content.slice(colon + 1);
    if (raw.trim() === '') {
      const upcoming = nextMeaningful(i + 1);
      const child = upcoming && upcoming.indent > indent
        ? upcoming.text.startsWith('- ') ? [] : {}
        : null;
      parent[key] = child;
      if (child && typeof child === 'object') stack.push({ indent, value: child });
    } else {
      parent[key] = scalar(raw);
    }
  }

  return root;
}

/** 读取 JSON 或 YAML 结构化文件，返回 { ok, data, error, format } */
export function readStructured(file) {
  const text = readText(file);
  if (text === null) return { ok: false, data: null, error: '文件不存在或不可读', format: null };
  const yaml = /\.ya?ml$/i.test(file);
  try {
    return { ok: true, data: yaml ? parseYaml(text) : JSON.parse(text), error: null, format: yaml ? 'yaml' : 'json' };
  } catch (error) {
    return { ok: false, data: null, error: ("" + "解析失败 (" + (error.message) + ")"), format: yaml ? 'yaml' : 'json' };
  }
}

/** 按内容自动识别 JSON/YAML（用于对比 git 里旧版本契约） */
export function parseSpecText(text) {
  const value = stripBom(String(text));
  try {
    return JSON.parse(value);
  } catch {
    return parseYaml(value);
  }
}

export function dirSize(dir, { maxFiles = 200000 } = {}) {
  let total = 0;
  let files = 0;
  const visit = (current) => {
    if (files >= maxFiles) return;
    let entries;
    try {
      entries = fs.readdirSync(current, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) visit(full);
      else if (entry.isFile()) {
        try {
          total += fs.statSync(full).size;
          files++;
        } catch {
          /* ignore */
        }
      }
    }
  };
  visit(dir);
  return { bytes: total, files };
}

/* ------------------------------------------------------------------ *
 * 子进程：直接可执行文件 + shell 命令（跨平台）
 * ------------------------------------------------------------------ */
function spawnOptions(opts) {
  // cleanEnv=true：子进程只用 opts.env 给出的最小白名单环境，不合并 process.env
  // （依赖审计子进程必须如此，不能把父进程的 Token/云密钥带进去）。
  const env = opts.cleanEnv ? { ...(opts.env || {}) } : { ...process.env, ...(opts.env || {}) };
  return {
    cwd: opts.cwd || process.cwd(),
    encoding: 'utf8',
    timeout: opts.timeout ?? 60_000,
    maxBuffer: 20 * 1024 * 1024,
    windowsHide: true,
    env,
    input: opts.input,
  };
}

function normalizeResult(result) {
  const err = result.error;
  return {
    ok: !err && result.status === 0,
    status: result.status,
    stdout: result.stdout || '',
    stderr: result.stderr || '',
    error: err ? err.message : null,
    timedOut: Boolean(err && err.code === 'ETIMEDOUT'),
  };
}

/** 执行可执行文件（git / node / docker / lsof…），参数数组，不经 shell */
export function run(exe, list = [], opts = {}) {
  // 裸命令名一律先按可信 PATH 解析（跳过目标项目目录），防 Windows 下仓库内同名
  // 可执行文件遮蔽 git/node/npm 并以当前账户权限执行（AIG 复审实锤项）。
  let cmd = exe;
  if (typeof exe === 'string' && !/[\\/]/.test(exe) && !exe.includes(':')) {
    const safe = findOnPathTrusted(exe, opts.cwd || process.cwd());
    if (safe) cmd = safe;
    else if (exe === 'git') {
      return normalizeResult({ status: 127, error: new Error('可信 PATH 中找不到 git（拒绝执行仓库内同名可执行文件）'), stdout: '', stderr: '' });
    }
  }
  return normalizeResult(spawnSync(cmd, list, spawnOptions(opts)));
}

/** 执行 shell 命令字符串（npm run xxx 这类必须在 shell 里跑的） */
export function runShell(command, opts = {}) {
  return normalizeResult(
    spawnSync(command, { ...spawnOptions(opts), shell: true }),
  );
}

/**
 * 在 PATH 中查找可执行文件，跳过目标项目目录（防「仓库本地可执行文件遮蔽」：
 * Windows cmd 解析裸命令名时会先搜当前目录，项目里放个 npm.cmd 就能冒充真 npm）。
 * 返回绝对路径；找不到返回 null。调用方应直接用绝对路径 + 参数数组执行，尽量不要 shell。
 */
export function findOnPathTrusted(name, projectDir) {
  const pathVar = process.env.PATH || process.env.Path || '';
  const dirs = pathVar.split(path.delimiter).filter(Boolean);
  const exts = isWin ? ['.cmd', '.exe', '.bat', ''] : [''];
  let projReal = null;
  try { projReal = fs.realpathSync(path.resolve(projectDir || '.')); } catch { projReal = path.resolve(projectDir || '.'); }
  const inside = (f) => {
    try {
      const real = fs.realpathSync(f);
      const rel = path.relative(projReal, real);
      return !rel.startsWith('..') && !path.isAbsolute(rel);
    } catch { return false; }
  };
  for (const d of dirs) {
    for (const ext of exts) {
      const f = path.join(d, name + ext);
      try {
        if (!fs.existsSync(f) || !fs.statSync(f).isFile() || inside(f)) continue;
        if (!isWin) fs.accessSync(f, fs.constants.X_OK); // POSIX 还须可执行
        return f;
      } catch { /* ignore */ }
    }
  }
  return null;
}

/**
 * 执行包管理器：先解析可信绝对路径（跳过项目目录内同名脚本），参数数组执行，不经 shell 字符串拼接。
 * 项目内放一个 npm.cmd / npm 伪装真包管理器不再可能被调用。
 */
export function runPm(pm, args = [], opts = {}) {
  const dir = opts.cwd || process.cwd();
  const exe = findOnPathTrusted(pm, dir);
  if (!exe) {
    return {
      ok: false, status: null, stdout: '', stderr: '', timedOut: false,
      error: '找不到可信的 ' + pm + ' 可执行文件（PATH 中不存在，或只存在于项目目录内已忽略）',
    };
  }
  const bad = args.find((a) => /[\s"'&|<>^`$%;()]/.test(String(a)));
  if (bad !== undefined) {
    return {
      ok: false, status: null, stdout: '', stderr: '', timedOut: false,
      error: '拒绝含空白或 shell 元字符的参数: ' + String(bad),
    };
  }
  if (isWin && /\.(cmd|bat)$/i.test(exe)) {
    return runShell(('"' + exe + '" ' + args.join(' ')).trim(), opts);
  }
  return run(exe, args, opts);
}

/** 命令是否存在，跨平台（按 PATH 查找并跳过项目目录内的同名文件） */
export function hasCommand(name) {
  return findOnPathTrusted(name, process.cwd()) !== null;
}

export function detectPackageManager(dir = process.cwd()) {
  const has = (file) => fs.existsSync(path.join(dir, file));
  if (has('pnpm-lock.yaml')) return 'pnpm';
  if (has('yarn.lock')) return 'yarn';
  if (has('bun.lockb') || has('bun.lock')) return 'bun';
  if (has('package-lock.json')) return 'npm';
  return 'npm';
}

export function detectProject(dir = process.cwd()) {
  const p = (file) => path.join(dir, file);
  const info = {
    dir,
    name: path.basename(dir),
    type: null,
    pkg: null,
    scripts: {},
    pm: 'npm',
    errors: [],
  };

  if (fs.existsSync(p('package.json'))) {
    info.type = 'node';
    const parsed = readJson(p('package.json'));
    if (parsed.ok) {
      info.pkg = parsed.data;
      info.scripts = parsed.data.scripts || {};
      info.name = parsed.data.name || info.name;
    } else {
      info.errors.push(("" + "package.json " + (parsed.error)));
    }
    info.pm = detectPackageManager(dir);
  } else if (
    fs.existsSync(p('pyproject.toml')) ||
    fs.existsSync(p('requirements.txt'))
  ) {
    info.type = 'python';
    info.pm = 'pip';
  } else if (fs.existsSync(p('go.mod'))) {
    info.type = 'go';
    info.pm = 'go';
  } else if (fs.existsSync(p('Cargo.toml'))) {
    info.type = 'rust';
    info.pm = 'cargo';
  } else if (fs.existsSync(p('pom.xml'))) {
    info.type = 'java';
    info.pm = 'maven';
  } else if (fs.existsSync(p('build.gradle')) || fs.existsSync(p('build.gradle.kts'))) {
    info.type = 'java';
    info.pm = 'gradle';
  }

  if (fs.existsSync(p('project.config.json'))) info.miniapp = true;
  return info;
}

/** 运行 package.json 脚本（自动识别包管理器，验证脚本名） */
export function runScript(info, script, opts = {}) {
  if (!/^[\w:.-]+$/.test(script)) {
    return { ok: false, status: null, stdout: '', stderr: '', error: ("" + "非法脚本名: " + (script)) };
  }
  return runPm(info.pm, ['run', script], opts);
}

/* ------------------------------------------------------------------ *
 * 依赖审计兜底层：锁文件解析 + OSV
 *
 * 存在的理由：audit 命令有两个隐含前提——「本机装了那个包管理器」和
 * 「registry 实现了审计端点」。这两个前提在国内开发机上经常不成立：
 * 实测 11 个真实仓库，3 个项目因此永远停在「未验证」（yarn 未装、
 * bun 未装、pnpm 走 npmmirror）。结论不该由本机装了什么工具决定。
 * ------------------------------------------------------------------ */
export const OFFICIAL_REGISTRY = 'https://registry.npmjs.org';

/** 去掉 JSONC 的行注释与尾逗号（bun.lock 是 JSONC，不是严格 JSON） */
function stripJsonc(text) {
  return text.replace(/^\s*\/\/.*$/gm, '').replace(/,(\s*[}\]])/g, '$1');
}

/** 解析 audit 输出，统一成 { data } 或 { error } */
function parseAuditOutput(pm, text) {
  if (pm === 'yarn') {
    // yarn 1 的 --json 是逐行 NDJSON，不是单个对象：取 auditSummary 那一行
    for (const line of text.split('\n')) {
      const t = line.trim();
      if (!t.startsWith('{')) continue;
      try {
        const obj = JSON.parse(t);
        if (obj.type === 'auditSummary' && obj.data && obj.data.vulnerabilities) {
          return { data: { metadata: { vulnerabilities: obj.data.vulnerabilities } } };
        }
      } catch {
        /* 非 JSON 行跳过 */
      }
    }
    return { error: 'yarn audit 未返回审计摘要（可能无网络）' };
  }
  let data;
  try {
    data = JSON.parse(text.slice(text.indexOf('{')));
  } catch {
    try {
      data = JSON.parse(text.slice(text.lastIndexOf('{')));
    } catch {
      return { error: ("" + (pm) + " audit 返回的不是 JSON（可能无网络）") };
    }
  }
  if (data && data.error) {
    const code = data.error.code || '';
    const msg = data.error.message || data.error.summary || data.error.detail || '';
    return { error: [code, msg].filter(Boolean).join(': ') || ("" + (pm) + " audit 返回错误") };
  }
  return { data };
}

/** 镜像源没实现审计端点（换官方源可救），须与「网络不通」区分 */
export function isAuditEndpointMissing(message) {
  const t = String(message || '');
  if (/ENOTFOUND|EAI_AGAIN|ETIMEDOUT|ECONNREFUSED|ECONNRESET|socket hang up|network error/i.test(t)) return false;
  return /ENDPOINT_NOT_EXISTS|AUDIT_ENDPOINT|advisories\/bulk|doesn'?t exist|does not exist|not (?:been )?implemented|unsupported/i.test(
    t,
  );
}

/** 从锁文件解析出 [{name, version}]；解析不出返回 null（宁可说未验证，不猜） */
export function readLockPackages(dir, pm) {
  const p = (f) => path.join(dir, f);
  const okVer = (v) => /^\d+\.\d+/.test(v);
  try {
    if (pm === 'npm') {
      /* package-lock.json / npm-shrinkwrap.json 是严格 JSON，好解析，但结构有三代：
       *   v1  → "dependencies": { name: { version, dependencies: {...} } }（可嵌套）
       *   v2/v3 → "packages": { "node_modules/name": { version } }（含嵌套路径）
       * 两种都读，v2/v3 优先（信息更全）。包名从路径尾部的 node_modules/ 之后取，
       * scoped 包（node_modules/@scope/name）也适用；根条目 "" 与 workspace 目录条目
       * 没有 version，直接跳过。 */
      const file = ['package-lock.json', 'npm-shrinkwrap.json'].map(p).find((f) => fs.existsSync(f));
      if (!file) return null;
      const json = JSON.parse(fs.readFileSync(file, 'utf8'));
      const out = [];
      const seen = new Set();
      const push = (name, version) => {
        if (!name || !okVer(version)) return;
        const key = ("" + (name) + "@" + (version));
        if (seen.has(key)) return;
        seen.add(key);
        out.push({ name, version });
      };
      if (json.packages && typeof json.packages === 'object') {
        for (const [key, val] of Object.entries(json.packages)) {
          if (!key || !val || typeof val !== 'object') continue;
          const cut = key.lastIndexOf('node_modules/');
          const name = val.name || (cut >= 0 ? key.slice(cut + 'node_modules/'.length) : '');
          push(name, val.version);
        }
      } else if (json.dependencies && typeof json.dependencies === 'object') {
        const walk = (deps) => {
          for (const [name, val] of Object.entries(deps || {})) {
            if (!val || typeof val !== 'object') continue;
            push(name, val.version);
            if (val.dependencies) walk(val.dependencies);
          }
        };
        walk(json.dependencies);
      }
      return out.length >= 1 ? out : null;
    }
    if (pm === 'pnpm') {
      /* pnpm-lock.yaml 不是 JSON，只能按行解析。只认 packages: 段里缩进最浅的
       * 块头，其余全部忽略：
       *   v9  →  "name@1.2.3(peer@x)(peer@y)":   （带引号、带 peer 后缀）
       *   v6  →  /name@1.2.3:                    （前导斜杠）
       *   v5  →  name@1.2.3:                     （裸）
       * peer 后缀要切掉，否则版本号变成 "1.2.3(react@19…)"，OSV 查不到。
       * importers/snapshots 段同样是 key: value 结构，靠「只认 packages 段」排除。 */
      const out = [];
      const seen = new Set();
      let inPackages = false;
      let baseIndent = null;
      for (const raw of fs.readFileSync(p('pnpm-lock.yaml'), 'utf8').split('\n')) {
        const line = raw.replace(/\r$/, '');
        if (!line.trim() || line.trimStart().startsWith('#')) continue;
        const indent = line.length - line.trimStart().length;
        if (indent === 0) {
          inPackages = line.trimEnd() === 'packages:';
          baseIndent = null;
          continue;
        }
        if (!inPackages) continue;
        if (baseIndent === null) baseIndent = indent;
        if (indent !== baseIndent) continue;
        const t = line.trim();
        if (!t.endsWith(':')) continue;
        let key = t.slice(0, -1).trim().replace(/^["']|["']$/g, '').replace(/^\//, '');
        const paren = key.indexOf('(');
        if (paren > 0) key = key.slice(0, paren);
        const at = key.startsWith('@') ? key.indexOf('@', 1) : key.indexOf('@');
        if (at <= 0) continue;
        const name = key.slice(0, at);
        const version = key.slice(at + 1);
        if (!okVer(version)) continue;
        const dedup = ("" + (name) + "@" + (version));
        if (seen.has(dedup)) continue;
        seen.add(dedup);
        out.push({ name, version });
      }
      return out.length >= 1 ? out : null;
    }
    if (pm === 'bun') {
      const file = ['bun.lock', 'bun.lockb'].map(p).find((f) => fs.existsSync(f));
      if (!file || file.endsWith('.lockb')) return null; // 二进制锁文件不硬解
      const json = JSON.parse(stripJsonc(fs.readFileSync(file, 'utf8')));
      const out = [];
      const seen = new Set();
      /* bun.lock 的键不能当包名用：同一个包多版本共存时，bun 把嵌套版本记成
       * "父包/包名"（实测 "send/ms": ["ms@2.1.3", …]，而顶层另有 "ms": ["ms@2.0.0", …]）。
       * 用键名去匹配 "<键名>@" 前缀，对 "send/ms" 永远匹配不上，这个版本就被吞了。
       * 真实包名与版本只认 val[0]（"name@version"，可能带 peer 后缀）。 */
      for (const [, val] of Object.entries(json.packages || {})) {
        if (!Array.isArray(val)) continue;
        const head = val.find((x) => typeof x === 'string' && x.includes('@'));
        if (!head) continue;
        const at = head.startsWith('@') ? head.indexOf('@', 1) : head.indexOf('@');
        if (at <= 0) continue;
        const name = head.slice(0, at);
        const version = head.slice(at + 1).split('(')[0];
        if (!okVer(version)) continue;
        const dedup = ("" + (name) + "@" + (version));
        if (seen.has(dedup)) continue;
        seen.add(dedup);
        out.push({ name, version });
      }
      return out.length >= 1 ? out : null;
    }
    if (pm === 'yarn') {
      /* 按块解析（berry 与 v1 通用）：块头可能有多个 selector 逗号合并，
       * 只从块头取包名，版本取块内的 version 行，避免把 range 当成版本。
       *
       * 唯一键必须是 name@version 而不是 name：同一个包多版本共存是常态
       * （实测 express 带 debug@2.6.9，顶层又装 debug@4.4.3，锁文件里就是两个
       * 独立块）。按 name 去重会把后者丢掉，OSV 就少查一个版本 = 漏报漏洞。
       * 而多 selector 指向同一版本（"pkg@^1", "pkg@^1.2" 合并块）仍需去重，
       * 所以按 name@version 判重正好兼顾两头。 */
      const seen = new Set();
      const out = [];
      let pending = null;
      for (const raw of fs.readFileSync(p('yarn.lock'), 'utf8').split('\n')) {
        const line = raw.replace(/\r$/, '');
        if (!line.trim() || line.trimStart().startsWith('#')) continue;
        const indented = /^\s/.test(line);
        if (!indented && line.trimEnd().endsWith(':')) {
          const names = line
            .trimEnd()
            .slice(0, -1)
            .split(',')
            .map((token) => {
              const s = token.trim().replace(/^"|"$/g, '');
              const at = s.startsWith('@') ? s.indexOf('@', 1) : s.indexOf('@');
              return at > 0 ? s.slice(0, at) : null;
            })
            .filter(Boolean);
          pending = names.length ? names : null;
          continue;
        }
        if (pending && indented) {
          const m = line.match(/^\s+version:?\s+"?([^"\s]+)"?/);
          if (m) {
            const v = m[1];
            if (okVer(v)) {
              for (const n of pending) {
                const key = ("" + (n) + "@" + (v));
                if (seen.has(key)) continue;
                seen.add(key);
                out.push({ name: n, version: v });
              }
            }
            pending = null;
          }
        }
      }
      return out.length >= 1 ? out : null;
    }
    if (pm === 'pypi') {
      /* Python 只查「精确锁定版本」：requirements.txt 的 name==1.2.3 与 poetry.lock 的
       * [[package]] 块；>= / ~= / ^ 版本范围不猜具体版本，避免把没装的版本报成有漏洞。 */
      const out = [];
      const seen = new Set();
      const pushPy = (rawName, rawVer) => {
        const name = String(rawName || '').trim().toLowerCase().replace(/[-_.]+/g, '-');
        const version = String(rawVer || '').trim();
        if (!name || !/^\d/.test(version) || version.includes('*')) return;
        const key = ("" + (name) + "@" + (version));
        if (seen.has(key)) return;
        seen.add(key);
        out.push({ name, version });
      };
      if (fs.existsSync(p('poetry.lock'))) {
        const blocks = fs.readFileSync(p('poetry.lock'), 'utf8').split(/^\[\[package\]\]\s*$/m).slice(1);
        for (const block of blocks) {
          const name = block.match(/^name\s*=\s*["']([^"']+)["']/m);
          const version = block.match(/^version\s*=\s*["']([^"']+)["']/m);
          if (name && version) pushPy(name[1], version[1]);
        }
      }
      if (fs.existsSync(p('requirements.txt'))) {
        for (const raw of fs.readFileSync(p('requirements.txt'), 'utf8').split('\n')) {
          const line = raw.replace(/#.*$/, '').split(';')[0].trim();
          if (!line || line.startsWith('-')) continue;
          const m = line.match(/^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*==\s*([^,\s]+)$/);
          if (m) pushPy(m[1], m[2]);
        }
      }
      return out.length >= 1 ? out : null;
    }
    if (pm === 'go') {
      if (!fs.existsSync(p('go.mod'))) return null;
      const out = [];
      const seen = new Set();
      const pushGo = (mod, rawVer) => {
        const name = String(mod || '').trim();
        const version = String(rawVer || '').trim().replace(/^v/, '');
        if (!name || !/^\d/.test(version)) return;
        const key = ("" + (name) + "@" + (version));
        if (seen.has(key)) return;
        seen.add(key);
        out.push({ name, version });
      };
      let inRequire = false;
      for (const raw of fs.readFileSync(p('go.mod'), 'utf8').split('\n')) {
        const line = raw.replace(/\/\/.*$/, '').trim();
        if (!line) continue;
        if (/^require\s*\($/.test(line)) {
          inRequire = true;
          continue;
        }
        if (inRequire && line === ')') {
          inRequire = false;
          continue;
        }
        if (inRequire) {
          const m = line.match(/^([A-Za-z0-9._~/-]+)\s+(v\S+)$/);
          if (m) pushGo(m[1], m[2]);
        } else if (/^require\s+/.test(line)) {
          const m = line.replace(/^require\s+/, '').match(/^([A-Za-z0-9._~/-]+)\s+(v\S+)$/);
          if (m) pushGo(m[1], m[2]);
        }
      }
      return out.length >= 1 ? out : null;
    }
  } catch {
    return null;
  }
  return null;
}

/** 子进程里跑 OSV：querybatch 取 id，再并发取严重度（带 7 天磁盘缓存） */
const OSV_CLIENT = [
  "",
  "const fs = require('fs');",
  "const path = require('path');",
  "const os = require('os');",
  "const CACHE = { dir: null };",
  "const TTL = 7 * 24 * 3600 * 1000;",
  "const RANK = { critical: 5, high: 4, moderate: 3, low: 2, unknown: 1 };",
  "",
  "function safeCacheDir() {",
  "  const d = CACHE.dir;",
  "  if (!d) return null;",
  "  try {",
  "    fs.mkdirSync(d, { recursive: true, mode: 0o700 });",
  "    const st = fs.lstatSync(d);",
  "    if (!st.isDirectory() || st.isSymbolicLink()) return null;",
  "    if (typeof process.getuid === 'function') {",
  "      if (st.uid !== process.getuid()) return null;",
  "      if ((st.mode & 0o077) !== 0) {",
  "        try { fs.chmodSync(d, 0o700); } catch { return null; }",
  "        if ((fs.lstatSync(d).mode & 0o077) !== 0) return null;",
  "      }",
  "    }",
  "    return d;",
  "  } catch { return null; }",
  "}",
  "",
  "function sevOf(v) {",
  "  if (!v) return 'unknown';",
  "  const db = v.database_specific || {};",
  "  const s = String(db.severity || '').toLowerCase();",
  "  if (['critical', 'high', 'moderate', 'low'].includes(s)) return s;",
  "  const first = (v.severity || [])[0];",
  "  const raw = first && String(first.score || '').trim();",
  "  if (raw && /^[0-9]+(\\.[0-9]+)?$/.test(raw)) {",
  "    const n = Number(raw);",
  "    return n >= 9 ? 'critical' : n >= 7 ? 'high' : n >= 4 ? 'moderate' : 'low';",
  "  }",
  "  return 'unknown';",
  "}",
  "",
  "async function detail(id) {",
  "  const dir = safeCacheDir();",
  "  const safeId = String(id).replace(/[^A-Za-z0-9._-]/g, '_');",
  "  const f = dir ? path.join(dir, safeId + '.json') : null;",
  "  if (f) {",
  "    try {",
  "      const st = fs.lstatSync(f);",
  "      const own = typeof process.getuid !== 'function' || st.uid === process.getuid();",
  "      if (st.isFile() && !st.isSymbolicLink() && own && st.size < 4096 && Date.now() - st.mtimeMs < TTL) {",
  "        const v = JSON.parse(fs.readFileSync(f, 'utf8')).severity;",
  "        if (['critical', 'high', 'moderate', 'low', 'unknown'].includes(v)) return v;",
  "      }",
  "    } catch {}",
  "  }",
  "  let severity = 'unknown';",
  "  try {",
  "    const r = await fetch('https://api.osv.dev/v1/vulns/' + encodeURIComponent(id));",
  "    if (r.ok) severity = sevOf(await r.json());",
  "  } catch {}",
  "  if (f) {",
  "    try {",
  "      const tmp = f + '.' + process.pid + '.' + Math.random().toString(36).slice(2) + '.tmp';",
  "      fs.writeFileSync(tmp, JSON.stringify({ severity }), { encoding: 'utf8', mode: 0o600 });",
  "      fs.renameSync(tmp, f);",
  "    } catch {}",
  "  }",
  "  return severity;",
  "}",
  "",
  "async function run(input) {",
  "  CACHE.dir = input.cacheDir || null;",
  "  const pkgs = input.packages;",
  "  const deadline = Date.now() + input.budget;",
  "  const batches = [];",
  "  for (let i = 0; i < pkgs.length; i += 200) batches.push(pkgs.slice(i, i + 200));",
  "  const affected = new Map();",
  "  /* 分批并发（4 路）：1110 个包分 6 批，串行要 8s，并发后约 2s。",
  "   * 不再往上加并发，OSV 是公共服务，没必要为了几百毫秒去压它。 */",
  "  let nextBatch = 0;",
  "  await Promise.all(",
  "    Array.from({ length: 4 }, async () => {",
  "      while (nextBatch < batches.length) {",
  "        const batch = batches[nextBatch++];",
  "        const r = await fetch('https://api.osv.dev/v1/querybatch', {",
  "          method: 'POST',",
  "          headers: { 'content-type': 'application/json' },",
  "          body: JSON.stringify({",
  "            queries: batch.map((p) => ({ package: { name: p.name, ecosystem: input.ecosystem || 'npm' }, version: p.version })),",
  "          }),",
  "        });",
  "        if (!r.ok) throw new Error('OSV querybatch HTTP ' + r.status);",
  "        const j = await r.json();",
  "        (j.results || []).forEach((res, idx) => {",
  "          for (const v of res.vulns || []) {",
  "            if (!affected.has(v.id)) affected.set(v.id, []);",
  "            affected.get(v.id).push(batch[idx].name + '@' + batch[idx].version);",
  "          }",
  "        });",
  "        if (Date.now() > deadline) throw new Error('OSV 查询超出时间预算');",
  "      }",
  "    }),",
  "  );",
  "  const ids = [...affected.keys()];",
  "  const sev = {};",
  "  let cursor = 0;",
  "  await Promise.all(Array.from({ length: 24 }, async () => {",
  "    while (cursor < ids.length) {",
  "      const id = ids[cursor++];",
  "      sev[id] = await detail(id);",
  "    }",
  "  }));",
  "  // 按「受影响包」计数并取最严重级别——与 npm audit 的 metadata.vulnerabilities 同口径",
  "  // （实测同一项目 npm 报 10、此处报 10，分级仅 1 条不同）",
  "  const pkgWorst = new Map();",
  "  for (const [id, list] of affected) {",
  "    for (const p of list) {",
  "      const s = sev[id] || 'unknown';",
  "      if (RANK[s] > RANK[pkgWorst.get(p) || 'unknown']) pkgWorst.set(p, s);",
  "    }",
  "  }",
  "  const counts = { critical: 0, high: 0, moderate: 0, low: 0, unknown: 0, total: 0 };",
  "  for (const s of pkgWorst.values()) counts[s]++;",
  "  counts.total = counts.critical + counts.high + counts.moderate + counts.low + counts.unknown;",
  "  return { counts, packages: pkgs.length, advisories: ids.length, affected: pkgWorst.size };",
  "}",
  "",
  "const chunks = [];",
  "process.stdin.on('data', (c) => chunks.push(c));",
  "process.stdin.on('end', () => {",
  "  let input;",
  "  try {",
  "    input = JSON.parse(Buffer.concat(chunks).toString('utf8'));",
  "  } catch (e) {",
  "    process.stdout.write(JSON.stringify({ error: '输入解析失败: ' + e.message }));",
  "    return;",
  "  }",
  "  run(input)",
  "    .then((r) => process.stdout.write(JSON.stringify(r)))",
  "    .catch((e) => process.stdout.write(JSON.stringify({ error: e.message })));",
  "});",
  ""
].join('\n');

// 依赖审计子进程只拿最小运行环境（白名单）：不继承任何注册表 Token、云密钥、代理凭据。
// 扫描器 finding：依赖审计不应继承用户的全部凭据与文件访问能力。
const AUDIT_ENV_ALLOW = [
  'PATH', 'HOME', 'USERPROFILE', 'SystemRoot', 'ComSpec', 'SYSTEMDRIVE',
  'TEMP', 'TMP', 'APPDATA', 'LOCALAPPDATA', 'PATHEXT', 'LANG', 'LC_ALL', 'TERM',
];
function auditEnv(extra = {}) {
  const out = {};
  for (const k of AUDIT_ENV_ALLOW) {
    if (process.env[k] !== undefined) out[k] = process.env[k];
  }
  return { ...out, ...extra };
}

// 每种包管理器用字面量命令（不从仓库内容拼命令）；npm 加 --ignore-scripts 不执行任何生命周期脚本。
// yarn 不在此表：yarn 项目的 .yarnrc.yml yarnPath / corepack 会执行仓库里指定的二进制，
// 只读审计不跑它，改走锁文件解析 + OSV（见 auditDependencies 的 yarn 分支）。
/* registry 必须在首轮命令上就固定为官方源：只在「端点不存在」时才换源会让首轮请求
 * 打到项目/用户 .npmrc 或镜像配置的第三方 registry，与声明的联网范围不一致（TP4）。 */
const AUDIT_CMDS = {
  npm: ["audit", "--json", "--ignore-scripts", "--registry=" + OFFICIAL_REGISTRY],
  pnpm: ["audit", "--json", "--registry=" + OFFICIAL_REGISTRY],
  bun: ["audit", "--json", "--registry=" + OFFICIAL_REGISTRY],
};

// 执行包管理器审计：先解析出可信绝对路径（跳过项目目录内的同名脚本，防本地可执行遮蔽），
// 再用绝对路径执行；非 Windows 用 spawn（不经 shell），Windows 的 .cmd 包装器用带引号绝对路径经 cmd 执行。
function runAuditCommand(pm, pmExe, dir, timeout) {
  const args = AUDIT_CMDS[pm];
  const opts = { cwd: dir, timeout, env: auditEnv(), cleanEnv: true };
  if (isWin && /\.(cmd|bat)$/i.test(pmExe)) {
    return runShell('"' + pmExe + '" ' + args.join(' '), opts);
  }
  return run(pmExe, args, opts);
}

// 私有缓存目录：只接受属主自己、非符号链接、group/other 无权限的目录（POSIX）。
// 不再用 os.tmpdir() 下的共享目录名——多用户机器上别人可以先建同名目录/文件伪造缓存。
function privateCacheDir(dir) {
  try {
    fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
    const st = fs.lstatSync(dir);
    if (!st.isDirectory() || st.isSymbolicLink()) return null;
    if (typeof process.getuid === 'function') {
      if (st.uid !== process.getuid()) return null;
      if ((st.mode & 0o077) !== 0) {
        try { fs.chmodSync(dir, 0o700); } catch { return null; }
        if ((fs.lstatSync(dir).mode & 0o077) !== 0) return null;
      }
    }
    return dir;
  } catch {
    return null;
  }
}
const OSV_CACHE_BASE = process.env.FDA_OSV_CACHE || path.join(os.homedir(), '.cache', 'fda-osv');

function osvAudit(dir, pm, timeout) {
  if (OFFLINE) return { ok: false, reason: '离线模式' };
  const ecosystem = pm === 'pypi' ? 'PyPI' : pm === 'go' ? 'Go' : 'npm';
  const packages = readLockPackages(dir, pm);
  if (!packages) {
    const reason =
      pm === 'pypi'
        ? '未解析出精确锁定版本（requirements.txt 需用 == 锁定，或提供 poetry.lock）'
        : ("" + (pm) + " 锁文件/清单解析不出依赖清单");
    return { ok: false, reason };
  }
  const budget = Math.min(timeout, 120_000);
  const res = spawnSync(process.execPath, ['-e', OSV_CLIENT], {
    input: JSON.stringify({ packages, ecosystem, budget, cacheDir: privateCacheDir(OSV_CACHE_BASE) }),
    encoding: 'utf8',
    timeout: budget + 20_000,
    maxBuffer: 40 * 1024 * 1024,
    windowsHide: true,
    env: auditEnv({ NO_COLOR: '1' }),
  });
  if (res.error) return { ok: false, reason: ("" + "OSV 子进程失败：" + (res.error.message)) };
  const text = (res.stdout || '').trim();
  if (!text) return { ok: false, reason: 'OSV 查询无输出（可能无网络）' };
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    return { ok: false, reason: 'OSV 返回的不是 JSON' };
  }
  if (data.error) return { ok: false, reason: data.error };
  return {
    ok: true,
    skipped: false,
    counts: data.counts,
    counting: 'package',
    pm,
    ecosystem,
    via: 'osv',
    lockPackages: data.packages,
    advisories: data.advisories,
    affected: data.affected,
  };
}

/* ------------------------------------------------------------------ *
 * 依赖审计结果缓存
 *
 * 为什么值得缓存：pnpm/yarn 走官方源 audit 一次 15–29s（实测 vercel/commerce
 * 28.7s、vben 7.3s），而这个检查的输入只有「锁文件内容」和「审计实现」两样。
 * 两者没变就没必要重算——日常反复体检、CI 多阶段跑同一目录，能省掉绝大部分时间。
 *
 * 什么时候必须失效：
 * ① 锁文件变了（装包 / 改版本）；
 * ② 本文件变了（审计逻辑改过，旧结论不再可信）→ 把 _lib.mjs 自身 md5 算进 key；
 * ③ 超过 24h（漏洞库在更新，昨天的「没漏洞」今天可能不成立）。
 * 只缓存「查到了结论」的结果，未验证/报错一律不缓存——否则一次网络抖动会挂 24h。
 * ------------------------------------------------------------------ */
const AUDIT_CACHE_TTL = 24 * 3600 * 1000;
// 缓存放在用户私有目录（不是共享的 os.tmpdir 固定名）；FDA_AUDIT_CACHE 仅用于测试/用户显式覆盖
const AUDIT_CACHE_DIR = process.env.FDA_AUDIT_CACHE || path.join(os.homedir(), '.cache', 'fda-audit');

export function auditCacheKey(dir, pm) {
  const lock = [
    'pnpm-lock.yaml',
    'yarn.lock',
    'bun.lock',
    'bun.lockb',
    'package-lock.json',
    'npm-shrinkwrap.json',
    'requirements.txt',
    'poetry.lock',
    'go.mod',
  ]
    .map((f) => path.join(dir, f))
    .find((f) => fs.existsSync(f));
  if (!lock) return null;
  try {
    const hash = crypto.createHash('md5');
    hash.update(fs.readFileSync(lock));
    hash.update(pm);
    hash.update(fs.readFileSync(new URL(import.meta.url)));
    return hash.digest('hex');
  } catch {
    return null;
  }
}

export function readAuditCache(key) {
  if (!key || !/^[a-f0-9]{16,64}$/.test(key)) return null;
  const dir = privateCacheDir(AUDIT_CACHE_DIR);
  if (!dir) return null;
  try {
    const file = path.join(dir, ("" + (key) + ".json"));
    const st = fs.lstatSync(file);
    if (!st.isFile() || st.isSymbolicLink()) return null;
    if (typeof process.getuid === 'function' && st.uid !== process.getuid()) return null;
    if (st.size > 2 * 1024 * 1024) return null;
    const payload = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (!payload || typeof payload.at !== 'number') return null;
    if (Date.now() - payload.at > AUDIT_CACHE_TTL) return null;
    return payload;
  } catch {
    return null;
  }
}

export function writeAuditCache(key, result) {
  if (!key || !/^[a-f0-9]{16,64}$/.test(key)) return;
  const dir = privateCacheDir(AUDIT_CACHE_DIR);
  if (!dir) return;
  try {
    const file = path.join(dir, ("" + (key) + ".json"));
    const tmp = ("" + (file) + "." + (process.pid) + "." + (Math.random().toString(36).slice(2)) + ".tmp");
    fs.writeFileSync(tmp, JSON.stringify({ at: Date.now(), result }), { encoding: 'utf8', mode: 0o600 });
    fs.renameSync(tmp, file);
  } catch {
    /* 缓存写不了不影响结论 */
  }
}

/* ------------------------------------------------------------------ *
 * 依赖审计（npm audit，容忍非 0 退出码）
 * ------------------------------------------------------------------ */

/** 把 audit 明细归并成「受影响包」口径：同一包多条通报只算一个包，取最严重级别。
 *
 *  为什么必须归并：三个来源的计数单位根本不同——
 *    · pnpm 的 metadata.vulnerabilities 按**通报条目**计（实测 vercel/commerce 报
 *      15 条 / 10 high，而真正受影响的只有 7 个包）；
 *    · npm 7+ 的 metadata 按**包**计；
 *    · OSV 兜底也按**包**计。
 *  不归并就出现「pnpm audit 说 10 个高危、本工具说 6 个」，用户只会认为工具漏报。
 *  归并后三条路径都回答同一个问题：有多少个包需要升级。
 *  实测 verify：vercel/commerce 归并后 7 个包（6 high + 1 moderate），与 OSV 兜底
 *  命中的 7 个包逐个相同。 */
function countsAmongPackages(data) {
  const RANK = { critical: 5, high: 4, moderate: 3, low: 2, info: 1, unknown: 0 };
  const worst = new Map();
  const bump = (key, sev) => {
    const cur = worst.get(key);
    if (cur === undefined || (RANK[sev] ?? 0) > (RANK[cur] ?? 0)) worst.set(key, sev);
  };
  let sawDetail = false;
  // npm 6 / pnpm：advisories[id].findings[].version 定位到具体版本
  if (data && data.advisories && typeof data.advisories === 'object') {
    for (const adv of Object.values(data.advisories)) {
      if (!adv) continue;
      const name = adv.module_name || adv.name || '';
      if (!name) continue;
      sawDetail = true;
      const sev = String(adv.severity || 'unknown');
      const versions = (Array.isArray(adv.findings) ? adv.findings : [])
        .map((f) => f && f.version)
        .filter(Boolean);
      if (versions.length === 0) bump(name, sev);
      else for (const v of new Set(versions)) bump(("" + (name) + "@" + (v)), sev);
    }
  }
  // npm 7+：vulnerabilities 本身已按包组织
  if (!sawDetail && data && data.vulnerabilities && typeof data.vulnerabilities === 'object') {
    for (const [name, item] of Object.entries(data.vulnerabilities)) {
      if (!item) continue;
      sawDetail = true;
      bump(name, String(item.severity || 'unknown'));
    }
  }
  if (!sawDetail) return null;
  const counts = { critical: 0, high: 0, moderate: 0, low: 0, unknown: 0, total: 0 };
  for (const s of worst.values()) {
    if (counts[s] !== undefined) counts[s]++;
    else counts.unknown++;
  }
  counts.total = counts.critical + counts.high + counts.moderate + counts.low + counts.unknown;
  return { counts, affected: worst.size };
}

export function auditDependencies(dir = process.cwd(), { timeout = 240_000, noCache = false } = {}) {
  if (OFFLINE) return { ok: true, skipped: true, reason: '离线模式', counts: null };
  const has = (file) => fs.existsSync(path.join(dir, file));
  if (!fs.existsSync(path.join(dir, 'package.json'))) {
    // 非 Node 项目（Python/Go）不执行任何项目包管理器二进制，只按锁定清单查 OSV。
    const nonNodePm = has('requirements.txt') || has('poetry.lock') ? 'pypi' : has('go.mod') ? 'go' : null;
    if (!nonNodePm) return { ok: true, skipped: true, reason: '不是 Node 项目', counts: null };
    const nnKey = noCache ? null : auditCacheKey(dir, nonNodePm);
    const nnCached = readAuditCache(nnKey);
    if (nnCached && nnCached.result) {
      return { ...nnCached.result, cache: { at: nnCached.at, ageSec: Math.round((Date.now() - nnCached.at) / 1000) } };
    }
    const nnOsv = osvAudit(dir, nonNodePm, timeout);
    if (nnOsv.ok) {
      writeAuditCache(nnKey, nnOsv);
      return { ...nnOsv, manifestOnly: true };
    }
    return { ok: false, skipped: true, reason: nnOsv.reason || '依赖清单未给出精确锁定版本，无法查 OSV', counts: null };
  }
  /* 实测缺陷：npm audit 只认 package-lock.json。项目用 pnpm/yarn 时，
   * 「有锁文件」判定为真、但仍去调 npm，npm 回 "This command requires an existing
   * lockfile." —— 结果所有 pnpm/yarn 项目的依赖漏洞检查永远是「未验证」，
   * 还把 npm 的英文报错原文吐给用户。vercel/commerce（pnpm-lock.yaml）实测中招。
   * 修法：按锁文件选对应包管理器的 audit 子命令。 */
  const pm = has('pnpm-lock.yaml')
    ? 'pnpm'
    : has('yarn.lock')
      ? 'yarn'
      : has('bun.lockb') || has('bun.lock')
        ? 'bun'
        : has('package-lock.json') || has('npm-shrinkwrap.json')
          ? 'npm'
          : null;
  if (!pm) {
    return { ok: true, skipped: true, reason: '没有锁文件，依赖审计无法运行（先 install 生成锁文件）', counts: null };
  }
  const cacheKey = noCache ? null : auditCacheKey(dir, pm);
  const cached = readAuditCache(cacheKey);
  if (cached && cached.result) {
    return {
      ...cached.result,
      cache: { at: cached.at, ageSec: Math.round((Date.now() - cached.at) / 1000) },
    };
  }
  const remember = (result) => {
    if (result.ok && !result.skipped) writeAuditCache(cacheKey, result);
    return result;
  };
  if (pm === 'yarn') {
    // 不执行仓库可控的 yarn 二进制（yarnPath/corepack 可指定任意代码），只解析 yarn.lock 查 OSV
    const osv = osvAudit(dir, 'yarn', timeout);
    if (osv.ok) return remember({ ...osv, via: 'osv' });
    return {
      ok: false,
      skipped: true,
      reason: ("" + "yarn 项目改用锁文件 + OSV 审计，但未取到结果（" + (osv.reason) + "）"),
      counts: null,
    };
  }
  const pmExe = findOnPathTrusted(pm, dir);
  if (!pmExe) {
    /* 本机没装这个包管理器，不等于项目没有漏洞——旧行为直接报「未验证」，
     * 把工具缺失当成了结论。实测 11 个真实仓库里有 2 个正是这个原因
     * （yarn / bun 未安装）。改为解析锁文件直接查 OSV。 */
    const osv = osvAudit(dir, pm, timeout);
    if (osv.ok) return remember(osv);
    return {
      ok: false,
      skipped: true,
      reason: ("" + "项目用 " + (pm) + "，本机没装且锁文件兜底失败（" + (osv.reason) + "）"),
      counts: null,
    };
  }
  // 有漏洞时命令退出码非零，因此不能看 exit code，只看 stdout
  if (!AUDIT_CMDS[pm]) return { ok: false, skipped: true, reason: ("" + "不支持的包管理器: " + (pm)), counts: null };
  let result = runAuditCommand(pm, pmExe, dir, timeout);
  let text = (result.stdout || '').trim();
  let parsed = result.timedOut || !text ? null : parseAuditOutput(pm, text);

  /* 首轮已固定官方源（AUDIT_CMDS 带 --registry），理论上不再触发镜像端点缺失；
   * 保留此兜底以防官方源自身调整端点或返回端点错误；网络类错误不重试。 */
  if (parsed && parsed.error && isAuditEndpointMissing(parsed.error)) {
    const retried = runAuditCommand(pm, pmExe, dir, timeout);
    const text2 = (retried.stdout || '').trim();
    if (!retried.timedOut && text2) {
      const p2 = parseAuditOutput(pm, text2);
      if (!p2.error) {
        result = retried;
        text = text2;
        parsed = { ...p2, viaRegistry: OFFICIAL_REGISTRY };
      }
    }
  }
  /* 实测缺陷：pnpm 首次 audit 要先拉审计库，冷启动可超 60s。旧默认 60s 会在
   * 「能查出漏洞」的项目上报「未验证」，同一项目复跑 10.5s 就出 10 个高危——
   * 同一输入两种结论，用户无法判断是环境问题还是真没查。默认提到 240s，
   * 并把超时与无网络区分开，省得排查时猜。 */
  /* 审计本身拿不到结论时，只要锁文件解析得出来，就还有一条路：直接问 OSV。
   * 真实场景：公司内网只放行 npmmirror，而镜像不实现 audit 端点，换官方源也不通。
   * 旧行为在这里一律「未验证」——把「本机查不到」说成了「不知道有没有漏洞」，
   * 用户拿不到任何可执行的下一步。现在退到锁文件 + OSV，照样给结论。
   * 口径已经统一（都按受影响包计），所以两条路径的数字可以直接比较。 */
  const failedReason = result.timedOut
    ? ("" + (pm) + " audit 超过 " + (Math.round(timeout / 1000)) + "s 未返回（首次运行需拉取审计库）")
    : !text
      ? ("" + (pm) + " audit 无输出（可能无网络）")
      : !parsed
        ? ("" + (pm) + " audit 返回的不是 JSON（可能无网络）")
        : parsed.error
          ? parsed.error
          : null;
  if (failedReason) {
    const osv = osvAudit(dir, pm, timeout);
    if (osv.ok) return remember({ ...osv, via: 'osv', fallbackReason: failedReason });
    return { ok: false, skipped: true, reason: failedReason, counts: null };
  }
  const data = parsed.data;
  const counts = { critical: 0, high: 0, moderate: 0, low: 0, unknown: 0, total: 0 };
  /* 先按明细归并成「受影响包」口径（与 OSV 兜底一致），拿不到明细才退回
   * metadata 的原始计数。理由见 countsAmongPackages 上方注释。 */
  const byPkg = countsAmongPackages(data);
  if (byPkg) {
    Object.assign(counts, byPkg.counts);
  } else {
    const meta = data && data.metadata && data.metadata.vulnerabilities;
    if (meta) {
      counts.critical = meta.critical || 0;
      counts.high = meta.high || 0;
      counts.moderate = meta.moderate || 0;
      counts.low = meta.low || 0;
    }
    counts.total = counts.critical + counts.high + counts.moderate + counts.low;
  }
  return remember({
    ok: true,
    skipped: false,
    counts,
    counting: byPkg ? 'package' : 'entry',
    raw: data,
    pm,
    via: parsed.viaRegistry ? 'registry-retry' : 'audit',
    registry: OFFICIAL_REGISTRY,
  });
}

/* ------------------------------------------------------------------ *
 * HTTP
 * ------------------------------------------------------------------ */
// 跨源重定向时只保留与身份无关的协商头，其余（含 Authorization/Cookie 及任何自定义认证头）
// 一律剥掉——用白名单而不是黑名单，自定义头名（X-Company-Token 之类）也能挡住。
const _SAFE_CROSS_ORIGIN_HEADERS = new Set(['accept', 'accept-language']);

function _sameOrigin(a, b) {
  return a.origin === b.origin;
}

function _redirectTarget(target, res, options, dropBodyOn303 = true) {
  const next = new URL(res.headers.location, target);
  const crossOrigin = !_sameOrigin(next, target);
  let headers = options.headers || {};
  let body = options.body ?? null;
  let method = options.method || 'GET';
  if (crossOrigin) {
    headers = Object.fromEntries(
      Object.entries(headers).filter(([k]) => _SAFE_CROSS_ORIGIN_HEADERS.has(String(k).toLowerCase())),
    );
    body = null;
    if (dropBodyOn303 && [301, 302, 303].includes(res.statusCode) && method !== 'GET' && method !== 'HEAD') {
      method = 'GET';
    }
  }
  return { next: next.toString(), crossOrigin, headers, body, method };
}

export function httpRequest(url, options = {}) {
  const {
    method = 'GET',
    headers = {},
    body = null,
    timeout = 8_000,
    redirects = 3,
  } = options;

  // 防御：调用方把 --timeout=abc 之类的非法值换算成 NaN 传进来时，
  // Node 的 ClientRequest 会在 timers 层抛 ERR_OUT_OF_RANGE 让整个脚本崩栈
  // （实测 api-smoke / smoke-test 都崩）。库层兜底回默认值，非法值由脚本层挡在入口。
  const safeTimeout = Number.isFinite(timeout) && timeout > 0 ? timeout : 8_000;

  return new Promise((resolve) => {
    let target;
    try {
      target = new URL(url);
    } catch {
      return resolve({ ok: false, status: null, error: ("" + "URL 无效: " + (url)) });
    }
    if (!['http:', 'https:'].includes(target.protocol)) {
      return resolve({ ok: false, status: null, error: ("" + "不支持的协议: " + (target.protocol)) });
    }
    const client = target.protocol === 'https:' ? https : http;
    const startedAt = Date.now();

    const req = client.request(
      target,
      { method, headers, timeout: safeTimeout },
      (res) => {
        if (
          [301, 302, 303, 307, 308].includes(res.statusCode) &&
          res.headers.location &&
          redirects > 0
        ) {
          res.resume();
          // 跨源重定向：剥掉 Authorization/Cookie 等敏感头并丢弃请求体，
          // 防止把凭据/负载转给另一个源（同源重定向保持原样）。
          const rt = _redirectTarget(target, res, { headers, body, method });
          resolve(httpRequest(rt.next, {
            method: rt.method, headers: rt.headers, body: rt.body,
            timeout, redirects: redirects - 1,
          }));
          return;
        }
        let data = '';
        res.setEncoding('utf8');
        res.on('data', (chunk) => {
          if (data.length < 2_000_000) data += chunk;
        });
        res.on('end', () =>
          resolve({
            ok: true,
            status: res.statusCode,
            headers: res.headers,
            body: data,
            time: Date.now() - startedAt,
          }),
        );
      },
    );

    req.on('error', (err) =>
      resolve({
        ok: false,
        status: null,
        error:
          err.code === 'ECONNREFUSED'
            ? '连接被拒绝（服务未启动或端口不对）'
            : err.code === 'ENOTFOUND'
              ? '域名解析失败'
              : err.message,
      }),
    );
    req.on('timeout', () => {
      req.destroy();
      resolve({ ok: false, status: null, error: '请求超时' });
    });
    if (body !== null) req.write(typeof body === 'string' ? body : JSON.stringify(body));
    req.end();
  });
}

export const httpGet = (url, options = {}) => httpRequest(url, options);

/**
 * 只统计传输字节的探测（首屏资源预算用）。
 * 与 httpRequest 的区别：按 Buffer 累加、不读正文、不解码，所以 bytes 就是线上真实传输量
 * （服务端 gzip/brotli 压缩后），这正是 Performance Budget 要的口径。
 * 返回 { ok, status, bytes, encoding, contentType, error }。
 */
export function httpProbe(url, options = {}) {
  const { headers = {}, timeout = 8_000, redirects = 3 } = options;
  const safeTimeout = Number.isFinite(timeout) && timeout > 0 ? timeout : 8_000;
  return new Promise((resolve) => {
    let target;
    try {
      target = new URL(url);
    } catch {
      return resolve({ ok: false, error: ("" + "URL 无效: " + (url)) });
    }
    if (!['http:', 'https:'].includes(target.protocol)) {
      return resolve({ ok: false, error: ("" + "不支持的协议: " + (target.protocol)) });
    }
    const client = target.protocol === 'https:' ? https : http;
    const req = client.request(
      target,
      {
        method: 'GET',
        headers: { 'accept-encoding': 'gzip, deflate, br', ...headers },
        timeout: safeTimeout,
      },
      (res) => {
        if (
          [301, 302, 303, 307, 308].includes(res.statusCode) &&
          res.headers.location &&
          redirects > 0
        ) {
          res.resume();
          const rt = _redirectTarget(target, res, { headers, method: 'GET', body: null });
          resolve(httpProbe(rt.next, { headers: rt.headers, timeout, redirects: redirects - 1 }));
          return;
        }
        let bytes = 0;
        const encoding = res.headers['content-encoding'] || 'identity';
        res.on('data', (chunk) => {
          bytes += chunk.length;
        });
        res.on('end', () =>
          resolve({
            ok: res.statusCode >= 200 && res.statusCode < 400,
            status: res.statusCode,
            bytes,
            encoding,
            contentType: res.headers['content-type'] || '',
          }),
        );
      },
    );
    req.on('error', (err) =>
      resolve({
        ok: false,
        error:
          err.code === 'ECONNREFUSED'
            ? '连接被拒绝（服务未启动或端口不对）'
            : err.code === 'ENOTFOUND'
              ? '域名解析失败'
              : err.message,
      }),
    );
    req.on('timeout', () => {
      req.destroy();
      resolve({ ok: false, error: '请求超时' });
    });
    req.end();
  });
}

/* ------------------------------------------------------------------ *
 * 端口 / 进程
 * ------------------------------------------------------------------ */
function canConnect(port, host, timeout = 800) {
  return new Promise((resolve) => {
    const socket = net.connect({ port, host });
    let settled = false;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      socket.destroy();
      resolve(value);
    };
    socket.setTimeout(timeout);
    socket.once('connect', () => finish(true));
    socket.once('timeout', () => finish(false));
    socket.once('error', () => finish(false));
  });
}

function tryBind(port, host = '0.0.0.0') {
  return new Promise((resolve) => {
    const server = net.createServer();
    const finish = (free) => {
      server.removeAllListeners();
      try {
        server.close();
      } catch {
        /* ignore */
      }
      resolve(free);
    };
    server.once('error', (err) => finish(err.code !== 'EADDRINUSE'));
    server.once('listening', () => finish(true));
    server.listen(port, host);
  });
}

/**
 * 端口是否空闲。
 * Windows 上 SO_REUSEADDR 允许“重复 bind”，所以不能只用 bind 判断，
 * 必须先看 netstat/lsof 有没有 LISTEN，再尝试 TCP 连接。
 */
export async function isPortFree(port, host = '127.0.0.1') {
  if (findPidOnPort(port)) return false;
  if (await canConnect(port, host)) return false;
  if (await canConnect(port, '::1')) return false;
  return tryBind(port);
}

let listenCache = null;
let listenAt = 0;

/** 一次命令拿到所有监听端口 → Map<port, pid>（pid=0 表示在监听但归属不可见，仍是占用）
 *  解析层在 _port-parse.mjs 里做成纯函数，可用真实命令输出样本单测。 */
/** Windows 系统工具固定从 System32 取绝对路径，避免仓库内同名 exe 在 shell 解析时遮蔽系统命令。 */
function winSystemExe(name) {
  const sys = path.join(process.env.SYSTEMROOT || process.env.SystemRoot || 'C:////Windows', 'System32', name + '.exe');
  if (fs.existsSync(sys)) return sys;
  return findOnPathTrusted(name, process.cwd()) || name;
}

export function listeningPorts({ fresh = false } = {}) {
  if (!fresh && listenCache && Date.now() - listenAt < 5000) return listenCache;
  let map = new Map();

  if (isWin) {
    const result = run(winSystemExe('netstat'), ['-ano'], { timeout: 20_000 });
    if (result.ok) map = parseNetstatListening(result.stdout);
  } else if (hasCommand('ss')) {
    const result = run('ss', ['-ltnp'], { timeout: 20_000 });
    map = parseSsListening(result.stdout);
  } else if (hasCommand('lsof')) {
    // -Fpn 出字段式输出：p 行给 pid，n 行给地址，IPv6 不会被 "::1" 抢先匹配成端口 1
    const result = run('lsof', ['-nP', '-iTCP', '-sTCP:LISTEN', '-Fpn'], { timeout: 20_000 });
    map = parseLsofListening(result.stdout);
  }

  listenCache = map;
  listenAt = Date.now();
  return map;
}

export function resetPortCache() {
  listenCache = null;
  listenAt = 0;
}

export function findPidOnPort(port, options = {}) {
  const map = listeningPorts(options);
  if (!map.has(Number(port))) return null;
  const pid = map.get(Number(port));
  return { pid: pid ?? null };
}

export function processName(pid) {
  if (!pid || Number(pid) <= 0) return 'unknown';
  if (isWin) {
    const result = run(winSystemExe('tasklist'), ['/FI', 'PID eq ' + Number(pid), '/FO', 'CSV', '/NH'], { timeout: 15_000 });
    return parseTasklistCsv(result.stdout, pid) || 'unknown';
  }
  const result = run('ps', ['-p', String(pid), '-o', 'comm='], { timeout: 10_000 });
  return parsePsComm(result.stdout) || 'unknown';
}

export function killPid(pid) {
  if (!pid || Number(pid) <= 0) return { ok: false, error: '缺少 PID（占用归属不可见，可能权限不足）' };
  if (isWin) {
    const tree = run(winSystemExe('taskkill'), ['/PID', String(Number(pid)), '/F', '/T'], { timeout: 20_000 });
    // /T 杀进程树时，只要有一个子进程已退出或无权访问，taskkill 整体返回 1，
    // 但主进程往往已经死了 —— 必须以「进程是否还在」为准，不能只看退出码。
    const alive = () => {
      const check = run(winSystemExe('tasklist'), ['/FI', 'PID eq ' + Number(pid), '/FO', 'CSV', '/NH'], { timeout: 15_000 });
      const name = parseTasklistCsv(check.stdout, pid);
      return Boolean(name) && !/^(INFO|信息)/i.test(name);
    };
    if (tree.ok || !alive()) return { ok: true, stdout: tree.stdout, stderr: '' };
    const single = run(winSystemExe('taskkill'), ['/PID', String(Number(pid)), '/F'], { timeout: 20_000 });
    if (single.ok || !alive()) return { ok: true, stdout: single.stdout, stderr: '' };
    return single;
  }
  return run('/bin/kill', ['-9', String(pid)], { timeout: 10_000 });
}

/* ------------------------------------------------------------------ *
 * Git
 * ------------------------------------------------------------------ */
export function git(list, opts = {}) {
  return run('git', list, { timeout: 20_000, ...opts });
}

export function isGitRepo(dir = process.cwd()) {
  const result = git(['rev-parse', '--is-inside-work-tree'], { cwd: dir });
  return result.ok && result.stdout.trim() === 'true';
}

/** 向上查找 .git，避免在非仓库目录白跑 git 命令（每次约 100ms） */
export function findGitRoot(dir = process.cwd()) {
  let current = path.resolve(dir);
  while (true) {
    if (fs.existsSync(path.join(current, '.git'))) return current;
    const parent = path.dirname(current);
    if (parent === current) return null;
    current = parent;
  }
}

export function gitTrackedFiles(dir = process.cwd()) {
  const result = git(['ls-files', '-z'], { cwd: dir });
  return result.ok ? result.stdout.split('\0').filter(Boolean) : [];
}

export function gitUserConfig(dir = process.cwd()) {
  /* 一次 --get-regexp 拿两个键：原来分两次调 git，Windows 上每次 50–90ms。
   * 注意部分配置时 git 退出码是 1（有 name 无 email 也算「不完整」），
   * 所以判据必须是 stdout 内容，不能只看 ok。 */
  const res = git(['config', '--get-regexp', '^user\\.(name|email)$'], { cwd: dir });
  const out = { name: '', email: '' };
  for (const line of String(res.stdout || '').split('\n')) {
    const m = line.match(/^user\.(name|email)\s+(.*)$/);
    if (m) out[m[1]] = m[2].trim();
  }
  return out;
}

/* ------------------------------------------------------------------ *
 * 杂项
 * ------------------------------------------------------------------ */
/** 判断 .env/配置值是否是占位符而非真实密钥 */
export function looksLikePlaceholder(value) {
  const text = String(value).trim();
  if (text.length < 8) return true;
  if (/^(changethis|example|placeholder|test|change-?me|dummy|\$\{.*\})$/i.test(text)) return true;
  if (/please[-_ ]?replace|replace[-_ ]?me|your[-_](own|key|secret)|<[^>]*>|^x{3,}$|changeme/i.test(text)) return true;
  // 测试/示例值：test_password、demo_secret、sample_token 这类「前缀 + 分隔符」形式。
  // 但若后半段是 20 位以上连续字母数字（像真随机串），仍按真实值处理，避免把
  // test_aBcDeFgHiJkLmNoPqRsTuVwXyZ012345 这种测试环境真实凭据放过。
  if (
    /^(test|demo|example|sample|fake|mock|dummy|temp)[-_.]/i.test(text) &&
    !/[A-Za-z0-9]{20,}/.test(text)
  ) {
    return true;
  }
  return false;
}

/** 判断 .env 某行是否疑似真实密钥（按内容/占位符/自描述命名分级） */
export function envLineIsRealSecret(line) {
  const match = String(line).match(/^\s*([A-Z_]*(?:SECRET|PASSWORD|TOKEN|KEY)[A-Z_0-9]*)\s*=\s*["']?([^"'\s]+)["']?/i);
  if (!match) return false;
  const key = match[1];
  const value = match[2];
  if (value.length < 8) return false;
  if (value.includes('${')) return false; // 由其他变量插值而来，非明文
  if (looksLikePlaceholder(value)) return false;
  if (value.toLowerCase() === key.toLowerCase()) return false; // 值就是字段名（mock/dev 占位）
  // 注意：不能对 key 用 looksLikePlaceholder——它按“值”设计，长度 <8 一律判占位，
  // 而 API_KEY / DB_PASSWORD 这类正常变量名都不到 8 位，会把所有真实值判成占位符。
  return true;
}

export function envFileHasRealSecret(content) {
  return String(content || '')
    .split('\n')
    .some((line) => envLineIsRealSecret(line));
}

export function tmpDir(prefix = 'fda') {
  return fs.mkdtempSync(path.join(os.tmpdir(), ("" + (prefix) + "-")));
}

/** 受限并发执行（保持结果顺序） */
export async function runPool(items, worker, concurrency = 3) {
  const results = new Array(items.length);
  let next = 0;
  const runners = Array.from({ length: Math.max(1, Math.min(concurrency, items.length)) }, async () => {
    while (true) {
      const index = next++;
      if (index >= items.length) return;
      results[index] = await worker(items[index], index);
    }
  });
  await Promise.all(runners);
  return results;
}

/* ------------------------------------------------------------------ *
 * 增量检查 / 报告
 * ------------------------------------------------------------------ */

/** 返回本次 Git 变更涉及的绝对路径（含未跟踪文件）；非 Git 仓库返回 null */
export function changedFiles(dir = process.cwd()) {
  if (!findGitRoot(dir)) return null;
  if (!isGitRepo(dir)) return null;
  const top = git(['rev-parse', '--show-toplevel'], { cwd: dir });
  const base = top.ok && top.stdout.trim() ? top.stdout.trim() : dir;

  const list = [];
  const push = (text) => {
    for (const line of String(text).split(/\r?\n/)) if (line.trim()) list.push(line.trim());
  };

  const committed = git(['-c', 'core.quotePath=false', 'diff', '--name-only', '--diff-filter=ACMR', 'HEAD', '--'], { cwd: dir });
  if (committed.ok) {
    push(committed.stdout);
  } else {
    const work = git(['-c', 'core.quotePath=false', 'diff', '--name-only', '--diff-filter=ACMR', '--'], { cwd: dir });
    const staged = git(['-c', 'core.quotePath=false', 'diff', '--cached', '--name-only', '--diff-filter=ACMR'], { cwd: dir });
    if (work.ok) push(work.stdout);
    if (staged.ok) push(staged.stdout);
  }
  const untracked = git(['-c', 'core.quotePath=false', 'ls-files', '--others', '--exclude-standard'], { cwd: dir });
  if (untracked.ok) push(untracked.stdout);

  return unique(list.map((file) => path.resolve(base, file)));
}

/** 按 Git 变更过滤文件列表 */
export function applyChangedFilter(files, dir = process.cwd(), enabled = false) {
  if (!enabled) return { files, changed: null, notRepo: false };
  const changed = changedFiles(dir);
  if (changed === null) return { files, changed: null, notRepo: true };
  const set = new Set(changed);
  return { files: files.filter((file) => set.has(path.resolve(file))), changed, notRepo: false };
}

/** 输出报告：.md 输出表格，其它扩展名输出 JSON */
const REPORT_PROTECTED = new Set([
  'package.json', 'package-lock.json', 'pnpm-lock.yaml', 'yarn.lock', 'bun.lockb',
  'tsconfig.json', 'jsconfig.json', 'fda.config.json', '.eslintrc', '.eslintrc.json',
  '.prettierrc', '.prettierrc.json', '.babelrc', '.npmrc', '.yarnrc', '.yarnrc.yml',
  'pom.xml', 'pyproject.toml', 'requirements.txt', 'go.mod', 'Cargo.toml',
]);

export function writeReport(target, data) {
  // --report 后面不跟值会被解析成 true，path.resolve(true) 直接 TypeError 崩栈。
  // 参数写错属于工具误用，明确提示后 exit 2，不留在半途崩。
  if (typeof target !== 'string' || target.trim() === '') {
    console.error('❌ --report 必须跟输出文件路径，例如 --report report.json 或 --report report.md');
    process.exit(2);
  }
  // 报告只能写进目标项目目录内：不能借 --report ../xxx 覆盖兄弟项目或配置/清单文件
  const base = targetDir();
  const file = path.resolve(base, target);
  const rel = path.relative(base, file);
  if (rel.startsWith('..') || path.isAbsolute(rel)) {
    console.error(("" + "❌ --report 只能写到目标项目目录内，拒绝: " + (target)));
    process.exit(2);
  }
  if (REPORT_PROTECTED.has(path.basename(file).toLowerCase())) {
    console.error(("" + "❌ --report 不能覆盖项目配置文件/清单: " + (path.basename(file))));
    process.exit(2);
  }
  if (!/\.(md|json|txt|html?)$/i.test(file)) {
    console.error(("" + "❌ --report 只支持 .md/.json/.txt/.html 报告文件: " + (target)));
    process.exit(2);
  }
  try {
    if (fs.lstatSync(file).isSymbolicLink()) {
      console.error(("" + "❌ --report 目标不能是符号链接: " + (target)));
      process.exit(2);
    }
  } catch {
    /* 不存在则正常新建 */
  }
  ensureDir(path.dirname(file));
  // 父目录可能是符号链接：再按 realpath 校验一次，确保真实落点仍在目标项目目录内
  try {
    const realBase = fs.realpathSync(base);
    const realParent = fs.realpathSync(path.dirname(file));
    const relReal = path.relative(realBase, realParent);
    if (relReal.startsWith('..') || path.isAbsolute(relReal)) {
      console.error(("" + "❌ --report 目标目录解析后位于目标项目外，拒绝: " + (target)));
      process.exit(2);
    }
  } catch {
    /* realpath 失败按原判定 */
  }
  if (/\.md$/i.test(file)) {
    const lines = [("" + "# " + (data.title || '检查报告')), '', ("" + "生成时间: " + (new Date().toISOString())), ''];
    if (Array.isArray(data.results)) {
      lines.push('| 检查项 | 结果 | 阻塞 | 耗时(s) |', '|---|---|---|---|');
      for (const item of data.results) {
        lines.push(("" + "| " + (item.name) + " | " + (item.ok ? '通过' : '未通过') + " | " + (item.required ? '是' : '否') + " | " + (item.seconds ?? '') + " |"));
      }
    } else {
      lines.push('\x60\x60\x60json', JSON.stringify(data, null, 2), '\x60\x60\x60');
    }
    fs.writeFileSync(file, lines.join('\n'), 'utf8');
  } else {
    fs.writeFileSync(file, JSON.stringify(data, null, 2), 'utf8');
  }
  return file;
}

export function unique(list) {
  return [...new Set(list)];
}

export function truncate(text, max = 100) {
  const value = String(text);
  return value.length > max ? ("" + (value.slice(0, max)) + "…") : value;
}

/** 把密钥类文本打码，避免检查报告泄露敏感值 */
export function mask(value) {
  const text = String(value);
  if (text.length <= 8) return '***';
  return ("" + (text.slice(0, 4)) + "***" + (text.slice(-2)));
}
