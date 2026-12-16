#!/usr/bin/env node
/**
 * 项目基础配置文件初始化（只创建缺失文件，默认不覆盖）
 *
 * 用法:
 *   node init-project.mjs             # 生成缺失的配置文件
 *   node init-project.mjs --dry-run   # 只列出将创建的文件
 *   node init-project.mjs --force     # 覆盖已存在文件
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, hasFlag, c } from './_lib.mjs';

const cwd = targetDir();
const dryRun = hasFlag('dry-run');
const force = hasFlag('force');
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

for (const [file, content] of Object.entries(FILES)) {
  const full = path.join(cwd, file);
  const exists = fs.existsSync(full);
  if (exists && !force) {
    r.info(`${file} 已存在，跳过`);
    continue;
  }
  if (dryRun) {
    r.warn(`${exists ? '将覆盖' : '将创建'} ${file}`);
    continue;
  }
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, content, 'utf8');
  r.ok(`${exists ? '已覆盖' : '已创建'} ${file}`);
}

if (dryRun) {
  console.log(c.gray('\n（dry-run：未写入任何文件，去掉 --dry-run 执行）'));
}

r.done({
  failExit: false,
  extra: [
    '',
    '下一步:',
    `  node ${path.join('scripts', 'env-doctor.mjs')}   # 环境诊断`,
    `  node ${path.join('scripts', 'doctor.mjs')}       # 交付前全量体检`,
  ],
});
