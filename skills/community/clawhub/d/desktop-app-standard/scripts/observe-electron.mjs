import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';

// Scan the supplied release files, including raw ASAR bytes, without loading the app.
const fs = createRequire(import.meta.url)(process.versions.electron ? 'original-fs' : 'node:fs');
async function credentials(files) {
  if (!Array.isArray(files) || !files.length) throw Error('Supply packaged files');
  let hits = 0;
  for (const file of files) {
    if (!fs.statSync(file).isFile() || !fs.statSync(file).size) throw Error('Expected non-empty release file');
    let tail = '';
    for await (const chunk of fs.createReadStream(file)) {
      const part = tail + chunk.toString('latin1');
      // Keep enough overlap for a prefix and minimum identifying payload.
      for (const hit of part.matchAll(/(?:gh[pousr]_|github_pat_|npm_)[a-zA-Z0-9_]{24}/g)) {
        if (hit.index + hit[0].length > tail.length) hits++;
      }
      tail = part.slice(-40);
    }
  }
  return hits;
}

// loadFile can resolve before Chromium clears the main-frame loading flag.
function waitForStop(page) {
  return new Promise((resolve,reject) => {
    const timer = setTimeout(() => finish(new Error('Window load timed out')), 10000);
    const stopped = () => finish();
    const changed = () => finish(new Error('Navigation or destruction during window load'));
    const navigate = details => { if (details?.isMainFrame !== false) changed(); };
    function finish(error) {
      clearTimeout(timer);
      page.off('did-stop-loading',stopped);
      page.off('did-start-navigation',navigate);
      page.off('destroyed',changed);
      if (error) reject(error);
      else resolve();
    }
    page.once('did-stop-loading',stopped);
    page.on('did-start-navigation',navigate);
    page.once('destroyed',changed);
  });
}

export async function observeWindow(win, files, response) {
  const page = win.webContents;
  if (page.isDestroyed()) throw Error('Wait for a live loaded window');
  const url = page.getURL();
  if (page.isLoadingMainFrame()) await waitForStop(page);
  if (page.isDestroyed() || page.isLoadingMainFrame() || page.getURL() !== url)
    throw Error('Navigation during window load');
  const {sandbox,contextIsolation,webSecurity,nodeIntegration} = page.getLastWebPreferences();
  const ciTokens = await credentials(files);
  // Pass the existing onHeadersReceived details when CSP comes from HTTP.
  let policy;
  if (response) {
    if (response.webContentsId !== page.id || response.url !== url || response.resourceType !== 'mainFrame')
      throw Error('CSP response does not belong to this page');
    policy = Object.entries(response.responseHeaders).find(([name]) =>
      name.toLowerCase() === 'content-security-policy')?.[1]?.find(v => v.trim());
  }
  policy ||= await page.executeJavaScriptInIsolatedWorld(999, [{code:
    "Array.from(document.head.querySelectorAll('meta[http-equiv]')).find(m=>m.httpEquiv.toLowerCase()==='content-security-policy')?.content"}]);
  if (page.isDestroyed() || page.isLoadingMainFrame() || page.getURL() !== url) throw Error('Navigation during measurement');
  return {kind:'electron', id:'webContents-'+page.id, preferences:{sandbox,contextIsolation,webSecurity,nodeIntegration},
    csp:typeof policy === 'string' && policy.trim() ? createHash('sha256').update(policy).digest('hex') : '',
    devToolsOpen:page.isDevToolsOpened(), ciTokens};
}

export function observeIpc(event, command, allowedOrigins, allowedCommands, evidence, id = 'ipc-'+event.sender.id) {
  const origin = event.senderFrame?.origin;
  if (!origin || origin === 'null') throw Error('Missing or opaque sender origin');
  const {validated,invalidAttempts,rejected,invalidEffects} = evidence ?? {};
  const target = {id,origin,command};
  const keys = Object.keys(target);
  const supplied = keys.filter(key=>Object.hasOwn(evidence ?? {},key) && evidence[key] !== undefined);
  if (supplied.some(key=>evidence[key] !== target[key])) throw Error('IPC evidence binding mismatch');
  // Partial historical metadata can detect conflicts, but cannot establish a binding.
  const binding = supplied.length === keys.length ? target : undefined;
  return {kind:'ipc',id,origin,command,allowedOrigins,allowedCommands,binding,
    validated,invalidAttempts,rejected,invalidEffects};
}

export function observeExternal(url, origins) {
  const dest = new URL(url);
  if (dest.username || dest.password) throw Error('URL contains credentials');
  return {kind:'external', id:'external', opened:dest.protocol+'//'+dest.host+'/', origins};
}

// Subscribe before the check. The caller owns the operation and its completion boundary.
export async function observeNoUpdate(updater, operation, readFeedback) {
  const row = {kind:'noUpdate',id:'update',downloads:0,installs:0,errors:0};
  const events = {'download-progress':'downloads','update-downloaded':'downloads',
    'before-quit-for-update':'installs',error:'errors'};
  const listeners = Object.entries(events).map(([event,field]) => [event,()=>row[field]++]);
  for (const pair of listeners) updater.on(...pair);
  try {
    const response = await operation();
    row.httpStatus = response.status;
    row.feedback = await readFeedback();
    return row;
  } finally {
    for (const pair of listeners) updater.off(...pair);
  }
}
