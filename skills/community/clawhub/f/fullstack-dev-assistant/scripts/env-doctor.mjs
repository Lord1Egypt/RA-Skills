#!/usr/bin/env node
/**
 * 环境诊断：运行时版本、包管理器、项目结构、依赖/环境变量、磁盘、Git、常用端口
 *
 * 用法: node env-doctor.mjs [--json] [--offline]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  run,
  detectProject,
  hasFlag,
  humanSize,
  findGitRoot,
  listeningPorts,
  processName,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🔍 开发环境诊断');
const data = { runtimes: {}, project: {}, ports: {}, warnings: [] };

/* 1. 运行时 ---------------------------------------------------------- */
r.section('运行时');
/* Node 版本直接取 process.version：本脚本就运行在这个 Node 上，spawn 一个
 * node 去问它自己的版本纯属浪费——Windows 上每次进程创建约 43–100ms，
 * 而 env-doctor 是 doctor 并行检查里最慢的一项，它的时长直接决定体检总时长。 */
const nodeVersion = process.version;
{
  const major = Number(nodeVersion.replace(/^v/, '').split('.')[0]);
  data.runtimes.node = nodeVersion;
  if (major >= 20) r.ok(("" + "Node.js " + (nodeVersion)));
  else if (major >= 18) r.warn(("" + "Node.js " + (nodeVersion) + "（建议 20 LTS 及以上）"));
  else r.fail(("" + "Node.js " + (nodeVersion) + " 过低，本套脚本要求 >= 18"));
}

const project = detectProject(cwd);

// 只探测项目真正用得到的运行时。版本探测在 Windows 上每个进程约 100-600ms，
// 所以 npm/git 这类已知命令不再单独探测，git 状态直接在下方检查里体现。
const probes = [];
if (project.type === 'python' || fs.existsSync(path.join(cwd, 'requirements.txt'))) {
  probes.push(['Python', 'python', ['--version']]);
}
if (project.type === 'go') probes.push(['Go', 'go', ['version']]);
if (project.type === 'rust') {
  probes.push(['Rust', 'rustc', ['--version']]);
  probes.push(['Cargo', 'cargo', ['--version']]);
}
if (project.type === 'java') {
  probes.push(['Java', 'java', ['-version']]);
}
if (['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml', 'compose.yml', 'compose.yaml'].some((file) => fs.existsSync(path.join(cwd, file)))) {
  probes.push(['Docker', 'docker', ['--version']]);
}
for (const [label, exe, args] of probes) {
  const result = run(exe, args, { timeout: 10_000 });
  const text = (result.stdout || result.stderr || '').trim().split('\n')[0];
  if (result.ok && text) {
    data.runtimes[exe] = text;
    r.ok(("" + (label) + ": " + (text)));
  }
}
if (project.type === 'python' && !data.runtimes.python) {
  const py3 = run('python3', ['--version']);
  if (py3.ok) {
    data.runtimes.python = py3.stdout.trim();
    r.ok(("" + "Python: " + (data.runtimes.python)));
  }
}

/* 2. 项目结构 -------------------------------------------------------- */
r.section('项目结构');
data.project = {
  type: project.type,
  name: project.name,
  packageManager: project.pm,
};
if (project.errors.length > 0) project.errors.forEach((e) => r.fail(e));

if (project.type === 'node') {
  r.ok(("" + "Node 项目: " + (project.name) + "（包管理器 " + (project.pm) + "）"));
  const locks = ['pnpm-lock.yaml', 'package-lock.json', 'yarn.lock', 'bun.lockb'].filter(
    (f) => fs.existsSync(path.join(cwd, f)),
  );
  if (locks.length > 1) r.warn(("" + "存在多个锁文件: " + (locks.join(', ')) + "，依赖版本会不一致"));
  else if (locks.length === 1) r.ok(("" + "锁文件: " + (locks[0])));
  else r.warn('未找到锁文件，建议提交锁文件保证依赖可复现');

  if (project.pkg && project.pkg.engines && project.pkg.engines.node) {
    r.info(("" + "package.json engines.node: " + (project.pkg.engines.node)));
  }
  const scripts = Object.keys(project.scripts);
  r.info(("" + "可用脚本: " + (scripts.length > 0 ? scripts.join(', ') : '（无）')));
} else if (project.type === 'python') {
  r.ok('Python 项目（pyproject.toml / requirements.txt）');
} else if (project.type === 'go') {
  r.ok('Go 项目（go.mod）');
} else {
  r.info('未识别到 Node/Python/Go 项目，按通用目录检查');
}
if (project.miniapp) r.ok('检测到微信小程序工程（project.config.json）');

/* 3. 依赖与环境变量 -------------------------------------------------- */
r.section('依赖与环境变量');
if (project.type === 'node') {
  if (fs.existsSync(path.join(cwd, 'node_modules'))) r.ok('node_modules 已安装');
  else r.warn('node_modules 不存在，请先安装依赖');

  const envFiles = ['.env', '.env.local', '.env.development'].filter((f) =>
    fs.existsSync(path.join(cwd, f)),
  );
  const example = ['.env.example', '.env.sample', '.env.template'].find((f) =>
    fs.existsSync(path.join(cwd, f)),
  );
  if (envFiles.length > 0) r.ok(("" + "环境变量文件: " + (envFiles.join(', '))));
  else r.info('未找到 .env（如项目不需要可忽略）');
  if (example) r.ok(("" + "模板文件: " + (example)));
  else if (envFiles.length > 0) r.warn('有 .env 但没有 .env.example，交付前建议生成模板');
}

/* 4. 磁盘 ------------------------------------------------------------ */
r.section('磁盘');
try {
  const stat = fs.statfsSync(cwd);
  const total = stat.blocks * stat.bsize;
  const free = stat.bavail * stat.bsize;
  const usedPercent = total > 0 ? ((total - free) / total) * 100 : 0;
  data.disk = { total, free, usedPercent: Number(usedPercent.toFixed(1)) };
  if (usedPercent >= 90) r.fail(("" + "磁盘使用率 " + (usedPercent.toFixed(0)) + "%，空间不足"));
  else if (usedPercent >= 75) r.warn(("" + "磁盘使用率 " + (usedPercent.toFixed(0)) + "%，剩余 " + (humanSize(free))));
  else r.ok(("" + "磁盘使用率 " + (usedPercent.toFixed(0)) + "%，剩余 " + (humanSize(free))));
} catch {
  r.info('当前平台不支持读取磁盘信息，跳过');
}

/* 5. Git ------------------------------------------------------------- */
r.section('Git');
const repoRoot = findGitRoot(cwd);
if (repoRoot) {
  const status = run('git', ['status', '--porcelain', '--branch'], { cwd });
  const lines = status.stdout.split('\n').filter(Boolean);
  const header = lines.find((line) => line.startsWith('##')) || '';
  const changes = lines.filter((line) => !line.startsWith('##')).length;
  if (changes > 0) r.warn(("" + "工作区有 " + (changes) + " 个未提交变更"));
  else r.ok('工作区干净');

  const branchName = header.replace(/^##\s+/, '').split(/\.\.\.|\s/)[0];
  if (branchName) {
    data.project.branch = branchName;
    if (['main', 'master'].includes(branchName)) r.info(("" + "当前分支: " + (branchName)));
    else r.info(("" + "当前分支: " + (branchName) + "（非 main，提交前确认目标分支）"));
  }
} else {
  r.info('当前目录不是 Git 仓库');
}

/* 6. 常用端口 -------------------------------------------------------- */
r.section('常用开发端口');
/* 端口分两类，因为「被占用」的含义正好相反：
 * 应用端口（3000/5173…）被占 = 你的 dev server 可能起不来，要处理；
 * 数据服务端口（5432/6379）被占 = 本地数据库/缓存正常运行，是好消息不是问题。
 * 原来一律 warn，实测在 vercel/commerce 上报「端口 5432 被占用」，纯噪音。 */
const APP_PORTS = [3000, 3001, 4173, 5173, 8000, 8080];
const DATA_PORTS = [5432, 6379];
const occupied = [];
const listening = listeningPorts();
const withNames = hasFlag('names');
for (const port of [...APP_PORTS, ...DATA_PORTS]) {
  if (!listening.has(port)) continue;
  const pid = listening.get(port);
  const name = withNames && pid ? ("" + ": " + (processName(pid))) : '';
  const isData = DATA_PORTS.includes(port);
  occupied.push({ port, pid: pid ?? null, name: name ? name.slice(2) : '', kind: isData ? 'service' : 'app' });
  if (isData) r.note(("" + "端口 " + (port) + " 已有服务在跑（本地数据库/缓存，通常正常）"));
  else r.warn(("" + "端口 " + (port) + " 被占用" + (name) + (pid ? ("" + " (PID " + (pid) + ")") : '')));
}
data.ports = occupied;
if (!occupied.some((item) => item.kind === 'app')) r.ok('常用应用端口均空闲');

jsonOut(data);

r.done({
  extra: [
    '',
    c.gray('提示：端口被占用可运行  node scripts/port-check.mjs --kill          '),
  ],
});
