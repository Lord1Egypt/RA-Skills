#!/usr/bin/env node
/**
 * 端口占用检查（跨平台）
 *
 * 用法:
 *   node port-check.mjs                    # 检查常用端口
 *   node port-check.mjs 3000 5173          # 检查指定端口
 *   node port-check.mjs 3000 --kill        # 杀掉占用进程（必须显式给端口）
 *   node port-check.mjs --strict           # 有占用时退出码 1（CI 用）
 *   node port-check.mjs 3000 --json        # 机读结果
 *
 * 退出码: 0=没有占用（或有占用但未开 --strict）  1=--strict 下有占用  2=--kill 未指定端口（拒绝执行）
 */
import {
  report,
  args,
  hasFlag,
  isPortFree,
  listeningPorts,
  processName,
  killPid,
  jsonOut,
  c,
} from './_lib.mjs';

const r = report('🔌 端口占用检查');
const kill = hasFlag('kill');
const strict = hasFlag('strict');
const ports = args.positional.map(Number).filter((n) => Number.isInteger(n) && n > 0 && n < 65536);

// 安全护栏：--kill 不带端口时拒绝执行。
// 否则会按默认端口列表逐个查杀，5432/6379 很可能是本机数据库和缓存。
if (kill && ports.length === 0) {
  console.error(c.red('❌ --kill 必须显式指定端口，例如: node port-check.mjs 3000 --kill'));
  console.error(c.gray('   拒绝按默认端口列表批量结束进程（5432/6379 可能是你的数据库和缓存）。'));
  process.exit(2);
}

const targets = ports.length > 0 ? ports : [3000, 3001, 4173, 5173, 8000, 8080, 5432, 6379];

// 给了端口参数但全部非法：绝不能悄悄退回默认端口列表——
// 那样“检查的端口”和“用户要的端口”完全无关，却照样判通过。
if (args.positional.length > 0 && ports.length === 0) {
  console.error(c.red(`❌ 无效端口参数: ${args.positional.join(' ')}（需要 1-65535 的整数）`));
  console.error(c.gray('   不带参数才检查默认端口列表。'));
  process.exit(2);
}
if (ports.length > 0 && ports.length < args.positional.length) {
  const bad = args.positional.filter((item) => !ports.includes(Number(item)));
  r.warn(`忽略无效端口参数: ${bad.join(' ')}（需要 1-65535 的整数）`);
}

let occupied = 0;
const detail = [];
const listening = listeningPorts();
const withNames = hasFlag('names');
for (const port of targets) {
  const known = listening.size > 0;
  const inUse = known ? listening.has(port) : !(await isPortFree(port));
  if (!inUse) {
    r.ok(`端口 ${port} 空闲`);
    detail.push({ port, state: 'free', pid: null, name: null });
    continue;
  }
  occupied++;
  const pid = known ? listening.get(port) : null;
  if (!pid) {
    r.warn(`端口 ${port} 被占用（未获取到 PID，可能权限不足）`);
    detail.push({ port, state: 'occupied', pid: null, name: null });
    continue;
  }
  const name = withNames ? processName(pid) : '';
  if (kill) {
    const result = killPid(pid);
    if (result.ok) {
      r.ok(`端口 ${port} 原占用进程已结束（${name ? `${name}，` : ''}PID ${pid}）`);
      detail.push({ port, state: 'killed', pid, name: name || null });
      occupied--;
    } else {
      r.fail(`结束进程 ${pid} 失败: ${(result.stderr || result.error || '').split('\n')[0]}`);
      detail.push({ port, state: 'kill-failed', pid, name: name || null });
    }
  } else {
    r.warn(`端口 ${port} 被占用${name ? `: ${name}` : ''} (PID ${pid})`);
    detail.push({ port, state: 'occupied', pid, name: name || null });
  }
}

jsonOut({ title: '端口占用检查', occupied, strict, ports: detail });

r.done({
  exitWhen: strict && occupied > 0,
  extra: [
    '',
    kill ? c.gray('已尝试结束占用进程。') : c.gray(`结束占用: node port-check.mjs ${targets.join(' ')} --kill`),
  ],
});
