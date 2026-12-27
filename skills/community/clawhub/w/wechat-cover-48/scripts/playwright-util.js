// Finds Playwright + a local Chrome/Chromium and screenshots an HTML string to PNG.
const fs = require('fs');

function loadPlaywright() {
  const tries = [];
  if (process.env.PLAYWRIGHT_MODULE) tries.push(process.env.PLAYWRIGHT_MODULE);
  tries.push('playwright', 'playwright-core');
  for (const t of tries) {
    try {
      const m = require(t);
      if (m && m.chromium) return m;
    } catch (_) {}
  }
  throw new Error(
    '未找到 Playwright。请在 scripts 目录运行 `npm install playwright-core`，或设置 PLAYWRIGHT_MODULE 指向已安装的 playwright。'
  );
}

function findChrome() {
  const list = [
    process.env.CHROME_PATH,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ];
  return list.find((p) => p && fs.existsSync(p));
}

async function launchBrowser() {
  const { chromium } = loadPlaywright();
  const exe = findChrome();
  const opts = { headless: true, args: ['--no-sandbox', '--font-render-hinting=none'] };
  if (exe) {
    opts.executablePath = exe;
    try {
      return await chromium.launch(opts);
    } catch (_) {}
  }
  return chromium.launch({ headless: true, args: ['--no-sandbox'] });
}

async function screenshotHTML(browser, html, { w, h, scale = 1.5, out }) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale });
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: w, height: h } });
  const dims = { width: Math.round(w * scale), height: Math.round(h * scale) };
  await page.close();
  return dims;
}

module.exports = { launchBrowser, screenshotHTML };
