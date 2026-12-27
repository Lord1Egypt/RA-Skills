// Finds a Chrome-family browser on this computer and talks to it over the DevTools
// protocol through a pipe (no WebSocket, no npm packages).
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir, homedir, platform } from 'node:os';
import path from 'node:path';

export function findChrome() {
  const env = process.env.FRAMECRAFT_CHROME || process.env.CHROME_PATH;
  if (env && existsSync(env)) return env;
  const os = platform();
  const candidates = [];
  if (os === 'darwin') {
    for (const app of ['Google Chrome', 'Google Chrome Canary', 'Chromium', 'Microsoft Edge', 'Brave Browser']) {
      candidates.push(`/Applications/${app}.app/Contents/MacOS/${app}`, path.join(homedir(), `Applications/${app}.app/Contents/MacOS/${app}`));
    }
  } else if (os === 'win32') {
    const roots = [process.env['PROGRAMFILES'], process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean);
    for (const r of roots) {
      candidates.push(path.join(r, 'Google/Chrome/Application/chrome.exe'), path.join(r, 'Microsoft/Edge/Application/msedge.exe'),
        path.join(r, 'Chromium/Application/chrome.exe'), path.join(r, 'BraveSoftware/Brave-Browser/Application/brave.exe'));
    }
  } else {
    for (const dir of (process.env.PATH || '').split(':')) {
      for (const name of ['google-chrome-stable', 'google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser', 'chrome', 'headless_shell']) {
        candidates.push(path.join(dir, name));
      }
    }
    candidates.push('/opt/google/chrome/chrome', '/snap/bin/chromium');
  }
  return candidates.find((p) => { try { return existsSync(p); } catch { return false; } }) || null;
}

export class Browser {
  static async launch({ executable, extraArgs = [] } = {}) {
    const exe = executable || findChrome();
    if (!exe) {
      throw new Error('No Chrome, Chromium, Edge or Brave found. Install one, or set FRAMECRAFT_CHROME to its path. Run `framecraft doctor` to check.');
    }
    const profile = mkdtempSync(path.join(tmpdir(), 'framecraft-profile-'));
    const args = [
      '--headless=new', '--remote-debugging-pipe', `--user-data-dir=${profile}`,
      '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking',
      '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
      '--hide-scrollbars', '--mute-audio', '--force-color-profile=srgb', '--font-render-hinting=none',
      '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required', '--enable-webgl', '--ignore-gpu-blocklist',
      ...(process.getuid && process.getuid() === 0 ? ['--no-sandbox'] : []),
      ...extraArgs, 'about:blank',
    ];
    const proc = spawn(exe, args, { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'] });
    const b = new Browser(proc, profile);
    let stderr = '';
    proc.stderr.on('data', (d) => { stderr = (stderr + d).slice(-4000); });
    await new Promise((resolve, reject) => {
      const onExit = (code) => reject(new Error(`Browser exited (${code}) before it was ready.\n${stderr}`));
      proc.once('exit', onExit);
      proc.once('error', reject);
      b.send('Browser.getVersion').then((v) => { proc.off('exit', onExit); b.version = v.product; resolve(); }, reject);
    });
    return b;
  }

  constructor(proc, profile) {
    this.proc = proc;
    this.profile = profile;
    this.seq = 0;
    this.pending = new Map();
    this.listeners = new Set();
    this.buf = '';
    this.out = proc.stdio[3];
    proc.stdio[4].on('data', (chunk) => {
      this.buf += chunk.toString('utf8');
      let i;
      while ((i = this.buf.indexOf('\0')) >= 0) {
        const raw = this.buf.slice(0, i);
        this.buf = this.buf.slice(i + 1);
        let msg;
        try { msg = JSON.parse(raw); } catch { continue; }
        if (msg.id != null && this.pending.has(msg.id)) {
          const { resolve, reject, method } = this.pending.get(msg.id);
          this.pending.delete(msg.id);
          if (msg.error) reject(new Error(`${method}: ${msg.error.message}`)); else resolve(msg.result);
        } else for (const l of this.listeners) l(msg);
      }
    });
    proc.on('exit', () => { for (const p of this.pending.values()) p.reject(new Error('Browser closed')); this.pending.clear(); });
  }

  send(method, params = {}, sessionId) {
    const id = ++this.seq;
    const msg = { id, method, params };
    if (sessionId) msg.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject, method });
      this.out.write(JSON.stringify(msg) + '\0');
    });
  }

  on(fn) { this.listeners.add(fn); return () => this.listeners.delete(fn); }

  async newPage({ width, height }) {
    const { targetId } = await this.send('Target.createTarget', { url: 'about:blank', width, height });
    const { sessionId } = await this.send('Target.attachToTarget', { targetId, flatten: true });
    return new Page(this, sessionId, targetId);
  }

  async close() {
    try { await Promise.race([this.send('Browser.close'), new Promise((r) => setTimeout(r, 1500))]); } catch { /* ignore */ }
    try { this.proc.kill('SIGKILL'); } catch { /* ignore */ }
    try { rmSync(this.profile, { recursive: true, force: true }); } catch { /* ignore */ }
  }
}

export class Page {
  constructor(browser, sessionId, targetId) {
    this.b = browser;
    this.sessionId = sessionId;
    this.targetId = targetId;
    this.logs = [];
    this.b.on((m) => {
      if (m.sessionId !== sessionId) return;
      if (m.method === 'Runtime.consoleAPICalled') {
        const text = m.params.args.map((a) => a.value !== undefined ? String(a.value) : a.description || '').join(' ');
        this.logs.push({ type: m.params.type, text });
      } else if (m.method === 'Runtime.exceptionThrown') {
        const d = m.params.exceptionDetails;
        this.logs.push({ type: 'error', text: (d.exception && d.exception.description) || d.text });
      } else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') {
        this.logs.push({ type: 'error', text: `${m.params.entry.text}${m.params.entry.url ? ' (' + m.params.entry.url + ')' : ''}` });
      }
    });
  }
  send(method, params) { return this.b.send(method, params, this.sessionId); }

  waitFor(method, timeoutMs = 30000) {
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => { off(); reject(new Error(`Timed out waiting for ${method}`)); }, timeoutMs);
      const off = this.b.on((m) => { if (m.sessionId === this.sessionId && m.method === method) { clearTimeout(t); off(); resolve(m.params); } });
    });
  }

  async open(url, { width, height, runtime, transparent }) {
    await this.send('Page.enable');
    await this.send('Runtime.enable');
    await this.send('Log.enable');
    await this.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    if (transparent) await this.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
    await this.send('Page.addScriptToEvaluateOnNewDocument', { source: runtime });
    const loaded = this.waitFor('Page.loadEventFired', 60000);
    const nav = await this.send('Page.navigate', { url });
    if (nav.errorText) throw new Error(`Could not open ${url}: ${nav.errorText}`);
    await loaded;
  }

  async eval(expression) {
    const r = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) {
      const d = r.exceptionDetails;
      throw new Error((d.exception && d.exception.description) || d.text);
    }
    return r.result.value;
  }

  async screenshot({ format = 'png', quality = 92, clip } = {}) {
    const params = { format, captureBeyondViewport: false, optimizeForSpeed: true };
    if (format === 'jpeg') params.quality = quality;
    if (clip) params.clip = { ...clip, scale: 1 };
    const r = await this.send('Page.captureScreenshot', params);
    return Buffer.from(r.data, 'base64');
  }
}
