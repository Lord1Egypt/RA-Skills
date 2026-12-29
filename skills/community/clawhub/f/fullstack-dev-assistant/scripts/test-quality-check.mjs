#!/usr/bin/env node
/**
 * 测试质量检查：查「测试跑了，但没测到东西」
 *
 * 为什么单独做一个脚本：test-run 只看退出码。而下面这几类问题跑测试永远发现不了——
 * 1) it.only 提交上去，CI 只跑那一个用例，其余全被忽略，结果照样全绿；
 * 2) 测试体里一条断言都没有（只有 await 调用），框架认为通过；
 * 3) 测试文件用固定 sleep 等异步，本地过、CI 挂，属于 flaky 源头。
 * 这三类只有静态扫描能发现，且都属于「检查绿了但东西是坏的」。
 *
 * 用法:
 *   node test-quality-check.mjs                 # 扫全仓测试文件
 *   node test-quality-check.mjs --strict        # 建议项也按失败处理
 *   node test-quality-check.mjs --changed       # 只看 Git 改动过的文件
 *   node test-quality-check.mjs --dir tests     # 只扫指定目录
 *   node test-quality-check.mjs --max-files 5000
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  readJson,
  readText,
  walkFiles,
  applyChangedFilter,
  jsonOut,
  c,
} from './_lib.mjs';

const root = targetDir();
const scanRoot = flag('dir') ? path.resolve(root, flag('dir')) : root;
const strict = hasFlag('strict');
const r = report('🧪 测试质量检查');
const advisory = strict ? 'fail' : 'warn';

// 测试文件识别按语言分派：只用扩展名会漏掉 Python/Go/Java 的命名约定。
const CODE_EXTS = [
  '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.mts', '.cts', '.vue', '.svelte',
  '.py', '.go', '.java', '.kt', '.rb', '.php', '.cs',
];
const TEST_NAME_RES = [
  /\.(?:test|spec)\.[^/\\]+$/i, // foo.test.ts / foo.spec.js
  /[._-](?:test|spec)\.[^/\\]+$/i, // foo_test.py / foo-test.go
  /^test_.*\.py$/i, // test_foo.py
  /(?:Test|Tests|IT|Spec)\.(?:java|kt|cs)$/, // FooTest.java
  /_spec\.rb$/i, // foo_spec.rb
];
const TEST_DIR_RE = /(?:^|[/\\])(?:__tests__|__test__|tests?|spec|e2e)(?:[/\\]|$)/i;

const isTestFile = (full) => {
  const base = path.basename(full);
  if (TEST_NAME_RES.some((re) => re.test(base))) return true;
  const rel = path.relative(root, full).replace(/\\/g, '/');
  // 路径里带 tests/ 目录但文件名不符合约定（fixture、helper）不算测试文件，
  // 只有同时含有用例声明才在后续判据里被看见，这里先按目录收进来。
  return TEST_DIR_RE.test(rel) && /\.(?:js|jsx|mjs|cjs|ts|tsx|vue|svelte|py|go)$/i.test(base);
};

const candidates = walkFiles(scanRoot, {
  exts: CODE_EXTS,
  maxFiles: Number(flag('max-files')) || 6000,
  maxSize: 1024 * 1024,
});
const allTests = candidates.filter(isTestFile);
const filtered = applyChangedFilter(allTests, root, hasFlag('changed'));
if (filtered.notRepo) r.warn('--changed 需要 Git 仓库，已退回全量扫描');
const tests = filtered.files;

if (tests.length === 0) {
  const pkg = readJson(path.join(root, 'package.json'));
  const hasTestScript = pkg.ok && Boolean(pkg.data.scripts && pkg.data.scripts.test);
  if (hasTestScript) {
    r.fail(("" + "package.json 声明了 test 脚本，但按命名约定找不到任何测试文件"));
    r.note('  脚本会「通过」，因为没有任何用例被执行。检查 test 脚本是否只是 echo 或指向不存在的目录。');
  } else {
    r.info('没有找到测试文件（按 *.test.* / *.spec.* / test_*.py / *_test.go 等约定）');
  }
  // 一个测试文件都没有：这是「未验证」，不是「通过 0」。
  // hasTestScript 时已有 fail 项 → exit 1；否则按未验证处理 → exit 2，避免被读成绿灯。
  if (!hasTestScript) r.info('结论：未验证（没有测试文件，也没有执行任何用例）');
  jsonOut({ testFiles: 0, only: 0, skip: 0, noAssert: 0, sleeps: 0 });
  r.done({ failExit: hasTestScript, toolError: !hasTestScript });
  process.exit(process.exitCode);
}

r.info(("" + "扫描 " + (tests.length) + " 个测试文件"));

// 各类问题的收集器。统一结构：文件 + 行号 + 证据，便于定位。
const hits = { only: [], skip: [], noAssert: [], customRunner: [], sleep: [], emptyCatch: [], weak: [] };

/* 用例声明：JS 的 it/test/specify（含 .each/.concurrent 变体）、Python def test_、Go func Test。
 * 前导断言 (?<![.\w$]) 是必须的：正则的 re.test(s) 在真实测试里遍地都是，
 * 没有它会把 139 处 .test( 当成 139 个用例（mutation_test.mjs 实测）。 */
const DECLARE_RES = [
  /(?<![.\w$])(?:it|test|specify)\s*(?:\.\s*(?:each|concurrent|failing|sequential))?\s*\(/g,
  /^\s*(?:async\s+)?def\s+test_\w+/gm,
  /^func\s+Test\w+\s*\(/gm,
  /@Test\b/g,
];
/* 断言：按语言列成表而不是一条大正则。两个原因：
 * 一条 200 字符宽的正则读不出哪部分是哪个语言；拆开后每种写法一目了然，
 * 加语言也不用改动已有的项。 */
const ASSERT_RES = [
  /(?<![.\w$])expect\s*\(/,
  /(?<![.\w$])assert\w*\s*[(.]/,
  /\bshould\b/,
  /\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\b/,
  /require\.\w+\(/,
  /assert\.\w+\(/,
  /self\.assert\w+\(/,
  /XCTAssert\w*\(/,
  /\.to(?:Be|Equal|Throw|Match|Have)\w*\(/,
];
const hasAssert = (text) => ASSERT_RES.some((re) => re.test(text));

/* 框架识别：只有认得出测试框架，才敢断言「零断言」。
 * 自研 runner 用 judge()/check() 自定义断言，硬判零断言就是误报——
 * 这个仓库自己的 mutation_test.mjs 就会被冤枉 142 次。宁可漏报不可误报。 */
const JS_FRAMEWORKS = new Set([
  'vitest', '@jest/globals', 'jest', 'mocha', 'node:test', 'assert',
  'node:assert', 'node:assert/strict', '@playwright/test', 'chai', 'uvu', 'ava', 'tap', 'jasmine', 'supertest',
]);
const jsImportRe = /(?:from|require\s*\()\s*['"]([^'"\n]+)['"]/g;
const hasJsFramework = (text) => {
  jsImportRe.lastIndex = 0;
  for (let m = jsImportRe.exec(text); m; m = jsImportRe.exec(text)) {
    if (JS_FRAMEWORKS.has(m[1])) return true;
  }
  return false;
};

const FRAMEWORK_RES = [
  { lang: 'py', re: /^\s*(?:import|from)\s+(?:pytest|unittest)\b/m },
  { lang: 'go', re: /^\s*"testing"$/m },
  { lang: 'jvm', re: /^\s*import\s+(?:static\s+)?org\.(?:junit|testng|assertj)\./m },
  { lang: 'ruby', re: /require\s+['"](?:rspec|minitest|test\/unit)/ },
  { lang: 'php', re: /PHPUnit\\Framework|use\s+PHPUnit/ },
  { lang: 'dotnet', re: /\busing\s+(?:Xunit|NUnit|Microsoft\.VisualStudio\.TestTools)/ },
];
const frameworkOf = (text) => {
  if (hasJsFramework(text)) return 'js';
  for (const { lang, re } of FRAMEWORK_RES) if (re.test(text)) return lang;
  return null;
};

const lineOf = (text, index) => text.slice(0, index).split('\n').length;

for (const file of tests) {
  const rel = path.relative(root, file).replace(/\\/g, '/');
  const text = readText(file);
  if (text === null) continue;

  // 1) .only 残留：CI 只跑一个用例却显示全绿，属于必改。
  const onlyRe = /\b(?:it|test|describe|specify|context|suite)\s*\.\s*only\b|\b(?:fit|fdescribe|fcontext)\s*\(/g;
  for (let m = onlyRe.exec(text); m; m = onlyRe.exec(text)) {
    hits.only.push({ file: rel, line: lineOf(text, m.index), text: m[0].replace(/\s+/g, '') });
  }

  // 2) skip/todo 残留：不是错误，但会让覆盖率数字骗人，记建议项。
  const skipRe = /\b(?:it|test|describe|specify|context|suite)\s*\.\s*(?:skip|todo)\b|\b(?:xit|xdescribe|xtest)\s*\(/g;
  for (let m = skipRe.exec(text); m; m = skipRe.exec(text)) {
    hits.skip.push({ file: rel, line: lineOf(text, m.index), text: m[0].replace(/\s+/g, '') });
  }

  // 3) 有声明、全文件零断言：这类「测试」跑完永远绿，最容易骗过覆盖率之外的判断。
  //    仅在识别到测试框架时判定，自研 runner 走自定义断言，不在判断范围内。
  let declares = 0;
  for (const re of DECLARE_RES) {
    re.lastIndex = 0;
    const found = text.match(re);
    if (found) declares += found.length;
  }
  const framework = frameworkOf(text);
  if (declares > 0 && !hasAssert(text)) {
    if (framework) hits.noAssert.push({ file: rel, cases: declares, framework });
    else hits.customRunner.push({ file: rel, cases: declares });
  }

  // 4) 固定 sleep：本地过、CI 挂的典型来源。只认 ≥1000ms 的，短延迟多为轮询步长。
  const sleepRes = [
    /\bsleep\s*\(\s*(\d{3,})\s*\)/g,
    /setTimeout\s*\([^,)]{0,60},\s*(\d{3,})\s*\)/g,
  ];
  for (const re of sleepRes) {
    for (let m = re.exec(text); m; m = re.exec(text)) {
      const ms = Number(m[1]);
      if (ms >= 1000) {
        hits.sleep.push({ file: rel, line: lineOf(text, m.index), ms });
        break; // 同一文件只报一次，避免一个循环里 20 行 sleep 刷屏
      }
    }
  }

  // 5) 空 catch：吞掉异常等于把失败当成功。只认完全空的块，带注释的不算。
  const catchRe = /catch\s*(?:\([^)]{0,40}\))?\s*\{\s*\}/g;
  for (let m = catchRe.exec(text); m; m = catchRe.exec(text)) {
    hits.emptyCatch.push({ file: rel, line: lineOf(text, m.index) });
  }

  // 6) 弱断言：toBeTruthy/toBeDefined 单独出现且全文件没有更具体的断言，
  //    意味着「只要不抛错就算过」，与不写断言的效果接近。
  const hasSpecific =
    /\.to(?:Be|Equal|StrictEqual|Match|Contain|Throw|Reject|HaveBeenCalled|MatchSnapshot)\w*\(/.test(text);
  if (!hasSpecific && framework) {
    const weakRe = /\.to(?:BeTruthy|Truthy|toBeDefined|Defined|not\.toBe(?:Null|Undefined))\s*\(/g;
    const weakHits = text.match(weakRe);
    if (weakHits && declares > 0) hits.weak.push({ file: rel, cases: declares, weak: weakHits.length });
  }
}

/* ---------------- 覆盖缺口（按文件引用） ----------------
 * 上面查的是「测试写得对不对」，这里查「哪些源码文件没有测试文件直接引用」。
 * 只认直接引用：模块经上层模块被间接测到的情况这里看不出来，
 * 所以只给建议项，措辞也只说「没有测试文件直接引用」。 */

// 入口、配置、纯类型声明没有独立逻辑，不参与统计
const ENTRY_LIKE_STEMS = [
  'index', 'main', 'app', 'server', 'config', 'configuration', 'setup', 'constants', 'types', 'interfaces', 'enums',
  'page', 'layout', 'route', 'loading', 'error', 'not-found', 'template', 'middleware', 'instrumentation',
];
const PY_ENTRY_FILES = ['__init__.py', 'conftest.py', 'manage.py', 'wsgi.py', 'asgi.py', 'settings.py', 'urls.py'];
const isEntryLike = (full) => {
  const base = path.basename(full);
  const stem = base.replace(/\.[^.]+$/, '');
  return (
    /\.d\.ts$/.test(base) ||
    /\.config\.[cm]?[jt]sx?$/.test(base) ||
    ENTRY_LIKE_STEMS.includes(stem) ||
    PY_ENTRY_FILES.includes(base)
  );
};
const scopeOf = (list) => applyChangedFilter(list, root, hasFlag('changed')).files;
const sourceFiles = scopeOf(candidates.filter((file) => !isTestFile(file) && !isEntryLike(file)));

/* 测试文件引用了哪些模块名，按语言各有各的写法：
 * JS/TS 看 import / require 的路径末段；Python 看 from ... import；Go 看同目录的 _test.go；
 * Java/C# 看「类名 + Test」的命名约定。 */
const SPEC_RE = /(?:\bfrom|\bimport|require\s*\(|import\s*\(|jest\.mock\s*\(|vi\.mock\s*\()\s*["']([^"'\n]+)["']/g;
const PY_IMPORT_RE = /^\s*(?:from\s+([\w.]+)\s+import\s+([\w., *()\\]+)|import\s+([\w., ]+))/gm;
const referenced = new Set();
const conventionStems = new Set();
// 引用关系取全部测试文件（--changed 时只把缺口范围收窄到变更的源码，否则会大面积误报）
for (const file of allTests) {
  const text = readText(file);
  if (text === null) continue;
  for (const m of text.matchAll(SPEC_RE)) {
    const parts = m[1]
      .split('?')[0]
      .replace(/\.[cm]?[jt]sx?$|\.vue$|\.svelte$|\.json$|\.css$/, '')
      .split('/');
    const last = parts[parts.length - 1];
    referenced.add(last === 'index' ? parts[parts.length - 2] : last);
  }
  for (const m of text.matchAll(PY_IMPORT_RE)) {
    const names = m[1]
      ? [...m[1].split('.'), ...m[2].replace(/[()*\\]/g, '').split(',')]
      : m[3].split(',');
    for (const name of names) if (name.trim()) referenced.add(name.trim());
  }
  const testStem = path.basename(file).replace(/\.[^.]+$/, '').replace(/^(?:test_)/, '').replace(/(?:_test|Tests?|IT|Specs?)$/, '');
  conventionStems.add(testStem);
}
const sizeOf = (file) => {
  try {
    return fs.statSync(file).size;
  } catch {
    return 0;
  }
};
const untested = sourceFiles
  .filter((file) => {
    const stem = path.basename(file).replace(/\.[^.]+$/, '');
    if (referenced.has(stem) || conventionStems.has(stem)) return false;
    return !fs.existsSync(path.join(path.dirname(file), ("" + (stem) + "_test.go")));
  })
  .map((file) => ({ file: path.relative(root, file).replace(/\\/g, '/'), bytes: sizeOf(file) }))
  .sort((a, b) => b.bytes - a.bytes);

/* ---------------- 报告 ---------------- */

// 输出按「能定位根因」的最少信息给：每类前 3 条明细，其余只给数量。
// 测试文件动辄几十个，逐行列会把输出刷成几百行，模型读它纯属浪费。
const listCap = hasFlag('verbose') ? 100 : 3;
const show = (items, fmt) => {
  items.slice(0, listCap).forEach((x) => r.note(("" + "  " + (fmt(x)))));
  if (items.length > listCap) r.note(("" + "  ... 另有 " + (items.length - listCap) + " 个"));
};

r.section('用例开关');
r.assert(
  hits.only.length === 0,
  '没有 .only 残留',
  ("" + (hits.only.length) + " 处 .only：CI 只跑这些用例，其余被静默忽略但仍显示全绿"),
);
if (hits.only.length) show(hits.only, (x) => ("" + (x.file) + ":" + (x.line) + "  " + (x.text)));

r.check(
  hits.skip.length === 0,
  ("" + "跳过/待办用例 " + (hits.skip.length) + " 处（skip/todo/xit），会拉低实际覆盖"),
  advisory,
);
if (hits.skip.length) show(hits.skip, (x) => ("" + (x.file) + ":" + (x.line) + "  " + (x.text)));

r.section('断言有效性');
if (hits.customRunner.length) {
  r.info(("" + (hits.customRunner.length) + " 个文件用自研断言（非 jest/vitest/pytest 等），跳过零断言判定"));
}
r.assert(
  hits.noAssert.length === 0,
  '每个测试文件都有断言',
  ("" + (hits.noAssert.length) + " 个测试文件只有用例声明、零断言：跑完必绿，等于没测"),
);
if (hits.noAssert.length) show(hits.noAssert, (x) => ("" + (x.file) + "  " + (x.cases) + " 个用例，0 条断言"));

r.check(
  hits.weak.length === 0,
  ("" + (hits.weak.length) + " 个文件只用 toBeTruthy/toBeDefined 一类弱断言"),
  advisory,
);
if (hits.weak.length) show(hits.weak, (x) => ("" + (x.file) + "  " + (x.cases) + " 个用例，仅 " + (x.weak) + " 条弱断言"));

r.check(hits.emptyCatch.length === 0, ("" + "空 catch " + (hits.emptyCatch.length) + " 处（吞掉异常当成功）"), advisory);
if (hits.emptyCatch.length) show(hits.emptyCatch, (x) => ("" + (x.file) + ":" + (x.line) + "  catch {}"));

r.section('稳定性');
r.check(
  hits.sleep.length === 0,
  ("" + (hits.sleep.length) + " 个文件用 ≥1s 的固定 sleep 等异步（CI 上易 flaky）"),
  advisory,
);
if (hits.sleep.length) show(hits.sleep, (x) => ("" + (x.file) + ":" + (x.line) + "  等待 " + (x.ms) + "ms"));

r.section('覆盖缺口（按文件引用）');
if (sourceFiles.length === 0) {
  r.info('没有可统计的源码模块（入口、配置与类型声明不计入）');
} else {
  const percent = Math.round((untested.length / sourceFiles.length) * 100);
  // 只给建议项：间接覆盖的模块也会出现在这里，判成必改就是误报
  r.assert(
    untested.length === 0,
    ("" + (sourceFiles.length) + " 个源码模块都有测试文件直接引用"),
    ("" + (untested.length) + "/" + (sourceFiles.length) + " 个源码模块（" + (percent) + "%）没有任何测试文件直接引用"),
    'warn',
  );
  // 按体积从大到小列：越大的模块越值得先补测试
  const gapCap = hasFlag('verbose') ? 50 : 5;
  untested.slice(0, gapCap).forEach((x) => r.note(("" + "  " + (x.file) + "  (" + (Math.max(1, Math.round(x.bytes / 1024))) + " KB)")));
  if (untested.length > gapCap) r.note(("" + "  ... 另有 " + (untested.length - gapCap) + " 个，--verbose 查看更多"));
  if (untested.length) {
    r.note('  只统计直接引用：经上层模块间接覆盖的模块也会列在这里。优先给体积最大的补测试。');
  }
}

// 假测试：test 脚本存在但不执行任何用例（echo、占位符）。
const pkg = readJson(path.join(root, 'package.json'));
if (pkg.ok) {
  const testScript = String((pkg.data.scripts || {}).test || '');
  if (/^(?:echo|printf|exit|true)\b/i.test(testScript.trim()) || /no test specified/i.test(testScript)) {
    r.fail(("" + "test 脚本不执行用例：" + (testScript.slice(0, 60))));
  } else if (testScript && /\bvitest\b|\bjest\b|\bmocha\b|\bpytest\b|\bgo test\b/.test(testScript)) {
    if (/--passWithNoTests/.test(testScript)) {
      r.warn('test 脚本带 --passWithNoTests：用例全被过滤掉也会退 0');
    }
  }
}

const summary = {
  testFiles: tests.length,
  only: hits.only.length,
  skip: hits.skip.length,
  noAssert: hits.noAssert.length,
  customRunner: hits.customRunner.length,
  weakAssert: hits.weak.length,
  emptyCatch: hits.emptyCatch.length,
  sleeps: hits.sleep.length,
  sourceModules: sourceFiles.length,
  untestedModules: untested.map((x) => x.file),
};
jsonOut(summary);

r.done({
  extra: [
    '',
    c.gray('范围：静态扫描测试代码结构，不判断测试是否覆盖业务逻辑（那要跑覆盖率）。'),
  ],
});
