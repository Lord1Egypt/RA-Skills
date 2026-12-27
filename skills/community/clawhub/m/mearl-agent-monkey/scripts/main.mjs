import { randomUUID } from 'node:crypto';
import { compileUserScript, installMonkeyPageRuntime } from './runtime.mjs';
import {
  appendImportChunk,
  appendLog,
  beginExportBundle,
  beginImportBundle,
  cancelImportBundle,
  checkScriptUpdate,
  createScript,
  deleteScript,
  emptyTrash,
  getActiveScriptsForSync,
  getScript,
  getStoreDir,
  handleScriptStorage,
  listScripts,
  purgeScript,
  queryLogs,
  readExportChunk,
  resolveCodeSource,
  restoreScript,
  setGlobalEnabled,
  updatePermissions,
  updateScript,
} from './store.mjs';
import {
  explainScriptMatch,
  parseUserScriptMetadata,
  validateUserScript,
} from './userscript.mjs';

export const name = 'monkey';
export const description = '兼容 Tampermonkey 的 AI 油猴用户脚本管理器，支持 Agent 创建、调试与工具箱管理';

export const pageRuntime = {
  version: 1,
  matches: ['http://*/*', 'https://*/*'],
  code: `(host) => (${installMonkeyPageRuntime.toString()})(host)`,
  initialize: 'initialize-monkey',
  events: {
    log: {
      command: 'ingest-log',
      policy: 'parallel',
      concurrency: 4,
      schema: {
        type: 'object',
        properties: {
          scriptId: { type: 'string' },
          runId: { type: ['string', 'null'] },
          world: { type: ['string', 'null'] },
          url: { type: ['string', 'null'] },
          level: { type: 'string' },
          source: { type: 'string' },
          message: { type: 'string' },
          error: { type: 'object' },
        },
        required: ['scriptId', 'level', 'message'],
        additionalProperties: false,
      },
    },
    gm: {
      command: 'handle-gm-call',
      policy: 'parallel',
      concurrency: 4,
      schema: {
        type: 'object',
        properties: {
          callId: { type: 'string' },
          scriptId: { type: 'string' },
          action: { type: 'string' },
          payload: { type: 'object' },
        },
        required: ['callId', 'scriptId', 'action'],
        additionalProperties: false,
      },
    },
    menu: {
      command: 'sync-menu',
      policy: 'latest',
      schema: {
        type: 'object',
        properties: {
          commands: { type: 'array' },
        },
        required: ['commands'],
        additionalProperties: false,
      },
    },
  },
};

const MONKEY_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8.5" cy="14.5" r="2"/><circle cx="15.5" cy="14.5" r="2"/></svg>';

export const toolbox = {
  version: 1,
  title: 'AI 油猴',
  description: '兼容 Tampermonkey 的用户脚本管理与调试',
  icon: MONKEY_ICON,
  displayMode: 'both',
  urlHandlers: [{ pathSuffix: '.user.js', queryParam: 'install-url' }],
  locales: {
    en: {
      title: 'Agentmonkey',
      description: 'Tampermonkey-compatible userscript manager & debugger',
    },
  },
  page: {
    type: 'sandbox',
    runtime: 'preact',
    entry: 'assets/toolbox/index.html',
    commands: [
      'page-list',
      'get',
      'validate',
      'create',
      'update',
      'delete',
      'status',
      'run',
      'logs',
      'storage',
      'tabs',
      'check-user-scripts',
      'global-toggle',
      'permissions-list',
      'permissions-update',
      'restore',
      'purge',
      'empty-trash',
      'check-update',
      'apply-update',
      'export-begin',
      'export-chunk',
      'import-begin',
      'import-chunk',
      'import-cancel',
      'preview-url',
      'install-url',
    ],
  },
  order: 88,
};

const menuCacheByTab = new Map();

function isHostConnectedAllowed(approvedHosts, targetUrl) {
  let host;
  try {
    host = new URL(targetUrl).hostname.toLowerCase();
  } catch {
    return false;
  }
  for (const allowed of approvedHosts ?? []) {
    const rule = String(allowed).trim().toLowerCase();
    if (!rule) continue;
    if (rule === '*') return true;
    if (rule === host) return true;
    if (host.endsWith(`.${rule}`)) return true;
  }
  return false;
}

async function syncBrowserUserScripts(app, dir) {
  const active = getActiveScriptsForSync(dir);
  const compiled = [];
  const allMatches = new Set();
  for (const script of active) {
    if (script.runAt === 'context-menu') continue;
    const built = compileUserScript(dir, script);
    if (!built.matches.length) continue;
    for (const m of built.matches) allMatches.add(m);
    compiled.push({
      id: built.id,
      matches: built.matches,
      ...(built.excludeMatches.length ? { excludeMatches: built.excludeMatches } : {}),
      runAt: built.runAt,
      world: built.world,
      allFrames: built.allFrames,
      code: built.compiledCode,
    });
  }
  try {
    const registered = await app.page('user_scripts', { scripts: compiled });
    if (allMatches.size > 0) {
      await app.page('activation', {
        enabled: true,
        matches: [...allMatches].slice(0, 64),
        persistence: 'persistent',
        frame: 'main',
        input: {},
      });
    } else {
      await app.page('activation', { enabled: false });
    }
    return { synced: true, registeredCount: registered?.scripts?.length ?? compiled.length };
  } catch (error) {
    return { synced: false, error: String(error?.message ?? error) };
  }
}

async function ensurePageInstance(app, tabId) {
  const { instances } = await app.page('list');
  const existing = instances.find(
    inst => inst.state === 'active' && inst.target.tabId === tabId,
  );
  if (existing) return existing;
  return app.page('attach', { tabId, frame: 'main', input: { manual: true } });
}

export default function register(app) {
  const dir = () => getStoreDir();

  // --- Runtime-only commands (page -> host) ---
  app.runtimeCommand('initialize-monkey', async () => ({ ready: true }));

  app.runtimeCommand('ingest-log', async ({ event }, context) => {
    const payload = event?.payload ?? {};
    const instance = await context.page.get().catch(() => null);
    appendLog(dir(), {
      ...payload,
      tabId: instance?.target?.tabId ?? null,
    });
    return { recorded: true };
  });

  app.runtimeCommand('sync-menu', async ({ event }, context) => {
    const instance = await context.page.get().catch(() => null);
    if (instance?.target?.tabId !== undefined) {
      menuCacheByTab.set(instance.target.tabId, event?.payload?.commands ?? []);
    }
    return { synced: true };
  });

  app.runtimeCommand('handle-gm-call', async ({ event }, context) => {
    const { callId, scriptId, action, payload = {} } = event?.payload ?? {};
    const storeDir = dir();
    let ok = true;
    let value = null;
    let errorMessage = '';
    try {
      const { script } = getScript(storeDir, { id: scriptId, includeCode: false });
      const approved = script.approvedPermissions ?? {
        mainWorld: false,
        sensitiveGrants: [],
        connectHosts: [],
      };
      if (action === 'storage_set') {
        value = handleScriptStorage(storeDir, {
          id: scriptId,
          action: 'set',
          key: payload.key,
          value: payload.value,
        });
      } else if (action === 'storage_delete') {
        value = handleScriptStorage(storeDir, {
          id: scriptId,
          action: 'delete',
          key: payload.key,
        });
      } else if (action === 'xhr') {
        const hasGrant =
          approved.sensitiveGrants.includes('GM_xmlhttpRequest') ||
          approved.sensitiveGrants.includes('GM.xmlHttpRequest');
        if (!hasGrant) {
          throw new Error('PERMISSION_REQUIRED: GM_xmlhttpRequest must be approved in the toolbox');
        }
        if (!isHostConnectedAllowed(approved.connectHosts, payload.url)) {
          throw new Error(
            `PERMISSION_REQUIRED: @connect host for ${payload.url} must be approved in the toolbox`,
          );
        }
        const controller = new AbortController();
        const timeout = Math.min(60000, Math.max(1000, Number(payload.timeout) || 30000));
        const timer = setTimeout(() => controller.abort(), timeout);
        try {
          const response = await fetch(payload.url, {
            method: payload.method || 'GET',
            headers: payload.headers || {},
            ...(payload.data !== undefined && !['GET', 'HEAD'].includes(payload.method)
              ? { body: payload.data }
              : {}),
            redirect: 'follow',
            signal: controller.signal,
          });
          const text = await response.text();
          const headers = [];
          response.headers.forEach((v, k) => headers.push(`${k}: ${v}`));
          value = {
            status: response.status,
            statusText: response.statusText,
            responseHeaders: headers.join('\r\n'),
            responseText: text.slice(0, 2 * 1024 * 1024),
            finalUrl: response.url,
          };
        } finally {
          clearTimeout(timer);
        }
      } else if (action === 'open_tab') {
        const hasGrant =
          approved.sensitiveGrants.includes('GM_openInTab') ||
          approved.sensitiveGrants.includes('GM.openInTab');
        if (!hasGrant) {
          throw new Error('PERMISSION_REQUIRED: GM_openInTab must be approved in the toolbox');
        }
        await app.invoke('tab_open', { url: String(payload.url || '') });
        value = { opened: true };
      } else if (action === 'notification') {
        appendLog(storeDir, {
          scriptId,
          level: 'info',
          source: 'gm_api',
          message: `[Notification] ${payload.title || script.name}: ${payload.text || ''}`,
        });
        value = { notified: true };
      } else if (action === 'download') {
        const hasGrant =
          approved.sensitiveGrants.includes('GM_download') ||
          approved.sensitiveGrants.includes('GM.download');
        if (!hasGrant) {
          throw new Error('PERMISSION_REQUIRED: GM_download must be approved in the toolbox');
        }
        throw new Error('GM_download is queued for user-initiated download in toolbox');
      } else {
        throw new Error(`Unsupported GM action: ${action}`);
      }
    } catch (error) {
      ok = false;
      errorMessage = String(error?.message ?? error);
      appendLog(storeDir, {
        scriptId,
        level: 'error',
        source: 'gm_api',
        message: errorMessage,
      });
    }
    await context.page
      .send({
        type: 'GM_RESPONSE',
        callId,
        ok,
        ...(ok ? { value } : { error: errorMessage }),
      })
      .catch(() => {});
    return { ok };
  });

  // --- 10 Public CLI Commands (also MCP plugin_invoke) ---
  app.command(
    'list',
    async input => {
      let effectiveInput = { ...(input ?? {}) };
      if (effectiveInput.tabId !== undefined && !effectiveInput.url) {
        const { tabs } = await app.invoke('tab_list', {});
        const tab = tabs.find(item => item.id === Number(effectiveInput.tabId));
        if (tab?.url) effectiveInput.url = tab.url;
      }
      return listScripts(dir(), effectiveInput);
    },
    '列出已安装用户脚本摘要（不含源码）；支持 query、enabled、url、tabId、offset、limit',
  );

  app.command(
    'get <id>',
    input => getScript(dir(), input),
    '读取单个脚本元数据、源码（支持 lineOffset/lineLimit）、依赖缓存、权限与 revision',
  );

  app.command(
    'validate',
    async input => {
      if (input?.id) {
        const { script } = getScript(dir(), { id: input.id, includeCode: true }, { fullCode: true });
        return validateUserScript(script.code);
      }
      const { code } = await resolveCodeSource(input ?? {});
      return validateUserScript(code);
    },
    '离线校验 .user.js 语法行列、元数据规范、Tampermonkey 兼容性及所需权限风险',
  );

  app.command(
    'create',
    async input => {
      const result = await createScript(dir(), input ?? {});
      if (result.success === false || result.dryRun) return result;
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...result, sync };
    },
    '新建或安装 .user.js 脚本（互斥传 code、filePath 或 url；url 支持 dryRun=true 预览风险）',
  );

  app.command(
    'update <id>',
    async input => {
      const result = await updateScript(dir(), input ?? {});
      if (result.success === false) return result;
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...result, sync };
    },
    '局部更新脚本（必须传 revision）；支持更新 code/filePath、enabled、overrides、refreshDeps',
  );

  app.command(
    'delete <id>',
    async input => {
      const result = deleteScript(dir(), input ?? {});
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...result, sync };
    },
    '软删除脚本并移入回收站（必须传 revision）',
  );

  app.command(
    'status',
    async input => {
      const storeDir = dir();
      const params = input ?? {};
      const { scripts, globalEnabled } = listScripts(storeDir, { limit: 100 }, { full: true });
      let targetUrl = typeof params.url === 'string' ? params.url : null;
      let tabId = params.tabId !== undefined ? Number(params.tabId) : null;
      let runtimeReady = true;
      let runtimeError = null;
      let registeredIds = new Set();
      let menuCommands = [];

      if (tabId !== null) {
        const { tabs } = await app.invoke('tab_list', {});
        const tab = tabs.find(t => t.id === tabId);
        if (!tab) throw new Error(`TAB_NOT_FOUND: Tab ${tabId} was not found`);
        targetUrl = tab.url;
      }

      if (tabId !== null || params.checkRuntime === true) {
        try {
          const registered = await app.page('user_scripts', {});
          registeredIds = new Set((registered?.scripts ?? []).map(s => s.id));
          const expectedActive = scripts.filter(
            s => globalEnabled && s.enabled && s.runAt !== 'context-menu' && s.matches.length > 0,
          );
          const needsResync =
            expectedActive.some(s => !registeredIds.has(s.id)) ||
            registeredIds.size !== expectedActive.length;
          if (needsResync) {
            const resynced = await syncBrowserUserScripts(app, storeDir);
            if (resynced.synced) {
              const refreshed = await app.page('user_scripts', {});
              registeredIds = new Set((refreshed?.scripts ?? []).map(s => s.id));
            }
          }
        } catch (error) {
          runtimeReady = false;
          runtimeError = String(error?.message ?? error);
        }
      }

      if (tabId !== null) {
        if (!/^https?:\/\//i.test(targetUrl || '')) {
          return {
            globalEnabled,
            tabId,
            url: targetUrl,
            injectable: false,
            runtimeReady,
            ...(runtimeError ? { runtimeError } : {}),
            reason: 'Only HTTP(S) pages support userscript injection',
            scripts: [],
            menuCommands: [],
          };
        }
        try {
          const { instances } = await app.page('list');
          const inst = instances.find(i => i.state === 'active' && i.target.tabId === tabId);
          if (inst) {
            const pageState = await app.page('send', {
              instanceId: inst.instanceId,
              message: { type: 'STATE' },
            });
            menuCommands = pageState?.menuCommands ?? [];
          } else {
            menuCommands = menuCacheByTab.get(tabId) ?? [];
          }
        } catch {
          menuCommands = menuCacheByTab.get(tabId) ?? [];
        }
      }

      const evaluations = scripts.map(script => {
        const matchInfo = targetUrl
          ? explainScriptMatch(
              {
                matches: script.matches,
                includes: script.includes,
                excludes: script.excludes,
                excludeMatches: script.excludeMatches,
              },
              targetUrl,
            )
          : { matched: null, reason: 'no_url_provided', rule: null };
        const state = !globalEnabled
          ? 'globally_disabled'
          : !script.enabled
            ? 'disabled'
            : matchInfo.matched === false
              ? matchInfo.reason
              : script.hasPendingPermissions
                ? 'pending_permissions'
                : tabId !== null && registeredIds.has(script.id)
                  ? 'registered'
                  : matchInfo.matched
                    ? 'matched'
                    : 'idle';
        return {
          id: script.id,
          name: script.name,
          enabled: script.enabled,
          runAt: script.runAt,
          world: script.world,
          matched: matchInfo.matched,
          rule: matchInfo.rule,
          state,
          pendingPermissions: script.pendingPermissions,
        };
      });

      return {
        globalEnabled,
        ...(tabId !== null ? { tabId } : {}),
        ...(targetUrl ? { url: targetUrl } : {}),
        injectable: targetUrl ? /^https?:\/\//i.test(targetUrl) : null,
        runtimeReady,
        ...(runtimeError ? { runtimeError } : {}),
        scripts: params.id ? evaluations.filter(e => e.id === params.id) : evaluations,
        menuCommands,
      };
    },
    '诊断目标 tabId 或 URL 的运行环境、脚本命中/排除原因、权限状态及已注册菜单项',
  );

  app.command(
    'run [id]',
    async input => {
      const storeDir = dir();
      const params = input ?? {};
      const tabId = Number(params.tabId);
      if (!Number.isSafeInteger(tabId) || tabId < 0) {
        throw new Error('INVALID_INPUT: An explicit tabId is required');
      }

      if (params.menuCommandId) {
        const inst = await ensurePageInstance(app, tabId);
        return app.page('send', {
          instanceId: inst.instanceId,
          message: { type: 'TRIGGER_MENU', menuCommandId: String(params.menuCommandId) },
        });
      }

      const runId = `run_${randomUUID().slice(0, 10)}`;
      let scriptObj;
      let isDraft = false;

      if (params.code !== undefined || params.filePath !== undefined) {
        const { code } = await resolveCodeSource({
          ...(params.code !== undefined ? { code: params.code } : {}),
          ...(params.filePath !== undefined ? { filePath: params.filePath } : {}),
        });
        const validation = validateUserScript(code);
        if (!validation.valid) return { success: false, runId, validation };
        isDraft = true;
        scriptObj = {
          id: params.id || 'draft',
          code,
          metadata: validation.metadata,
          storage: {},
          approvedPermissions: { mainWorld: false, sensitiveGrants: [], connectHosts: [] },
        };
      } else {
        if (!params.id) {
          throw new Error('INVALID_INPUT: Provide script id, code, filePath, or menuCommandId');
        }
        const { script } = getScript(storeDir, { id: params.id, includeCode: true }, { fullCode: true });
        scriptObj = {
          ...script,
          storage: handleScriptStorage(storeDir, { id: script.id, action: 'list' }).entries.reduce(
            (acc, entry) => {
              const g = handleScriptStorage(storeDir, { id: script.id, action: 'get', key: entry.key });
              if (g.found) acc[entry.key] = g.value;
              return acc;
            },
            {},
          ),
        };
      }

      if (params.reload === true) {
        if (!isDraft) await syncBrowserUserScripts(app, storeDir);
        await app.invoke('page_navigate', { tabId, refresh: true });
        const waitMs = Math.min(15000, Math.max(200, Number(params.waitMs) || 1200));
        await new Promise(resolve => setTimeout(resolve, waitMs));
        const recentLogs = queryLogs(storeDir, { id: scriptObj.id, tabId, limit: 30 });
        return {
          success: true,
          runId,
          mode: 'reload',
          scriptId: scriptObj.id,
          tabId,
          logs: recentLogs.logs,
        };
      }

      const inst = await ensurePageInstance(app, tabId);
      const compiled = compileUserScript(storeDir, scriptObj, { runId, rethrow: true });
      let executionError = null;
      try {
        await app.page('execute_script', {
          instanceId: inst.instanceId,
          code: compiled.compiledCode,
          world: compiled.world,
        });
      } catch (error) {
        executionError = String(error?.message ?? error);
      }

      await new Promise(resolve => setTimeout(resolve, 150));
      const captured = queryLogs(storeDir, { runId, limit: 30 });
      return {
        success: executionError === null,
        runId,
        mode: 'immediate',
        scriptId: scriptObj.id,
        world: compiled.world,
        requestedWorld: compiled.requestedWorld,
        tabId,
        ...(executionError ? { error: executionError } : {}),
        logs: captured.logs,
      };
    },
    '在目标 tabId 试跑已装脚本或草稿代码（支持 reload=true 验证 document-start，或 menuCommandId 触发菜单）',
  );

  app.command(
    'logs',
    input => queryLogs(dir(), input ?? {}),
    '查看脚本结构化运行日志与映射后的源码异常行号；支持 id、tabId、runId、level、limit',
  );

  app.command(
    'storage <id>',
    async input => {
      const result = handleScriptStorage(dir(), input ?? {});
      if (['set', 'delete', 'clear'].includes(input?.action)) {
        await syncBrowserUserScripts(app, dir());
      }
      return result;
    },
    '管理脚本隔离的 GM_*Value 键值存储（action: list/get/set/delete/clear）',
  );

  // --- Toolbox-only commands (human UI & sensitive approvals) ---
  app.toolboxCommand(
    'page-list',
    input => listScripts(dir(), { ...(input ?? {}), limit: 100 }, { full: true, allowDeleted: true }),
    '读取工具箱完整脚本列表（含回收站与权限详情）',
  );

  app.toolboxCommand(
    'tabs',
    async () => {
      const { tabs } = await app.invoke('tab_list', {});
      return {
        tabs: tabs
          .filter(tab => /^https?:\/\//.test(tab.url))
          .map(({ id, title, url, active }) => ({ id, title, url, active })),
      };
    },
    '列出当前浏览器可注入的 HTTP(S) 标签页',
  );

  app.toolboxCommand(
    'check-user-scripts',
    async () => {
      await app.page('user_scripts', {});
      const sync = await syncBrowserUserScripts(app, dir());
      return { ready: true, sync };
    },
    '检查并触发浏览器「允许用户脚本」宿主引导，就绪后自动同步脚本',
  );

  app.toolboxCommand(
    'global-toggle',
    async input => {
      const state = setGlobalEnabled(dir(), Boolean(input?.enabled));
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...state, sync };
    },
    '切换 AI 油猴全局总开关',
  );

  app.toolboxCommand(
    'permissions-list',
    input => {
      const { script } = getScript(dir(), { id: input?.id, includeCode: false });
      return {
        id: script.id,
        requiredPermissions: script.requiredPermissions,
        approvedPermissions: script.approvedPermissions,
        pendingPermissions: script.pendingPermissions,
      };
    },
    '查看脚本所需权限与已批准权限',
  );

  app.toolboxCommand(
    'permissions-update',
    async input => {
      const result = updatePermissions(dir(), input ?? {});
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...result, sync };
    },
    '在工具箱中由用户批准或撤销脚本的高危权限（MAIN world / @connect / 敏感 @grant）',
  );

  app.toolboxCommand(
    'restore',
    async input => {
      const result = restoreScript(dir(), input ?? {});
      const sync = await syncBrowserUserScripts(app, dir());
      return { ...result, sync };
    },
    '从回收站恢复脚本',
  );

  app.toolboxCommand('purge', input => purgeScript(dir(), input ?? {}), '彻底删除单个脚本及其存储');
  app.toolboxCommand('empty-trash', () => emptyTrash(dir()), '清空回收站');
  app.toolboxCommand('check-update', input => checkScriptUpdate(dir(), input?.id), '检查脚本上游更新及权限变更');

  app.toolboxCommand(
    'apply-update',
    async input => {
      const check = await checkScriptUpdate(dir(), input?.id);
      if (!check.hasUpdate) return { updated: false, check };
      const { script } = getScript(dir(), { id: input?.id, includeCode: false });
      const res = await updateScript(dir(), {
        id: script.id,
        revision: script.revision,
        code: check.remoteCode,
        refreshDeps: true,
      });
      const sync = await syncBrowserUserScripts(app, dir());
      return { updated: true, ...res, sync };
    },
    '应用已确认的脚本上游更新',
  );

  app.toolboxCommand('export-begin', input => beginExportBundle(dir(), input ?? {}), '开始分块导出脚本备份');
  app.toolboxCommand('export-chunk', input => readExportChunk(dir(), input ?? {}), '读取导出分块');
  app.toolboxCommand('import-begin', input => beginImportBundle(dir(), input ?? {}), '开始分块导入脚本备份');
  app.toolboxCommand(
    'import-chunk',
    async input => {
      const res = await appendImportChunk(dir(), input ?? {});
      if (res.imported) await syncBrowserUserScripts(app, dir());
      return res;
    },
    '追加导入分块并在完成后导入脚本',
  );
  app.toolboxCommand('import-cancel', input => cancelImportBundle(dir(), input ?? {}), '取消导入');

  app.toolboxCommand(
    'preview-url',
    async input => {
      const url = typeof input?.url === 'string' ? input.url.trim() : '';
      if (!/^https?:\/\//i.test(url)) {
        throw new Error('INVALID_INPUT: url must be an HTTP(S) URL');
      }
      const resolved = await resolveCodeSource({ url });
      const validation = validateUserScript(resolved.code);
      const { scripts } = listScripts(dir(), { includeDeleted: false });
      const metaName = validation.metadata?.name || '';
      const metaNs = validation.metadata?.namespace || '';
      const existing = scripts.find(
        s => s.name === metaName && (s.namespace || '') === metaNs,
      ) ?? null;
      return {
        url,
        code: resolved.code,
        valid: validation.valid,
        metadata: validation.metadata,
        world: validation.world,
        syntaxErrors: validation.syntaxErrors,
        metadataWarnings: validation.metadataWarnings,
        requiredPermissions: validation.requiredPermissions,
        existingScript: existing
          ? { id: existing.id, name: existing.name, version: existing.version, revision: existing.revision }
          : null,
      };
    },
    '拉取并预览远程 .user.js 脚本元数据、权限与源码',
  );

  app.toolboxCommand(
    'install-url',
    async input => {
      const url = typeof input?.url === 'string' ? input.url.trim() : '';
      const code = typeof input?.code === 'string' ? input.code : undefined;
      const approvePermissions = input?.approvePermissions === true;
      const existingId = typeof input?.existingId === 'string' ? input.existingId : null;
      const existingRevision = typeof input?.existingRevision === 'number' ? input.existingRevision : undefined;

      let res;
      if (existingId && existingRevision !== undefined) {
        res = await updateScript(dir(), {
          id: existingId,
          revision: existingRevision,
          ...(code !== undefined ? { code } : { url }),
          enabled: true,
          refreshDeps: true,
        });
      } else {
        res = await createScript(dir(), {
          ...(url ? { url } : { code }),
          enabled: true,
        });
      }

      let finalScript = res.script;
      if (approvePermissions && finalScript.hasPendingPermissions) {
        const permRes = updatePermissions(dir(), {
          id: finalScript.id,
          mainWorld: finalScript.requiredPermissions.mainWorld,
          sensitiveGrants: finalScript.requiredPermissions.sensitiveGrants,
          connectHosts: finalScript.requiredPermissions.connectHosts,
        });
        finalScript = permRes.script;
      }

      const sync = await syncBrowserUserScripts(app, dir());
      return {
        script: finalScript,
        updated: Boolean(existingId && existingRevision !== undefined),
        sync,
      };
    },
    '在工具箱中确认并安装远程 .user.js 脚本（可一步批准所需权限）',
  );
}
