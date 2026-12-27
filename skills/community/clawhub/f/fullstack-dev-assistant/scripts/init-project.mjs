#!/usr/bin/env node
/**
 * 项目基础配置文件初始化（只创建缺失文件，默认不覆盖）
 *
 * 用法:
 *   node init-project.mjs             # 生成缺失的配置文件（不覆盖已有文件）
 *   node init-project.mjs --dry-run   # 只列出将创建的文件
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, hasFlag, c } from './_lib.mjs';

const cwd = targetDir();
const dryRun = hasFlag('dry-run');
const r = report('📁 项目基础配置初始化');

const FILES = {
  '.gitignore': `# 依赖
node_modules/
.pnp
.pnp.js
.pnpm-store/

# 构建产物
dist/
build/
out/
.next/
.nuxt/
.output/
.svelte-kit/
coverage/
*.tsbuildinfo

# 环境变量（.env.example 需要提交）
.env
.env.local
.env.*.local
!.env.example

# 日志
logs/
*.log
npm-debug.log*
yarn-debug.log*
pnpm-debug.log*

# 编辑器 / 系统
.idea/
.vscode/*
!.vscode/settings.json
!.vscode/extensions.json
.DS_Store
Thumbs.db
`,
  '.dockerignore': `node_modules
npm-debug.log*
.git
.gitignore
.env
.env.*
!.env.example
dist
build
coverage
.vscode
.idea
README.md
Dockerfile
docker-compose*.yml
docker-compose*.yaml
`,
  '.editorconfig': `root = true

[*]
indent_style = space
indent_size = 2
end_of_line = lf
charset = utf-8
trim_trailing_whitespace = true
insert_final_newline = true

[*.md]
trim_trailing_whitespace = false

[*.py]
indent_size = 4
`,
  '.vscode/settings.json': `{
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": "explicit"
  },
  "files.eol": "\\n",
  "files.trimTrailingWhitespace": true
}
`,
  '.vscode/extensions.json': `{
  "recommendations": [
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "bradlc.vscode-tailwindcss"
  ]
}
`,
};

/* 写入隔离（不跟随符号链接、不覆盖已有文件）：
 * 1) 从 cwd 到目标逐级 lstat，任何一级是符号链接就跳过——不跟随链接写项目外；
 * 2) 解析已存在祖先的 realpath，确认最终落点在项目真实根目录内；
 * 3) 只创建缺失文件，用 flag:'wx' 独占创建，已存在（含链接）一律跳过/拒绝。 */
const realRoot = (() => {
  try { return fs.realpathSync(cwd); } catch { return cwd; }
})();
const hasSymlinkComponent = (full) => {
  const rel = path.relative(cwd, full);
  let cur = cwd;
  for (const part of rel.split(path.sep)) {
    cur = path.join(cur, part);
    try {
      if (fs.lstatSync(cur).isSymbolicLink()) return true;
    } catch {
      return false; // 后面的路径还不存在，不可能是符号链接
    }
  }
  return false;
};
const escapesProject = (full) => {
  const parent = path.dirname(full);
  let probe = parent;
  const rest = [];
  while (!fs.existsSync(probe)) {
    const up = path.dirname(probe);
    if (up === probe) break;
    rest.unshift(path.basename(probe));
    probe = up;
  }
  let realBase = probe;
  try { realBase = fs.realpathSync(probe); } catch { /* 保留原值 */ }
  const resolved = path.resolve(realBase, ...rest);
  const rel = path.relative(realRoot, resolved);
  return rel.startsWith('..') || path.isAbsolute(rel);
};
let blocked = 0;

for (const [file, content] of Object.entries(FILES)) {
  const full = path.join(cwd, file);
  const exists = fs.existsSync(full);
  if (hasSymlinkComponent(full) || escapesProject(full)) {
    r.fail(`跳过 ${file}：路径含符号链接或解析后位于项目目录外，拒绝写入`);
    blocked++;
    continue;
  }
  if (exists) {
    r.info(`${file} 已存在，跳过`);
    continue;
  }
  if (dryRun) {
    r.warn(`将创建 ${file}`);
    continue;
  }
  try {
    fs.mkdirSync(path.dirname(full), { recursive: true });
    // wx：独占创建，目标已存在（含竞态下出现的符号链接）时抛 EEXIST，不覆盖
    fs.writeFileSync(full, content, { encoding: 'utf8', flag: 'wx', mode: 0o644 });
    r.ok(`已创建 ${file}`);
  } catch (error) {
    if (error && error.code === 'EEXIST') {
      r.info(`${file} 已存在，跳过`);
    } else {
      r.fail(`写入 ${file} 失败：${error && error.message ? error.message : error}`);
      blocked++;
    }
  }
}

if (dryRun) {
  console.log(c.gray('\n（dry-run：未写入任何文件，去掉 --dry-run 执行）'));
}

r.done({
  failExit: blocked > 0,
  extra: [
    '',
    '下一步:',
    `  node ${path.join('scripts', 'env-doctor.mjs')}   # 环境诊断`,
    `  node ${path.join('scripts', 'doctor.mjs')}       # 交付前全量体检`,
  ],
});
