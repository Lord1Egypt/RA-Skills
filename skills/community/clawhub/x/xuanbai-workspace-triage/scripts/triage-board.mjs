#!/usr/bin/env node
/**
 * Xuanbai Workspace Color Triage — Zero-Dependency Offline CLI & HTML Board Generator v2.1.0
 * Zero network calls, zero external dependencies. Works standalone in any workspace.
 *
 * Usage:
 *   node scripts/triage-board.mjs --demo --preset faceted_jewels --out triage-board.html
 *   node scripts/triage-board.mjs --input tasks.md --preset editorial_stars --out triage-board.html
 *   node scripts/triage-board.mjs --input tasks.json --format markdown
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'

const PRESETS = {
  faceted_jewels: {
    name: '宝石棱面',
    palette: { today: '♦️', pinned: '💎', active: '🔸', unpinned: '', done: '❇️', system: '▫️' },
  },
  editorial_stars: {
    name: '极简星曜',
    palette: { today: '✦', pinned: '◈', active: '◐', unpinned: '', done: '✓', system: '◦' },
  },
  modern_badges: {
    name: '现代微徽章',
    palette: { today: '🔥', pinned: '🧭', active: '⚡', unpinned: '', done: '✅', system: '⚙️' },
  },
  swiss_prism: {
    name: '瑞士棱晶',
    palette: { today: '🔺', pinned: '💠', active: '🔶', unpinned: '', done: '🔹', system: '▫️' },
  },
  minimal_focus: {
    name: '经典圆点',
    palette: { today: '🔴', pinned: '🟣', active: '🟡', unpinned: '', done: '🟢', system: '⚪' },
  },
  swiss_blocks: {
    name: '建筑方块',
    palette: { today: '🟥', pinned: '🟪', active: '🟨', unpinned: '', done: '🟩', system: '⬜' },
  },
}

const LABELS = {
  today: '今日重点',
  pinned: '置顶常驻',
  active: '进行中',
  unpinned: '常规任务',
  done: '已完成',
  system: '系统自动',
}

function parseArgs(argv) {
  const out = { input: '', out: 'triage-board.html', preset: 'faceted_jewels', format: 'html', demo: false }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    if (a === '--demo') out.demo = true
    else if (a === '--input' && argv[i + 1]) out.input = argv[++i]
    else if (a === '--out' && argv[i + 1]) out.out = argv[++i]
    else if (a === '--preset' && argv[i + 1]) out.preset = argv[++i]
    else if (a === '--format' && argv[i + 1]) out.format = argv[++i]
  }
  return out
}

function classifyTitle(title, done = false) {
  if (done) return 'done'
  const low = title.toLowerCase()
  if (/\[auto\]|\[scheduled\]|\[cron\]|定时|巡检/.test(low)) return 'system'
  if (/p0|紧急|今日|deadline|截止|必破/.test(low)) return 'today'
  if (/常驻|置顶|核心|长期|roadmap/.test(low)) return 'pinned'
  if (/跟进|进行中|wip|review|核对/.test(low)) return 'active'
  return 'unpinned'
}

function parseTasksFromMarkdown(md) {
  const tasks = []
  let idx = 1
  for (const raw of md.split(/\r?\n/)) {
    const m = raw.match(/^\s*[-*]\s+(?:\[([ xX])\]\s+)?(.+)$/)
    if (!m) continue
    const isDone = (m[1] || '').toLowerCase() === 'x'
    const title = m[2].trim()
    if (!title) continue
    tasks.push({ id: `t${idx++}`, title, bucket: classifyTitle(title, isDone) })
  }
  return tasks
}

function getDemoTasks() {
  return [
    { id: 't1', title: 'Q1 核心产品发布与全渠道增长方案', bucket: 'today' },
    { id: 't2', title: '关键客户提案终稿复核（P0）', bucket: 'today' },
    { id: 't3', title: '长期技术架构与自动化工作流调校', bucket: 'pinned' },
    { id: 't4', title: '周度项目预算核对与进度跟进', bucket: 'active' },
    { id: 't5', title: '官网视觉灵感收集与笔记整理', bucket: 'unpinned' },
    { id: 't6', title: '品牌视觉规范文档定稿', bucket: 'done' },
    { id: 't7', title: '[AUTO] 每日健康巡检与日志归档', bucket: 'system' },
  ]
}

function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

function buildHtml(tasks, initialPreset) {
  const payload = JSON.stringify({ tasks, presets: PRESETS, labels: LABELS, initialPreset })
    .replace(/<\/script>/gi, '<\\/script>')
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>玄白工坊 · 任务色标分诊看板</title>
<style>
  :root{--bg:#0e1015;--rail:#14171f;--fg:#eceff4;--sub:#939db0;--line:rgba(255,255,255,.09);--acc:#6e3cff}
  @media(prefers-color-scheme:light){:root{--bg:#fff;--rail:#f7f8fa;--fg:#111827;--sub:#4b5563;--line:rgba(15,23,42,.09)}}
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--fg);font:13.5px/1.5 system-ui,-apple-system,sans-serif;padding:24px;max-width:920px;margin:0 auto}
  header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:14px;border-bottom:1px solid var(--line);margin-bottom:16px}
  h1{font-size:17px;font-weight:700}
  .presets{display:flex;gap:6px;flex-wrap:wrap}
  .btn{background:var(--rail);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:5px 10px;font-size:12px;cursor:pointer}
  .btn.active{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}
  .row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 10px;border-bottom:1px solid var(--line)}
  .row-l{display:flex;align-items:center;gap:10px;min-width:0}
  .sym{width:22px;text-align:center;flex:none}
  .sw{display:flex;gap:4px}
  .sw button{width:24px;height:24px;border-radius:6px;border:1px solid var(--line);background:transparent;cursor:pointer;color:var(--fg);font-size:12px}
  .sw button.on{border-color:var(--acc);background:rgba(110,60,255,.18)}
  footer{margin-top:20px;padding-top:12px;border-top:1px solid var(--line);display:flex;justify-content:space-between;color:var(--sub);font-size:12px}
  a{color:#8b5cf6;text-decoration:none}
</style>
</head>
<body>
<header>
  <div><h1>玄白工坊 · 任务色标分诊看板</h1><div style="font-size:12px;color:var(--sub)">离线单文件工作台 · 6 套高定图标风格切换 · 导出 Markdown</div></div>
  <div class="presets" id="presets"></div>
</header>
<div id="list"></div>
<footer>
  <span>由 玄白工坊（Xuanbai Studio）出品</span>
  <span><button class="btn" id="btnCopyMd">复制分类后 Markdown</button> · <a href="https://xuanbaislide.com" target="_blank" rel="noopener">xuanbaislide.com</a></span>
</footer>
<script>
const DATA=${payload};
let presetKey=DATA.presets[DATA.initialPreset]?DATA.initialPreset:'faceted_jewels';
const keys=['today','pinned','active','unpinned','done','system'];
function render(){
  const pal=DATA.presets[presetKey].palette;
  document.getElementById('presets').innerHTML=Object.entries(DATA.presets).map(([k,v])=>'<button class="btn'+(k===presetKey?' active':'')+'" data-p="'+k+'">'+v.name+'</button>').join('');
  document.getElementById('list').innerHTML=DATA.tasks.map((t,i)=>{
    const g=pal[t.bucket]||'';
    const sw=keys.map(k=>'<button class="'+(t.bucket===k?'on':'')+'" data-i="'+i+'" data-k="'+k+'" title="'+DATA.labels[k]+'">'+(pal[k]||'·')+'</button>').join('');
    return '<div class="row"><div class="row-l"><span class="sym">'+(g||'·')+'</span><span>'+t.title.replace(/</g,'&lt;')+'</span></div><div class="sw">'+sw+'</div></div>';
  }).join('');
}
document.getElementById('presets').onclick=e=>{const b=e.target.closest('[data-p]');if(b){presetKey=b.dataset.p;render();}};
document.getElementById('list').onclick=e=>{const b=e.target.closest('[data-k]');if(b){DATA.tasks[+b.dataset.i].bucket=b.dataset.k;render();}};
document.getElementById('btnCopyMd').onclick=()=>{
  const pal=DATA.presets[presetKey].palette;
  const md=DATA.tasks.map(t=>'- ['+(t.bucket==='done'?'x':' ')+'] '+(pal[t.bucket]?pal[t.bucket]+' ':'')+t.title).join('\\n');
  navigator.clipboard?.writeText(md);
  alert('已复制 '+DATA.tasks.length+' 条分类任务到剪贴板');
};
render();
</script>
</body>
</html>`
}

const args = parseArgs(process.argv.slice(2))
const preset = PRESETS[args.preset] ? args.preset : 'faceted_jewels'
let tasks = []
if (args.demo || !args.input) {
  tasks = getDemoTasks()
} else {
  const raw = readFileSync(resolve(args.input), 'utf8')
  if (args.input.toLowerCase().endsWith('.json')) {
    const arr = JSON.parse(raw)
    tasks = (Array.isArray(arr) ? arr : []).map((x, i) => ({
      id: String(x.id || `t${i + 1}`),
      title: String(x.title || x.name || '').trim(),
      bucket: x.bucket && LABELS[x.bucket] ? x.bucket : classifyTitle(String(x.title || ''), Boolean(x.done)),
    })).filter((x) => x.title)
  } else {
    tasks = parseTasksFromMarkdown(raw)
  }
}

if (args.format === 'markdown') {
  const pal = PRESETS[preset].palette
  for (const t of tasks) {
    const g = pal[t.bucket] || ''
    console.log(`- [${t.bucket === 'done' ? 'x' : ' '}] ${g ? `${g} ` : ''}${t.title}`)
  }
} else {
  const outPath = resolve(args.out)
  writeFileSync(outPath, buildHtml(tasks, preset), 'utf8')
  console.log(JSON.stringify({ ok: true, preset, count: tasks.length, out: outPath }))
}
