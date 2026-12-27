(async () => {
  const bridge = window.mearl;
  const context = await bridge.ready();
  const { html, render, useState, useEffect } = bridge.ui;

  const dict = {
    zh_CN: {
      tabCurrent: '当前页',
      tabAll: '全部脚本',
      tabTrash: '回收站',
      tabLogs: '日志',
      newScript: '新建脚本',
      newShort: '新建',
      importBtn: '导入脚本',
      importMenu: '导入脚本 / 备份',
      exportMenu: '导出全部备份',
      moreTitle: '更多操作',
      refreshTitle: '刷新列表',
      searchPlaceholder: '搜索脚本名称、简介或匹配规则…',
      globalLabel: '启用',
      emptyTitle: '还没有用户脚本',
      emptyDesc: '兼容 Tampermonkey .user.js，可手动新建、导入备份，或直接让 Agent 帮你编写并调试',
      emptyCurrentTitle: '当前页暂无命中脚本',
      emptyCurrentDesc: '当前标签页没有匹配的已启用脚本，你可以直接为当前网站新建一个',
      emptyTrashTitle: '回收站是空的',
      emptyTrashDesc: '移入回收站的脚本会暂时保留在这里，可随时恢复或彻底删除',
      emptyLogsTitle: '暂无运行日志',
      emptyLogsDesc: '脚本运行时的 console 输出、GM_* 调用错误与异常堆栈会显示在这里',
      save: '保存',
      saving: '保存中…',
      runNow: '运行',
      back: '返回',
      delete: '删除',
      restore: '恢复',
      purge: '彻底删除',
      emptyTrashBtn: '清空回收站',
      pendingPerm: '待批准 · 暂未运行',
      approveAll: '批准并启用',
      revokeAll: '撤销高危权限',
      permissionsTitle: '权限审批（高危能力需人工确认，批准前不会运行）',
      installTitle: '安装用户脚本',
      installUpdateTitle: '更新已有用户脚本',
      installLoading: '正在拉取并校验远程 .user.js 脚本…',
      installConfirm: '确认安装',
      installApproveConfirm: '批准权限并安装',
      installInstalling: '安装中…',
      installViewRaw: '查看原文件',
      installCancel: '取消',
      installSource: '来源地址',
      installMatches: '生效站点',
      installPermsWarn: '该脚本申请以下高危权限，确认安装将同时批准并启用：',
      installViewCode: '展开查看源码',
      installDone: '已安装并同步到浏览器',
      menuTitle: '已注册脚本菜单',
      validateErr: '校验未通过',
      savedMsg: '已保存并同步到浏览器',
      running: '运行中…',
      ranOk: '已在当前页运行',
      noPending: '当前脚本无待审批高危权限',
      permGuideTitle: '需要开启浏览器「允许用户脚本」',
      permGuideDesc: '点击「去开启」直达 Mearl 扩展详情页打开开关，完成后点「重新检测」。',
      permGuideOpen: '去开启',
      permGuideRetry: '重新检测',
    },
    en: {
      tabCurrent: 'Current Page',
      tabAll: 'All Scripts',
      tabTrash: 'Trash',
      tabLogs: 'Logs',
      newScript: 'New Script',
      newShort: 'New',
      importBtn: 'Import Script',
      importMenu: 'Import Script / Backup',
      exportMenu: 'Export Backup',
      moreTitle: 'More actions',
      refreshTitle: 'Refresh',
      searchPlaceholder: 'Search scripts, descriptions, or match rules…',
      globalLabel: 'Active',
      emptyTitle: 'No userscripts yet',
      emptyDesc: 'Tampermonkey .user.js compatible. Create one, import a backup, or ask an Agent to write and test it.',
      emptyCurrentTitle: 'No scripts match this page',
      emptyCurrentDesc: 'No enabled scripts match the active tab. You can create one tailored for this site.',
      emptyTrashTitle: 'Trash is empty',
      emptyTrashDesc: 'Deleted scripts stay here until you restore or permanently remove them.',
      emptyLogsTitle: 'No logs yet',
      emptyLogsDesc: 'Script console output, GM_* errors, and mapped stack traces appear here.',
      save: 'Save',
      saving: 'Saving…',
      runNow: 'Run',
      back: 'Back',
      delete: 'Delete',
      restore: 'Restore',
      purge: 'Delete Permanently',
      emptyTrashBtn: 'Empty Trash',
      pendingPerm: 'Pending · Paused',
      approveAll: 'Approve & Enable',
      revokeAll: 'Revoke High-Risk Permissions',
      permissionsTitle: 'Permission Approval (Paused until approved)',
      installTitle: 'Install Userscript',
      installUpdateTitle: 'Update Existing Userscript',
      installLoading: 'Fetching and validating remote .user.js…',
      installConfirm: 'Install',
      installApproveConfirm: 'Approve & Install',
      installInstalling: 'Installing…',
      installViewRaw: 'View Raw File',
      installCancel: 'Cancel',
      installSource: 'Source URL',
      installMatches: 'Matched Sites',
      installPermsWarn: 'This script requests high-risk permissions. Installing will approve and enable them:',
      installViewCode: 'Preview source code',
      installDone: 'Installed and synced to browser',
      menuTitle: 'Registered Menu Commands',
      validateErr: 'Validation failed',
      savedMsg: 'Saved and synced to browser',
      running: 'Running…',
      ranOk: 'Executed on current page',
      noPending: 'No pending high-risk permissions',
      permGuideTitle: 'Enable "Allow User Scripts" in browser',
      permGuideDesc: 'Click "Enable" to open Mearl extension details, turn on Allow User Scripts, then click Recheck.',
      permGuideOpen: 'Enable',
      permGuideRetry: 'Recheck',
    },
  };

  const t = key => dict[String(context.locale || 'zh_CN').startsWith('zh') ? 'zh_CN' : 'en'][key];

  const Icon = ({ name, cls = 'icon' }) => {
    const paths = {
      plus: html`<path d="M12 5v14M5 12h14" />`,
      search: html`<circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" />`,
      refresh: html`<path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" /><path d="M21 3v5h-5" />`,
      upload: html`<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />`,
      download: html`<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" />`,
      code: html`<rect x="3" y="3" width="18" height="18" rx="4" /><circle cx="8.5" cy="14.5" r="2" /><circle cx="15.5" cy="14.5" r="2" />`,
      play: html`<polygon points="6 3 20 12 6 21 6 3" />`,
      back: html`<path d="m12 19-7-7 7-7" /><path d="M19 12H5" />`,
      more: html`<circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none" /><circle cx="19" cy="12" r="1.2" fill="currentColor" stroke="none" /><circle cx="5" cy="12" r="1.2" fill="currentColor" stroke="none" />`,
      trash: html`<path d="M3 6h18" /><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" /><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />`,
    };
    return html`<svg class=${cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
  };

  const TEMPLATE = `// ==UserScript==
// @name         New Script
// @namespace    https://mearl.dev/agent-monkey
// @version      0.1.0
// @description  Custom page enhancement
// @match        https://example.com/*
// @run-at       document-idle
// @grant        GM_addStyle
// ==/UserScript==

GM_addStyle('/* your css */');
console.log('Agentmonkey script loaded');
`;

  function App() {
    const [tab, setTab] = useState('all');
    const [globalEnabled, setGlobalEnabled] = useState(true);
    const [scripts, setScripts] = useState([]);
    const [activeTabInfo, setActiveTabInfo] = useState(null);
    const [pageStatus, setPageStatus] = useState(null);
    const [logs, setLogs] = useState([]);
    const [query, setQuery] = useState('');
    const [selectedId, setSelectedId] = useState(null);
    const [draftCode, setDraftCode] = useState('');
    const [draftRev, setDraftRev] = useState(null);
    const [isNewDraft, setIsNewDraft] = useState(false);
    const [busy, setBusy] = useState(false);
    const [loaded, setLoaded] = useState(false);
    const [refreshing, setRefreshing] = useState(false);
    const [moreOpen, setMoreOpen] = useState(false);
    const [installUrl, setInstallUrl] = useState(() => context?.query?.['install-url'] || '');
    const [installPreview, setInstallPreview] = useState(null);
    const [installLoading, setInstallLoading] = useState(false);
    const [installError, setInstallError] = useState('');
    const [installingUrl, setInstallingUrl] = useState(false);

    const toast = (message, type = 'success') => {
      void bridge.invoke('host.toast', { message: String(message || ''), type }).catch(() => {});
    };

    useEffect(() => {
      if (!moreOpen) return;
      const close = () => setMoreOpen(false);
      window.addEventListener('click', close);
      return () => window.removeEventListener('click', close);
    }, [moreOpen]);

    async function refreshAll() {
      setRefreshing(true);
      try {
        const [listRes, tabsRes, logsRes] = await Promise.all([
          bridge.invoke('page-list', { includeDeleted: true }),
          bridge.invoke('tabs', {}).catch(() => ({ tabs: [] })),
          bridge.invoke('logs', { limit: 60 }).catch(() => ({ logs: [] })),
        ]);
        setGlobalEnabled(listRes.globalEnabled !== false);
        setScripts(listRes.scripts || []);
        setLogs(logsRes.logs || []);
        const currentTab =
          (tabsRes.tabs || []).find(item => item.id === context.tabId) ||
          (tabsRes.tabs || []).find(item => item.active) ||
          (tabsRes.tabs || [])[0] ||
          null;
        setActiveTabInfo(currentTab);
        const st = await bridge
          .invoke('status', currentTab ? { tabId: currentTab.id } : { checkRuntime: true })
          .catch(() => null);
        setPageStatus(st);
        if (st?.runtimeReady === false && String(st.runtimeError || '').includes('USER_SCRIPTS_DISABLED:')) {
          await bridge.invoke('check-user-scripts', {}).catch(() => {});
        }
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setLoaded(true);
        setRefreshing(false);
      }
    }

    useEffect(() => {
      void refreshAll();
    }, []);

    useEffect(() => {
      if (!installUrl) {
        setInstallPreview(null);
        setInstallError('');
        return;
      }
      let cancelled = false;
      setInstallLoading(true);
      setInstallError('');
      setInstallPreview(null);
      bridge
        .invoke('preview-url', { url: installUrl })
        .then(res => {
          if (!cancelled) setInstallPreview(res);
        })
        .catch(err => {
          if (!cancelled) setInstallError(String(err?.message ?? err));
        })
        .finally(() => {
          if (!cancelled) setInstallLoading(false);
        });
      return () => {
        cancelled = true;
      };
    }, [installUrl]);

    function dismissInstallUrl() {
      setInstallUrl('');
      setInstallPreview(null);
      setInstallError('');
      void bridge.invoke('host.setQuery', { name: 'install-url', value: null }).catch(() => {});
    }

    function openRawUserscriptUrl() {
      if (!installUrl) return;
      try {
        const raw = new URL(installUrl);
        raw.searchParams.set('mearl_raw', '1');
        window.open(raw.toString(), '_blank', 'noopener');
      } catch {
        // ignore invalid URL
      }
    }

    async function confirmInstallUrl() {
      if (!installPreview || !installPreview.valid) return;
      setInstallingUrl(true);
      try {
        await bridge.invoke('install-url', {
          url: installPreview.url,
          code: installPreview.code,
          approvePermissions: true,
          existingId: installPreview.existingScript?.id,
          existingRevision: installPreview.existingScript?.revision,
        });
        toast(t('installDone'));
        dismissInstallUrl();
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setInstallingUrl(false);
      }
    }

    async function openScript(id) {
      setIsNewDraft(false);
      setSelectedId(id);
      try {
        const { script } = await bridge.invoke('get', { id, includeCode: true });
        setDraftCode(script.code || '');
        setDraftRev(script.revision);
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    function startNewScript() {
      setIsNewDraft(true);
      setSelectedId('__new__');
      const hostMatch = activeTabInfo?.url
        ? `${new URL(activeTabInfo.url).origin}/*`
        : 'https://example.com/*';
      setDraftCode(TEMPLATE.replace('https://example.com/*', hostMatch));
      setDraftRev(null);
    }

    async function saveDraft() {
      setBusy(true);
      try {
        if (isNewDraft) {
          const res = await bridge.invoke('create', { code: draftCode, enabled: true });
          if (res.success === false) {
            const msg =
              res.validation?.syntaxErrors?.[0]?.message ||
              res.validation?.metadataWarnings?.join('; ') ||
              t('validateErr');
            toast(`${t('validateErr')}: ${msg}`, 'error');
            return;
          }
          setIsNewDraft(false);
          setSelectedId(res.script.id);
          setDraftRev(res.script.revision);
          toast(t('savedMsg'), 'success');
        } else {
          const res = await bridge.invoke('update', {
            id: selectedId,
            revision: draftRev,
            code: draftCode,
          });
          if (res.success === false) {
            const msg =
              res.validation?.syntaxErrors?.[0]?.message ||
              res.validation?.metadataWarnings?.join('; ') ||
              t('validateErr');
            toast(`${t('validateErr')}: ${msg}`, 'error');
            return;
          }
          setDraftRev(res.script.revision);
          toast(t('savedMsg'), 'success');
        }
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setBusy(false);
      }
    }

    async function toggleScript(script, event) {
      event.stopPropagation();
      try {
        await bridge.invoke('update', {
          id: script.id,
          revision: script.revision,
          enabled: !script.enabled,
        });
        await refreshAll();
        if (selectedId === script.id) setDraftRev(r => (r ? r + 1 : r));
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    async function toggleGlobal() {
      try {
        const res = await bridge.invoke('global-toggle', { enabled: !globalEnabled });
        setGlobalEnabled(res.globalEnabled);
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    async function approvePermissions(script, approve) {
      try {
        const req = script.requiredPermissions || {
          mainWorld: false,
          sensitiveGrants: [],
          connectHosts: [],
        };
        const res = await bridge.invoke('permissions-update', {
          id: script.id,
          mainWorld: approve ? req.mainWorld : false,
          sensitiveGrants: approve ? req.sensitiveGrants : [],
          connectHosts: approve ? req.connectHosts : [],
        });
        setDraftRev(res.script.revision);
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    async function runOnActiveTab(scriptId) {
      if (!activeTabInfo) return;
      setBusy(true);
      try {
        const res = await bridge.invoke('run', { id: scriptId, tabId: activeTabInfo.id });
        toast(res.success ? t('ranOk') : res.error || t('validateErr'), res.success ? 'success' : 'error');
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setBusy(false);
      }
    }

    async function triggerMenu(commandId) {
      if (!activeTabInfo) return;
      try {
        await bridge.invoke('run', { tabId: activeTabInfo.id, menuCommandId: commandId });
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    async function moveToTrash(script) {
      try {
        await bridge.invoke('delete', { id: script.id, revision: script.revision });
        setSelectedId(null);
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      }
    }

    async function handleImportFile(event) {
      const file = event.target.files?.[0];
      event.target.value = '';
      if (!file) return;
      setBusy(true);
      try {
        const buf = new Uint8Array(await file.arrayBuffer());
        const { transferId } = await bridge.invoke('import-begin', { bytes: buf.length });
        const chunkSize = 144 * 1024;
        for (let offset = 0; offset < buf.length; offset += chunkSize) {
          const part = buf.subarray(offset, offset + chunkSize);
          let binary = '';
          for (let i = 0; i < part.length; i += 8192) {
            binary += String.fromCharCode(...part.subarray(i, i + 8192));
          }
          await bridge.invoke('import-chunk', {
            transferId,
            data: btoa(binary),
            done: offset + chunkSize >= buf.length,
          });
        }
        toast(t('savedMsg'), 'success');
        await refreshAll();
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setBusy(false);
      }
    }

    async function handleExport() {
      setBusy(true);
      try {
        const meta = await bridge.invoke('export-begin', { withStorage: true });
        const parts = [];
        for (let i = 0; i < meta.chunks; i++) {
          const chunk = await bridge.invoke('export-chunk', { transferId: meta.transferId, index: i });
          parts.push(Uint8Array.from(atob(chunk.data), c => c.charCodeAt(0)));
        }
        const blob = new Blob(parts, { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `agent-monkey-backup-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (error) {
        if (!error?.handledByHost) toast(error?.message ?? error, 'error');
      } finally {
        setBusy(false);
      }
    }

    const activeScripts = scripts.filter(s => !s.deletedAt);
    const deletedScripts = scripts.filter(s => Boolean(s.deletedAt));
    const matchedIds = new Set(
      (pageStatus?.scripts || []).filter(s => s.matched).map(s => s.id),
    );
    const filteredScripts = (
      tab === 'current'
        ? activeScripts.filter(s => matchedIds.has(s.id))
        : tab === 'trash'
          ? deletedScripts
          : activeScripts
    ).filter(item => {
      if (!query.trim()) return true;
      const q = query.trim().toLowerCase();
      return (
        item.name.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        (item.matches || []).some(m => m.toLowerCase().includes(q))
      );
    });

    const selectedScript = activeScripts.find(s => s.id === selectedId) || null;

    function renderEmpty(titleKey, descKey, showActions = false) {
      return html`
        <div class="empty-state">
          <div class="empty-icon"><${Icon} name="code" cls="icon-lg" /></div>
          <div class="empty-title">${t(titleKey)}</div>
          <div class="empty-desc">${t(descKey)}</div>
          ${showActions && html`
            <div class="empty-actions">
              <button class="btn primary sm" onClick=${startNewScript}>
                <${Icon} name="plus" cls="icon-sm" />
                ${t('newScript')}
              </button>
              <label class="btn sm">
                <${Icon} name="upload" cls="icon-sm" />
                ${t('importBtn')}
                <input type="file" accept=".user.js,.js,.json" style="display:none" onChange=${handleImportFile} />
              </label>
            </div>
          `}
        </div>
      `;
    }

    return html`
      <div class="app">
        <div class="topbar">
          <div class="tabs">
            <button class=${`tab-btn ${tab === 'current' ? 'active' : ''}`} onClick=${() => setTab('current')}>
              ${t('tabCurrent')}
              ${matchedIds.size > 0 && html`<span class="tab-count">${matchedIds.size}</span>`}
            </button>
            <button class=${`tab-btn ${tab === 'all' ? 'active' : ''}`} onClick=${() => setTab('all')}>
              ${t('tabAll')}
              ${activeScripts.length > 0 && html`<span class="tab-count">${activeScripts.length}</span>`}
            </button>
            <button class=${`tab-btn ${tab === 'trash' ? 'active' : ''}`} onClick=${() => setTab('trash')}>
              ${t('tabTrash')}
              ${deletedScripts.length > 0 && html`<span class="tab-count">${deletedScripts.length}</span>`}
            </button>
            <button class=${`tab-btn ${tab === 'logs' ? 'active' : ''}`} onClick=${() => setTab('logs')}>
              ${t('tabLogs')}
            </button>
          </div>
          <div class="toolbar-actions">
            <button class="toggle-pill" onClick=${toggleGlobal} role="switch" aria-checked=${globalEnabled}>
              <span>${t('globalLabel')}</span>
              <span class=${`toggle-track ${globalEnabled ? 'on' : ''}`}>
                <span class="toggle-thumb"></span>
              </span>
            </button>
            <button class="btn primary sm" onClick=${startNewScript}>
              <${Icon} name="plus" cls="icon-sm" />
              ${t('newShort')}
            </button>
            <div class="menu-anchor" onClick=${e => e.stopPropagation()}>
              <button
                class="icon-btn sm"
                title=${t('moreTitle')}
                aria-label=${t('moreTitle')}
                aria-expanded=${moreOpen}
                onClick=${() => setMoreOpen(v => !v)}
              >
                <${Icon} name="more" />
              </button>
              ${moreOpen && html`
                <div class="dropdown-menu" role="menu">
                  <label class="menu-item" role="menuitem">
                    <${Icon} name="upload" cls="icon-sm" />
                    <span>${t('importMenu')}</span>
                    <input
                      type="file"
                      accept=".user.js,.js,.json"
                      style="display:none"
                      onChange=${e => { setMoreOpen(false); void handleImportFile(e); }}
                    />
                  </label>
                  <button
                    class="menu-item"
                    role="menuitem"
                    disabled=${busy || activeScripts.length === 0}
                    onClick=${() => { setMoreOpen(false); void handleExport(); }}
                  >
                    <${Icon} name="download" cls="icon-sm" />
                    <span>${t('exportMenu')}</span>
                  </button>
                  ${deletedScripts.length > 0 && html`
                    <div class="menu-divider"></div>
                    <button
                      class="menu-item danger"
                      role="menuitem"
                      disabled=${busy}
                      onClick=${async () => {
                        setMoreOpen(false);
                        await bridge.invoke('empty-trash', {});
                        await refreshAll();
                      }}
                    >
                      <${Icon} name="trash" cls="icon-sm" />
                      <span>${t('emptyTrashBtn')}</span>
                    </button>
                  `}
                </div>
              `}
            </div>
          </div>
        </div>

        ${installUrl && html`
          <div class="section-box" style="margin-bottom: 12px; border-color: rgba(59, 130, 246, 0.35);">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;">
              <div class="section-title" style="margin:0;">
                ${installPreview?.existingScript ? t('installUpdateTitle') : t('installTitle')}
              </div>
              <div class="toolbar-actions">
                <button class="btn sm" onClick=${openRawUserscriptUrl}>${t('installViewRaw')}</button>
                <button class="btn sm" onClick=${dismissInstallUrl}>${t('installCancel')}</button>
              </div>
            </div>
            <div class="card-desc" style="word-break:break-all;margin-bottom:8px;">
              ${t('installSource')}: ${installUrl}
            </div>
            ${installLoading && html`<div class="card-desc">${t('installLoading')}</div>`}
            ${installError && html`<div class="badge warn" style="display:block;padding:8px;">${installError}</div>`}
            ${installPreview && html`
              <div style="display:flex;flex-direction:column;gap:8px;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                  <strong>${installPreview.metadata?.name || 'Untitled'}</strong>
                  <span class="badge">v${installPreview.metadata?.version || '0.1.0'}</span>
                  ${installPreview.metadata?.author && html`<span class="card-desc">${installPreview.metadata.author}</span>`}
                  ${installPreview.existingScript && html`
                    <span class="badge">v${installPreview.existingScript.version} → v${installPreview.metadata?.version || '0.1.0'}</span>
                  `}
                </div>
                ${installPreview.metadata?.description && html`
                  <div class="card-desc">${installPreview.metadata.description}</div>
                `}
                ${(installPreview.metadata?.matches || []).length > 0 && html`
                  <div class="card-desc">
                    ${t('installMatches')}: ${(installPreview.metadata.matches || []).join(', ')}
                  </div>
                `}
                ${(installPreview.requiredPermissions?.mainWorld ||
                  (installPreview.requiredPermissions?.sensitiveGrants || []).length > 0 ||
                  (installPreview.requiredPermissions?.connectHosts || []).length > 0) && html`
                  <div style="display:flex;flex-direction:column;gap:6px;">
                    <div class="card-desc" style="color:#f59e0b;">${t('installPermsWarn')}</div>
                    <div class="toolbar-actions" style="flex-wrap:wrap;">
                      ${installPreview.requiredPermissions.mainWorld && html`<span class="badge warn">mainWorld: MAIN</span>`}
                      ${(installPreview.requiredPermissions.sensitiveGrants || []).map(g => html`<span class="badge warn">grant: ${g}</span>`)}
                      ${(installPreview.requiredPermissions.connectHosts || []).map(h => html`<span class="badge warn">connect: ${h}</span>`)}
                    </div>
                  </div>
                `}
                ${!installPreview.valid && html`
                  <div class="badge warn" style="display:block;padding:8px;">
                    ${t('validateErr')}: ${(installPreview.syntaxErrors || []).map(e => e.message).join('; ')}
                  </div>
                `}
                <details>
                  <summary class="card-desc" style="cursor:pointer;">${t('installViewCode')}</summary>
                  <textarea class="code-area" style="min-height:180px;margin-top:6px;" readonly value=${installPreview.code || ''}></textarea>
                </details>
                <div class="toolbar-actions">
                  <button
                    class="btn primary sm"
                    disabled=${installingUrl || !installPreview.valid}
                    onClick=${confirmInstallUrl}
                  >
                    ${installingUrl
                      ? t('installInstalling')
                      : (installPreview.requiredPermissions?.mainWorld ||
                          (installPreview.requiredPermissions?.sensitiveGrants || []).length > 0 ||
                          (installPreview.requiredPermissions?.connectHosts || []).length > 0)
                        ? t('installApproveConfirm')
                        : t('installConfirm')}
                  </button>
                </div>
              </div>
            `}
          </div>
        `}

        ${tab === 'logs'
          ? html`
              <div class="list-pane">
                ${logs.length === 0
                  ? renderEmpty('emptyLogsTitle', 'emptyLogsDesc', false)
                  : [...logs].reverse().map(
                      log => html`
                        <div class=${`log-row ${log.level === 'error' ? 'error' : ''}`}>
                          [${new Date(log.timestamp).toLocaleTimeString()}] [${log.scriptId || 'system'}/${log.source}]
                          ${log.message}
                          ${log.error?.line ? ` (line ${log.error.line})` : ''}
                        </div>
                      `,
                    )}
              </div>
            `
          : html`
              <div class=${`workspace ${selectedId ? 'has-editor' : ''}`}>
                <div class="list-col">
                  <div class="search-row">
                    <div class="search-box">
                      <${Icon} name="search" cls="icon-sm" />
                      <input
                        class="search-input"
                        value=${query}
                        onInput=${e => setQuery(e.target.value)}
                        placeholder=${t('searchPlaceholder')}
                      />
                    </div>
                    <button class="icon-btn" title=${t('refreshTitle')} onClick=${refreshAll} disabled=${refreshing}>
                      <${Icon} name="refresh" cls=${`icon ${refreshing ? 'spin' : ''}`} />
                    </button>
                  </div>
                  <div class="list-pane">
                  ${tab === 'current' && pageStatus?.menuCommands?.length > 0 && html`
                    <div class="section-box">
                      <div class="section-title">${t('menuTitle')}</div>
                      <div class="toolbar-actions" style="flex-wrap:wrap">
                        ${pageStatus.menuCommands.map(
                          cmd => html`
                            <button class="btn sm" onClick=${() => triggerMenu(cmd.id)}>
                              ${cmd.caption}
                            </button>
                          `,
                        )}
                      </div>
                    </div>
                  `}

                  ${!loaded
                    ? html`
                        <div class="skeleton-list" aria-busy="true">
                          <div class="skeleton-card"></div>
                          <div class="skeleton-card"></div>
                        </div>
                      `
                    : filteredScripts.length === 0
                      ? tab === 'current'
                        ? renderEmpty('emptyCurrentTitle', 'emptyCurrentDesc', true)
                        : tab === 'trash'
                          ? renderEmpty('emptyTrashTitle', 'emptyTrashDesc', false)
                          : renderEmpty('emptyTitle', 'emptyDesc', true)
                      : filteredScripts.map(
                        script => html`
                          <div
                            class=${`card ${selectedId === script.id ? 'selected' : ''}`}
                            onClick=${() => tab !== 'trash' && openScript(script.id)}
                          >
                            <div class="card-head">
                              <div class="card-title-row">
                                <span class="card-title">${script.name}</span>
                                <span class="badge">v${script.version}</span>
                                ${script.hasPendingPermissions && html`<span class="badge warn">${t('pendingPerm')}</span>`}
                              </div>
                              <div class="toolbar-actions">
                                ${tab === 'trash'
                                  ? html`
                                      <button class="btn sm" onClick=${async e => { e.stopPropagation(); await bridge.invoke('restore', { id: script.id }); await refreshAll(); }}>
                                        ${t('restore')}
                                      </button>
                                      <button class="btn danger sm" onClick=${async e => { e.stopPropagation(); await bridge.invoke('purge', { id: script.id }); await refreshAll(); }}>
                                        ${t('purge')}
                                      </button>
                                    `
                                  : html`
                                      <button
                                        class="toggle-pill"
                                        style="background:transparent;padding:0"
                                        role="switch"
                                        aria-checked=${script.enabled}
                                        onClick=${e => toggleScript(script, e)}
                                      >
                                        <span class=${`toggle-track ${script.enabled ? 'on' : ''}`}>
                                          <span class="toggle-thumb"></span>
                                        </span>
                                      </button>
                                    `}
                              </div>
                            </div>
                            <div class="card-desc">${script.description || (script.matches || []).join(', ')}</div>
                          </div>
                        `,
                      )}
                  </div>
                </div>

                ${selectedId && html`
                  <div class="editor-pane">
                    <div class="card-head">
                      <button class="btn ghost sm" onClick=${() => setSelectedId(null)}>
                        <${Icon} name="back" cls="icon-sm" />
                        ${t('back')}
                      </button>
                      <div class="toolbar-actions">
                        ${!isNewDraft && activeTabInfo && html`
                          <button class="btn sm" disabled=${busy} onClick=${() => runOnActiveTab(selectedId)}>
                            <${Icon} name="play" cls="icon-sm" />
                            ${t('runNow')}
                          </button>
                        `}
                        ${!isNewDraft && selectedScript && html`
                          <button class="icon-btn sm" style="color:var(--danger)" title=${t('delete')} disabled=${busy} onClick=${() => moveToTrash(selectedScript)}>
                            <${Icon} name="trash" />
                          </button>
                        `}
                        <button class="btn primary sm" disabled=${busy} onClick=${saveDraft}>
                          ${busy ? t('saving') : t('save')}
                        </button>
                      </div>
                    </div>

                    <textarea
                      class="code-area"
                      value=${draftCode}
                      onInput=${e => setDraftCode(e.target.value)}
                      spellcheck="false"
                    ></textarea>

                    ${selectedScript && (() => {
                      const hasPending = selectedScript.pendingPermissions.length > 0;
                      const hasApproved = Boolean(
                        selectedScript.approvedPermissions?.mainWorld ||
                        selectedScript.approvedPermissions?.sensitiveGrants?.length > 0 ||
                        selectedScript.approvedPermissions?.connectHosts?.length > 0,
                      );
                      return html`
                        <div class="section-box perm-box">
                          <div class="section-body">
                            <div class="section-title">${t('permissionsTitle')}</div>
                            ${!hasPending
                              ? html`<div class="card-desc">${t('noPending')}</div>`
                              : html`
                                  <div class="toolbar-actions" style="flex-wrap:wrap">
                                    ${selectedScript.pendingPermissions.map(
                                      p => html`<span class="badge warn">${p.type}: ${p.value}</span>`,
                                    )}
                                  </div>
                                `}
                          </div>
                          ${(hasPending || hasApproved) && html`
                            <div class="toolbar-actions" style="flex-wrap:wrap">
                              ${hasPending && html`
                                <button class="btn primary sm" onClick=${() => approvePermissions(selectedScript, true)}>
                                  ${t('approveAll')}
                                </button>
                              `}
                              ${hasApproved && html`
                                <button class="btn danger sm" onClick=${() => approvePermissions(selectedScript, false)}>
                                  ${t('revokeAll')}
                                </button>
                              `}
                            </div>
                          `}
                        </div>
                      `;
                    })()}
                  </div>
                `}
              </div>
            `}
      </div>
    `;
  }

  render(html`<${App} />`, document.getElementById('app'));
})();
