#!/usr/bin/env node
// Render one style into WeChat cover PNGs: 2.35:1 (1350x575) and 1:1 (900x900) at scale 1.5.
const fs = require('fs');
const path = require('path');
const { getStyle, renderCoverHTML } = require('./engine');
const { launchBrowser, screenshotHTML } = require('./playwright-util');
const { parseArgs, contentFromFlags } = require('./cli-util');

const USAGE = `用法:
  node scripts/render.js --style 19 --title "月合入 1.1 万个 PR" --highlight "1.1 万" \\
    --subtitle "回滚率反而只有 0.47%" --stat-label "回滚率" --stat-value "0.47%" \\
    --note "PR 809 → 10,926 · 贡献者 15 → 227" --footer "架构约束 + 静态分析 + 验证" \\
    [--eyebrow "AI 工程观察"] [--meta "GROK BOT · 2026"] [--bars "809,1784,4203,5648,10926"] \\
    [--json content.json] [--out ./out] [--formats both|235|11] [--scale 1.5]

  --style       风格编号 01–48 或风格名（省略时用 01）
  --json        从 JSON 文件读取文案字段，命令行参数会覆盖同名项
  --formats     both（默认，2.35:1 + 1:1）| 235 | 11
  --out         输出目录（默认 ./wechat-cover-out）
  --scale       截图倍率（默认 1.5 → 1350x575 / 900x900）`;

async function main() {
  const { flags } = parseArgs(process.argv.slice(2));
  if (flags.help) {
    console.log(USAGE);
    return;
  }
  let content = {};
  if (flags.json && flags.json !== true) content = JSON.parse(fs.readFileSync(flags.json, 'utf8'));
  content = { ...content, ...contentFromFlags(flags) };

  const style = getStyle(flags.style || '01');
  const outDir = path.resolve(flags.out && flags.out !== true ? flags.out : './wechat-cover-out');
  fs.mkdirSync(outDir, { recursive: true });

  const want = flags.formats && flags.formats !== true ? String(flags.formats).split(',').map((s) => s.trim()) : ['both'];
  const formats = want.includes('both') ? ['235', '11'] : want.filter((f) => f === '235' || f === '11');
  if (!formats.length) throw new Error('--formats 只支持 both、235 或 11');
  const scale = Number(flags.scale && flags.scale !== true ? flags.scale : 1.5);

  const browser = await launchBrowser();
  const files = [];
  try {
    for (const fmt of formats) {
      const { html, w, h } = renderCoverHTML(style, content, { format: fmt });
      const base = `cover-${style.id}-${fmt}`;
      const htmlPath = path.join(outDir, `${base}.html`);
      const pngPath = path.join(outDir, `${base}.png`);
      fs.writeFileSync(htmlPath, html);
      const dims = await screenshotHTML(browser, html, { w, h, scale, out: pngPath });
      files.push({ format: fmt === '235' ? '2.35:1' : '1:1', png: pngPath, html: htmlPath, ...dims });
    }
  } finally {
    await browser.close();
  }
  console.log(
    JSON.stringify(
      {
        style: { id: style.id, name: style.name, category: style.category },
        outDir,
        files,
      },
      null,
      2
    )
  );
}

main().catch((err) => {
  console.error(err && err.message ? err.message : err);
  process.exit(1);
});
