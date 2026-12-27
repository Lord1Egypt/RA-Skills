import { readCachedRequire, readCachedResource } from './store.mjs';
import {
  deriveBrowserMatchPatterns,
  determineTargetWorld,
  parseUserScriptMetadata,
  toBrowserRunAt,
} from './userscript.mjs';

export function buildGmShimSnippet(config) {
  return `
const __monkeyCfg = ${JSON.stringify(config)};
const __monkeyStore = Object.assign(Object.create(null), __monkeyCfg.storage || {});
const __monkeyListeners = new Map();
let __monkeyListenerSeq = 0;

function __monkeyBridge() {
  return globalThis.__mearlMonkeyBridge || null;
}

function __monkeyReport(level, source, message, errorObj) {
  const bridge = __monkeyBridge();
  if (bridge && typeof bridge.log === 'function') {
    bridge.log({
      scriptId: __monkeyCfg.id,
      runId: __monkeyCfg.runId || null,
      world: __monkeyCfg.world,
      url: String(location.href || ''),
      level,
      source,
      message: String(message ?? ''),
      error: errorObj || undefined,
    });
  }
}

function __monkeyNotifyListeners(key, oldVal, newVal, remote) {
  for (const entry of __monkeyListeners.values()) {
    if (entry.key === key) {
      try { entry.cb(key, oldVal, newVal, Boolean(remote)); } catch {}
    }
  }
}

function __monkeyHostCall(action, payload) {
  const bridge = __monkeyBridge();
  if (bridge && typeof bridge.hostCall === 'function') {
    return bridge.hostCall(__monkeyCfg.id, action, payload);
  }
  return Promise.reject(new Error('PERMISSION_OR_BRIDGE_UNAVAILABLE: Agent-Monkey host bridge is not attached in this world'));
}

const unsafeWindow = typeof window !== 'undefined' ? window : globalThis;
const GM_info = Object.freeze({
  scriptHandler: 'Agent-Monkey',
  version: '1.0.0',
  script: Object.freeze({
    name: __monkeyCfg.meta.name || __monkeyCfg.id,
    namespace: __monkeyCfg.meta.namespace || '',
    version: __monkeyCfg.meta.version || '0.1.0',
    description: __monkeyCfg.meta.description || '',
    author: __monkeyCfg.meta.author || '',
    matches: __monkeyCfg.meta.matches || [],
    includes: __monkeyCfg.meta.includes || [],
    excludes: __monkeyCfg.meta.excludes || [],
    grants: __monkeyCfg.meta.grants || [],
    'run-at': __monkeyCfg.meta.runAt || 'document-idle',
  }),
  scriptMetaStr: __monkeyCfg.metaStr || '',
});

function GM_log(...args) {
  const text = args.map(a => (typeof a === 'string' ? a : JSON.stringify(a))).join(' ');
  console.log('[Agent-Monkey:' + __monkeyCfg.id + ']', ...args);
  __monkeyReport('info', 'script', text);
}

function GM_addStyle(css) {
  const style = document.createElement('style');
  style.setAttribute('data-agent-monkey', __monkeyCfg.id);
  style.textContent = String(css ?? '');
  (document.head || document.documentElement).appendChild(style);
  return style;
}

function GM_addElement(parentOrTag, tagOrAttrs, maybeAttrs) {
  let parent = document.head || document.documentElement;
  let tag = parentOrTag;
  let attrs = tagOrAttrs;
  if (parentOrTag && typeof parentOrTag === 'object' && parentOrTag.nodeType === 1) {
    parent = parentOrTag;
    tag = tagOrAttrs;
    attrs = maybeAttrs;
  }
  const el = document.createElement(String(tag));
  if (attrs && typeof attrs === 'object') {
    for (const [k, v] of Object.entries(attrs)) {
      if (k === 'textContent') el.textContent = String(v);
      else el.setAttribute(k, String(v));
    }
  }
  parent.appendChild(el);
  return el;
}

function GM_getValue(key, defaultValue) {
  return Object.prototype.hasOwnProperty.call(__monkeyStore, key) ? __monkeyStore[key] : defaultValue;
}

function GM_setValue(key, value) {
  const oldVal = __monkeyStore[key];
  __monkeyStore[key] = value;
  __monkeyNotifyListeners(key, oldVal, value, false);
  __monkeyHostCall('storage_set', { key: String(key), value }).catch(err => {
    __monkeyReport('error', 'gm_api', 'GM_setValue failed: ' + err.message);
  });
}

function GM_deleteValue(key) {
  const oldVal = __monkeyStore[key];
  delete __monkeyStore[key];
  __monkeyNotifyListeners(key, oldVal, undefined, false);
  __monkeyHostCall('storage_delete', { key: String(key) }).catch(err => {
    __monkeyReport('error', 'gm_api', 'GM_deleteValue failed: ' + err.message);
  });
}

function GM_listValues() {
  return Object.keys(__monkeyStore);
}

function GM_addValueChangeListener(key, cb) {
  const id = ++__monkeyListenerSeq;
  __monkeyListeners.set(id, { key: String(key), cb });
  return id;
}

function GM_removeValueChangeListener(id) {
  __monkeyListeners.delete(id);
}

function GM_getResourceText(name) {
  const item = (__monkeyCfg.resources || {})[name];
  return item ? item.text : null;
}

function GM_getResourceURL(name) {
  const item = (__monkeyCfg.resources || {})[name];
  return item ? item.dataUrl : null;
}

function GM_setClipboard(data) {
  const text = String(data ?? '');
  if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).catch(() => {});
  }
}

function GM_registerMenuCommand(caption, onClick, accessKey) {
  const bridge = __monkeyBridge();
  if (bridge && typeof bridge.registerMenu === 'function') {
    return bridge.registerMenu(__monkeyCfg.id, String(caption), onClick, accessKey);
  }
  return 'menu_' + Math.random().toString(36).slice(2, 10);
}

function GM_unregisterMenuCommand(menuId) {
  const bridge = __monkeyBridge();
  if (bridge && typeof bridge.unregisterMenu === 'function') {
    bridge.unregisterMenu(__monkeyCfg.id, String(menuId));
  }
}

function GM_openInTab(url, options) {
  __monkeyHostCall('open_tab', { url: String(url), options: options || {} }).catch(err => {
    __monkeyReport('error', 'gm_api', 'GM_openInTab failed: ' + err.message);
  });
  return { closed: false, close() {} };
}

function GM_notification(detailsOrText, title, image, onClick) {
  const payload =
    typeof detailsOrText === 'object' && detailsOrText
      ? detailsOrText
      : { text: String(detailsOrText ?? ''), title: title || GM_info.script.name, image };
  __monkeyHostCall('notification', { text: payload.text || '', title: payload.title || GM_info.script.name })
    .then(() => { if (typeof onClick === 'function') onClick(); })
    .catch(err => __monkeyReport('error', 'gm_api', 'GM_notification failed: ' + err.message));
}

function GM_xmlhttpRequest(details) {
  const req = details && typeof details === 'object' ? details : {};
  let aborted = false;
  __monkeyHostCall('xhr', {
    method: String(req.method || 'GET').toUpperCase(),
    url: String(req.url || ''),
    headers: req.headers || {},
    data: typeof req.data === 'string' ? req.data : undefined,
    timeout: Number(req.timeout) || 30000,
  })
    .then(res => {
      if (aborted) return;
      const response = {
        status: res.status,
        statusText: res.statusText || '',
        responseHeaders: res.responseHeaders || '',
        responseText: res.responseText || '',
        response: res.responseText || '',
        finalUrl: res.finalUrl || req.url,
        readyState: 4,
      };
      if (typeof req.onload === 'function') req.onload(response);
      if (typeof req.onloadend === 'function') req.onloadend(response);
    })
    .catch(err => {
      if (aborted) return;
      __monkeyReport('error', 'gm_api', 'GM_xmlhttpRequest failed: ' + err.message);
      if (typeof req.onerror === 'function') req.onerror({ error: err.message });
    });
  return { abort() { aborted = true; } };
}

function GM_download(urlOrDetails, name) {
  const payload =
    typeof urlOrDetails === 'object' && urlOrDetails
      ? { url: String(urlOrDetails.url || ''), name: String(urlOrDetails.name || '') }
      : { url: String(urlOrDetails || ''), name: String(name || '') };
  __monkeyHostCall('download', payload).catch(err => {
    __monkeyReport('error', 'gm_api', 'GM_download failed: ' + err.message);
  });
}

const GM = {
  info: GM_info,
  addStyle: GM_addStyle,
  addElement: GM_addElement,
  getValue: async (k, d) => GM_getValue(k, d),
  setValue: async (k, v) => GM_setValue(k, v),
  deleteValue: async k => GM_deleteValue(k),
  listValues: async () => GM_listValues(),
  getResourceText: async n => GM_getResourceText(n),
  getResourceUrl: async n => GM_getResourceURL(n),
  setClipboard: async d => GM_setClipboard(d),
  registerMenuCommand: async (c, fn, k) => GM_registerMenuCommand(c, fn, k),
  unregisterMenuCommand: async id => GM_unregisterMenuCommand(id),
  openInTab: GM_openInTab,
  notification: GM_notification,
  xmlHttpRequest: GM_xmlhttpRequest,
  download: GM_download,
};
`;
}

export function compileUserScript(dir, script, options = {}) {
  const code = script.code || '';
  const meta = script.metadata || parseUserScriptMetadata(code);
  const requestedWorld = determineTargetWorld(meta);
  const approvedMain = options.allowMainWorld === true || script.approvedPermissions?.mainWorld === true;
  const effectiveWorld = requestedWorld === 'MAIN' && approvedMain ? 'MAIN' : 'USER_SCRIPT';

  const resources = {};
  for (const res of meta.resources ?? []) {
    const cached = readCachedResource(dir, res.url);
    if (cached) resources[res.name] = cached;
  }

  const requireParts = [];
  for (const reqUrl of meta.requires ?? []) {
    const cached = readCachedRequire(dir, reqUrl);
    if (cached !== null) {
      requireParts.push(`/* @require ${reqUrl} */\n${cached}\n`);
    }
  }

  const includes = meta.includes ?? [];
  const excludes = [...(meta.excludes ?? []), ...(script.overrides?.excludes ?? [])];
  const needsRuntimeUrlFilter = includes.length > 0 || excludes.length > 0;

  const urlFilterCode = needsRuntimeUrlFilter
    ? `
const __monkeyMatchRule = (rule, href) => {
  const s = String(rule || '').trim();
  if (!s) return false;
  if (s.startsWith('/') && s.lastIndexOf('/') > 0) {
    const idx = s.lastIndexOf('/');
    try { return new RegExp(s.slice(1, idx), s.slice(idx + 1)).test(href); } catch { return false; }
  }
  const rx = '^' + s.split('*').map(p => p.replace(/[.*+?^\${}()|[\\]\\\\]/g, '\\\\$&')).join('.*') + '$';
  try { return new RegExp(rx, 'i').test(href); } catch { return false; }
};
const __href = String(location.href || '');
const __excludes = ${JSON.stringify(excludes)};
if (__excludes.some(r => __monkeyMatchRule(r, __href))) return;
const __includes = ${JSON.stringify(includes)};
const __matches = ${JSON.stringify([...(meta.matches ?? []), ...(script.overrides?.matches ?? [])])};
if (__includes.length && !__matches.length && !__includes.some(r => __monkeyMatchRule(r, __href))) return;
`
    : '';

  const shim = buildGmShimSnippet({
    id: script.id || 'draft',
    runId: options.runId || null,
    world: effectiveWorld,
    storage: script.storage || {},
    resources,
    meta: {
      name: meta.name,
      namespace: meta.namespace,
      version: meta.version,
      description: meta.description,
      author: meta.author,
      matches: meta.matches,
      includes: meta.includes,
      excludes: meta.excludes,
      grants: meta.grants,
      runAt: meta.runAt,
    },
  });

  const prefix = `(() => {\n${urlFilterCode}\n${shim}\n${requireParts.join('\n')}\ntry {\n`;
  const lineOffset = prefix.split('\n').length - 1;
  const suffix = `\n} catch (__err) {\n  const __rawStack = String(__err && __err.stack || '');\n  const __loc = __rawStack.match(/:(\\d+):(\\d+)/);\n  const __mappedLine = __loc ? Math.max(1, Number(__loc[1]) - ${lineOffset}) : null;\n  __monkeyReport('error', 'script', String(__err && __err.message || __err), {\n    name: String(__err && __err.name || 'Error'),\n    message: String(__err && __err.message || __err),\n    line: __mappedLine,\n    column: __loc ? Number(__loc[2]) : null,\n    stack: __rawStack.slice(0, 2000),\n  });\n  ${options.rethrow ? 'throw __err;' : 'console.error("[Agent-Monkey:" + __monkeyCfg.id + "]", __err);'}\n}\n})()`;

  const browserPatterns = deriveBrowserMatchPatterns(meta, script.overrides);

  return {
    id: script.id || 'draft',
    world: effectiveWorld,
    requestedWorld,
    runAt: toBrowserRunAt(meta.runAt),
    allFrames: !meta.noframes,
    matches: browserPatterns.matches,
    excludeMatches: browserPatterns.excludeMatches,
    lineOffset,
    compiledCode: `${prefix}${code}${suffix}`,
  };
}

export function installMonkeyPageRuntime(host) {
  const menus = new Map();
  const pendingCalls = new Map();
  let callSeq = 0;
  let menuSeq = 0;

  function emitMenus() {
    const list = [...menus.values()].map(({ id, scriptId, caption, accessKey }) => ({
      id,
      scriptId,
      caption,
      ...(accessKey ? { accessKey } : {}),
    }));
    host.emit('menu', { commands: list }).catch(() => {});
  }

  const bridge = {
    log(entry) {
      host.emit('log', entry).catch(() => {});
    },
    registerMenu(scriptId, caption, onClick, accessKey) {
      const id = `mc_${++menuSeq}`;
      menus.set(id, { id, scriptId, caption, onClick, accessKey });
      emitMenus();
      return id;
    },
    unregisterMenu(_scriptId, id) {
      if (menus.delete(id)) emitMenus();
    },
    hostCall(scriptId, action, payload) {
      const callId = `gm_${++callSeq}_${Date.now()}`;
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          pendingCalls.delete(callId);
          reject(new Error('GM host call timed out'));
        }, 35000);
        pendingCalls.set(callId, { resolve, reject, timer });
        host
          .emit('gm', { callId, scriptId, action, payload: payload || {} })
          .catch(err => {
            clearTimeout(timer);
            pendingCalls.delete(callId);
            reject(err);
          });
      });
    },
  };

  globalThis.__mearlMonkeyBridge = bridge;

  return {
    async receive(message) {
      if (!message || typeof message !== 'object') return null;
      if (message.type === 'STATE') {
        return {
          url: String(location.href || ''),
          readyState: document.readyState,
          menuCommands: [...menus.values()].map(({ id, scriptId, caption, accessKey }) => ({
            id,
            scriptId,
            caption,
            ...(accessKey ? { accessKey } : {}),
          })),
        };
      }
      if (message.type === 'TRIGGER_MENU') {
        const item = menus.get(message.menuCommandId);
        if (!item) throw new Error(`Menu command "${message.menuCommandId}" not found`);
        if (typeof item.onClick === 'function') await item.onClick();
        return { triggered: true, id: item.id, scriptId: item.scriptId, caption: item.caption };
      }
      if (message.type === 'GM_RESPONSE') {
        const pending = pendingCalls.get(message.callId);
        if (pending) {
          clearTimeout(pending.timer);
          pendingCalls.delete(message.callId);
          if (message.ok) pending.resolve(message.value);
          else pending.reject(new Error(message.error || 'GM host call failed'));
        }
        return { ok: true };
      }
      return null;
    },
    dispose() {
      for (const pending of pendingCalls.values()) {
        clearTimeout(pending.timer);
        pending.reject(new Error('Page runtime disposed'));
      }
      pendingCalls.clear();
      menus.clear();
      if (globalThis.__mearlMonkeyBridge === bridge) {
        delete globalThis.__mearlMonkeyBridge;
      }
    },
  };
}
