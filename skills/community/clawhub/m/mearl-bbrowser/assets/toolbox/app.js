(async () => {
  const bridge = window.mearl;
  const context = await bridge.ready();
  const { html, render, useState, useEffect, useMemo, useRef, h } = bridge.ui;

  const MAX_RAW_CHARS = 120000;
  const MAX_TREE_DEPTH = 12;
  const MAX_TREE_STRING = 480;
  const TREE_PAGE_SIZE = 50;
  const NARROW_BREAKPOINT = 560;

  const messages = {
    zh: {
      search: '搜索适配器…',
      clear: '清空搜索',
      install: '安装社区库',
      update: '更新社区库',
      empty: '尚无站点适配器，安装社区库后即可浏览和执行。',
      none: '没有匹配的适配器',
      chooseTitle: '选择左侧适配器开始试用',
      chooseHint: '自动使用当前浏览器登录态执行，支持参数填写、CLI 命令复制与结构化结果查看。',
      community: '社区',
      local: '本地',
      back: '返回列表',
      noArgs: '无需额外参数，直接点击「执行」即可。',
      execute: '执行',
      running: '执行中…',
      runShortcut: '执行（Ctrl/⌘ + Enter）',
      reset: '重置参数',
      copy: '复制命令',
      copyResult: '复制 JSON',
      copied: '命令已复制',
      copiedResult: '结果已复制',
      result: '执行结果',
      resultIdle: '尚未执行',
      resultSuccess: '成功',
      resultCollapse: '收起结果',
      resultExpand: '展开结果',
      resultEmptyTitle: '填写参数并点击「执行」',
      resultEmptyHint: '执行结果会直接展示在这里，支持树形浏览与原始 JSON 复制。',
      viewTree: '树形',
      viewRaw: '原文',
      truncated: n => `…（预览已省略 ${n} 个字符，点击复制按钮可获取完整内容）`,
      treeItems: n => `${n} 项`,
      treeKeys: n => `${n} 个字段`,
      treeShowMore: n => `展开更多（剩余 ${n}）`,
      busy: '加载中…',
      loaded: '社区库已就绪',
      failed: '操作失败',
      note: '使用当前浏览器登录态执行，请先确认操作说明',
      scope: '社区库按整库安装和更新',
      readOnly: '只读',
      write: '可能写数据',
      adaptersCount: n => `${n} 个适配器`,
    },
    en: {
      search: 'Filter adapters…',
      clear: 'Clear search',
      install: 'Install community library',
      update: 'Update library',
      empty: 'No adapters yet. Install the community library to browse and run them.',
      none: 'No matching adapters',
      chooseTitle: 'Pick an adapter to get started',
      chooseHint: 'Runs with your current browser login, with CLI command copy and structured JSON inspection.',
      community: 'Community',
      local: 'Local',
      back: 'Back to list',
      noArgs: 'No extra arguments required. Click Execute to run.',
      execute: 'Execute',
      running: 'Running…',
      runShortcut: 'Execute (Ctrl/⌘ + Enter)',
      reset: 'Reset arguments',
      copy: 'Copy command',
      copyResult: 'Copy JSON',
      copied: 'Command copied',
      copiedResult: 'Result copied',
      result: 'Output',
      resultIdle: 'Not run yet',
      resultSuccess: 'Success',
      resultCollapse: 'Collapse result',
      resultExpand: 'Expand result',
      resultEmptyTitle: 'Fill in arguments and click Execute',
      resultEmptyHint: 'Results appear here with an interactive JSON tree and raw view.',
      viewTree: 'Tree',
      viewRaw: 'Raw',
      truncated: n => `… (${n} chars omitted in preview; Copy copies full output)`,
      treeItems: n => `${n} items`,
      treeKeys: n => `${n} keys`,
      treeShowMore: n => `Show more (${n} remaining)`,
      busy: 'Loading…',
      loaded: 'Community library is ready',
      failed: 'Operation failed',
      note: 'Runs with your browser’s current login; review the description first',
      scope: 'The community library is installed and updated as a whole',
      readOnly: 'Read-only',
      write: 'May write',
      adaptersCount: n => `${n} adapters`,
    },
  };

  function Icon({ name, className = 'icon' }) {
    const nodes = window.bbrowserIcons?.[name];
    if (!nodes) return null;
    return h(
      'svg',
      {
        class: className,
        viewBox: '0 0 24 24',
        fill: 'none',
        stroke: 'currentColor',
        'stroke-width': 1.9,
        'stroke-linecap': 'round',
        'stroke-linejoin': 'round',
        'aria-hidden': 'true',
      },
      nodes.map(([tag, attrs]) => h(tag, attrs)),
    );
  }

  function JsonNode({ name, value, depth = 0, dict }) {
    const isArray = Array.isArray(value);
    const isObj = value !== null && typeof value === 'object';
    const size = isObj ? (isArray ? value.length : Object.keys(value).length) : 0;
    const [open, setOpen] = useState(depth === 0 || (depth === 1 && size <= 20));
    const [limit, setLimit] = useState(TREE_PAGE_SIZE);

    if (!isObj) {
      let cls = 'jt-null';
      let display = 'null';
      if (typeof value === 'string') {
        cls = 'jt-string';
        const preview = value.length > MAX_TREE_STRING ? `${value.slice(0, MAX_TREE_STRING)}…` : value;
        display = JSON.stringify(preview);
      } else if (typeof value === 'number') {
        cls = 'jt-number';
        display = String(value);
      } else if (typeof value === 'boolean') {
        cls = 'jt-boolean';
        display = String(value);
      } else if (value === undefined) {
        display = 'undefined';
      }
      return html`<div class="jt-node">
        <span class="jt-row">
          ${name !== undefined && html`<span class="jt-key">${name}</span><span class="jt-colon">:</span>`}
          <span class=${cls}>${display}</span>
        </span>
      </div>`;
    }

    const openBrace = isArray ? '[' : '{';
    const closeBrace = isArray ? ']' : '}';

    if (size === 0 || depth >= MAX_TREE_DEPTH) {
      return html`<div class="jt-node">
        <span class="jt-row">
          ${name !== undefined && html`<span class="jt-key">${name}</span><span class="jt-colon">:</span>`}
          <span class="jt-brace">${openBrace}</span>
          ${size > 0 && html`<span class="jt-summary">${isArray ? dict.treeItems(size) : dict.treeKeys(size)}</span>`}
          <span class="jt-brace">${closeBrace}</span>
        </span>
      </div>`;
    }

    const visibleEntries = open
      ? isArray
        ? value.slice(0, limit).map((item, idx) => [String(idx), item])
        : Object.entries(value).slice(0, limit)
      : [];
    const remaining = size - visibleEntries.length;

    return html`<div class="jt-node">
      <button type="button" class="jt-row" aria-expanded=${open} onClick=${() => setOpen(v => !v)}>
        <span class=${`jt-caret ${open ? 'open' : ''}`}><${Icon} name="chevronRight" className="icon-sm" /></span>
        ${name !== undefined && html`<span class="jt-key">${name}</span><span class="jt-colon">:</span>`}
        <span class="jt-brace">${openBrace}</span>
        ${!open && html`<span class="jt-summary">${isArray ? dict.treeItems(size) : dict.treeKeys(size)}</span><span class="jt-brace">${closeBrace}</span>`}
      </button>
      ${open && html`<div class="jt-children">
        ${visibleEntries.map(([k, v]) => html`<${JsonNode} key=${k} name=${k} value=${v} depth=${depth + 1} dict=${dict} />`)}
        ${remaining > 0 && html`<button type="button" class="jt-more" onClick=${() => setLimit(current => current + TREE_PAGE_SIZE)}>
          ${dict.treeShowMore(remaining)}
        </button>`}
        <span class="jt-brace">${closeBrace}</span>
      </div>`}
    </div>`;
  }

  function App() {
    const [locale, setLocale] = useState(context.locale);
    const [catalog, setCatalog] = useState({ adapters: [], installed: false });
    const [initialized, setInitialized] = useState(false);
    const [showLoading, setShowLoading] = useState(false);
    const [query, setQuery] = useState('');
    const [selectedFile, setSelectedFile] = useState(null);
    const [draftsByFile, setDraftsByFile] = useState({});
    const [resultsByFile, setResultsByFile] = useState({});
    const [resultExpanded, setResultExpanded] = useState(false);
    const [resultView, setResultView] = useState('tree');
    const [commandExpanded, setCommandExpanded] = useState(false);
    const [expandedGroups, setExpandedGroups] = useState({});
    const [copiedKind, setCopiedKind] = useState('');
    const [busy, setBusy] = useState('');

    const locked = useRef(false);
    const mounted = useRef(true);
    const copiedTimer = useRef(null);
    const resultsRef = useRef(resultsByFile);
    resultsRef.current = resultsByFile;

    const isZh = String(locale).startsWith('zh');
    const dict = messages[isZh ? 'zh' : 'en'];
    const t = key => dict[key];

    const toast = (message, type = 'success') => bridge.invoke('host.toast', { message, type });

    const clearCopied = () => {
      if (copiedTimer.current !== null) {
        clearTimeout(copiedTimer.current);
        copiedTimer.current = null;
      }
      setCopiedKind('');
    };

    const flashCopied = kind => {
      if (copiedTimer.current !== null) clearTimeout(copiedTimer.current);
      setCopiedKind(kind);
      copiedTimer.current = setTimeout(() => {
        if (mounted.current) setCopiedKind('');
        copiedTimer.current = null;
      }, 1800);
    };

    const act = async (action, work) => {
      if (locked.current) return;
      locked.current = true;
      setBusy(action);
      try {
        await work();
      } catch (error) {
        if (!error.handledByHost) await toast(error.message || t('failed'), 'error');
      } finally {
        locked.current = false;
        if (mounted.current) setBusy('');
      }
    };

    const loadCatalog = async () => {
      const next = await bridge.invoke('catalog', {});
      if (!mounted.current) return;
      setCatalog(next);
      setSelectedFile(current => {
        if (current && next.adapters.some(item => item.file === current)) return current;
        const fallback =
          next.adapters.length > 0 && window.innerWidth > NARROW_BREAKPOINT
            ? next.adapters[0].file
            : null;
        if (fallback !== current) {
          setCommandExpanded(false);
          clearCopied();
          setResultExpanded(Boolean(fallback && resultsRef.current[fallback]));
        }
        return fallback;
      });
    };

    useEffect(() => {
      if (initialized) {
        setShowLoading(false);
        return;
      }
      const timer = setTimeout(() => {
        if (mounted.current) setShowLoading(true);
      }, 300);
      return () => clearTimeout(timer);
    }, [initialized]);

    useEffect(() => {
      mounted.current = true;
      act('load', loadCatalog).finally(() => {
        if (mounted.current) setInitialized(true);
      });
      const off = bridge.onContextChange(next => setLocale(next.locale));
      return () => {
        mounted.current = false;
        if (copiedTimer.current !== null) clearTimeout(copiedTimer.current);
        off();
      };
    }, []);

    const selected = useMemo(
      () => catalog.adapters.find(item => item.file === selectedFile) ?? null,
      [catalog.adapters, selectedFile],
    );

    const values = useMemo(
      () => (selected ? draftsByFile[selected.file] ?? {} : {}),
      [selected, draftsByFile],
    );

    const execution = selected ? resultsByFile[selected.file] ?? null : null;

    const groups = useMemo(() => {
      const q = query.trim().toLowerCase();
      const map = new Map();
      for (const adapter of catalog.adapters) {
        if (q && !`${adapter.name} ${adapter.description} ${adapter.domain}`.toLowerCase().includes(q)) {
          continue;
        }
        const group = adapter.name.includes('/') ? adapter.name.split('/')[0] : (adapter.domain || adapter.name);
        if (!map.has(group)) map.set(group, []);
        map.get(group).push(adapter);
      }
      return [...map].sort((a, b) => a[0].localeCompare(b[0]));
    }, [catalog.adapters, query]);

    const defaultCollapseGroups = groups.length > 8;
    const isGroupOpen = (group, adapters) => {
      if (query.trim()) return true;
      if (Object.hasOwn(expandedGroups, group)) return expandedGroups[group];
      if (!defaultCollapseGroups) return true;
      return Boolean(selected && adapters.some(item => item.file === selected.file));
    };
    const toggleGroup = (group, currentlyOpen) => {
      setExpandedGroups(prev => ({ ...prev, [group]: !currentlyOpen }));
    };

    const command = useMemo(
      () => (selected ? window.bbrowserCommand(selected, values) : null),
      [selected, values],
    );

    const argEntries = selected ? Object.entries(selected.args) : [];
    const hasFilledArgs = argEntries.some(([key]) => Boolean(values[key]));
    const invalid =
      Boolean(selected) &&
      argEntries.some(([key, definition]) => definition?.required && !values[key]);

    const choose = adapter => {
      setSelectedFile(adapter.file);
      setCommandExpanded(false);
      clearCopied();
      setResultExpanded(Boolean(resultsByFile[adapter.file]));
    };

    const setFieldValue = (key, value) => {
      if (!selected) return;
      setDraftsByFile(previous => ({
        ...previous,
        [selected.file]: { ...(previous[selected.file] ?? {}), [key]: value },
      }));
    };

    const resetDraft = () => {
      if (!selected) return;
      setDraftsByFile(previous => {
        const next = { ...previous };
        delete next[selected.file];
        return next;
      });
    };

    const copyText = async (text, kind, toastMsg) => {
      try {
        await bridge.invoke('host.clipboard.writeText', { text });
        if (!mounted.current) return;
        flashCopied(kind);
        await toast(toastMsg);
      } catch (error) {
        if (!error.handledByHost) await toast(error.message || t('failed'), 'error');
      }
    };

    const execute = () => {
      if (!selected || !command || invalid) return;
      const targetFile = selected.file;
      const targetCommand = command.text;
      const targetInput = command.input;
      return act('execute', async () => {
        const startedAt = Date.now();
        const data = await bridge.invoke('execute', targetInput);
        if (data?.success === false) throw new Error(data.error?.message || t('failed'));
        const payload =
          data && typeof data === 'object' && Object.hasOwn(data, 'result') ? data.result : data;
        if (!mounted.current) return;
        setResultsByFile(previous => ({
          ...previous,
          [targetFile]: {
            id: `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
            data: payload,
            command: targetCommand,
            durationMs: Math.max(1, Date.now() - startedAt),
          },
        }));
        setResultExpanded(true);
      });
    };

    const update = () =>
      act('update', async () => {
        const task = await bridge.invoke('host.task.start', {
          command: 'site',
          input: { tokens: ['update'] },
          executionTimeoutMs: 300000,
        });
        await bridge.waitTask(task.taskId, { timeoutMs: 310000 });
        await loadCatalog();
        await toast(t('loaded'));
      });

    const handleFieldKeyDown = event => {
      if (event.isComposing) return;
      if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
        event.preventDefault();
        execute();
      }
    };

    const rawText = useMemo(() => {
      if (!execution) return '';
      if (typeof execution.data === 'string') return execution.data;
      try {
        return JSON.stringify(execution.data, null, 2);
      } catch {
        return String(execution.data);
      }
    }, [execution]);

    const displayRawText = useMemo(() => {
      if (rawText.length <= MAX_RAW_CHARS) return rawText;
      return `${rawText.slice(0, MAX_RAW_CHARS)}\n${dict.truncated(rawText.length - MAX_RAW_CHARS)}`;
    }, [rawText, dict]);

    const isStructured = Boolean(execution && execution.data !== null && typeof execution.data === 'object');
    const effectiveView = isStructured ? resultView : 'raw';
    const isRunning = busy === 'execute';
    const countText = dict.adaptersCount(catalog.adapters.length);

    return html`<main class=${`shell ${selected ? 'has-selection' : ''}`}>
      <aside class="sidebar">
        <div class="sidebar-top">
          <div class="search-box">
            <span class="search-icon"><${Icon} name="search" className="icon-sm" /></span>
            <input
              aria-label=${t('search')}
              placeholder=${t('search')}
              value=${query}
              onInput=${event => setQuery(event.target.value)}
              onKeyDown=${event => {
                if (event.key === 'Escape' && query) {
                  event.stopPropagation();
                  setQuery('');
                }
              }}
            />
            ${query
              ? html`<button type="button" class="search-clear" title=${t('clear')} aria-label=${t('clear')} onClick=${() => setQuery('')}>
                  <${Icon} name="x" className="icon-sm" />
                </button>`
              : html`<span class="catalog-count" title=${countText} aria-label=${countText}>${catalog.adapters.length}</span>`}
          </div>
        </div>

        <nav class="list" aria-label=${t('search')}>
          ${groups.map(([group, adapters]) => {
            const open = isGroupOpen(group, adapters);
            return html`<section class="group-section" key=${group}>
              <button
                type="button"
                class="group"
                aria-expanded=${open}
                onClick=${() => toggleGroup(group, open)}
              >
                <span class="group-left">
                  <span class=${`group-caret ${open ? 'open' : ''}`}><${Icon} name="chevronRight" className="icon-sm" /></span>
                  <span class="group-name">${group}</span>
                </span>
                <span class="group-count">${adapters.length}</span>
              </button>
              ${open && html`<div class="group-items">
                ${adapters.map(adapter => {
                  const shortName = adapter.name.startsWith(`${group}/`)
                    ? adapter.name.slice(group.length + 1)
                    : adapter.name;
                  return html`<button
                    type="button"
                    key=${adapter.file}
                    class="adapter"
                    title=${adapter.description ? `${adapter.name} — ${adapter.description}` : adapter.name}
                    disabled=${Boolean(busy)}
                    aria-pressed=${selected?.file === adapter.file}
                    onClick=${() => choose(adapter)}
                  >
                    <span class="adapter-name">${shortName}</span>
                    ${adapter.source === 'local' && html`<span class="adapter-tag">${t('local')}</span>`}
                  </button>`;
                })}
              </div>`}
            </section>`;
          })}
          ${!groups.length &&
            (initialized
              ? html`<div class="empty">${t(catalog.adapters.length ? 'none' : 'empty')}</div>`
              : showLoading
                ? html`<div class="empty">${t('busy')}</div>`
                : null)}
        </nav>

        <div class="sidebar-footer">
          <button
            type="button"
            class=${`library-btn ${!initialized || catalog.installed ? '' : 'install'}`}
            title=${t('scope')}
            disabled=${!initialized || Boolean(busy)}
            aria-busy=${busy === 'update'}
            onClick=${update}
          >
            ${busy === 'update'
              ? html`<span class="spinner spinning" aria-hidden="true"></span>`
              : html`<${Icon} name=${catalog.installed ? 'refresh' : 'download'} className="icon-sm" />`}
            ${t(catalog.installed ? 'update' : 'install')}
          </button>
        </div>
      </aside>

      <section class="detail">
        ${selected
          ? html`
              <div class=${`form-pane ${resultExpanded ? 'expanded-below' : 'collapsed-below'}`}>
                <div class="heading">
                  <div class="heading-left">
                    <button
                      type="button"
                      class="icon-btn back-btn"
                      title=${t('back')}
                      aria-label=${t('back')}
                      disabled=${Boolean(busy)}
                      onClick=${() => setSelectedFile(null)}
                    >
                      <${Icon} name="arrowLeft" />
                    </button>
                    <h2 title=${selected.name}>${selected.name}</h2>
                    ${selected.source === 'local' && html`<span class="badge">${t('local')}</span>`}
                    ${selected.readOnly === true && html`<span class="badge badge-readonly">${t('readOnly')}</span>`}
                    ${selected.readOnly === false && html`<span class="badge badge-write">${t('write')}</span>`}
                  </div>

                  <div class="heading-actions">
                    ${hasFilledArgs && html`<button
                      type="button"
                      class="icon-btn"
                      title=${t('reset')}
                      aria-label=${t('reset')}
                      disabled=${Boolean(busy)}
                      onClick=${resetDraft}
                    >
                      <${Icon} name="rotateCcw" />
                    </button>`}
                    <button
                      type="button"
                      class="run-btn"
                      title=${t('runShortcut')}
                      disabled=${Boolean(busy) || invalid}
                      aria-busy=${isRunning}
                      onClick=${execute}
                    >
                      <span class=${`spinner ${isRunning ? 'spinning' : ''}`} aria-hidden="true"></span>
                      ${!isRunning && html`<${Icon} name="play" className="icon-sm" />`}
                      ${t('execute')}
                    </button>
                  </div>
                </div>

                ${(selected.description || t('note')) && html`<p class="desc" title=${t('note')}>${selected.description || t('note')}</p>`}

                ${argEntries.length > 0
                  ? html`<div class=${`fields ${argEntries.length > 1 ? 'two-col' : ''}`}>
                      ${argEntries.map(([key, definition]) => {
                        const isReq = Boolean(definition?.required);
                        const placeholder = String(
                          typeof definition === 'string' ? definition : definition?.description || key,
                        );
                        return html`<label class="field" key=${key}>
                          <span class="field-label">
                            <span class="field-label-name">${key}</span>
                            ${isReq && html`<span class="field-req" aria-hidden="true">*</span>`}
                          </span>
                          <textarea
                            rows="1"
                            disabled=${Boolean(busy)}
                            required=${isReq}
                            value=${values[key] ?? ''}
                            placeholder=${placeholder}
                            onKeyDown=${handleFieldKeyDown}
                            onInput=${event => setFieldValue(key, event.target.value)}
                          />
                        </label>`;
                      })}
                    </div>`
                  : html`<div class="fields"></div><p class="no-args">${t('noArgs')}</p>`}

                <div class=${`command-bar ${commandExpanded ? 'expanded' : ''}`}>
                  <span class="command-prompt" aria-hidden="true">$</span>
                  <code
                    role="button"
                    tabIndex="0"
                    aria-expanded=${commandExpanded}
                    title=${command.text}
                    class=${`command-code ${commandExpanded ? 'expanded' : ''}`}
                    onClick=${() => {
                      if (!window.getSelection()?.toString()) setCommandExpanded(v => !v);
                    }}
                    onKeyDown=${event => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault();
                        setCommandExpanded(v => !v);
                      }
                    }}
                  >
                    ${command.text}
                  </code>
                  <button
                    type="button"
                    class=${`icon-btn command-copy ${copiedKind === 'command' ? 'copied' : ''}`}
                    title=${copiedKind === 'command' ? t('copied') : t('copy')}
                    aria-label=${t('copy')}
                    onClick=${() => copyText(command.text, 'command', t('copied'))}
                  >
                    ${copiedKind === 'command'
                      ? html`<${Icon} name="check" className="icon-sm" />`
                      : html`<${Icon} name="copy" className="icon-sm" />`}
                  </button>
                </div>
              </div>

              <div class=${`result-drawer ${resultExpanded ? 'expanded' : 'collapsed'}`}>
                <div class="result-bar">
                  <button
                    type="button"
                    class="result-toggle"
                    aria-expanded=${resultExpanded}
                    title=${t(resultExpanded ? 'resultCollapse' : 'resultExpand')}
                    onClick=${() => setResultExpanded(v => !v)}
                  >
                    ${isRunning
                      ? html`<span class="result-status running">
                          <span class="spinner spinning" aria-hidden="true"></span>
                          ${t('running')}
                        </span>`
                      : execution
                        ? html`<span class="result-status ok">
                            <${Icon} name="checkCircle" />
                            ${t('resultSuccess')}
                          </span>`
                        : html`<span class="result-status idle-title">
                            <${Icon} name="terminal" />
                            ${t('result')}
                          </span>
                          <span class="result-idle-hint">· ${t('resultIdle')}</span>`}
                    ${execution && html`<span class="result-meta">${execution.durationMs}ms</span>`}
                  </button>

                  <div class="result-tools">
                    ${resultExpanded && isStructured && html`<div class="segmented">
                      <button
                        type="button"
                        aria-pressed=${effectiveView === 'tree'}
                        onClick=${() => setResultView('tree')}
                      >
                        ${t('viewTree')}
                      </button>
                      <button
                        type="button"
                        aria-pressed=${effectiveView === 'raw'}
                        onClick=${() => setResultView('raw')}
                      >
                        ${t('viewRaw')}
                      </button>
                    </div>`}

                    ${execution && html`
                      <button
                        type="button"
                        class=${`icon-btn ${copiedKind === 'exec-command' ? 'copied' : ''}`}
                        title=${copiedKind === 'exec-command' ? t('copied') : t('copy')}
                        aria-label=${t('copy')}
                        onClick=${() => copyText(execution.command, 'exec-command', t('copied'))}
                      >
                        <${Icon} name=${copiedKind === 'exec-command' ? 'check' : 'terminal'} />
                      </button>
                      <button
                        type="button"
                        class=${`icon-btn ${copiedKind === 'result' ? 'copied' : ''}`}
                        title=${copiedKind === 'result' ? t('copiedResult') : t('copyResult')}
                        aria-label=${t('copyResult')}
                        onClick=${() => copyText(rawText, 'result', t('copiedResult'))}
                      >
                        <${Icon} name=${copiedKind === 'result' ? 'check' : 'copy'} />
                      </button>
                    `}

                    <button
                      type="button"
                      class="icon-btn"
                      aria-expanded=${resultExpanded}
                      aria-label=${t(resultExpanded ? 'resultCollapse' : 'resultExpand')}
                      title=${t(resultExpanded ? 'resultCollapse' : 'resultExpand')}
                      onClick=${() => setResultExpanded(v => !v)}
                    >
                      <${Icon} name=${resultExpanded ? 'chevronDown' : 'chevronUp'} />
                    </button>
                  </div>
                </div>

                ${resultExpanded && html`<div class=${`result-body ${isRunning && execution ? 'dimmed' : ''}`}>
                  ${!execution && !isRunning
                    ? html`<div class="detail-empty">
                        <${Icon} name="terminal" />
                        <div class="detail-empty-title">${t('resultEmptyTitle')}</div>
                        <p class="detail-empty-hint">${t('resultEmptyHint')}</p>
                      </div>`
                    : !execution
                      ? html`<div class="detail-empty">
                          <span class="spinner spinning" aria-hidden="true"></span>
                          <span>${t('running')}</span>
                        </div>`
                      : effectiveView === 'tree'
                        ? html`<div class="json-tree"><${JsonNode} key=${execution.id} value=${execution.data} dict=${dict} /></div>`
                        : html`<pre class="result-pre">${displayRawText}</pre>`}
                </div>`}
              </div>
            `
          : !initialized
            ? showLoading
              ? html`<div class="detail-empty">
                  <span class="spinner spinning" aria-hidden="true"></span>
                  <span>${t('busy')}</span>
                </div>`
              : null
            : html`<div class="detail-empty">
                <${Icon} name="terminal" />
                <div class="detail-empty-title">${t(catalog.adapters.length ? 'chooseTitle' : 'install')}</div>
                <p class="detail-empty-hint">${t(catalog.adapters.length ? 'chooseHint' : 'empty')}</p>
                ${!catalog.installed && !catalog.adapters.length && html`<button
                  type="button"
                  class="primary-cta"
                  disabled=${Boolean(busy)}
                  onClick=${update}
                >
                  <${Icon} name="download" className="icon-sm" />
                  ${t('install')}
                </button>`}
              </div>`}
      </section>
    </main>`;
  }

  render(html`<${App} />`, document.getElementById('app'));
})();
