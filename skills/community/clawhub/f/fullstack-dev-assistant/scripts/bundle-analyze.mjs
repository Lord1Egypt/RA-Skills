#!/usr/bin/env node
/**
 * Bundle 分析：扫描构建产物、识别可优化的大依赖、给出对应打包器的分析配置
 *
 * 用法: node bundle-analyze.mjs [--dir dist] [--json]
 *       node bundle-analyze.mjs --save-baseline .fda/bundle-baseline.json   # 记录当前体积基线
 *       node bundle-analyze.mjs --baseline .fda/bundle-baseline.json        # 与基线对比（默认增长 >10% 提醒）
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  args,
  walkFiles,
  humanSize,
  readJson,
  detectPackageManager,
  valueFlag,
  writeReport,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('📊 Bundle 分析与优化建议');

const parsed = readJson(path.join(cwd, 'package.json'));
if (!parsed.ok) {
  // 没有 package.json 就谈不上 bundle 分析：这是“不适用”（2），不是项目缺陷（1）
  r.info(("" + "不适用：未找到/无法解析 package.json（" + (parsed.error) + "）"));
  r.done({ failExit: false, toolError: true });
  process.exit(2);
}
const pkg = parsed.data;
const strict = Boolean(args.flags.strict);
const deps = { ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) };
const pm = detectPackageManager(cwd);

/* 1. 项目类型 --------------------------------------------------------- */
r.section('项目类型');
const bundlers = [
  ['next', 'Next.js'],
  ['vite', 'Vite'],
  ['webpack', 'Webpack'],
  ['@rspack/core', 'Rspack'],
  ['nuxt', 'Nuxt'],
  ['@sveltejs/kit', 'SvelteKit'],
  ['astro', 'Astro'],
].filter(([dep]) => deps[dep]);
if (bundlers.length === 0) r.info('未识别到常见打包器');
else bundlers.forEach(([, name]) => r.ok(name));

/* 2. 产物扫描 --------------------------------------------------------- */
r.section('构建产物');
const baselinePath = valueFlag('baseline', '.fda/bundle-baseline.json');
const savePath = valueFlag('save-baseline', '.fda/bundle-baseline.json');
const totalByDir = {};
let grandTotal = 0;
const dirs = (flag('dir') ? [flag('dir')] : ['dist', 'build', 'out', '.next/static', '.output/public']).filter(
  (dir) => fs.existsSync(path.resolve(cwd, dir)),
);
if (dirs.length === 0) {
  r.info('未找到产物目录，先执行 build（如 npm run build）');
} else {
  for (const dir of dirs) {
    const full = path.resolve(cwd, dir);
    const files = walkFiles(full, { maxFiles: 3000, maxSize: 100 * 1024 * 1024 });
    const assets = [];
    for (const file of files) {
      let size = 0;
      try {
        size = fs.statSync(file).size;
      } catch {
        continue;
      }
      if (/\.(js|mjs|css)$/i.test(file)) assets.push({ file: path.relative(full, file), size, ext: path.extname(file) });
    }
    assets.sort((a, b) => b.size - a.size);
    const total = assets.reduce((sum, item) => sum + item.size, 0);
    totalByDir[dir] = total;
    grandTotal += total;
    r.info(("" + (dir) + "/ JS+CSS 共 " + (assets.length) + " 个，" + (humanSize(total))));
    assets.slice(0, 8).forEach((item) => {
      const line = ("" + (item.file.padEnd(48)) + " " + (humanSize(item.size)));
      if (item.size > 500 * 1024) r.warn(("" + (line) + "  ← 单文件过大"));
      else r.note(line);
    });
    const oversize = assets.filter((item) => item.size > 500 * 1024);
    if (oversize.length > 0 && strict) {
      r.fail(("" + (dir) + "/ " + (oversize.length) + " 个文件超过 500KB（--strict 下视为必改，首屏会明显变慢）"));
    }
    const unusedMaps = files.filter((file) => file.endsWith('.map'));
    if (unusedMaps.length > 0) r.warn(("" + (dir) + "/ 含 " + (unusedMaps.length) + " 个 .map 文件（sourcemap），生产环境可关闭"));
  }
}

/* 2.5 体积基线对比：单个字节数说明不了变好还是变坏，与基线对比才有结论 */
let baselineInfo = null;
if (baselinePath || savePath) {
  r.section('体积基线');
  if (savePath) {
    try {
      const saved = writeReport(savePath, { savedAt: new Date().toISOString(), totalBytes: grandTotal, dirs: totalByDir });
      r.ok(("" + "已保存体积基线 " + (path.relative(cwd, saved)) + "（" + (humanSize(grandTotal)) + "）"));
    } catch (error) {
      r.warn(("" + "基线保存失败: " + (error.message)));
    }
  }
  if (baselinePath) {
    let baseline = null;
    try {
      baseline = JSON.parse(fs.readFileSync(path.resolve(cwd, baselinePath), 'utf8'));
    } catch {
      baseline = null;
    }
    if (!baseline || typeof baseline.totalBytes !== 'number' || baseline.totalBytes <= 0) {
      r.warn(("" + "基线文件不存在或格式不对: " + (baselinePath) + "（先 --save-baseline 生成）"));
    } else if (grandTotal === 0) {
      r.warn('本次没有扫到产物，无法与基线对比');
    } else {
      const delta = grandTotal - baseline.totalBytes;
      const pct = (delta / baseline.totalBytes) * 100;
      const maxGrowth = Number(flag('max-growth', 10));
      const sign = delta >= 0 ? '+' : '-';
      const summaryText = ("" + (sign) + (pct.toFixed(1)) + "%（" + (sign) + (humanSize(Math.abs(delta))) + "）：" + (humanSize(baseline.totalBytes)) + " → " + (humanSize(grandTotal)));
      baselineInfo = { baselineBytes: baseline.totalBytes, totalBytes: grandTotal, deltaBytes: delta, pct };
      if (delta > 0 && pct > maxGrowth) {
        r.warn(("" + "产物体积比基线增长 " + (summaryText) + "，超过阈值 " + (maxGrowth) + "%（查是否引入大依赖或重复打包）"));
      } else {
        r.ok(("" + "产物体积对比基线 " + (summaryText)));
      }
    }
  }
}

/* 3. 可优化依赖 ------------------------------------------------------- */
r.section('可优化依赖');
const HEAVY = {
  moment: '换 dayjs / date-fns，体积可减小 80%+',
  lodash: '改用 lodash-es 并按需引入，或直接 lodash/xxx',
  antd: '确认使用按需引入（antd 5 默认支持 tree-shaking）',
  '@ant-design/icons': '按需引入具体图标，不要全量导入',
  echarts: '用 echarts/core 按需注册图表类型',
  rxjs: '只导入需要的操作符，避免全量',
  'core-js': '按 browserslist 按需 polyfill，不要全量引入',
  jquery: '现代前端基本不需要',
  'chart.js': '确认只注册实际使用的图表类型',
  'three': '按需引入模块，避免全量打包',
};
let heavyHits = 0;
for (const [dep, tip] of Object.entries(HEAVY)) {
  if (deps[dep]) {
    r.warn(("" + (dep) + ": " + (tip)));
    heavyHits++;
  }
}
if (heavyHits === 0) r.ok('未发现常见的大体积依赖');

/* 4. 分析工具配置 ----------------------------------------------------- */
r.section('分析工具');
if (deps.vite || deps.nuxt || deps.astro || deps['@sveltejs/kit']) {
  // 片段必须按项目实际框架生成：硬编码 react() 会让 Vue 项目照抄即构建失败
  const framework = deps.vue || deps.nuxt
    ? { name: 'vue', imp: "import vue from '@vitejs/plugin-vue';", call: 'vue(), ' }
    : deps.react
      ? { name: 'react', imp: "import react from '@vitejs/plugin-react';", call: 'react(), ' }
      : null;
  r.note(("" + "\n  " + (pm) + " add -D rollup-plugin-visualizer\n\n  // vite.config.ts\n  import { visualizer } from 'rollup-plugin-visualizer';\n" + (framework ? ("" + "  " + (framework.imp) + "\n") : '') + "  export default defineConfig({\n    plugins: [" + (framework ? framework.call : '') + "visualizer({ gzipSize: true, brotliSize: true, open: true })],\n  });\n"));
} else if (deps.next) {
  r.note(("" + "\n  " + (pm) + " add -D @next/bundle-analyzer\n\n  // next.config.mjs\n  import bundleAnalyzer from '@next/bundle-analyzer';\n  const withBundleAnalyzer = bundleAnalyzer({ enabled: process.env.ANALYZE === 'true' });\n  export default withBundleAnalyzer({});\n\n  ANALYZE=true " + (pm) + " run build\n"));
} else if (deps.webpack) {
  r.note(("" + "\n  " + (pm) + " add -D webpack-bundle-analyzer\n\n  // webpack.config.js\n  const { BundleAnalyzerPlugin } = require('webpack-bundle-analyzer');\n  module.exports = { plugins: [new BundleAnalyzerPlugin()] };\n"));
} else {
  r.info('未识别打包器，跳过工具配置建议');
}

jsonOut({ bundlers: bundlers.map(([, name]) => name), dirs, totalBytes: grandTotal, totalByDir, baseline: baselineInfo });

r.done({
  failExit: false,
  exitWhen: strict && r.counts.fail > 0,
  extra: [
    '',
    c.gray('建议顺序：先删无用依赖 → 再路由级代码分割 → 最后才考虑手动 manualChunks。'),
  ],
});
