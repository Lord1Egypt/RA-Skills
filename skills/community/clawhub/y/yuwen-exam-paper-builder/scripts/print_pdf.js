#!/usr/bin/env node
/**
 * print_pdf.js — HTML 转 PDF（语文组卷用）
 * 用法: NODE_PATH=<含puppeteer-core的node_modules> node print_pdf.js input.html [output.pdf]
 *
 * 自动探测 Chrome / Edge（macOS + Windows）。找不到时可用环境变量 BROWSER_PATH 指定。
 * 若无 puppeteer-core，兜底命令（Chrome headless）：
 *   "<chrome路径>" --headless=new --disable-gpu --no-first-run --no-pdf-header-footer \
 *     --virtual-time-budget=30000 --print-to-pdf=out.pdf file:///abs/path.html
 */
const path = require("path");
const fs = require("fs");

function findBrowser() {
  if (process.env.BROWSER_PATH && fs.existsSync(process.env.BROWSER_PATH)) {
    return process.env.BROWSER_PATH;
  }
  const candidates = process.platform === "win32" ? [
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  ] : [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium-browser",
  ];
  for (const p of candidates) if (fs.existsSync(p)) return p;
  throw new Error("未找到 Chrome/Edge，请设 BROWSER_PATH 环境变量");
}

async function main() {
  const [input, output] = process.argv.slice(2);
  if (!input) { console.error("用法: node print_pdf.js input.html [output.pdf]"); process.exit(1); }
  const src = path.resolve(input);
  const dst = path.resolve(output || src.replace(/\.html?$/i, ".pdf"));
  const exe = findBrowser();

  let puppeteer;
  try { puppeteer = require("puppeteer-core"); }
  catch (e) { console.error("未安装 puppeteer-core，请用上面的 Chrome headless 兜底命令"); process.exit(2); }

  const browser = await puppeteer.launch({ executablePath: exe, headless: true, args: ["--no-sandbox"] });
  const page = await browser.newPage();
  await page.goto("file://" + src, { waitUntil: "load" });
  await page.evaluateHandle("document.fonts.ready");
  await new Promise(r => setTimeout(r, 800)); // 字体/着重号渲染余量
  await page.pdf({ path: dst, format: "A4", printBackground: true,
    margin: { top: "17mm", bottom: "19mm", left: "14mm", right: "14mm" },
    displayHeaderFooter: true,
    headerTemplate: '<div style="width:100%;font-size:7.5pt;color:#666;font-family:-apple-system,sans-serif;padding:0 14mm;display:flex;justify-content:space-between;align-items:flex-end;"><span>YOUR-ORG 页眉（替换为机构名或去掉）</span><img src="LOGO_DATA_URI_OR_REMOVE" style="height:9mm"/></div>',
    footerTemplate: '<div style="width:100%;font-size:7.5pt;color:#666;font-family:-apple-system,sans-serif;padding:0 14mm;display:flex;justify-content:space-between;"><span>YOUR-ORG · 教研组</span><span>第 <span class="pageNumber"></span> 页 / 共 <span class="totalPages"></span> 页</span></div>' });
  await browser.close();
  console.log("OK:", dst, fs.statSync(dst).size, "bytes");
}
main().catch(e => { console.error(e.message); process.exit(1); });
