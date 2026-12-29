#!/usr/bin/env node
/**
 * README 完整性检查：交付所需的章节与命令是否齐全
 *
 * 用法: node readme-check.mjs [--strict]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, hasFlag, readText, readJson, jsonOut, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('📖 README 完整性检查');
const strict = hasFlag('strict');

const readme = ['README.md', 'Readme.md', 'readme.md', 'README.MD']
  .map((f) => path.join(cwd, f))
  .find((f) => fs.existsSync(f));

if (!readme) {
  r.fail('没有 README，别人拿到项目不知道怎么跑');
  jsonOut({ title: 'README 完整性检查', readme: null, missingHard: ['README'], counts: r.counts });
  r.done();
  process.exit(1);
}
const content = readText(readme) || '';
// monorepo 常见：根 README 只是占位，真正文档在子目录（如 axum 的 axum/README.md）
const isPlaceholderRootReadme = content.length < 500 && /README\.md/i.test(content) && !/安装|install|Quick Start/i.test(content);
r.ok(("" + "找到 " + (path.basename(readme)) + "（" + (content.length) + " 字符" + (isPlaceholderRootReadme ? '，根 README 为占位' : '') + "）"));

// 库项目（无 start/dev 脚本、Go 库无 main.go、Rust 库无 src/main.rs）可以没有安装/启动命令
const looksLikeLibrary = (() => {
  if (fs.existsSync(path.join(cwd, 'go.mod')) && !fs.existsSync(path.join(cwd, 'main.go'))) return true;
  if (fs.existsSync(path.join(cwd, 'Cargo.toml')) && !fs.existsSync(path.join(cwd, 'src/main.rs'))) return true;
  // Python 包（pip 里被依赖的那种）同样不需要「安装/启动命令」写在 README 里：
  // Flask 的安装说明在 docs/installation.rst，README 只是介绍 + 一个示例。
  if (fs.existsSync(path.join(cwd, 'pyproject.toml'))) {
    const py = readText(path.join(cwd, 'pyproject.toml')) || '';
    // 有 ASGI/WSGI 服务入口的才算应用；只有 [project] 打包元数据的是库
    const hasAppEntry = /(uvicorn|gunicorn|streamlit|django|hypercorn|waitress)/i.test(py);
    if (/\[project\]/.test(py) && !hasAppEntry) return true;
  }
  const pkg = readJson(path.join(cwd, 'package.json'));
  if (pkg.ok) {
    const d = pkg.data;
    // 发布到 npm 的包（有 bin/files 且非 private）同样是「库」：
    // create-vue 的 README 写的是 npm create vue@latest，不是「克隆后 npm install」，
    // 按应用判据会误报缺安装步骤/安装命令/启动命令（实测 3 条 ❌）。
    if (!d.private && (d.bin || d.files) && (d.main || d.exports || d.bin || d.module || d.types)) return true;
    const pkgScripts = d.scripts || {};
    return !pkgScripts.start && !pkgScripts.dev && !pkgScripts.build && !pkgScripts.serve;
  }
  return false;
})();

const linkedDocs = /\]\((?:\.\/)?(?:development|deployment|docs?|CONTRIBUTING|getting[-_]started)[^)]*\.?md?\)/i.test(content);
const commandSource = linkedDocs ? ("" + (content) + "\n" + (['development.md', 'deployment-docker-compose.md', 'deployment.md', 'CONTRIBUTING.md', 'docs/']
  .map((f) => readText(path.join(cwd, f)) || '')
  .join('\n'))) : content;

const hasHeading = /^#\s+\S+/m.test(content) || /<h1[^>]*>\S+/i.test(content);
// 用图片 logo 代替文字标题是常见做法（express 用 HTML <picture>，也有用 Markdown ![]()），
// 但读屏软件与爬虫拿不到项目名。判 fail 是对的，文案要说明代价。
const headSnippet = content.slice(0, 600);
const logoOnly =
  !hasHeading &&
  (/!\[[^\]]*\]\([^)]+\)/.test(headSnippet) || /<(picture|img|svg)\b/i.test(headSnippet));
// 简介判据：H1 之后、第一个二级标题之前的正文 ≥ 20 字。
// 旧版用「全文 > 100 字符」当代理，把「标题 + 说明 + 安装 + 启动」这种合格 README 判成缺简介。
/* 实测踩坑：不能加 m 标志。m 模式下 $ 会匹配任意行尾，而 \r 本身也是行终止符，
 * 于是 CRLF 文件里 (\r?\n)+ 吃完换行后位置正好在 \r 之前，非贪婪的 [\s\S]*?
 * 直接取 0 长度返回空串 —— 结果是「所有 Windows 检出（core.autocrlf=true）的 README
 * 都判缺简介」。Vercel 官方 README 就因此被判「❌ 缺少项目简介」。
 * 去掉 m，用 (?:^|\r?\n) 定位 H1，用 $(?![\s\S]) 表示真正的文本末尾。 */
const introBlock = (content.match(/(?:^|\r?\n)#[ \t]+[^\r\n]*(?:\r?\n)+([\s\S]*?)(?=\r?\n##[ \t]|$(?![\s\S]))/) || [])[1] || '';
const introText = introBlock.replace(/[#>*\x60_|\-\s\[\]()]/g, '');
// 阈值 8 字：一句话说明通常就有 10 来字，卡到 20 会把「这是一个用于自测的项目」判成缺简介
const hasIntro = introText.length >= 8 || /(简介|介绍|Overview|Features|功能特性)/i.test(content);
// 根 README 只给链接、把命令放在子文档的写法很常见；这时要确认子文档链接确实存在，
// 而不是判它"缺安装步骤"。
const COMMAND_HINTS = {
  安装步骤: /安装|Install|快速开始/i,
  安装命令: /npm (install|i|ci)|pnpm (install|i)|uv sync|docker compose/i,
  启动命令: /npm run (dev|start)|uvicorn|docker compose up/i,
};
const checks = [
  // 标题和简介分开判：一个有 H1 但没写用途的项目，和连标题都没有的项目是两种问题
  ['项目标题', hasHeading, 'fail', '有项目标题'],
  ['项目简介', hasIntro, 'fail'],
  ['环境要求', /(环境要求|Requirements|Prerequisites|Node\.js\s*[>≥=]|Python\s*[>≥=])/i.test(commandSource), 'warn'],
  ['安装步骤', /(安装|Install|Getting Started|快速开始|Quick Start)/i.test(content) || linkedDocs, 'fail'],
  ['安装命令', /(npm (install|i|ci|create)|npx |pnpm (install|i|dlx|create)|yarn (install|create)|bun (install|x|create)|pip install|pipx run|uvx |poetry install|uv sync|go (get|install|mod download)|cargo install|mvn (install|verify)|gradle (build|install)|npm run (init|setup|bootstrap)|docker compose( up| build)|docker-compose up)/i.test(commandSource), 'fail'],
  ['启动命令', /(npm run (dev|start)|npm run \w+|pnpm (dev|start)|yarn (dev|start)|uvicorn|gunicorn|go run|cargo run|mvn spring-boot:run|gradle (bootRun|run)|node (src|dist|index)|gulp|开发者工具|docker compose up|docker-compose up)/i.test(commandSource), 'fail'],
  ['环境变量说明', /(环境变量|Environment Variables|\.env)/i.test(commandSource), 'warn'],
  ['访问地址/端口', /(localhost|127\.0\.0\.1|:\d{4})/i.test(commandSource), 'warn'],
  ['部署说明', /(部署|Deployment|Docker|production)/i.test(commandSource), 'warn'],
  // 判据要看“有没有真的画出目录树”，而不是“有没有用对标题词”：
  // 本 skill 自己的 README 用 ## 结构 + 树状符号，按词面判会误报缺失。
  ['目录结构', /(目录结构|项目结构|Directory|Project Structure|Structure)/i.test(content) || /[├└]──/.test(content), 'warn'],
  ['测试说明', /(测试|Test|test)/i.test(commandSource), 'warn'],
];

const missingHard = [];
for (const [label, ok, level, okText] of checks) {
  if (ok) {
    if (okText) {
      r.ok(okText);
      continue;
    }
    const hint = COMMAND_HINTS[label];
    if (linkedDocs && hint && !hint.test(content)) {
      r.ok(("" + "包含 " + (label) + "（详细命令在链接的子文档）"));
    } else r.ok(("" + "包含 " + (label)));
  } else if (level === 'fail') {
    if (isPlaceholderRootReadme) {
      r.warn(("" + "缺少 " + (label) + "（根 README 为占位，文档在子目录 README 中）"));
    } else if (label === '项目标题' && logoOnly) {
      // 有 logo 说明「是什么项目」的信息在，缺的是机器可读的文本形式：
      // express 这类顶级项目也这样写，判阻塞过重。降为建议，但把代价说清。
      r.warn('缺少文字标题（检测到图片 logo）：读屏软件与搜索引擎拿不到项目名，建议加一行 \x60# 项目名\x60');
    } else if (looksLikeLibrary && ['安装步骤', '安装命令', '启动命令'].includes(label)) {
      r.warn(("" + "缺少 " + (label) + "（库项目可选）"));
    } else {
      missingHard.push(label);
      r.fail(("" + "缺少 " + (label)));
    }
  } else {
    r.warn(("" + "缺少 " + (label) + "（建议补充）"));
  }
}

const techHits = [/React/i, /Vue/i, /Next/i, /Nest/i, /FastAPI/i, /Node/i, /TypeScript/i, /Go\b/i, /PostgreSQL/i, /Redis/i, /Docker/i]
  .filter((re) => re.test(content)).length;
if (techHits >= 2) r.ok(("" + "说明了技术栈（命中 " + (techHits) + " 个技术名词）"));
else r.warn(("" + "技术栈说明偏少（只命中 " + (techHits) + " 个，建议写明主要语言/框架/数据库）"));

const envFile = path.join(cwd, '.env.example');
if (fs.existsSync(envFile) && !/\.env\.example/.test(content)) {
  r.warn('存在 .env.example 但 README 没提到它');
}

jsonOut({
  title: 'README 完整性检查',
  readme: path.basename(readme),
  chars: content.length,
  placeholderRoot: isPlaceholderRootReadme,
  library: looksLikeLibrary,
  missingHard,
  warns: r.warns,
  counts: r.counts,
});

r.done({
  failExit: missingHard.length > 0,
  exitWhen: strict && (missingHard.length > 0 || r.counts.warn > 0),
  extra: [
    ...(missingHard.length > 0 ? ['', ("" + "必改缺失: " + (missingHard.join('、')))] : []),
    /* 结构清单是静态的，全绿时每次刷 4 行没有增量信息；缺章节时才有指导意义。 */
    ...(hasFlag('verbose') || missingHard.length > 0
      ? [
          '',
          '最小 README 结构:',
          '  # 项目名 + 一句话说明',
          '  ## 环境要求    ## 安装与启动    ## 环境变量',
          '  ## 目录结构    ## 测试          ## 部署',
          '',
          c.gray('提示：README 是交付物的一部分，不是可选项。'),
        ]
      : ['', c.gray('README 是交付物的一部分，不是可选项（完整结构清单见 --verbose）。')]),
  ],
});
