#!/usr/bin/env node
/**
 * 模块依赖体检：悬空导入、循环依赖、孤立模块
 *
 * 不改文件、不执行命令，只静态解析：
 *   - JS/TS/JSX/TSX/Vue/Svelte：相对 import/require + tsconfig/jsconfig 的 paths 别名，
 *     报悬空导入、循环依赖、孤立模块；
 *   - Python / Go：只报循环导入（语言解析规则差异大，不判悬空，避免误报）。
 *
 * 用法:
 *   node import-graph-check.mjs                 # 检查本地模块依赖图
 *   node import-graph-check.mjs --strict        # 循环依赖/孤立模块也按失败处理（exit 1）
 *   node import-graph-check.mjs --changed       # 悬空导入只查变更文件（循环/孤立仍按全图）
 *   node import-graph-check.mjs --limit 20      # 每类明细最多显示多少条（默认 20）
 *   node import-graph-check.mjs --report artifacts/import-graph.json --json
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  walkFilesAsync,
  readTextAsync,
  applyChangedFilter,
  runPool,
  IO_CONCURRENCY,
  jsonOut,
  writeReport,
  cliRawFlag,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🧭 模块依赖体检');
const strict = hasFlag('strict');
const limit = Math.max(1, Number(flag('limit', 20)) || 20);

const EXTS = ['.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.mts', '.cts', '.vue', '.svelte'];
// 解析相对导入时按序探测：原路径 → 补扩展名 → 目录 index；.json/.css 等非源码资源也算存在的目标
const RESOLVE_EXTS = [...EXTS, '.json', '.css', '.scss', '.less', '.sass', '.wasm', '.svg'];
// TS 项目里 ESM 习惯写 './x.js' 实际文件是 './x.ts'，按扩展名映射回源码扩展
const ESM_TS_MAP = { '.js': ['.ts', '.tsx'], '.jsx': ['.tsx'], '.mjs': ['.mts'], '.cjs': ['.cts'] };

const allFiles = await walkFilesAsync(cwd, { exts: EXTS, maxFiles: 6000 });
const selected = applyChangedFilter(allFiles, cwd, hasFlag('changed'));
if (selected.notRepo) r.info('--changed：当前目录不是 Git 仓库，改为全量检查');
else if (hasFlag('changed')) {
  r.info(("" + "--changed：悬空导入只查 " + (selected.files.length) + " 个变更文件（循环依赖与孤立模块仍按全图，全量模块 " + (allFiles.length) + "）"));
}
const changedSet = hasFlag('changed') && selected.changed ? new Set(selected.changed) : null;
const files = allFiles;
const pyFiles = await walkFilesAsync(cwd, { exts: ['.py'], maxFiles: 6000 });
const goFiles = await walkFilesAsync(cwd, { exts: ['.go'], maxFiles: 6000 });
const hasJs = files.length > 0;
const hasPy = pyFiles.length > 0;
const hasGo = goFiles.length > 0;
const noSource = !hasJs && !hasPy && !hasGo;

if (noSource) {
  r.warn('不适用：未扫描到 JS/TS/Vue/Svelte 或 Python/Go 源码模块 —— 本次没有检查证据，不代表依赖图干净（确认目录是否正确）');
}

const relOf = (file) => path.relative(cwd, file).split(path.sep).join('/');
const isRelative = (spec) => spec === '.' || spec === '..' || spec.startsWith('./') || spec.startsWith('../');

// 注释里的 import 是历史残留，不能当成真实依赖报出来（与 i18n-check 同一套剥离口径）
const stripComments = (content) =>
  content
    .replace(/\/\*[\s\S]*?\*\//g, (block) => block.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:])\/\/[^\n]*/g, (line) => line.replace(/[^\n]/g, ' '))
    .replace(/<!--[\s\S]*?-->/g, (block) => block.replace(/[^\n]/g, ' '));

// export ... from / import ... from / 副作用 import / 动态 import() / require()
// 必须从行首（允许前导空白）开始：否则测试夹具字符串（"import './x'" 作为样例文本
// 写在别的代码行里）会被当成真实导入，在自查与真实项目里制造误报。
const SPEC_RES = [
  /^[ \t]*(?:import|export)\s+(?:type\s+)?(?:[^'"\x60;]*?\sfrom\s+)?['"]([^'"\n]+)['"]/gm,
  /^[ \t]*(?:(?:const|let|var)\s+[^=\n]+=\s*(?:await\s+)?|module\.exports\s*=\s*)?(?:import|require)\s*\(\s*['"]([^'"\n]+)['"]\s*\)/gm,
];

/* ---------------- tsconfig / jsconfig paths 别名 ---------------- */
const stripJsonNoise = (text) =>
  text
    .replace(/\/\*[\s\S]*?\*\//g, ' ')
    .replace(/(^|[^:])\/\/[^\n]*/g, '$1')
    .replace(/,\s*([}\]])/g, '$1');

function loadAliases(root) {
  for (const name of ['tsconfig.json', 'jsconfig.json']) {
    const file = path.join(root, name);
    if (!fs.existsSync(file)) continue;
    let config;
    try {
      config = JSON.parse(stripJsonNoise(fs.readFileSync(file, 'utf8')));
    } catch {
      continue;
    }
    const options = config.compilerOptions || {};
    const baseUrl = path.resolve(root, options.baseUrl || '.');
    const entries = [];
    for (const [pattern, targets] of Object.entries(options.paths || {})) {
      if (!Array.isArray(targets)) continue;
      for (const target of targets) {
        if (typeof target !== 'string') continue;
        const star = pattern.includes('*');
        const [pre, suf] = star ? pattern.split('*') : [pattern, ''];
        entries.push({ pre, suf, star, target, baseUrl });
      }
    }
    if (entries.length > 0) return entries;
  }
  return [];
}

const aliases = loadAliases(cwd);
const aliasMatches = (spec, entries) =>
  entries.filter((item) => {
    if (item.star) {
      return spec.startsWith(item.pre) && spec.endsWith(item.suf) && spec.length >= item.pre.length + item.suf.length;
    }
    return spec === item.pre;
  });

function probeModule(base) {
  const ext = path.extname(base).toLowerCase();
  const candidates = [base];
  for (const e of RESOLVE_EXTS) candidates.push(base + e);
  for (const alt of ESM_TS_MAP[ext] || []) candidates.push(base.slice(0, -ext.length) + alt);
  for (const e of RESOLVE_EXTS) candidates.push(path.join(base, ("" + "index" + (e))));
  for (const cand of candidates) {
    try {
      if (fs.existsSync(cand) && fs.statSync(cand).isFile()) return cand;
    } catch {
      /* 探测失败按不存在处理 */
    }
  }
  return null;
}

function resolveSpec(fromFile, spec) {
  const clean = spec.replace(/[?#].*$/, '');
  if (isRelative(spec)) return probeModule(path.resolve(path.dirname(fromFile), clean));
  if (/^[a-z][a-z0-9+.-]*:/i.test(clean)) return null; // node: / http: / data:
  for (const item of aliasMatches(clean, aliases)) {
    let mapped = item.target;
    if (item.star && mapped.includes('*')) {
      const middle = clean.slice(item.pre.length, clean.length - item.suf.length);
      mapped = mapped.replace('*', middle);
    }
    const found = probeModule(path.resolve(item.baseUrl, mapped.replace(/[?#].*$/, '')));
    if (found) return found;
  }
  return null;
}

// 逐文件解析 JS/TS：相对导入必判；非相对导入只在命中 tsconfig paths 别名时才参与判定
const parsed = await runPool(
  files,
  async (file) => {
    const raw = await readTextAsync(file);
    if (!raw) return { file, specs: [] };
    const text = stripComments(raw);
    const lineStarts = [0];
    for (let i = 0; i < text.length; i++) if (text[i] === '\n') lineStarts.push(i + 1);
    const lineAt = (index) => {
      let lo = 0;
      let hi = lineStarts.length - 1;
      while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (lineStarts[mid] <= index) lo = mid;
        else hi = mid - 1;
      }
      return lo + 1;
    };
    const specs = [];
    for (const re of SPEC_RES) {
      re.lastIndex = 0;
      let match;
      while ((match = re.exec(text))) {
        const spec = match[1].trim();
        // 动态通配（import.meta.glob('./dir/*.js')）不是单文件导入，解析不了就不报
        if (!spec || spec.includes('*')) continue;
        if (!isRelative(spec) && aliasMatches(spec, aliases).length === 0) continue;
        specs.push({ spec, line: lineAt(match.index) });
      }
    }
    return { file, specs };
  },
  IO_CONCURRENCY,
);

const dangling = [];
const adj = new Map();
const referenced = new Set();
let edgeCount = 0;

for (const item of parsed) {
  if (!item) continue;
  const from = item.file;
  const targets = [];
  for (const { spec, line } of item.specs) {
    const resolvedFile = resolveSpec(from, spec);
    if (resolvedFile) {
      targets.push(resolvedFile);
      referenced.add(resolvedFile);
    } else if (!changedSet || changedSet.has(from)) {
      dangling.push({ file: relOf(from), line, spec });
    }
  }
  if (targets.length > 0) {
    adj.set(from, targets);
    edgeCount += targets.length;
  }
}
// 节点补全：没有出边但被引用的文件也要进图（否则环检测会漏掉“返回到叶子”的情况）
for (const file of referenced) if (!adj.has(file)) adj.set(file, []);

/* ---------------- Python / Go：循环导入 ---------------- */
const pyRoots = [cwd, path.join(cwd, 'src'), path.join(cwd, 'app'), path.join(cwd, 'lib'), path.join(cwd, 'python')]
  .filter((dir) => fs.existsSync(dir));
const isFile = (cand) => {
  try {
    return fs.existsSync(cand) && fs.statSync(cand).isFile();
  } catch {
    return false;
  }
};
const pyModuleAt = (dir, dotted) => {
  const parts = String(dotted || '').split('.').filter(Boolean);
  if (parts.length === 0) return null;
  const base = path.join(dir, ...parts);
  for (const cand of [("" + (base) + ".py"), path.join(base, '__init__.py')]) if (isFile(cand)) return cand;
  return null;
};
const pyModuleFile = (dotted) => {
  for (const root of pyRoots) {
    const found = pyModuleAt(root, dotted);
    if (found) return found;
  }
  return null;
};
const readPyImports = (text) =>
  text
    .split('\n')
    .map((line) => line.replace(/#.*$/, ''))
    .flatMap((line) => {
      const out = [];
      let m = line.match(/^[ \t]*import\s+(.+)$/);
      if (m) {
        for (const part of m[1].split(',')) {
          const name = part.trim().split(/\s+as\s+/)[0].trim();
          if (name) out.push({ level: 0, module: name, names: [] });
        }
        return out;
      }
      m = line.match(/^[ \t]*from\s+(\.*)([\w.]*)\s+import\s+(.+)$/);
      if (m) {
        const names = m[3]
          .replace(/[()]/g, '')
          .split(',')
          .map((part) => part.trim().split(/\s+as\s+/)[0].trim())
          .filter((name) => name && name !== '*');
        out.push({ level: m[1].length, module: m[2], names });
      }
      return out;
    });

const pyAdj = new Map();
if (hasPy) {
  const pyParsed = await runPool(
    pyFiles,
    async (file) => ({ file, text: (await readTextAsync(file)) || '' }),
    IO_CONCURRENCY,
  );
  for (const item of pyParsed) {
    if (!item) continue;
    const from = item.file;
    const targets = [];
    for (const spec of readPyImports(item.text)) {
      if (spec.level === 0) {
        const base = pyModuleFile(spec.module);
        if (base) targets.push(base);
        for (const name of spec.names) {
          if (!spec.module) continue;
          const sub = pyModuleFile(("" + (spec.module) + "." + (name)));
          if (sub) targets.push(sub);
        }
      } else {
        let dir = path.dirname(from);
        for (let up = 1; up < spec.level; up += 1) dir = path.dirname(dir);
        const base = spec.module ? pyModuleAt(dir, spec.module) : null;
        if (base) targets.push(base);
        for (const name of spec.names) {
          const target = pyModuleAt(dir, spec.module ? ("" + (spec.module) + "." + (name)) : name);
          if (target) targets.push(target);
        }
      }
    }
    const unique = [...new Set(targets)].filter((target) => target !== from);
    if (unique.length > 0) pyAdj.set(from, unique);
  }
}

let goModule = null;
const goModFile = path.join(cwd, 'go.mod');
if (hasGo && fs.existsSync(goModFile)) {
  try {
    const match = fs.readFileSync(goModFile, 'utf8').match(/^\s*module\s+(\S+)/m);
    if (match) goModule = match[1];
  } catch {
    /* 读不到 go.mod 就跳过 Go 检查 */
  }
}
const goAdj = new Map();
if (hasGo && goModule) {
  const goParsed = await runPool(
    goFiles,
    async (file) => ({ file, text: stripComments((await readTextAsync(file)) || '') }),
    IO_CONCURRENCY,
  );
  for (const item of goParsed) {
    if (!item) continue;
    const dir = path.dirname(item.file);
    const specs = [];
    let match;
    const blockRe = /^[ \t]*import\s*\(([\s\S]*?)\)/gm;
    while ((match = blockRe.exec(item.text))) {
      for (const quoted of match[1].matchAll(/["\x60]([^"\x60\n]+)["\x60]/g)) specs.push(quoted[1]);
    }
    const singleRe = /^[ \t]*import\s+(?:[A-Za-z0-9_.]+\s+)?["\x60]([^"\x60\n]+)["\x60]/gm;
    while ((match = singleRe.exec(item.text))) specs.push(match[1]);
    const targets = [];
    for (const spec of specs) {
      if (spec !== goModule && !spec.startsWith(("" + (goModule) + "/"))) continue;
      const relDir = spec === goModule ? '' : spec.slice(goModule.length + 1);
      const targetDir = path.resolve(cwd, relDir);
      try {
        if (fs.existsSync(targetDir) && fs.statSync(targetDir).isDirectory()) targets.push(targetDir);
      } catch {
        /* ignore */
      }
    }
    const unique = [...new Set(targets)].filter((target) => target !== dir);
    if (unique.length > 0) goAdj.set(dir, unique);
  }
}

/* 循环依赖：DFS 三色标记，栈里出现灰色节点即成环；
 * 环按字典序最小起点旋转做规范化，同一组环只报一次。 */
const WHITE = 0;
const GRAY = 1;
const BLACK = 2;
function findCycles(graph) {
  const color = new Map();
  const stack = [];
  const cycles = [];
  const seenCycles = new Set();
  const visit = (node) => {
    color.set(node, GRAY);
    stack.push(node);
    for (const next of graph.get(node) || []) {
      const state = color.get(next) || WHITE;
      if (state === WHITE) visit(next);
      else if (state === GRAY) {
        const start = stack.indexOf(next);
        if (start === -1) continue;
        const ring = stack.slice(start);
        let minIndex = 0;
        for (let i = 1; i < ring.length; i++) {
          if (relOf(ring[i]) < relOf(ring[minIndex])) minIndex = i;
        }
        const rotated = [...ring.slice(minIndex), ...ring.slice(0, minIndex)];
        const key = rotated.map(relOf).join(' -> ');
        if (!seenCycles.has(key)) {
          seenCycles.add(key);
          cycles.push([...rotated.map(relOf), relOf(rotated[0])]);
        }
      }
    }
    stack.pop();
    color.set(node, BLACK);
  };
  for (const node of graph.keys()) if ((color.get(node) || WHITE) === WHITE) visit(node);
  return cycles;
}
const cycles = [...findCycles(adj), ...findCycles(pyAdj), ...findCycles(goAdj)];
cycles.sort((a, b) => a.join(' -> ').localeCompare(b.join(' -> ')));

/* 孤立模块：没有任何其它模块引用它。入口、测试、配置文件、脚本目录与文件路由约定
 * （Next.js/Remix 的 pages/、app/、routes/ 由框架按目录加载）不算孤立，避免误报。 */
const ENTRY_STEMS = new Set(['index', 'main', 'app', 'server', 'entry', 'client', 'bootstrap', 'sw', 'registerServiceWorker']);
const NON_ORPHAN_DIR_RE =
  /(?:^|\/)(?:__tests__|tests?|specs?|e2e|cypress|stories|storybook|\.storybook|scripts?|bin|tools|docs|migrations?|seeds?|prisma|public|static|fixtures?|mocks?)\//i;
const ROUTER_DIR_RE = /(?:^|\/)(?:pages|app|routes|router)\//i;
const CONFIG_FILE_RE =
  /(?:^|\/)(?:[^/]*\.config\.[^/]+|(?:middleware|layout|page|loading|error|not-found|template|default|route|sitemap|robots|manifest|icon|opengraph-image)\.[cm]?[jt]sx?)$/i;
const TEST_OR_TYPE_RE = /\.(?:test|spec|stories|config|d)\.[^/]+$/i;

const orphans = [];
if (hasJs) {
  for (const file of files) {
    if (referenced.has(file)) continue;
    const rel = relOf(file);
    if (NON_ORPHAN_DIR_RE.test(rel) || ROUTER_DIR_RE.test(rel) || CONFIG_FILE_RE.test(rel) || TEST_OR_TYPE_RE.test(rel)) continue;
    const depth = rel.split('/').length;
    const stem = path.basename(file).replace(/\.[^.]+$/, '');
    if (depth <= 2 && ENTRY_STEMS.has(stem)) continue;
    orphans.push(rel);
  }
  orphans.sort((a, b) => a.localeCompare(b));
}

const showLines = (items, format) => {
  items.slice(0, limit).forEach((item) => r.note(format(item)));
  if (items.length > limit) r.note(("" + "... 另有 " + (items.length - limit) + " 条（--limit 调整显示数量）"));
};

if (!noSource) {
  if (hasJs) {
    r.section('悬空导入');
    if (dangling.length === 0) {
      r.ok(("" + "没有悬空导入（解析 " + (edgeCount) + " 条本地依赖" + (aliases.length ? '，含 tsconfig paths 别名' : '') + "）"));
    } else {
      r.fail(("" + "悬空导入 " + (dangling.length) + " 处：import 指向不存在的本地文件（相对路径或 tsconfig paths 别名；重构后残留/拼写错误）"));
      showLines(dangling, (item) => ("" + (item.file) + ":" + (item.line) + "  导入 '" + (item.spec) + "' 找不到对应文件"));
    }
  }

  r.section('循环依赖');
  const langNote = [hasJs && 'JS/TS', hasPy && 'Python', hasGo && 'Go'].filter(Boolean).join(' + ');
  if (cycles.length === 0) {
    r.ok(("" + "没有发现循环依赖（" + (langNote) + "）"));
  } else {
    r.warn(("" + "循环依赖 " + (cycles.length) + " 组（" + (langNote) + "；会拖累构建/转译与单元测试隔离，把共享部分抽到第三个模块）"));
    showLines(cycles, (chain) => chain.join(' → '));
  }

  if (hasJs) {
    r.section('孤立模块');
    if (orphans.length === 0) {
      r.ok('没有发现未被引用的源码模块');
    } else {
      r.warn(("" + "未被任何模块引用的文件 " + (orphans.length) + " 个（确认是否死代码；约定路由/入口/测试/配置已跳过）"));
      showLines(orphans, (rel) => rel);
    }
  }
}

const summary = {
  title: '模块依赖体检',
  scope: hasFlag('changed') ? 'changed' : 'all',
  scanned: files.length,
  pythonFiles: pyFiles.length,
  goFiles: goFiles.length,
  aliases: aliases.length,
  edges: edgeCount,
  dangling: dangling.length,
  cycles: cycles.length,
  orphans: orphans.length,
  details: {
    dangling: dangling.slice(0, limit * 2),
    cycles: cycles.slice(0, limit * 2),
    orphans: orphans.slice(0, limit * 2),
  },
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({
  toolError: noSource,
  exitWhen: strict && cycles.length + orphans.length > 0,
  extra: [
    '',
    c.gray('范围：JS/TS 解析相对导入与 tsconfig/jsconfig paths 别名（extends 继承的父配置不递归）；Python/Go 只查循环导入；第三方包不判。'),
  ],
});
