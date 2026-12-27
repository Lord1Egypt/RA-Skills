import {spawn} from 'node:child_process';
import {existsSync, mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import {setTimeout as delay} from 'node:timers/promises';

export const chrome = process.env.HTML_SHOT_EXECUTABLE || [
  ...[process.env.ProgramFiles, process.env['ProgramFiles(x86)'],process.env.LOCALAPPDATA].filter(Boolean)
    .flatMap(base => ['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'].map(p => join(base,p))),
  '/usr/bin/google-chrome','/usr/bin/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
].find(p => existsSync(p));

export async function browser(run) {
  if (!chrome) throw Error('Set HTML_SHOT_EXECUTABLE to a Chromium browser executable');
  const profile = mkdtempSync(join(tmpdir(), 'style-probe-'));
  const child = spawn(chrome, ['--headless','--no-first-run','--no-default-browser-check','--disable-extensions',
    '--disable-background-networking','--remote-debugging-port=0','--user-data-dir=' + profile,'about:blank'],
    {stdio:'ignore', windowsHide:true});
  let ws, send, closed = false, fault;
  child.on('error', e => { fault = e; });
  child.on('close', () => { closed = true; });
  try {
    let endpoint;
    for (let n = 0; n < 200 && !endpoint; n++) {
      if (fault || closed) throw fault || Error('Chromium exited before opening DevTools');
      await delay(80);
      const file = join(profile,'DevToolsActivePort');
      if (!existsSync(file)) continue;
      const port = readFileSync(file,'utf8').split(/\r?\n/)[0];
      if (!/^\d+$/.test(port)) continue;
      const res = await fetch('http://127.0.0.1:' + port + '/json/list', {signal:AbortSignal.timeout(3000)});
      endpoint = (await res.json()).find(t => t.type === 'page')?.webSocketDebuggerUrl;
    }
    if (!endpoint) throw Error('Chromium startup timed out');
    ws = new WebSocket(endpoint);
    await once(ws,'open',{signal:AbortSignal.timeout(5000)});
    const pending = new Map();
    ws.onmessage = ({data}) => {
      const {id,result,error} = JSON.parse(data);
      pending.get(id)?.(result,error);
    };
    let seq = 0;
    send = (method, params = {}) => new Promise((resolve,reject) => {
      const id = ++seq;
      const timer = setTimeout(() => { pending.delete(id); reject(Error(method + ' timeout')); }, 8000);
      pending.set(id, (result,error) => {
        clearTimeout(timer);
        pending.delete(id);
        if (error) reject(Error(method + ': ' + error.message));
        else resolve(result);
      });
      ws.send(JSON.stringify({id,method,params}));
    });
    return await run(send);
  } finally {
    if (send && ws.readyState === 1) ws.send(JSON.stringify({id:0,method:'Browser.close'}));
    ws?.close();
    for (let n = 0; !closed && n < 160; n++) await delay(50);
    if (!closed) {
      child.kill();
      for (let n = 0; !closed && n < 80; n++) await delay(50);
    }
    // Chromium subprocesses can hold profile files briefly after the browser exits.
    for (let attempt=0;;attempt++) {
      try { rmSync(profile,{recursive:true,force:true}); break; }
      catch (error) {
        if (attempt >= 20 || !['EPERM','EBUSY','ENOTEMPTY','EACCES'].includes(error.code)) throw error;
        await delay(250);
      }
    }
  }
}
