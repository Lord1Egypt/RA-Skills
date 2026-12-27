#!/usr/bin/env node
// Render preview PNGs for the 48 styles and build a gallery.html the user can browse.
const fs = require('fs');
const path = require('path');
const { styles, categories, renderCoverHTML } = require('./engine');
const { esc } = require('./kit');
const { launchBrowser, screenshotHTML } = require('./playwright-util');
const { parseArgs, contentFromFlags, selectStyles } = require('./cli-util');

const DEMO = {
  eyebrow: 'AI 工程观察',
  meta: 'GROK BOT · 2026.06—10',
  title: '月合入 1.1 万个 PR',
  highlight: '1.1 万',
  subtitle: '回滚率反而只有 0.47%',
  statLabel: '回滚率',
  statValue: '0.47%',
  note: 'PR 809 → 10,926 · 贡献者 15 → 227',
  footer: '不靠人肉 review：架构约束 + 静态分析 + 验证',
  bars: [809, 1784, 4203, 5648, 10926],
};

const USAGE = `用法:
  node scripts/gallery.js --list                 # 列出 48 种风格目录
  node scripts/gallery.js [--out ./gallery-out]  # 渲染全部 48 张预览 + gallery.html
    [--styles all|1-12|19,25,31] [--scale 0.75] [--title "48 种公众号封面风格"]
    [--title ... 等文案参数，同 render.js] [--no-demo]

  不传文案参数时用示例文案渲染；传了任意文案参数则只用传入的内容（缺省字段走默认值）。
  --no-demo 强制不用示例文案。`;

function galleryHTML(styleList, title, content) {
  const groups = [];
  for (const cat of categories) {
    const inCat = styleList.filter((s) => s.category === cat.category);
    if (!inCat.length) continue;
    const cards = inCat
      .map(
        (s) => `<article class="card">
  <img src="previews/${s.id}.png" alt="${esc(s.id + ' ' + s.name)}" loading="lazy">
  <div class="meta"><h3><span class="id">${esc(s.id)}</span>${esc(s.name)}</h3><p>${esc(s.desc)}</p></div>
</article>`
      )
      .join('\n');
    groups.push(`<section><h2>${esc(cat.category)}</h2><div class="grid">\n${cards}\n</div></section>`);
  }
  const cur = [content.eyebrow, content.title, content.subtitle].filter(Boolean).map(esc).join(' ｜ ');
  return `<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<style>
:root{color-scheme:light dark}
*{box-sizing:border-box}
body{margin:0;padding:28px 32px 48px;font-family:-apple-system,"PingFang SC","Hiragino Sans GB",sans-serif;background:#f6f6f4;color:#171717}
@media(prefers-color-scheme:dark){body{background:#111;color:#eee}.card{background:#1b1b1b!important;border-color:#2c2c2c!important}.card p{color:#aaa!important}.preview{background:#191919!important;border-color:#2c2c2c!important}.sub{color:#999!important}}
header{margin-bottom:20px}
h1{font-size:24px;margin:0 0 8px}
.sub{font-size:14px;color:#666;margin:0}
.preview{background:#eaeae6;border:1px solid #ddd;border-radius:10px;padding:10px 14px;margin-top:14px;font-size:13px;color:#444}
section{margin-top:30px}
h2{font-size:18px;margin:0 0 14px;padding-bottom:8px;border-bottom:2px solid currentColor}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.card{background:#fff;border:1px solid #e2e2de;border-radius:12px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.04)}
.card img{display:block;width:100%;height:auto;background:#ddd}
.meta{padding:10px 12px 12px}
h3{font-size:14px;margin:0 0 4px;display:flex;align-items:center;gap:6px}
.id{display:inline-block;background:#171717;color:#fff;border-radius:5px;font-size:11px;padding:1px 6px;font-family:ui-monospace,Menlo,monospace}
.card p{font-size:12px;line-height:1.55;color:#666;margin:0}
</style></head>
<body>
<header>
  <h1>${esc(title)}</h1>
  <p class="sub">共 ${styleList.length} 种风格 · 每张预览为 2.35:1 横封面，选中后会同时输出 2.35:1（1350×575）和 1:1（900×900）两个尺寸。</p>
  <div class="preview">当前文案：${cur || '示例文案'}</div>
</header>
${groups.join('\n')}
</body></html>`;
}

async function main() {
  const { flags } = parseArgs(process.argv.slice(2));
  if (flags.help) {
    console.log(USAGE);
    return;
  }
  if (flags.list) {
    for (const cat of categories) {
      console.log(`\n## ${cat.category}`);
      for (const s of cat.styles) console.log(`${s.id}  ${s.name} — ${s.desc}`);
    }
    return;
  }
  const picked = selectStyles(flags.styles && flags.styles !== true ? flags.styles : 'all', styles);
  const flagContent = contentFromFlags(flags);
  const content = flags.json && flags.json !== true
    ? JSON.parse(fs.readFileSync(flags.json, 'utf8'))
    : {};
  let finalContent = { ...content, ...flagContent };
  if (!Object.keys(finalContent).length && !flags['no-demo']) finalContent = DEMO;

  const outDir = path.resolve(flags.out && flags.out !== true ? flags.out : './wechat-cover-gallery');
  const previewDir = path.join(outDir, 'previews');
  fs.mkdirSync(previewDir, { recursive: true });
  const scale = Number(flags.scale && flags.scale !== true ? flags.scale : 0.75);

  const browser = await launchBrowser();
  const rendered = [];
  try {
    for (const style of picked) {
      const { html, w, h } = renderCoverHTML(style, finalContent, { format: '235' });
      const out = path.join(previewDir, `${style.id}.png`);
      const dims = await screenshotHTML(browser, html, { w, h, scale, out });
      rendered.push({ id: style.id, name: style.name, png: out, ...dims });
    }
  } finally {
    await browser.close();
  }

  const title = (flags.title && flags.title !== true ? flags.title : '48 种公众号封面风格');
  const htmlPath = path.join(outDir, 'gallery.html');
  fs.writeFileSync(htmlPath, galleryHTML(picked, title, finalContent));
  console.log(
    JSON.stringify(
      { gallery: htmlPath, previews: rendered.length, outDir, styles: rendered.map((r) => `${r.id} ${r.name}`) },
      null,
      2
    )
  );
}

main().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
