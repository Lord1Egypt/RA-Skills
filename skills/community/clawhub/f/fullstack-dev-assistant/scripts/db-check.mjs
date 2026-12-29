#!/usr/bin/env node
/**
 * 数据层与迁移检查：ORM 识别、迁移目录、危险迁移、环境变量、种子脚本
 *
 * 用法:
 *   node db-check.mjs              # 静态检查（不连数据库）
 *   node db-check.mjs --status     # 额外执行 prisma migrate status（需要数据库）
 *   node db-check.mjs --strict     # 危险迁移也视为失败
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  hasFlag,
  readJson,
  readText,
  walkFiles,
  run,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🗄️  数据层与迁移检查');
const strict = hasFlag('strict');

const exists = (file) => fs.existsSync(path.join(cwd, file));
const pkg = readJson(path.join(cwd, 'package.json'));
const deps = pkg.ok ? { ...(pkg.data.dependencies || {}), ...(pkg.data.devDependencies || {}) } : {};

/* 1. ORM 识别 --------------------------------------------------------- */
r.section('ORM / 迁移工具');
const orms = [];
if (exists('prisma/schema.prisma')) orms.push('prisma');
if (deps['@prisma/client'] || deps.prisma) orms.push('prisma');
if (exists('drizzle.config.ts') || exists('drizzle.config.js')) orms.push('drizzle');
if (deps['drizzle-orm']) orms.push('drizzle');
if (walkFiles(cwd, { includeNames: ['alembic.ini'], maxFiles: 5000 }).length > 0) orms.push('alembic');
if (exists('ormconfig.json') || exists('ormconfig.ts') || exists('src/data-source.ts') || exists('data-source.ts')) orms.push('typeorm');
if (deps['typeorm']) orms.push('typeorm');
if (exists('knexfile.js') || exists('knexfile.ts') || deps.knex) orms.push('knex');
if (deps.sequelize) orms.push('sequelize');
const ormList = [...new Set(orms)];
if (ormList.length === 0) r.warn('未识别到 ORM/迁移工具（不用数据库可忽略）');
else ormList.forEach((orm) => r.ok(orm));

/* 2. schema 与环境变量 ------------------------------------------------ */
r.section('Schema 与连接配置');
if (exists('prisma/schema.prisma')) {
  const schema = readText(path.join(cwd, 'prisma/schema.prisma')) || '';
  const models = [...schema.matchAll(/^model\s+(\w+)/gm)].map((match) => match[1]);
  r.ok(("" + "Prisma schema: " + (models.length) + " 个 model" + (models.length ? ("" + "（" + (models.slice(0, 5).join(', ')) + (models.length > 5 ? '…' : '') + "）") : '')));
  const url = (schema.match(/url\s*=\s*env\("([^"]+)"\)/) || [])[1];
  if (url) r.ok(("" + "datasource 使用环境变量 " + (url)));
  else if (/url\s*=\s*"[^"]+"/.test(schema)) r.fail('datasource URL 硬编码在 schema 里');
  const noId = models.filter((model) => {
    const block = (schema.match(new RegExp(("" + "model" + "\\" + "s+" + (model) + "\\" + "s*" + "\\" + "{[" + "\\" + "s" + "\\" + "S]*?" + "\\" + "}"))) || [''])[0];
    return !/@id\b|@@id\(/.test(block);
  });
  if (noId.length > 0) r.warn(("" + "以下 model 没有主键: " + (noId.join(', '))));
}

const envExample = ['.env.example', '.env.sample', '.env.template'].map((f) => path.join(cwd, f)).find((f) => fs.existsSync(f));
if (envExample) {
  const content = readText(envExample) || '';
  r.check(/DATABASE_URL|DB_HOST|POSTGRES|MYSQL|MONGO/i.test(content), '环境变量模板包含数据库连接配置', 'warn');
} else if (fs.existsSync(path.join(cwd, '.env'))) {
  r.info('使用根目录 .env 提供数据库配置（未生成 .env.example）');
} else if (ormList.length > 0) {
  r.warn('缺少 .env.example，协作者不知道需要哪些数据库变量');
}

/* 3. 迁移目录 --------------------------------------------------------- */
r.section('迁移文件');
const migrationDirs = ['prisma/migrations', 'drizzle', 'migrations', 'db/migrations', 'database/migrations', 'alembic/versions']
  .map((dir) => path.join(cwd, dir))
  .filter((dir) => fs.existsSync(dir));
// Alembic 可能在 backend/ 等子目录：递归找 versions 目录
const alembicVersions = walkFiles(cwd, { exts: ['.py'], maxFiles: 5000 }).filter((file) =>
  /[\\/]alembic[\\/]versions[\\/]/i.test(file),
);
if (alembicVersions.length > 0) migrationDirs.push(path.dirname(alembicVersions[0]));
if (migrationDirs.length === 0) {
  if (ormList.length > 0) r.fail('识别到 ORM 但没有迁移目录（生产变更无法审计/回滚）');
  else r.info('没有迁移目录');
} else {
  for (const dir of migrationDirs) {
    const files = walkFiles(dir, { exts: ['.sql', '.ts', '.js', '.py', '.prisma'], maxFiles: 2000, maxSize: 2 * 1024 * 1024 });
    r.ok(("" + (path.relative(cwd, dir)) + ": " + (files.length) + " 个迁移文件"));
    const destructive = [];
    for (const file of files) {
      if (/\.(undo|down|rollback)\./i.test(path.basename(file)) || /roll-?back/i.test(file)) continue;
      const content = readText(file) || '';
      if (/\b(DROP\s+TABLE|DROP\s+COLUMN|TRUNCATE|ALTER\s+COLUMN\s+\w+\s+SET\s+NOT\s+NULL)\b/i.test(content)) {
        destructive.push(path.relative(cwd, file));
      }
    }
    if (destructive.length > 0) {
      const message = ("" + "检测到可能破坏数据的迁移: " + (destructive.slice(0, 5).join(', ')));
      if (strict) r.fail(("" + (message) + "（确认已备份/有回滚方案）"));
      else r.warn(("" + (message) + "（上线前确认备份与回滚）"));
    } else {
      r.ok('未发现 DROP/TRUNCATE 类破坏性语句');
    }
  }
}

/* 4. 迁移状态（可选，需要数据库） ------------------------------------- */
if (hasFlag('status')) {
  r.section('迁移状态');
  if (ormList.includes('prisma')) {
    const prismaCli = path.join(cwd, 'node_modules', 'prisma', 'build', 'index.js');
    if (!fs.existsSync(prismaCli)) {
      r.warn('未找到本地 prisma CLI（node_modules/prisma）：先 npm ci 安装依赖；不用 npx（包执行器）自动下载未固定版本');
    } else {
      const result = run(process.execPath, [prismaCli, 'migrate', 'status'], { cwd, timeout: 60_000 });
      if (result.ok) r.ok('prisma migrate status 正常');
      else {
        r.warn('prisma migrate status 未通过（可能是数据库未启动/未配置）');
        r.note((result.stderr || result.stdout).split('\n').filter(Boolean).slice(-6).join('\n   '));
      }
    }
  } else {
    r.info('--status 目前只支持 Prisma');
  }
}

/* 5. 种子/初始化 ------------------------------------------------------ */
r.section('种子与初始化');
const scriptNames = pkg.ok ? Object.keys(pkg.data.scripts || {}) : [];
// Python 项目：prestart / initial_data / seed 文件
let pySeedFiles = [];
if (fs.existsSync(path.join(cwd, 'pyproject.toml')) || fs.existsSync(path.join(cwd, 'requirements.txt'))) {
  pySeedFiles = walkFiles(cwd, { exts: ['.py', '.sh'], maxFiles: 2000 })
    .filter((file) => /prestart|initial[-_]data|seed/i.test(path.basename(file)));
}
const seedScript = scriptNames.find((name) => /seed|fixture|init-?data/i.test(name));
if (seedScript) r.ok(("" + "种子脚本: " + (seedScript)));
else if (pySeedFiles.length > 0) {
  r.ok(("" + "种子/初始化文件: " + (pySeedFiles.slice(0, 3).map((file) => path.relative(cwd, file)).join(', ')) + (pySeedFiles.length > 3 ? '…' : '')));
} else {
  r.warn('没有 seed 脚本（本地/测试数据靠手工造）');
}
if (exists('prisma/seed.ts') || exists('prisma/seed.js')) r.ok('存在 prisma seed 文件');

jsonOut({ orms: ormList, migrationDirs: migrationDirs.map((dir) => path.relative(cwd, dir)) });

r.done({
  extra: [
    '',
    c.gray('说明：默认只做静态检查；加 --status 才连接数据库。危险迁移请先备份并准备回滚。'),
  ],
});
