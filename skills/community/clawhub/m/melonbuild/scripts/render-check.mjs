// check：只做脚本能 100% 判断、出现就一定是缺陷的检查，不做「像不像设计稿」的判断。
//   1. 页面脚本报错
//   2. 声明的交互流程（routes 清单的 flows）每一步都走得通
//   3. 需求要支持的屏宽（widths）下没有横向溢出
// 像不像设计稿（图标、照片、字号、间距、多出来或少了的控件）需要理解上下文，交给 AI：
// check 按设计稿宽度给每个单元截一张页面图，和帧图放在一起，由 AI 对照着看。
import {readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, realpathSync, unlinkSync} from 'node:fs';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {homedir} from 'node:os';
import {join, resolve, dirname, delimiter} from 'node:path';
import {pathToFileURL} from 'node:url';
import {taskPool} from './task-pool.mjs';

const PLAYWRIGHT_PACKAGES = new Set(['playwright', '@playwright/test', 'playwright-core']);
/** MelonBuild 在本机的全局缓存目录（用户不需要感知的东西都放这里，不放进项目）：
 *  macOS ~/Library/Caches/melonbuild，Windows %LOCALAPPDATA%\melonbuild，其他 $XDG_CACHE_HOME 或 ~/.cache 下的 melonbuild */
export function cacheRoot(env = process.env, home = homedir(), platform = process.platform) {
  if (platform === 'darwin') return join(home, 'Library', 'Caches', 'melonbuild');
  if (platform === 'win32') return join(env.LOCALAPPDATA || join(home, 'AppData', 'Local'), 'melonbuild');
  return join(env.XDG_CACHE_HOME || join(home, '.cache'), 'melonbuild');
}
/** 我们自己的 Playwright 安装位置：只在本机找不到 Playwright 时才用 */
export const playwrightCache = (env = process.env, home = homedir(), platform = process.platform) => join(cacheRoot(env, home, platform), 'playwright');
/**
 * 本机已有的 Playwright：看 `playwright` / `playwright-core` 命令能不能找到（项目的 node_modules/.bin 优先，再看 PATH），
 * 顺着命令的真实路径找到它所属的包，直接用那份库。Python 版 Playwright 也叫 playwright，但不是 npm 包，会被跳过。
 */
export function findPlaywright(project = '.', env = process.env, cache = playwrightCache()) {
  const win = process.platform === 'win32';
  const dirs = [join(resolve(project), 'node_modules', '.bin'), ...String(env.PATH ?? env.Path ?? '').split(delimiter).filter(Boolean)];
  for (const dir of dirs) {
    for (const name of ['playwright', 'playwright-core']) {
      const bin = join(dir, win ? name + '.cmd' : name);
      if (!existsSync(bin)) continue;
      let start;
      try {
        if (win) {
          // npm 在 Windows 上生成 .cmd 转发脚本，里面写着包内 cli.js 的相对路径
          const m = readFileSync(bin, 'utf8').match(/%(?:~dp0|dp0)%\\?([^"\r\n]*?node_modules[^"\r\n]*?cli\.js)/i);
          if (!m) continue;
          start = dirname(resolve(dir, m[1].replace(/\\/g, '/')));
        } else start = dirname(realpathSync(bin));
      } catch { continue; }
      for (let d = start, i = 0; i < 6; d = dirname(d), i++) {
        const pkg = join(d, 'package.json');
        if (!existsSync(pkg)) continue;
        try { if (PLAYWRIGHT_PACKAGES.has(JSON.parse(readFileSync(pkg, 'utf8')).name)) return d; } catch {}
        break;
      }
    }
  }
  const cached = join(cache, 'node_modules', 'playwright-core');
  return existsSync(join(cached, 'package.json')) ? cached : null;
}
function loadChromium(project) {
  let dir = findPlaywright(project);
  if (!dir) {
    const cache = playwrightCache();
    console.error('check: 本机没有 Playwright，正在把库安装到 ' + cache + '（约 14 MB，只需一次，不改动项目）……');
    mkdirSync(cache, {recursive: true});
    if (!existsSync(join(cache, 'package.json'))) writeFileSync(join(cache, 'package.json'), '{"private":true}\n');
    execFileSync(process.platform === 'win32' ? 'npm.cmd' : 'npm', ['install', '--no-audit', '--no-fund', '--loglevel=error', '--prefix', cache, 'playwright-core@1'], {stdio: ['ignore', 'ignore', 'inherit'], shell: process.platform === 'win32', timeout: 5 * 60 * 1000});
    dir = join(cache, 'node_modules', 'playwright-core');
  }
  return {chromium: createRequire(import.meta.url)(dir).chromium, cli: join(dir, 'cli.js')};
}
// 浏览器体积是大头（无界面 Chromium 约 100 MB 压缩包），库本身只有十几 MB。所以按「不下载」优先：
//   1. 用户已装的 Chrome / Edge（前端开发机几乎都有）
//   2. 本机已有的 Playwright 浏览器，不管版本（新旧版本都能跑这里用到的功能）
//   3. 都没有才下载，只下最小的无界面版本，一次
function cachedBrowsers() {
  const roots = [process.env.PLAYWRIGHT_BROWSERS_PATH,
    process.platform === 'darwin' ? join(homedir(), 'Library', 'Caches', 'ms-playwright')
      : process.platform === 'win32' ? join(process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local'), 'ms-playwright')
      : join(process.env.XDG_CACHE_HOME || join(homedir(), '.cache'), 'ms-playwright')].filter(Boolean);
  const found = [];
  for (const root of roots) {
    let dirs = [];
    try { dirs = readdirSync(root); } catch { continue; }
    for (const dir of dirs.filter(d => /^chromium(_headless_shell)?-\d+$/.test(d)).sort((a, b) => Number(b.split('-').pop()) - Number(a.split('-').pop()))) {
      for (const rel of ['chrome-headless-shell-linux64/chrome-headless-shell', 'chrome-linux64/chrome', 'chrome-linux/chrome', 'chrome-headless-shell-linux/chrome-headless-shell',
        'chrome-mac/Chromium.app/Contents/MacOS/Chromium', 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
        'chrome-headless-shell-mac-arm64/chrome-headless-shell', 'chrome-headless-shell-mac-x64/chrome-headless-shell',
        'chrome-win/chrome.exe', 'chrome-win64/chrome.exe', 'chrome-headless-shell-win64/chrome-headless-shell.exe']) {
        if (existsSync(join(root, dir, rel))) found.push(join(root, dir, rel));
      }
    }
  }
  return found;
}
// 后台预热与 check 可能同时进行：预热时在缓存目录写下进程号，check 发现预热还在跑就等它装完，免得装两遍
const warmupLock = () => join(playwrightCache(), 'warmup.pid');
const alive = pid => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
/** 等后台预热最多 maxSeconds 秒：预热结束（或没有预热）返回 true，还在下载返回 false */
async function waitForWarmup(maxSeconds = Number(process.env.MELONBUILD_CHECK_WAIT ?? 180)) {
  for (let i = 0; ; i++) {
    let pid;
    try { pid = Number(readFileSync(warmupLock(), 'utf8')); } catch { return true; }
    if (!pid || pid === process.pid || !alive(pid)) return true;
    if (i >= maxSeconds) return false;
    if (i === 0) console.error('check: 后台预热还在安装浏览器，最多等 ' + maxSeconds + ' 秒……');
    await new Promise(done => setTimeout(done, 1000));
  }
}
export async function launch(project, log = () => {}) {
  const {chromium, cli} = loadChromium(project);
  for (const channel of ['chrome', 'msedge']) {
    try { const b = await chromium.launch({headless: true, channel}); log('本机 ' + channel); return b; } catch {}
  }
  for (const executablePath of cachedBrowsers()) {
    try { const b = await chromium.launch({headless: true, executablePath}); log(executablePath); return b; } catch {}
  }
  console.error('check: 本机没有可用的 Chrome，正在下载无界面 Chromium（约 100 MB，只需一次）……');
  // 网络慢或卡住时不能无限等：15 分钟还没下完就放弃，下次运行会重新下载
  execFileSync(process.execPath, [cli, 'install', '--only-shell', 'chromium'], {stdio: ['ignore', 'ignore', 'inherit'], timeout: 15 * 60 * 1000});
  const b = await chromium.launch({headless: true}); log('新下载的无界面 Chromium'); return b;
}

/** 生码开始时在后台跑：把 check 要用的 Playwright 库和浏览器准备好，写完代码跑 check 时就不用等 */
export async function warmup(project = '.') {
  mkdirSync(playwrightCache(), {recursive: true});
  writeFileSync(warmupLock(), String(process.pid));
  try {
    const started = Date.now();
    let used = '';
    const browser = await launch(project, x => { used = x; });
    await browser.close();
    console.log(`warmup: 渲染检查已就绪（库 ${findPlaywright(project)}，浏览器 ${used}，${((Date.now() - started) / 1000).toFixed(1)}s）`);
  } finally {
    try { if (readFileSync(warmupLock(), 'utf8') === String(process.pid)) unlinkSync(warmupLock()); } catch {}
  }
}

// ---------- 交互流程与窄屏 ----------
// routes 清单里的 flows：每条流程是一串步骤，写成 JSON 就行，不用手写 Playwright 脚本。
//   {"goto": "/dates"}            打开地址（相对 baseURL）
//   {"click": "立即报名"}          点击：按钮 / 链接 / 标签页 / 复选框等的可见名称（完全一致），找不到再按文字找；
//                                  也可以写 Playwright 选择器：css=… text=… role=…
//   {"fill": "手机号", "value": "13800138000"}   输入框：按标签、占位文字或可见名称找
//   {"check": "同意协议"}          勾选复选框
//   {"see": "· 都在这里了哦 ·"}    等这段文字出现（5 秒内）
//   {"notSee": "加载中..."}        等这段文字消失
//   {"url": "/profile"}           等地址包含这段
//   {"count": "article", "is": 1} 等看得见的、匹配 CSS 选择器的元素数量相符
//   {"reload": true}              刷新页面（检查数据是否保存）
//   {"shot": "3624:2904"}         截当前状态；用设计稿帧 id 命名时自动和这一帧拼对照图
// 一句话说不清的（按键、悬停、上传、读值断言、改视口…）直接写 Playwright 函数当一步：
//   async ({page, shot}) => { await page.getByRole('textbox').press('Enter'); }   抛错即失败
// 清单写成 routes.mjs（export default {...}）就能放函数；setup 在每个页面打开地址前执行，context 原样传给 Playwright。
// 流程里出现页面脚本报错也算失败。widths 给出要检查横向溢出的屏宽，对 units 里的每个地址都查一遍。
// 报错原文：第一行只说「超时了」，原因在 Playwright 的 call log 里（找到了哪个元素、它不可见 / 在动 / 被挡住）。
// 保留第一行和 call log 末尾几行，去掉颜色码，模型不用自己再包一层去拿。
export function errorText(e) {
  const lines = String(e?.message ?? e).replace(/\u001b\[[0-9;]*m/g, '').split('\n').map(l => l.trim()).filter(Boolean);
  const log = lines.findIndex(l => /^Call log:?$/i.test(l));
  // 第一行之后、call log 之前是报错自带的细节（比如 strict mode 匹配到的几个元素），留前 4 行
  const head = [lines[0] ?? '', ...lines.slice(1, log < 0 ? 1 : log).slice(0, 4)].join(' | ');
  if (log < 0) return head;
  // 去掉只说「在重试 / 等了多少毫秒」的行，按内容去重（「3 × 」这类计数不算区别），留下定位结果和失败原因
  const seen = new Set(), tail = [];
  for (const l of lines.slice(log + 1)) {
    const key = l.replace(/^\d+\s*×\s*/, '').replace(/^-\s*/, '');
    if (/^(waiting \d+ms|retrying .*action|waiting for element to be visible, enabled and stable)$/.test(key) || seen.has(key)) continue;
    seen.add(key); tail.push('- ' + key);
  }
  tail.splice(0, Math.max(0, tail.length - 6));
  return [head, ...tail].join(' | ').slice(0, 1200);
}
// 未处理的 Promise 拒绝如果不是 Error（比如表单校验 reject 一个 {errorFields} 对象），页面报错只剩「Object」。
// 打开页面前注入：拦下这类拒绝，把内容序列化后重新抛出，页面报错里就能看到具体内容。
const REJECTION_HOOK = () => {
  window.addEventListener('unhandledrejection', ev => {
    if (ev.reason instanceof Error) return;
    ev.preventDefault();
    let text;
    try { text = JSON.stringify(ev.reason); } catch { text = String(ev.reason); }
    setTimeout(() => { throw new Error('Unhandled promise rejection: ' + String(text).slice(0, 400)); });
  });
};
const isSelector = t => /^(css|text|role|xpath|id)=|^[#.[]|^\/\//.test(t);
// 惰性定位：不当场挑元素，交给 Playwright 在点击时解析，页面跳转、重新渲染后会自动重新找。
// 只看可见元素：用户只能操作看得见的东西，隐藏的同名元素（另一种布局、未打开的弹层）不算
const visible = loc => { try { return loc.filter({visible: true}); } catch { return loc; } };
function locate(page, target, kinds) {
  if (isSelector(target)) return visible(page.locator(target)).first();
  return visible(kinds.map(make => make(target)).reduce((a, b) => a.or(b)).or(page.getByText(target, {exact: true}))).first();
}
const CLICKABLE = page => ['button', 'link', 'tab', 'menuitem', 'checkbox', 'radio', 'option', 'switch'].map(role => t => page.getByRole(role, {name: t, exact: true}));
const FIELDS = page => [t => page.getByLabel(t, {exact: true}), t => page.getByPlaceholder(t, {exact: true}), t => page.getByRole('textbox', {name: t, exact: true})];
/** 执行一步：JSON 步骤，或 Playwright 函数（拿到 {page, shot}，能做 Playwright 能做的任何事，抛错即失败） */
async function runStep(page, step, baseURL, shot) {
  if (typeof step === 'function') return step({page, shot});
  const timeout = 5000;
  if (step.goto !== undefined) return page.goto(new URL(step.goto, baseURL).href, {waitUntil: 'load', timeout: 15000});
  if (step.click !== undefined) return locate(page, step.click, CLICKABLE(page)).click({timeout});
  if (step.fill !== undefined) return locate(page, step.fill, FIELDS(page)).fill(String(step.value ?? ''), {timeout});
  if (step.check !== undefined) return locate(page, step.check, [t => page.getByRole('checkbox', {name: t, exact: true}), t => page.getByLabel(t, {exact: true})]).check({timeout});
  if (step.see !== undefined) return visible(page.getByText(step.see, {exact: false})).first().waitFor({state: 'visible', timeout});
  if (step.notSee !== undefined) return page.getByText(step.notSee, {exact: false}).first().waitFor({state: 'hidden', timeout});
  if (step.url !== undefined) return page.waitForURL(u => u.href.includes(step.url), {timeout});
  if (step.count !== undefined) {
    // 只数看得见的元素，等到数量相符（最多 5 秒）
    const loc = visible(page.locator(step.count)), want = Number(step.is);
    let got;
    for (const end = Date.now() + timeout; Date.now() < end; await page.waitForTimeout(100)) if ((got = await loc.count()) === want) return;
    throw new Error(`看得见的 ${step.count} 有 ${got} 个，期望 ${want} 个`);
  }
  if (step.reload) return page.reload({waitUntil: 'load'});
  if (step.stub !== undefined) {
    // 模拟接口返回（只在测试里生效，不改产品代码）：失败、为空、慢
    return page.route(step.stub, route => route.fulfill({status: step.status ?? 200,
      contentType: step.json !== undefined ? 'application/json' : 'text/plain',
      body: step.json !== undefined ? JSON.stringify(step.json) : String(step.body ?? '')}));
  }
  if (step.scroll !== undefined) {
    if (step.scroll === 'bottom') return page.evaluate(() => {
      for (const el of [document.scrollingElement, ...document.querySelectorAll('*')]) if (el && el.scrollHeight > el.clientHeight + 1) el.scrollTop = el.scrollHeight;
    });
    if (step.scroll === 'top') return page.evaluate(() => { for (const el of [document.scrollingElement, ...document.querySelectorAll('*')]) if (el) el.scrollTop = 0; });
    return locate(page, step.scroll, CLICKABLE(page)).scrollIntoViewIfNeeded({timeout});
  }
  if (step.drag !== undefined) {
    // 按住拖动：从目标元素（或视口上方）中心开始，按 dx / dy 移动后松开（下拉刷新、滑动）
    const box = step.drag === true ? null : await locate(page, step.drag, CLICKABLE(page)).boundingBox({timeout});
    const size = page.viewportSize();
    const x = box ? box.x + box.width / 2 : size.width / 2, y = box ? box.y + box.height / 2 : size.height / 4;
    await page.mouse.move(x, y); await page.mouse.down();
    await page.mouse.move(x + (step.dx ?? 0), y + (step.dy ?? 0), {steps: 12}); await page.mouse.up();
    return;
  }
  if (step.shot !== undefined) return shot(step.shot);
  if (step.wait !== undefined) return page.waitForTimeout(Math.min(Number(step.wait) || 0, 5000));
  throw new Error('不认识的步骤：' + JSON.stringify(step));
}
const describe = step => typeof step === 'function' ? '函数' + (step.name ? ' ' + step.name : '') :
  Object.entries(step).map(([k, v]) => k + (v === true ? '' : ' ' + JSON.stringify(v))).join(' ');
// 流程可以是一串步骤，也可以整条写成一个 Playwright 函数
const stepsOf = flow => (typeof flow === 'function' ? [flow] : flow ?? []);
const isTimeout = e => e?.name === 'TimeoutError' || /Timeout \d+ms exceeded/.test(String(e?.message));
async function runFlow(open, name, flow, baseURL, viewport, takeShot) {
  const steps = stepsOf(flow), errors = [], shots = [];
  let failed = null, timedOut = false;
  const page = await open(viewport);
  try {
    page.on('pageerror', e => errors.push(errorText(e)));
    for (const [i, step] of steps.entries()) {
      try { await runStep(page, step, baseURL, shot => takeShot(page, shot, true, shots)); }
      catch (e) { failed = `第 ${i + 1} 步 ${describe(step)}：${errorText(e)}`; timedOut = isTimeout(e); break; }
    }
    if (!failed && errors.length) failed = '页面脚本报错：' + errors[0];
    // 失败时自动截下当时的页面，不用再加截图代码重跑一遍
    if (failed) {
      const out = await takeShot(page, 'fail-' + name.replace(/[^\w.-]+/g, '_'), false, shots).catch(() => null);
      if (out) failed += `\n      失败时截图：${out}`;
    }
  } finally { await page.close(); }
  return {timedOut, shots, flow: {name, steps: steps.length, failed}};
}
async function runWidth(open, width, baseURL, urls) {
  const problems = [];
  let timedOut = false;
  const page = await open({width, height: 800});
  try {
    for (const url of urls) {
      try {
        await page.goto(new URL(url, baseURL).href, {waitUntil: 'load', timeout: 15000});
        const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        if (wide > 1) problems.push(`${width}px ${url}：横向溢出 ${wide}px`);
      } catch (e) { problems.push(`${width}px ${url}：打不开（${errorText(e)}）`); timedOut ||= isTimeout(e); }
    }
  } finally { await page.close(); }
  return {timedOut, widths: problems};
}

/** 截当前状态：等字体，按页面真实内容高度截（不篡改内部 overflow，固定高度的聊天窗、弹窗照原样），关掉动画；截完恢复视口，流程可以接着走 */
async function capture(page, out) {
  await page.evaluate(() => Promise.race([document.fonts.ready, new Promise(done => setTimeout(done, 1500))]));
  const size = page.viewportSize();
  const full = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight ?? 0));
  const grow = size && full > size.height;
  if (grow) { await page.setViewportSize({width: size.width, height: Math.min(full, 16000)}); await page.waitForTimeout(200); }
  await page.screenshot({path: out, animations: 'disabled'});
  if (grow) await page.setViewportSize(size);
}

/** 清单：routes.json，或 routes.mjs / .js（export default {...}，步骤和 setup 可以写函数） */
async function loadManifest(routes) {
  if (/\.[cm]?js$/i.test(routes)) { const mod = await import(pathToFileURL(resolve(routes)).href); return mod.default ?? mod; }
  return JSON.parse(readFileSync(routes, 'utf8'));
}

/** 解析倍率：默认 1（不猜桌面稿为 3x 手机稿）；支持在清单或单元中显式指定 scale 或 viewport */
const resolveScale = (entryScale, configScale) => {
  const s = Number(entryScale ?? configScale ?? 1);
  return Number.isFinite(s) && s > 0 ? s : 1;
};

/**
 * previews：prepare 下载帧图的目录（mb.mjs 按 AST 位置给出）。清单旁边的 preview/ 优先，
 * 所以清单放哪都能配上对照图，不用把清单挪到帧图旁边或建软链接。
 */
const imgMime = f => /\.svg$/i.test(f) ? 'image/svg+xml' : /\.jpe?g$/i.test(f) ? 'image/jpeg' : /\.webp$/i.test(f) ? 'image/webp' : /\.gif$/i.test(f) ? 'image/gif' : 'image/png';

/** 将设计稿与渲染图按真实设计尺寸拼接成对比图：按 max(W,H) 更小自动选上下或左右拼，不降采样 */
async function composeCompare(browser, framePath, pagePath, outPath, designWidth = 0, label = '') {
  const fSrc = `data:${imgMime(framePath)};base64,${readFileSync(framePath).toString('base64')}`;
  const pSrc = `data:${imgMime(pagePath)};base64,${readFileSync(pagePath).toString('base64')}`;
  const page = await browser.newPage({viewport: {width: 800, height: 600}});
  try {
    await page.setContent(`<!doctype html><meta charset="utf-8"><style>
      *{box-sizing:border-box}body{margin:0;background:#94a3b8;font:600 16px/32px system-ui,-apple-system,sans-serif}
      .wrap{display:flex;gap:12px;width:fit-content}.wrap.v{flex-direction:column}.wrap.h{flex-direction:row;align-items:flex-start}
      .panel{background:#fff;display:flex;flex-direction:column}
      .bar{height:32px;padding:0 12px;color:#fff;white-space:nowrap}
      .bar.d{background:#1e293b}.bar.r{background:#0f4c81}
      img{display:block}
    </style><div id="w" class="wrap"><div class="panel"><div id="bd" class="bar d"></div><img id="d"></div><div class="panel"><div id="br" class="bar r"></div><img id="r"></div></div>`);
    const meta = await page.evaluate(async ([fs, ps, targetW, lbl]) => {
      const load = (id, src) => new Promise((res, rej) => {
        const el = document.getElementById(id);
        el.onload = () => res({w: el.naturalWidth, h: el.naturalHeight});
        el.onerror = rej;
        el.src = src;
      });
      const [d, r] = await Promise.all([load('d', fs), load('r', ps)]);
      // Display Design at its real Figma frame CSS width (restoring overview-downscaled previews
      // without stretching small widget frames to a full-page viewport).
      let dw = d.w, dh = d.h;
      if (d.w > 0 && targetW > 0 && d.w !== targetW) {
        dw = targetW;
        dh = Math.round(d.h * (targetW / d.w));
      }
      const dEl = document.getElementById('d'), rEl = document.getElementById('r');
      dEl.style.width = dw + 'px'; dEl.style.height = dh + 'px';
      rEl.style.width = r.w + 'px'; rEl.style.height = r.h + 'px';
      const labelH = 32, gap = 12;
      const horizMax = Math.max(dw + gap + r.w, labelH + Math.max(dh, r.h));
      const vertMax = Math.max(Math.max(dw, r.w), (labelH + dh) + gap + (labelH + r.h));
      const layout = vertMax < horizMax ? 'vertical' : 'horizontal';
      document.getElementById('w').classList.add(layout === 'vertical' ? 'v' : 'h');
      document.getElementById('bd').textContent = `${lbl ? lbl + ' · ' : ''}DESIGN (Figma) — ${dw}×${dh}`;
      document.getElementById('br').textContent = `RENDERED (Actual) — ${r.w}×${r.h}`;
      const rect = document.getElementById('w').getBoundingClientRect();
      return {layout, width: Math.ceil(rect.width), height: Math.ceil(rect.height)};
    }, [fSrc, pSrc, designWidth, label]);
    await page.setViewportSize({width: Math.max(1, meta.width), height: Math.max(1, Math.min(meta.height, 4096))});
    await page.screenshot({path: outPath, fullPage: true});
    return meta.layout;
  } finally {
    await page.close();
  }
}

function pngSize(file) {
  try {
    const b = readFileSync(file);
    if (b.length >= 24 && b[0] === 137 && b[1] === 80 && b[2] === 78 && b[3] === 71) {
      return {w: b.readUInt32BE(16), h: b.readUInt32BE(20)};
    }
  } catch {}
  return null;
}

const isPackableCompare = (w, h) => w > 0 && h > 0 && ((w <= 750 && h <= 1500) || (w <= 1500 && h <= 730));

/** 出现 >=3 张可拼版中小对比图（支持竖屏左右拼 <=750×1500 与中弹窗上下拼 <=1500×730）时，按高度降序 1:1 原像素自动拼成 <=1568px 拼版图。 */
async function packSmallCompares(browser, items, shotsDir) {
  const smalls = [];
  for (const item of items) {
    if (!item.compare) continue;
    const sz = pngSize(item.compare);
    if (sz && isPackableCompare(sz.w, sz.h)) smalls.push({ref: item, ...item, ...sz});
  }
  if (smalls.length < 3) return {sheets: [], packed: new Set()};
  smalls.sort((a, b) => b.h - a.h || b.w - a.w);
  const MAX_SIDE = 1568, GAP = 16, PAD = 16, BORDER = 2;
  const maxInner = MAX_SIDE - PAD * 2;
  const groups = [];
  let cur = [], curH = 0, rowW = 0, rowH = 0, hasRows = false;
  for (const s of smalls) {
    const cellW = s.w + BORDER * 2, cellH = s.h + BORDER * 2;
    const nextRowW = rowW ? rowW + GAP + cellW : cellW;
    if (rowW && nextRowW <= maxInner) {
      const nextH = curH - rowH + Math.max(rowH, cellH);
      if (nextH <= maxInner) { cur.push(s); curH = nextH; rowH = Math.max(rowH, cellH); rowW = nextRowW; continue; }
    }
    const nextH = hasRows ? curH + GAP + cellH : cellH;
    if (cur.length && nextH > maxInner) {
      groups.push(cur); cur = [s]; curH = cellH; rowW = cellW; rowH = cellH; hasRows = true;
    } else {
      cur.push(s); curH = nextH; rowW = cellW; rowH = cellH; hasRows = true;
    }
  }
  if (cur.length) groups.push(cur);
  // 只有实际能合并（每组至少 2 张）才生成拼版
  const sheets = [], packed = new Set();
  let idx = 0;
  for (const group of groups) {
    if (group.length < 2) continue;
    idx++;
    const outPath = join(shotsDir, `compare-sheet-${idx}.png`);
    const cells = group.map(g => {
      const src = `data:image/png;base64,${readFileSync(g.compare).toString('base64')}`;
      return `<div class="cell"><img src="${src}" width="${g.w}" height="${g.h}"></div>`;
    }).join('');
    const page = await browser.newPage({viewport: {width: MAX_SIDE, height: 800}});
    try {
      await page.setContent(`<!doctype html><meta charset="utf-8"><style>
        *{box-sizing:border-box}body{margin:0;padding:${PAD}px;background:#e2e8f0}
        .grid{display:flex;flex-wrap:wrap;gap:${GAP}px;align-items:flex-start;max-width:${MAX_SIDE - PAD * 2}px}
        .cell{background:#fff;border:2px solid #94a3b8;border-radius:4px;overflow:hidden}
        img{display:block}
      </style><div id="g" class="grid">${cells}</div>`, {waitUntil: 'load'});
      const rect = await page.evaluate(() => {
        const cells = [...document.querySelectorAll('.cell')];
        const maxR = Math.max(...cells.map(c => c.getBoundingClientRect().right), 0);
        const maxB = Math.max(...cells.map(c => c.getBoundingClientRect().bottom), 0);
        return {w: Math.ceil(maxR) + 16, h: Math.ceil(maxB) + 16};
      });
      await page.setViewportSize({width: Math.max(1, Math.min(rect.w, MAX_SIDE)), height: Math.max(1, Math.min(rect.h, MAX_SIDE))});
      await page.screenshot({path: outPath, fullPage: true});
      sheets.push({path: outPath, ids: group.map(g => g.id)});
      for (const g of group) packed.add(g.ref);
    } finally {
      await page.close();
    }
  }
  return {sheets, packed};
}

export async function renderCheck({routes, project = '.', selected, flowNames = [], concurrency, report, getUnit, previews}) {
  const config = await loadManifest(routes);
  const baseURL = new URL(config.baseURL ?? 'http://localhost:5173');
  const allIds = Object.keys(config.units ?? {});
  if (!allIds.length) throw new Error('清单里没有单元：units 需要列出本次实现的单元（单元 id → 地址）');
  // 单元 id 必须是设计稿里的帧：先全部核对一遍，一次说清哪些不是，不跑到一半才中断
  const variantIds = Object.values(config.units ?? {}).flatMap(e => typeof e === 'object' ? Object.keys(e.variants ?? {}) : []);
  const notFrames = [...new Set([...allIds, ...variantIds, ...selected])].filter(id => { try { getUnit(id); return false; } catch { return true; } });
  if (notFrames.length) throw new Error('units 里这些 id 不是设计稿帧：' + notFrames.join(', ') + '。单元用设计稿帧 id（如 12:34）作键；没有对应设计稿帧的页面放进 pages（只查窄屏溢出），或在流程里用 shot 截图');
  const unknownFlows = flowNames.filter(n => !(n in (config.flows ?? {})));
  if (unknownFlows.length) throw new Error('清单里没有流程：' + unknownFlows.join(', ') + '（已有：' + (Object.keys(config.flows ?? {}).join(', ') || '无') + '）');
  // 点名了单元（--unit）或流程（--flow，可以同时给）时，只做点名的那部分；都不点名就全量检查
  // 变体属于某个页面：点名变体时跑它所属的页面，到那一步再截它
  const ownerOf = id => allIds.find(u => id === u || (typeof config.units[u] === 'object' && config.units[u]?.variants?.[id]));
  const ids = selected.length ? [...new Set(selected.map(ownerOf).filter(Boolean))] : flowNames.length ? [] : allIds;
  const all = !selected.length && !flowNames.length;
  const flowsToRun = all ? Object.keys(config.flows ?? {}) : flowNames;
  if (!(await waitForWarmup())) {
    // 浏览器还在下载：不拖住交付，这次跳过（构建照常）
    console.log('check: 跳过。后台还在下载浏览器（网络较慢），已等 ' + (process.env.MELONBUILD_CHECK_WAIT ?? 180) + ' 秒。构建照常完成，交付时说明这一项没跑；下载完成后可以再运行 check。');
    return {passed: true, skipped: true};
  }
  // 全尺寸页面截图放在清单旁边的 shots/，并列出对应的设计稿 preview 路径供独立高清查看
  const work = dirname(resolve(routes)), shots = join(work, 'shots');
  const previewDirs = [join(work, 'preview'), previews].filter(Boolean);
  const frameOf = id => previewDirs.flatMap(dir => ['png', 'jpg', 'jpeg', 'webp'].map(ext => join(dir, id.replace(':', '-') + '.' + ext))).find(existsSync) ?? null;
  mkdirSync(shots, {recursive: true});
  const browser = await launch(project);
  const started = Date.now(), pages = [], errors = [], flows = [], widths = [], flowShots = [];
  let viewport = config.viewport ?? null, firstTitle = null;
  // 每个页面：context 原样传给 Playwright（语言、时区、深色、触屏…），相对地址按 baseURL 解析，打开地址前先跑 setup（模拟接口、冻结时间、预置登录态…）
  const open = async (size, setup) => {
    const page = await browser.newPage({...(config.context ?? {}), viewport: size, baseURL: baseURL.href});
    // 函数步骤和 JSON 步骤一样：等待 5 秒、打开地址 15 秒（Playwright 默认 30 秒，出错时白等）
    page.setDefaultTimeout(5000); page.setDefaultNavigationTimeout(15000);
    await page.addInitScript(REJECTION_HOOK);
    for (const fn of [config.setup, setup]) if (typeof fn === 'function') await fn({page});
    return page;
  };
  // 流程中途截图：保存全尺寸截图；匹配到设计稿帧时同时生成原尺寸拼接对比图
  const takeShot = async (page, name, linkFrame, into) => {
    const id = String(name).replace(/^.*[/\\]/, '').replace(/\.png$/i, ''), file = id.replace(':', '-') + '.png', out = join(shots, file);
    await capture(page, out);
    const frame = linkFrame ? frameOf(id) : null;
    let compare = null, compareLayout = null;
    if (frame) {
      const cmpPath = join(shots, 'compare-' + file);
      try {
        let designW = 0;
        try { const u = getUnit(id), raw = u.canvasXY?.width ?? u.width ?? 0; designW = raw > 0 ? Math.round(raw / resolveScale(undefined, config.scale)) : 0; } catch {}
        compareLayout = await composeCompare(browser, frame, out, cmpPath, designW, id);
        compare = cmpPath;
      } catch {}
    }
    const vp = page.viewportSize();
    into.push({id, page: out, frame, compare, compareLayout, viewport: vp});
    return out;
  };
  // 单元的视口：清单指定的，或按设计稿帧尺寸和缩放比例算
  const unitSize = (id, entry) => {
    const unit = getUnit(id);
    const designWidth = unit.canvasXY?.width ?? unit.width ?? 375, designHeight = unit.canvasXY?.height ?? unit.height ?? 812;
    const scale = resolveScale(entry.scale, config.scale);
    return entry.viewport ?? config.viewport ?? {width: Math.round(designWidth / scale), height: Math.round(designHeight / scale)};
  };
  // 流程用第一个单元的视口；单元本身有问题时留给单元自己报错
  // 这次要截的画面数：页面本身 + 它们的变体（点名时只算点到的）
  const screenCount = ids.reduce((n, id) => {
    const e = config.units[id], vs = typeof e === 'object' ? Object.keys(e.variants ?? {}) : [];
    return n + [id, ...vs].filter(x => !selected.length || selected.includes(x)).length;
  }, 0);
  const unknown = selected.filter(id => !ownerOf(id));
  if (unknown.length) throw new Error('清单里没有这些单元或变体：' + unknown.join(', '));
  if (!viewport) try {
    const first = config.units[ids[0] ?? allIds[0]];
    viewport = unitSize(ids[0] ?? allIds[0], typeof first === 'string' ? {url: first} : first ?? {});
  } catch {}
  viewport ??= {width: 375, height: 812};
  try {
    const runUnit = async id => {
      const entry = typeof config.units[id] === 'string' ? {url: config.units[id]} : config.units[id];
      if (!entry?.url) throw new Error('单元 ' + id + ' 没有地址');
      const size = unitSize(id, entry);
      const variants = Object.entries(entry.variants ?? {}).map(([vid, v]) => [vid, Array.isArray(v) ? {steps: v} : v]);
      let page = null, timedOut = false;
      const own = {pages: [], errors: [], shots: []};
      const file = id.replace(':', '-') + '.png', frame = frameOf(id);
      let stepInfo = '';
      try {
        // 单元可以带 steps（和 flows 同样的步骤）：模拟接口（stub）先生效，再打开地址，然后等待 / 点击 / 滚动到这个状态
        const steps = entry.steps ?? (entry.click ?? []).map(click => ({click}));
        stepInfo = 'setup ';
        page = await open(size, entry.setup);
        page.on('pageerror', e => own.errors.push(`${id} ${entry.url}：${errorText(e)}`));
        const shot = name => takeShot(page, name, true, own.shots);
        for (const [si, step] of steps.entries()) {
          if (step.stub === undefined) continue;
          stepInfo = `第 ${si + 1} 步 ${describe(step)} `;
          await runStep(page, step, baseURL, shot);
        }
        stepInfo = '';
        const reachBase = async () => {
          await page.goto(new URL(entry.url, baseURL).href, {waitUntil: 'load', timeout: 15000});
          for (const [si, step] of steps.entries()) {
            if (step.stub !== undefined) continue;
            stepInfo = `第 ${si + 1} 步 ${describe(step)} `;
            await runStep(page, step, baseURL, shot);
          }
          stepInfo = '';
        };
        await reachBase();
        if (firstTitle === null) firstTitle = await page.title().catch(() => '');
        const shotOf = async vid => {
          const vfile = vid.replace(':', '-') + '.png';
          await capture(page, join(shots, vfile));
          let cmp = null, lay = null;
          const vframe = frameOf(vid);
          if (vframe) {
            const out = join(shots, 'compare-' + vfile);
            try {
              const u = getUnit(vid), raw = u.canvasXY?.width ?? u.width ?? 0;
              lay = await composeCompare(browser, vframe, join(shots, vfile), out, raw > 0 ? Math.round(raw / resolveScale(entry.scale, config.scale)) : 0, vid);
              cmp = out;
            } catch {}
          }
          return {id: vid, page: join(shots, vfile), frame: vframe, compare: cmp, compareLayout: lay, viewport: size};
        };
        // 点名复查某个变体时，不重复截它所属页面
        if (!selected.length || selected.includes(id)) {
          await page.waitForTimeout(300);
          own.pages.push(await shotOf(id));
        }
        // 变体：在同一个页面上依次操作出来；每个变体之前先回到这个页面的基准状态，彼此不受影响
        const todo = variants.filter(([vid]) => !selected.length || selected.includes(vid));
        for (const [vi, [vid, v]] of todo.entries()) {
          if (vi > 0) await reachBase();
          try {
            for (const [si, step] of (v.steps ?? []).entries()) {
              stepInfo = `变体 ${vid} 第 ${si + 1} 步 ${describe(step)} `;
              await runStep(page, step, baseURL, shot);
            }
            stepInfo = `变体 ${vid} `;
            own.pages.push(await shotOf(vid));
          } catch (e) {
            // 一个变体失败不影响同一页面的其他变体
            timedOut ||= isTimeout(e);
            const failShot = await takeShot(page, 'fail-' + vid.replace(/[^\w.-]+/g, '_'), false, own.shots).catch(() => null);
            own.errors.push(`${vid} ${entry.url}：${stepInfo}失败（${errorText(e)}）${failShot ? `\n      失败时截图：${failShot}` : ''}`);
          }
          stepInfo = '';
        }
      } catch (error) {
        timedOut = isTimeout(error);
        let failShot = null;
        if (page && stepInfo) failShot = await takeShot(page, 'fail-' + id.replace(/[^\w.-]+/g, '_'), false, own.shots).catch(() => null);
        own.errors.push(`${id} ${entry.url}：${stepInfo ? stepInfo + '失败' : '打不开'}（${errorText(error)}）${failShot ? `\n      失败时截图：${failShot}` : ''}`);
      } finally {
        await page?.close();
      }
      return {...own, timedOut};
    };
    // 单元、流程、窄屏放进同一个队列；重试时整份结果替换，不留下上一次的报错和截图
    const urls = [...new Set([...Object.values(config.units ?? {}).map(e => typeof e === 'string' ? e : e.url), ...(config.pages ?? [])])];
    const tasks = [
      ...ids.map(id => () => runUnit(id)),
      ...flowsToRun.map(name => () => runFlow(open, name, config.flows[name], baseURL, viewport, takeShot)),
      ...(all ? config.widths ?? [] : []).map(width => () => runWidth(open, width, baseURL, urls)),
    ];
    const results = new Array(tasks.length);
    const pool = await taskPool(tasks.length, async i => (results[i] = await tasks[i]()), concurrency);
    for (const [i, own] of results.entries()) {
      if (own.pages) pages.push(...own.pages);
      if (own.flow) flows.push({...own.flow, shared: pool.shared.has(i)});
      errors.push(...own.errors ?? []); flowShots.push(...own.shots ?? []); widths.push(...own.widths ?? []);
    }
    if (report) writeFileSync(report, JSON.stringify({errors, flows, widths, pages, flowShots}, null, 2) + '\n');
    const failedFlows = flows.filter(f => f.failed);
    console.log(`check: ${screenCount} 个单元（${baseURL.origin}${firstTitle !== null ? ` title=${JSON.stringify(firstTitle)}` : ''}），脚本报错 ${errors.length}` +
      (flows.length ? `，流程 ${flows.length - failedFlows.length}/${flows.length} 通过` : '') +
      ((config.widths ?? []).length && all ? `，窄屏问题 ${widths.length}` : '') +
      `，用时 ${Math.round((Date.now() - started) / 1000)} 秒（最多 ${pool.peak} 个页面同时运行${pool.recovered ? `，${pool.recovered} 项超时后单独重试通过` : ''}）`);
    for (const e of errors.slice(0, 30)) console.log('  ✗ 报错 ' + e);
    for (const f of flows) console.log(`  ${f.failed ? '✗' : '✓'} 流程 ${f.name}${f.failed ? ' — ' + f.failed : ''}`);
    const mixed = failedFlows.filter(f => f.shared).map(f => f.name);
    if (mixed.length) console.log(`    这些流程失败时有别的检查同时在跑；如果会改同一份后端数据，可单独复查：--flow ${mixed.join(',')}`);
    for (const w of widths.slice(0, 20)) console.log('  ✗ 窄屏 ' + w);
    // 设计还原交给 AI：有设计稿帧时直接输出原尺寸拼接对比图（标明拼接方向，不降采样）；高清单图保留在同目录供按需细看，不并列打印以免跳过对比图
    console.log('\n页面对比图与截图（原尺寸拼接，未降采样）：');
    const noFrame = pages.filter(p => !p.frame).map(p => p.id);
    if (noFrame.length) console.log(`  没找到设计稿原图，只有页面截图：${noFrame.join(', ')}（在 ${previewDirs.join('、')} 里找过；可运行 melonbuild preview <ast> ${noFrame.join(' ')} 补拉）`);
    const meta = p => p.viewport ? `  (viewport ${p.viewport.width}×${p.viewport.height})` : '';
    const layoutTag = l => l === 'vertical' ? '[上: Design / 下: Rendered]' : l === 'horizontal' ? '[左: Design / 右: Rendered]' : '';
    const validFlowShots = flowShots.filter(p => !p.id.startsWith('fail-'));
    const {sheets, packed} = await packSmallCompares(browser, [...pages, ...validFlowShots], shots);
    for (const p of pages) {
      if (packed.has(p)) continue;
      if (p.compare) console.log(`  ${p.id}  ${p.compare}  ${layoutTag(p.compareLayout)}${meta(p)}`);
      else console.log(`  ${p.id}  ${p.page}${p.frame ? '  vs  ' + p.frame : ''}${meta(p)}`);
    }
    // 失败截图已经写在对应的流程 / 报错下面，这里不再重复
    for (const p of validFlowShots) {
      if (packed.has(p)) continue;
      if (p.compare) console.log(`  ${p.id}  ${p.compare}  ${layoutTag(p.compareLayout)}  (流程对比图)${meta(p)}`);
      else console.log(`  ${p.id}  ${p.page}${p.frame ? '  vs  ' + p.frame : ''}  (流程截图)${meta(p)}`);
    }
    for (const [si, s] of sheets.entries()) {
      console.log(`  拼版 ${si + 1}  ${s.path}  [含 ${s.ids.length} 张小图对比，从左到右、上到下：${s.ids.join(', ')}；各单图仍保留在 shots/]`);
    }
    return {passed: !errors.length && !failedFlows.length && !widths.length};
  } finally {
    await browser.close();
  }
}

/** 素材总览图：每张图一个格子，下面写文件名，拼成一张图，一眼认出哪个文件是哪张图 */
export async function contactSheet(files, out, project = '.') {
  const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const type = f => /\.svg$/i.test(f) ? 'image/svg+xml' : /\.jpe?g$/i.test(f) ? 'image/jpeg' : /\.webp$/i.test(f) ? 'image/webp' : /\.gif$/i.test(f) ? 'image/gif' : 'image/png';
  const cells = files.map(f => `<figure><div><img src="data:${type(f)};base64,${readFileSync(f).toString('base64')}"></div><figcaption>${esc(f.split(/[\\/]/).pop())}</figcaption></figure>`).join('');
  const html = `<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:8px;font:11px sans-serif;display:grid;grid-template-columns:repeat(8,150px);gap:8px;background:#fff}
figure{margin:0}div{width:150px;height:110px;display:flex;align-items:center;justify-content:center;background:repeating-conic-gradient(#eee 0 25%,#fff 0 50%) 0 0/12px 12px;border:1px solid #ddd}
img{max-width:146px;max-height:106px}figcaption{word-break:break-all;line-height:13px;margin-top:2px}</style>${cells}`;
  if (!(await waitForWarmup())) throw new Error('素材总览图需要浏览器，后台安装完成后可重试。');
  mkdirSync(dirname(resolve(out)), {recursive: true});
  const browser = await launch(project);
  try {
    const page = await browser.newPage({viewport: {width: 8 * 158 + 8, height: 50}});
    await page.setContent(html, {waitUntil: 'load'});
    await page.screenshot({path: out, fullPage: true});
  } finally { await browser.close(); }
}
