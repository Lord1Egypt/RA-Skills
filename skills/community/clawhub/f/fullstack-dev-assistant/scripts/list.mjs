#!/usr/bin/env node
/**
 * 列出脚本：按组给出用途，选脚本时用
 *
 * 用法:
 *   node list.mjs                  # 全部，按组
 *   node list.mjs --group source   # 只看某组（entry/exec/source/html/doc/env/self）
 *   node list.mjs --server         # 只看需要服务已启动的
 *   node list.mjs --json
 */
import { flag, hasFlag, JSON_OUT, jsonOut, c } from './_lib.mjs';
import { GROUPS, SCRIPTS, groupOrder, publicScripts } from './_registry.mjs';

const wantGroup = flag('group', '') ? String(flag('group')) : '';
const onlyServer = hasFlag('server');
const onlyPublic = !hasFlag('all');

if (wantGroup && !GROUPS[wantGroup]) {
  console.error(("" + "❌ 未知分组: " + (wantGroup) + "（可选: " + (groupOrder.join(', ')) + "）"));
  process.exit(2);
}

let items = onlyPublic ? publicScripts() : SCRIPTS;
if (wantGroup) items = items.filter((s) => s.group === wantGroup);
if (onlyServer) items = items.filter((s) => s.server);

if (JSON_OUT) {
  jsonOut({
    total: items.length,
    groups: groupOrder
      .filter((key) => items.some((s) => s.group === key))
      .map((key) => ({
        key,
        label: GROUPS[key].label,
        desc: GROUPS[key].desc,
        scripts: items.filter((s) => s.group === key),
      })),
  });
  process.exit(0);
}

const width = Math.max(...items.map((s) => s.file.length)) + 2;
console.log(("" + "共 " + (items.length) + " 个脚本（加 --all 显示内部库）" + "\n"));
for (const key of groupOrder) {
  const group = items.filter((s) => s.group === key);
  if (group.length === 0) continue;
  console.log(("" + (c.bold(("" + "[" + (GROUPS[key].label) + "]"))) + " " + (c.gray(GROUPS[key].desc))));
  for (const item of group) {
    const marks = [];
    if (item.server) marks.push('需服务');
    if (item.writes) marks.push('会写文件');
    const tail = marks.length > 0 ? c.gray(("" + "  (" + (marks.join(' / ')) + ")")) : '';
    console.log(("" + "  " + (item.file.padEnd(width)) + (item.purpose) + (tail)));
  }
  console.log('');
}
console.log(c.gray('参数详情：node scripts/<name>.mjs --help ；分组筛选：--group <key>'));
