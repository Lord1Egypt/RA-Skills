// check：只做脚本能 100% 判断、出现就一定是缺陷的检查，不做「像不像设计稿」的判断。
//   1. 裂图：页面上看得见的图片（img 和背景图）都要真的加载成功
//   2. 页面脚本报错
//   3. 声明的交互流程（routes 清单的 flows）每一步都走得通
//   4. 需求要支持的屏宽（widths）下没有横向溢出
// 像不像设计稿（图标、照片、字号、间距、多出来或少了的控件）需要理解上下文，交给 AI：
// check 按设计稿宽度给每个单元截一张页面图，和帧图放在一起，由 AI 对照着看。
import {readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, realpathSync, unlinkSync} from 'node:fs';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {homedir} from 'node:os';
import {join, resolve, dirname, delimiter} from 'node:path';

/** 裂图：页面上看得见的图片（img 和背景图），地址单独加载一次，明确加载失败才算；加载慢、懒加载都不算 */
async function brokenImages() {
  const fileOf = value => { try { return decodeURIComponent(new URL(value, location.href).pathname.split('/').at(-1)); } catch { return value; } };
  const urls = new Set();
  for (const el of document.querySelectorAll('body *')) {
    const style = getComputedStyle(el);
    if (!el.getClientRects().length || style.visibility === 'hidden') continue;
    if (el instanceof HTMLImageElement) { const src = el.currentSrc || el.getAttribute('src'); if (src) urls.add(new URL(src, location.href).href); continue; }
    for (const [, , src] of String(style.backgroundImage ?? '').matchAll(/url\(\s*(["']?)(.*?)\1\s*\)/g)) urls.add(new URL(src, location.href).href);
  }
  const broken = [];
  await Promise.all([...urls].filter(u => !u.startsWith('data:')).map(src => new Promise(done => {
    const img = new Image();
    img.onload = () => done();
    img.onerror = () => { broken.push(fileOf(src)); done(); };
    setTimeout(done, 20000); // 只是不无限等；超时不算裂图
    img.src = src;
  })));
  return broken;
}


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
// 流程里出现页面脚本报错也算失败。widths 给出要检查横向溢出的屏宽，对 units 里的每个地址都查一遍。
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
async function runStep(page, step, baseURL, shotsDir) {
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
  if (step.shot !== undefined) {
    const file = String(step.shot).replace(/^.*[/\\]/, '').replace(/\.png$/i, '') + '.png';
    if (shotsDir) { mkdirSync(shotsDir, {recursive: true}); await page.screenshot({path: join(shotsDir, file)}); }
    return;
  }
  if (step.wait !== undefined) return page.waitForTimeout(Math.min(Number(step.wait) || 0, 5000));
  throw new Error('不认识的步骤：' + JSON.stringify(step));
}
const describe = step => Object.entries(step).map(([k, v]) => k + (v === true ? '' : ' ' + JSON.stringify(v))).join(' ');
async function runFlows(browser, config, baseURL, viewport, shotsDir) {
  const results = [];
  for (const [name, steps] of Object.entries(config.flows ?? {})) {
    const page = await browser.newPage({viewport});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message.split('\n')[0]));
    let failed = null;
    for (const [i, step] of steps.entries()) {
      try { await runStep(page, step, baseURL, shotsDir); }
      catch (e) { failed = `第 ${i + 1} 步 ${describe(step)}：${e.message.split('\n')[0]}`; break; }
    }
    if (!failed && errors.length) failed = '页面脚本报错：' + errors[0];
    results.push({name, steps: steps.length, failed});
    await page.close();
  }
  return results;
}
async function runWidths(browser, config, baseURL, urls) {
  const problems = [];
  for (const width of config.widths ?? []) {
    const page = await browser.newPage({viewport: {width, height: 800}});
    for (const url of urls) {
      try {
        await page.goto(new URL(url, baseURL).href, {waitUntil: 'load', timeout: 15000});
        const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        if (wide > 1) problems.push(`${width}px ${url}：横向溢出 ${wide}px`);
      } catch (e) { problems.push(`${width}px ${url}：打不开（${e.message.split('\n')[0]}）`); }
    }
    await page.close();
  }
  return problems;
}

/** 左右拼成一张对照图，两边缩放到同样宽度 */
async function pairImage(browser, left, right, out) {
  mkdirSync(dirname(out), {recursive: true});
  const data = f => 'data:image/' + (f.endsWith('.jpg') ? 'jpeg' : f.split('.').at(-1)) + ';base64,' + readFileSync(f).toString('base64');
  const page = await browser.newPage({viewport: {width: 2 * 375 + 24, height: 800}});
  try {
    await page.setContent(`<!doctype html><style>body{margin:0;padding:8px;display:flex;gap:8px;align-items:flex-start;background:#888}img{width:375px;display:block}</style><img src="${data(left)}"><img src="${data(right)}">`, {waitUntil: 'load'});
    const height = await page.evaluate(async () => {
      await Promise.all([...document.images].map(img => img.decode().catch(() => {})));
      return Math.max(document.documentElement.scrollHeight, document.body.scrollHeight);
    });
    if (height > 800) await page.setViewportSize({width: 2 * 375 + 24, height: Math.min(height, 16000)});
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    await page.screenshot({path: out, fullPage: true});
    return out;
  } finally { await page.close(); }
}

/** 设计稿像素 → CSS 像素：2x/3x 稿按屏宽判断（与 fidelity.md 的倍率规则一致） */
const scaleOf = width => (width >= 1000 ? 3 : width >= 600 ? 2 : 1);

export async function renderCheck({routes, project = '.', selected, report, getUnit}) {
  const config = JSON.parse(readFileSync(routes, 'utf8'));
  const baseURL = new URL(config.baseURL ?? 'http://localhost:5173');
  const ids = selected.length ? selected : Object.keys(config.units ?? {});
  if (!ids.length) throw new Error('清单里没有单元：units 需要列出本次实现的单元（单元 id → 地址）');
  // 只查某个单元时（--unit）不跑流程和窄屏，方便改完一处快速复查
  const withFlows = !selected.length;
  if (!(await waitForWarmup())) {
    // 浏览器还在下载：不拖住交付，这次跳过（构建照常）
    console.log('check: 跳过。后台还在下载浏览器（网络较慢），已等 ' + (process.env.MELONBUILD_CHECK_WAIT ?? 180) + ' 秒。构建照常完成，交付时说明这一项没跑；下载完成后可以再运行 check。');
    return {passed: true, skipped: true};
  }
  // 截图放在清单旁边（工作目录 W 下），和 preview 帧图配对
  const work = dirname(resolve(routes)), shots = join(work, 'shots');
  mkdirSync(shots, {recursive: true});
  const browser = await launch(project);
  const pageSlots = new Array(ids.length), broken = [], errors = [];
  let flows = [], widths = [], viewport = null, firstTitle = null;
  try {
    let cursor = 0;
    const worker = async () => {
      while (cursor < ids.length) {
        const idx = cursor++;
        const id = ids[idx];
        const entry = typeof config.units[id] === 'string' ? {url: config.units[id]} : config.units[id];
        if (!entry?.url) throw new Error('单元 ' + id + ' 没有地址');
        const unit = getUnit(id);
        const designWidth = unit.canvasXY?.width ?? unit.width ?? 375, designHeight = unit.canvasXY?.height ?? unit.height ?? 812;
        const scale = scaleOf(designWidth);
        const size = {width: Math.round(designWidth / scale), height: Math.round(designHeight / scale)};
        viewport ??= size;
        const page = await browser.newPage({viewport: size});
        page.on('pageerror', e => errors.push(`${id} ${entry.url}：${e.message.split('\n')[0]}`));
        const file = id.replace(':', '-') + '.png', frame = ['png', 'jpg', 'jpeg', 'webp'].map(ext => join(work, 'preview', id.replace(':', '-') + '.' + ext)).find(existsSync) ?? null;
        let stepInfo = '';
        try {
          // 单元可以带 steps（和 flows 同样的步骤）：模拟接口（stub）先生效，再打开地址，然后等待 / 点击 / 滚动到这个状态
          const steps = entry.steps ?? (entry.click ?? []).map(click => ({click}));
          for (const [si, step] of steps.entries()) {
            if (step.stub === undefined) continue;
            stepInfo = `第 ${si + 1} 步 ${describe(step)} `;
            await runStep(page, step, baseURL, shots);
          }
          stepInfo = '';
          await page.goto(new URL(entry.url, baseURL).href, {waitUntil: 'load', timeout: 15000});
          if (firstTitle === null) firstTitle = await page.title().catch(() => '');
          for (const [si, step] of steps.entries()) {
            if (step.stub !== undefined) continue;
            stepInfo = `第 ${si + 1} 步 ${describe(step)} `;
            await runStep(page, step, baseURL, shots);
          }
          stepInfo = '';
          await page.evaluate(() => Promise.race([document.fonts.ready, new Promise(done => setTimeout(done, 1500))]));
          await page.waitForTimeout(300);
          for (const name of await page.evaluate(brokenImages)) broken.push(`${id} ${entry.url}：${name}`);
          // 按页面真实渲染结果截图（不强行篡改内部 overflow/max-height，避免破坏固定高度聊天窗或滚动弹窗）
          const full = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight ?? 0));
          if (full > size.height) { await page.setViewportSize({width: size.width, height: Math.min(full, 16000)}); await page.waitForTimeout(200); }
          await page.screenshot({path: join(shots, file)});
          pageSlots[idx] = {id, page: join(shots, file), frame, pair: frame ? await pairImage(browser, frame, join(shots, file), join(work, 'pairs', file)) : null};
        } catch (error) {
          errors.push(`${id} ${entry.url}：${stepInfo ? stepInfo + '失败' : '打不开'}（${error.message.split('\n')[0]}）`);
        } finally {
          await page.close();
        }
      }
    };
    await Promise.all(Array.from({length: Math.min(5, ids.length)}, worker));
    const pages = pageSlots.filter(Boolean);
    if (withFlows) {
      const urls = [...new Set(Object.values(config.units ?? {}).map(e => typeof e === 'string' ? e : e.url)), ...(config.pages ?? [])];
      [flows, widths] = await Promise.all([
        runFlows(browser, config, baseURL, viewport ?? {width: 375, height: 812}, shots),
        runWidths(browser, config, baseURL, [...new Set(urls)]),
      ]);
    }
    if (report) writeFileSync(report, JSON.stringify({broken, errors, flows, widths, pages}, null, 2) + '\n');
    const failedFlows = flows.filter(f => f.failed);
    console.log(`check: ${ids.length} 个单元（${baseURL.origin}${firstTitle !== null ? ` title=${JSON.stringify(firstTitle)}` : ''}），裂图 ${broken.length}，脚本报错 ${errors.length}` +
      (flows.length ? `，流程 ${flows.length - failedFlows.length}/${flows.length} 通过` : '') +
      ((config.widths ?? []).length && withFlows ? `，窄屏问题 ${widths.length}` : ''));
    for (const b of broken.slice(0, 30)) console.log('  ✗ 裂图 ' + b);
    for (const e of errors.slice(0, 30)) console.log('  ✗ 报错 ' + e);
    for (const f of flows) console.log(`  ${f.failed ? '✗' : '✓'} 流程 ${f.name}${f.failed ? ' — ' + f.failed : ''}`);
    for (const w of widths.slice(0, 20)) console.log('  ✗ 窄屏 ' + w);
    // 设计还原交给 AI：每个单元一张「设计稿帧 | 页面截图」左右对照图，打开一张就能对比
    console.log('\n对照图（左：设计稿帧，右：页面截图）：');
    for (const p of pages) console.log(`  ${p.id}  ${p.pair ?? p.page + '  (没有帧图：先运行 melonbuild preview)'}`);
    return {passed: !broken.length && !errors.length && !failedFlows.length && !widths.length};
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
