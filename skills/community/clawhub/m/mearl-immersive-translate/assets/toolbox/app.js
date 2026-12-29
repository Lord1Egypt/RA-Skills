(async () => {
  const bridge = window.mearl;
  let context = await bridge.ready();
  const { html, render, useState, useEffect, useLayoutEffect, useRef, h } = bridge.ui;

  // Lucide monochrome icon nodes; see lucide.LICENSE.
  const ICONS = {
    globe: [
      ['circle', { cx: '12', cy: '12', r: '10' }],
      ['path', { d: 'M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20' }],
      ['path', { d: 'M2 12h20' }],
    ],
    languages: [
      ['path', { d: 'm5 8 6 6' }],
      ['path', { d: 'm4 14 6-6 2-3' }],
      ['path', { d: 'M2 5h12' }],
      ['path', { d: 'M7 2h1' }],
      ['path', { d: 'm22 22-5-10-5 10' }],
      ['path', { d: 'M14 18h6' }],
    ],
    rotateCcw: [
      ['path', { d: 'M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8' }],
      ['path', { d: 'M3 3v5h5' }],
    ],
    pin: [
      ['path', { d: 'M12 17v5' }],
      ['path', { d: 'M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z' }],
    ],
    chevronDown: [['path', { d: 'm6 9 6 6 6-6' }]],
    chevronRight: [['path', { d: 'm9 18 6-6-6-6' }]],
  };

  function Icon({ name, className = 'icon' }) {
    const nodes = ICONS[name];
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

  const dictionary = locale =>
    String(locale).startsWith('zh')
      ? {
          auto: '本站自动翻译',
          language: '翻译为',
          agent: '翻译 Agent',
          agentUnavailable: '未安装',
          model: '翻译模型',
          customModel: '自定义模型',
          effort: '思考级别',
          effortDefault: '跟随模型',
          effortNone: '不思考',
          effortMinimal: '极低',
          effortLow: '低（更快）',
          effortMedium: '中',
          effortHigh: '高',
          effortXhigh: '更高',
          effortMax: '最高',
          startPage: '翻译本页',
          stopPage: '停止翻译',
          start: '开启本站自动翻译',
          stop: '关闭本站并恢复原文',
          siteAuto: '本站自动',
          restart: '重新翻译当前页',
          restartShort: '重新翻译',
          apply: '应用并重译',
          defaultModel: '跟随本机配置',
          engine: '翻译引擎',
          autoEngine: '自动',
          agentEngine: 'Agent',
          autoHint: name => `当前屏快速显示译文，${name} 完成后自动替换，并预翻译下一屏。`,
          refining: name => `${name} 翻译中`,
          paused: '切回网页后继续',
          refined: name => `${name} 译文`,
          agentFallback: name => `${name} 暂不可用，继续使用浏览器译文。`,
          browserFallback: name => `浏览器内置暂不可用，继续使用 ${name}。`,
          browser: '浏览器内置',
          preparing: '正在准备本地翻译',
          downloading: '正在下载语言包',
          activation: '请在网页中点击一下',
          activationHint: '首次使用需要在网页中点击或按键，才能下载本地语言包。',
          browserUnavailable:
            '当前浏览器或网页不支持内置翻译，请使用受支持的桌面 Chrome 和安全网页，或选择本机 Agent。',
          languageUnknown: '无法识别原文语言，请选择本机 Agent。',
          emptyTranslation: '浏览器未返回译文，请重试。',
          modelsFailed: '模型列表暂不可用，可使用默认配置或自定义模型。',
          bilingual: '双语',
          original: '原文',
          translated: '译文',
          readingArea: '当前阅读区域',
          queued: '准备翻译',
          translating: '正在翻译',
          watching: '当前区域已完成',
          initializing: '等待页面就绪',
          empty: '暂无需要翻译的正文',
          limited: '已达到本页段落上限',
          error: '翻译中断',
          partial: '部分段落未译',
          failedParagraphs: '未译',
          idle: '尚未开始',
          idleHint: '点击「翻译本页」开始阅读，或开启本站自动翻译。',
          done: '已译',
          pending: '待译',
          cached: '缓存',
          detected: '页面已识别',
          deferred: '段随滚动翻译',
          paragraphs: '段',
          floating: '页面悬浮开关',
          limit: '上限',
          limitLabel: '本页最多翻译',
          retry: '重试失败段落',
          skipped: '段因长度或数量限制跳过',
          failed: '操作失败',
          noPage: '请在要翻译的普通网页上打开此工具。',
          loading: '读取页面状态',
        }
      : {
          auto: 'Auto-translate this site',
          language: 'Translate to',
          agent: 'Translation Agent',
          agentUnavailable: 'Unavailable',
          model: 'Translation model',
          customModel: 'Custom model',
          effort: 'Reasoning effort',
          effortDefault: 'Model default',
          effortNone: 'None',
          effortMinimal: 'Minimal',
          effortLow: 'Low (faster)',
          effortMedium: 'Medium',
          effortHigh: 'High',
          effortXhigh: 'Extra high',
          effortMax: 'Maximum',
          startPage: 'Translate page',
          stopPage: 'Stop',
          start: 'Enable auto-translate for this site',
          stop: 'Disable site and restore original',
          siteAuto: 'Auto site',
          restart: 'Translate this page again',
          restartShort: 'Translate again',
          apply: 'Apply and translate',
          defaultModel: 'Use local settings',
          engine: 'Translation engine',
          autoEngine: 'Auto',
          agentEngine: 'Agent',
          autoHint: name =>
            `Fast visible translations, replaced by ${name} when ready. ${name} also prepares the next screen.`,
          refining: name => `Translating with ${name}`,
          paused: 'Resumes when the tab is visible',
          refined: name => `${name} translations`,
          agentFallback: name => `${name} is unavailable. Browser translations remain available.`,
          browserFallback: name => `Browser translation is unavailable. Continuing with ${name}.`,
          browser: 'Browser built-in',
          preparing: 'Preparing local translation',
          downloading: 'Downloading language pack',
          activation: 'Click anywhere on the webpage',
          activationHint:
            'First use requires a click or key press on the webpage to download the local language pack.',
          browserUnavailable:
            'Built-in translation is unavailable in this browser or page. Use a supported desktop Chrome on a secure page, or select a local Agent.',
          languageUnknown: 'Could not identify the source language. Select a local Agent.',
          emptyTranslation: 'The browser returned no translation. Please retry.',
          modelsFailed: 'Model list unavailable. Use your local configuration or enter a custom model.',
          bilingual: 'Bilingual',
          original: 'Original',
          translated: 'Translated',
          readingArea: 'Current reading area',
          queued: 'Preparing translation',
          translating: 'Translating',
          watching: 'Reading area complete',
          initializing: 'Waiting for the page',
          empty: 'No text needs translation',
          limited: 'Paragraph limit reached',
          error: 'Translation interrupted',
          partial: 'Some paragraphs failed',
          failedParagraphs: 'Failed',
          idle: 'Not started',
          idleHint: 'Click "Translate this page" to start, or enable auto-translate for this site.',
          done: 'Translated',
          pending: 'Pending',
          cached: 'Cached',
          detected: 'Detected on page',
          deferred: 'paragraphs translate as you scroll',
          paragraphs: 'paragraphs',
          floating: 'Floating switch',
          limit: 'Limit',
          limitLabel: 'Paragraph limit',
          retry: 'Retry failed paragraphs',
          skipped: 'paragraphs skipped by length or count limits',
          failed: 'Operation failed',
          noPage: 'Open this tool from the webpage you want to translate.',
          loading: 'Reading page status',
        };

  const DEFAULT_CAPABILITY = {
    provider: 'codex',
    displayName: 'Codex',
    available: true,
    modes: ['agent'],
    permissions: ['read-only'],
    structuredOutput: true,
    streaming: true,
    cancellation: true,
    listModels: true,
    customModel: true,
    reasoningEffort: true,
  };

  function App() {
    const [locale, setLocale] = useState(context.locale);
    const [tabId, setTabId] = useState(null);
    const [site, setSite] = useState('');
    const [capabilities, setCapabilities] = useState([DEFAULT_CAPABILITY]);
    const [provider, setProvider] = useState('codex');
    const [models, setModels] = useState([]);
    const [modelsLoadedFor, setModelsLoadedFor] = useState(null);
    const [modelsError, setModelsError] = useState(false);
    const [customModel, setCustomModel] = useState(false);
    const [engine, setEngine] = useState(null);
    const [initialized, setInitialized] = useState(false);
    const [floating, setFloating] = useState(false);
    const [targetLang, setTargetLang] = useState('zh-CN');
    const [model, setModel] = useState('');
    const [limit, setLimit] = useState(200);
    const [reasoningEffort, setReasoningEffort] = useState('low');
    const [state, setState] = useState(null);
    const [busy, setBusy] = useState(true);

    const modelsCache = useRef(new Map());
    const epoch = useRef(0);
    const updates = useRef(0);
    const writing = useRef(false);
    const saves = useRef(Promise.resolve());
    const settingsRevision = useRef(0);
    const t = dictionary(locale);

    const activeCapability =
      capabilities.find(item => item.provider === provider) ?? {
        ...DEFAULT_CAPABILITY,
        provider,
        displayName: provider === 'codex' ? 'Codex' : provider,
        listModels: provider === 'codex',
        customModel: provider === 'codex',
        reasoningEffort: provider === 'codex',
      };
    const providerName = activeCapability.displayName || provider;
    const activeStateProvider = state?.provider || provider;
    const activeStateProviderName =
      capabilities.find(item => item.provider === activeStateProvider)?.displayName ||
      (activeStateProvider === 'codex' ? 'Codex' : activeStateProvider);
    const showModel =
      activeCapability.listModels !== false || activeCapability.customModel !== false;
    const showEffort = activeCapability.reasoningEffort !== false;

    useEffect(
      () =>
        bridge.onContextChange?.(next => {
          context = next;
          setLocale(next.locale);
        }),
      [],
    );

    const errorText = value => {
      const text = String(value || '');
      if (text.includes('BROWSER_TRANSLATION_UNAVAILABLE')) return t.browserUnavailable;
      if (text.includes('BROWSER_TRANSLATION_LANGUAGE_UNKNOWN')) return t.languageUnknown;
      if (text.includes('BROWSER_TRANSLATION_EMPTY')) return t.emptyTranslation;
      return text;
    };

    const showErrorToast = message => {
      void bridge
        .invoke('host.toast', { message: `${t.failed}：${message}`, type: 'error' })
        .catch(() => {});
    };

    const report = failure => {
      if (!failure.handledByHost) showErrorToast(errorText(failure.message || failure));
    };

    useEffect(() => {
      let cancelled = false;
      void bridge
        .invoke('host.model.capabilities')
        .then(value => {
          if (cancelled || !Array.isArray(value?.providers) || !value.providers.length) return;
          setCapabilities(value.providers);
        })
        .catch(() => {});
      return () => {
        cancelled = true;
      };
    }, []);

    useEffect(() => {
      if (!['agent', 'auto'].includes(engine)) return;
      if (activeCapability.listModels === false) {
        setModels([]);
        setModelsLoadedFor(provider);
        setModelsError(false);
        return;
      }
      if (modelsCache.current.has(provider)) {
        setModels(modelsCache.current.get(provider));
        setModelsLoadedFor(provider);
        setModelsError(false);
        return;
      }
      let cancelled = false;
      setModels([]);
      setModelsLoadedFor(null);
      setModelsError(false);
      void bridge
        .invoke('host.model.list', { provider })
        .then(value => {
          if (!Array.isArray(value?.models)) throw new Error('Invalid model list');
          if (!cancelled) {
            modelsCache.current.set(provider, value.models);
            setModels(value.models);
            setModelsLoadedFor(provider);
          }
        })
        .catch(() => {
          if (!cancelled) setModelsError(true);
        });
      return () => {
        cancelled = true;
      };
    }, [engine, provider, activeCapability.listModels]);

    useLayoutEffect(() => {
      let cancelled = false;
      const current = ++epoch.current;
      void (async () => {
        const active = await bridge.invoke('host.tab.active');
        const supported = active && /^https?:\/\//.test(active.url);
        if (cancelled) return;
        setTabId(supported ? active.tabId : null);
        setSite(supported ? new URL(active.url).host : '');
        const initial = supported
          ? await bridge.invoke('bootstrap', { tabId: active.tabId })
          : { preferences: await bridge.invoke('preferences'), state: null };
        if (cancelled || current !== epoch.current) return;
        const preferences = initial.preferences;
        const nextEngine = preferences.engine === 'codex' ? 'agent' : (preferences.engine ?? 'agent');
        setEngine(nextEngine);
        setProvider(preferences.provider || 'codex');
        setTargetLang(preferences.targetLang);
        setModel(preferences.model || '');
        setLimit(preferences.maxParagraphs);
        setReasoningEffort(preferences.reasoningEffort ?? 'low');
        setFloating(preferences.floating ?? false);
        setState(initial.state);
      })()
        .catch(failure => {
          if (!cancelled) {
            setEngine('agent');
            report(failure);
          }
        })
        .finally(() => {
          if (!cancelled) {
            setBusy(false);
            setInitialized(true);
          }
        });
      return () => {
        cancelled = true;
        epoch.current++;
      };
    }, []);

    useEffect(() => {
      if (!state?.instanceId) return;
      let cancelled = false;
      let stop;
      let timer;
      let pollTimer;
      let refreshing = false;
      const instanceId = state.instanceId;
      const current = epoch.current;

      const refresh = async () => {
        if (cancelled || refreshing || writing.current) return;
        refreshing = true;
        const revision = updates.current;
        try {
          const value = await bridge.invoke('host.page.send', {
            instanceId,
            message: { type: 'STATE' },
          });
          if (!cancelled && current === epoch.current && revision === updates.current) {
            setState(previous => ({ ...previous, ...value, instanceId }));
            if (value.enabled && (value.pending || value.busy || value.refining)) {
              clearTimeout(pollTimer);
              pollTimer = setTimeout(refresh, 750);
            }
          }
        } catch (failure) {
          if (cancelled) return;
          try {
            const instance = await bridge.invoke('host.page.get', { instanceId });
            if (!cancelled && current === epoch.current && revision === updates.current) {
              if (instance.state !== 'active') {
                setState(previous => ({ ...previous, enabled: false, status: 'idle', instanceId: null }));
              } else {
                report(failure);
              }
            }
          } catch {
            if (!cancelled && current === epoch.current && revision === updates.current) {
              report(failure);
            }
          }
        } finally {
          refreshing = false;
        }
      };

      void bridge
        .subscribe('page', { instanceId }, event => {
          if (cancelled || current !== epoch.current) return;
          if (event.type === 'connection-error') {
            showErrorToast(event.error?.message || t.failed);
            return;
          }
          clearTimeout(timer);
          if (event.type === 'invalidated') {
            if (writing.current) return;
            updates.current++;
            setState(previous => ({ ...previous, enabled: false, status: 'idle', instanceId: null }));
            return;
          }
          if (event.type === 'running') {
            clearTimeout(pollTimer);
            pollTimer = setTimeout(refresh, 0);
            return;
          }
          if (event.type === 'received') return;
          timer = setTimeout(refresh, 120);
        })
        .then(unsubscribe => {
          if (cancelled) unsubscribe();
          else stop = unsubscribe;
        })
        .catch(failure => {
          if (!cancelled) report(failure);
        });

      void refresh();
      window.addEventListener('focus', refresh);
      return () => {
        cancelled = true;
        stop?.();
        clearTimeout(timer);
        clearTimeout(pollTimer);
        window.removeEventListener('focus', refresh);
      };
    }, [state?.instanceId]);

    const save = patch => {
      const revision = ++settingsRevision.current;
      const current = epoch.current;
      saves.current = saves.current
        .then(() => bridge.invoke('settings', patch))
        .catch(failure => {
          if (revision === settingsRevision.current && current === epoch.current) report(failure);
        });
    };

    const run = async (command, input = {}) => {
      if (writing.current) return;
      writing.current = true;
      const revision = ++updates.current;
      setBusy(true);
      const current = epoch.current;
      try {
        await saves.current;
        const value = await bridge.invoke(command, { tabId, ...input });
        if (current === epoch.current && revision === updates.current) {
          setState(previous => ({ ...previous, ...value }));
        }
      } catch (failure) {
        if (current === epoch.current && revision === updates.current) report(failure);
      } finally {
        writing.current = false;
        setBusy(false);
      }
    };

    const enabled = Boolean(state?.enabled);
    const siteEnabled = state?.siteEnabled ?? enabled;
    const status = enabled ? state.status : siteEnabled ? 'initializing' : 'idle';
    const stateEngine = state?.engine === 'codex' ? 'agent' : (state?.engine ?? 'agent');
    const changed =
      enabled &&
      (stateEngine !== engine ||
        state.targetLang !== targetLang ||
        state.maxParagraphs !== limit ||
        (['agent', 'auto'].includes(engine) &&
          ((state.provider || 'codex') !== provider ||
            (showModel && (state.model || '') !== model.trim()) ||
            (showEffort && (state.reasoningEffort ?? 'low') !== reasoningEffort))));

    const browserStatus =
      enabled &&
      !state.error &&
      ['browser', 'auto'].includes(stateEngine) &&
      (stateEngine !== 'auto' || state.pending > 0)
        ? state.browserState?.status
        : null;

    const statusText =
      stateEngine !== 'auto' && browserStatus === 'activation-required'
        ? t.activation
        : stateEngine !== 'auto' && browserStatus === 'downloading'
          ? t.downloading +
            (Number.isFinite(state.browserState.progress)
              ? ' ' + Math.round(Math.max(0, Math.min(1, state.browserState.progress)) * 100) + '%'
              : '')
          : status === 'refining'
            ? t.refining(activeStateProviderName)
            : t[status] || status;

    const modelsLoaded = modelsLoadedFor === provider;
    const modelChoice =
      customModel ||
      (model && (modelsLoaded || modelsError) && !models.some(option => option.id === model))
        ? '__custom__'
        : model;

    const translated = state?.translated ?? 0;
    const pending = state?.pending ?? 0;
    const cached = state?.cached ?? 0;
    const paragraphs = state?.paragraphs ?? translated + pending;
    const selectedModel = models.find(option => (model ? option.id === model : option.isDefault));
    const efforts = selectedModel?.reasoningEfforts ?? ['low', 'medium', 'high'];
    const effortNames = {
      default: t.effortDefault,
      none: t.effortNone,
      minimal: t.effortMinimal,
      low: t.effortLow,
      medium: t.effortMedium,
      high: t.effortHigh,
      xhigh: t.effortXhigh,
      max: t.effortMax,
    };

    const selectModel = value => {
      setCustomModel(value === '__custom__');
      if (value === '__custom__') return;
      setModel(value);
      const next = models.find(option => (value ? option.id === value : option.isDefault));
      const effort =
        reasoningEffort === 'default' ||
        !next?.reasoningEfforts ||
        next.reasoningEfforts.includes(reasoningEffort)
          ? reasoningEffort
          : next.reasoningEfforts.includes('low')
            ? 'low'
            : 'default';
      setReasoningEffort(effort);
      save({ model: value, reasoningEffort: effort });
    };

    const start = (pageOnly = false) =>
      run(pageOnly ? 'start-page' : 'start', {
        engine: engine || 'agent',
        provider,
        targetLang,
        maxParagraphs: limit,
        model: model.trim(),
        reasoningEffort,
      });

    if (!initialized) {
      return html`<main class="startup" aria-busy="true" aria-label=${t.loading}>
        <div class="site-bar">
          <span class="skeleton skeleton-title"></span>
          <span class="skeleton skeleton-action"></span>
        </div>
        <div class="fields">
          ${[0, 1, 2, 3].map(
            idx =>
              html`<div class="skeleton-field" key=${idx}>
                <span class="skeleton skeleton-label"></span>
                <span class="skeleton skeleton-input"></span>
              </div>`,
          )}
        </div>
        <span class="skeleton skeleton-label"></span>
      </main>`;
    }

    const summaryItems = [];
    if (enabled && stateEngine === 'auto') {
      summaryItems.push(
        `${t.refined(activeStateProviderName)} ${state.refined ?? 0} / ${paragraphs} ${t.paragraphs}`,
      );
    }
    if (enabled && state.deferred > 0) {
      summaryItems.push(`${state.deferred} ${t.deferred}`);
    }
    if (enabled && cached > 0) {
      summaryItems.push(`${t.cached} ${cached} ${t.paragraphs}`);
    }
    if (enabled && state.skipped > 0) {
      summaryItems.push(`${state.skipped} ${t.skipped}`);
    }

    const hasIssue = Boolean(enabled && (state.error || state.failed > 0 || state.warning));

    return html`<main>
      <section class="site-bar">
        <div class="site-copy">
          <span class=${'site-icon' + (enabled || siteEnabled ? ' is-active' : '')} aria-hidden="true">
            <${Icon} name="globe" />
          </span>
          <strong class="site-name" title=${state?.site || site}>
            ${state?.site || site || t.loading}
          </strong>
        </div>
        <div class="site-actions">
          <button
            type="button"
            class=${'button site-pin' + (siteEnabled ? ' is-pinned' : '')}
            aria-label=${siteEnabled ? t.stop : t.start}
            aria-pressed=${siteEnabled}
            title=${siteEnabled ? t.stop : t.start}
            disabled=${busy || tabId === null}
            onClick=${() => (siteEnabled ? run('stop') : start())}
          >
            <${Icon} name="pin" className="icon-sm" />${t.siteAuto}
          </button>
          ${!siteEnabled &&
          html`<button
            type="button"
            class=${'button site-action' + (enabled ? ' danger-subtle' : ' primary')}
            disabled=${busy || tabId === null}
            onClick=${() => (enabled ? run('stop-page') : start(true))}
          >
            ${!enabled && html`<${Icon} name="languages" className="icon-sm" />`}${enabled
              ? t.stopPage
              : t.startPage}
          </button>`}
        </div>
      </section>

      <section class="status" aria-label=${t.readingArea} aria-live="polite">
        <div class="status-heading">
          <span class="status-label">
            ${!busy && tabId === null ? t.idle : statusText}
          </span>
          <div class="display-toggle" aria-label=${t.readingArea}>
            ${['bilingual', 'original', 'translated'].map(
              mode => html`<button
                key=${mode}
                type="button"
                class=${(enabled ? state.mode : 'bilingual') === mode ? 'selected' : ''}
                aria-pressed=${(enabled ? state.mode : 'bilingual') === mode}
                disabled=${busy || !enabled}
                onClick=${() => run('display', { mode })}
              >
                ${t[mode]}
              </button>`,
            )}
          </div>
        </div>

        <div class="progress-summary">
          <span>
            ${t.done} <strong>${enabled ? translated : 0}</strong>
            <span class="muted"> / ${enabled ? paragraphs : 0} ${t.paragraphs}</span>
          </span>
          <span class="muted">
            ${t.pending} ${enabled ? pending : 0}${enabled && state.failed > 0 && html` · ${t.failedParagraphs} ${state.failed}`}
          </span>
        </div>
        <progress
          aria-label=${t.readingArea}
          max=${enabled ? Math.max(1, paragraphs) : 1}
          value=${enabled ? translated : 0}
        ></progress>
        <div class="page-summary">
          ${enabled
            ? summaryItems.length > 0
              ? summaryItems.flatMap((item, index) =>
                  index > 0
                    ? [
                        html`<span key=${`sep-${index}`} class="page-summary-sep" aria-hidden="true">·</span>`,
                        html`<span key=${index}>${item}</span>`,
                      ]
                    : [html`<span key=${index}>${item}</span>`],
                )
              : html`<span>${statusText}</span>`
            : html`<span>${!busy && tabId === null ? t.noPage : siteEnabled ? t.initializing : t.idleHint}</span>`}
        </div>
        ${enabled && browserStatus === 'activation-required' && html`<p class="field-note">${t.activationHint}</p>`}
        ${hasIssue &&
        html`<div class=${'status-notice' + (state.error || state.failed > 0 ? ' is-error' : '')}>
          <div class="status-notice-text">
            ${state.warning &&
            html`<p title=${errorText(state.warning)}>
              ${['agent', 'codex'].includes(state.warningEngine)
                ? t.agentFallback(activeStateProviderName)
                : t.browserFallback(activeStateProviderName)}
            </p>`}
            ${(state.error || state.failed > 0) &&
            html`<p class="error">${errorText(state.error || state.failureError)}</p>`}
          </div>
          <button type="button" class="button" disabled=${busy} onClick=${() => run('retry')}>
            ${t.retry}
          </button>
        </div>`}
      </section>

      <section class="preferences">
        <div class="pref-row">
          <label class="pref-label" for="pref-lang">${t.language}</label>
          <div class="pref-control">
            <span class="select-field">
              <select
                id="pref-lang"
                aria-label=${t.language}
                value=${targetLang}
                disabled=${busy}
                onChange=${event => {
                  setTargetLang(event.target.value);
                  save({ targetLang: event.target.value });
                }}
              >
                <option value="zh-CN">简体中文</option>
                <option value="en">English</option>
                <option value="ja">日本語</option>
                <option value="ko">한국어</option>
              </select>
              <span class="select-chevron"><${Icon} name="chevronDown" className="icon-sm" /></span>
            </span>
          </div>
        </div>

        <div class="pref-row">
          <span class="pref-label">${t.engine}</span>
          <div class="pref-control">
            <div class="display-toggle engine-toggle" role="group" aria-label=${t.engine}>
              ${['auto', 'agent', 'browser'].map(
                value => html`<button
                  key=${value}
                  type="button"
                  class=${(engine || 'agent') === value ? 'selected' : ''}
                  aria-pressed=${(engine || 'agent') === value}
                  disabled=${busy}
                  onClick=${() => {
                    if (engine === value) return;
                    setEngine(value);
                    save({ engine: value });
                  }}
                >
                  ${value === 'auto' ? t.autoEngine : value === 'agent' ? t.agentEngine : t.browser}
                </button>`,
              )}
            </div>
          </div>
        </div>

        ${['agent', 'auto'].includes(engine) &&
        html`<div class="pref-row">
          <label class="pref-label" for="pref-agent">${t.agent}</label>
          <div class="pref-control">
            <span class="select-field">
              <select
                id="pref-agent"
                aria-label=${t.agent}
                value=${provider}
                disabled=${busy}
                onChange=${event => {
                  const nextProvider = event.target.value;
                  setProvider(nextProvider);
                  setCustomModel(false);
                  save({ provider: nextProvider });
                }}
              >
                ${!capabilities.some(item => item.provider === provider) &&
                html`<option value=${provider}>${providerName}</option>`}
                ${capabilities.map(
                  item =>
                    html`<option
                      key=${item.provider}
                      value=${item.provider}
                      disabled=${item.available === false}
                      title=${item.error || item.displayName || item.provider}
                    >
                      ${item.displayName || item.provider}${item.available === false
                        ? ` (${t.agentUnavailable})`
                        : ''}
                    </option>`,
                )}
              </select>
              <span class="select-chevron"><${Icon} name="chevronDown" className="icon-sm" /></span>
            </span>
          </div>
        </div>`}

        ${['agent', 'auto'].includes(engine) &&
        showModel &&
        html`<div class="pref-row">
          <label class="pref-label" for="pref-model">${t.model}</label>
          <div class="pref-control">
            <span class="select-field">
              <select
                id="pref-model"
                aria-label=${t.model}
                value=${modelChoice}
                disabled=${busy}
                onChange=${event => selectModel(event.target.value)}
              >
                <option value="">${t.defaultModel}</option>
                ${modelChoice !== '__custom__' &&
                model &&
                !models.some(option => option.id === model) &&
                html`<option value=${model}>${model}</option>`}
                ${models.map(
                  option =>
                    html`<option key=${option.id} value=${option.id} title=${option.description || option.id}>
                      ${option.displayName}
                    </option>`,
                )}
                ${activeCapability.customModel !== false &&
                html`<option value="__custom__">${t.customModel}</option>`}
              </select>
              <span class="select-chevron"><${Icon} name="chevronDown" className="icon-sm" /></span>
            </span>
          </div>
        </div>`}

        ${['agent', 'auto'].includes(engine) &&
        showModel &&
        modelChoice === '__custom__' &&
        html`<div class="pref-row">
          <label class="pref-label" for="pref-custom-model">${t.customModel}</label>
          <div class="pref-control">
            <input
              id="pref-custom-model"
              aria-label=${t.customModel}
              value=${model}
              placeholder=${t.defaultModel}
              disabled=${busy}
              onInput=${event => setModel(event.target.value)}
              onBlur=${event => save({ model: event.target.value.trim() })}
            />
          </div>
        </div>`}

        ${['agent', 'auto'].includes(engine) &&
        showEffort &&
        html`<div class="pref-row">
          <label class="pref-label" for="pref-effort">${t.effort}</label>
          <div class="pref-control">
            <span class="select-field">
              <select
                id="pref-effort"
                aria-label=${t.effort}
                value=${reasoningEffort}
                disabled=${busy}
                onChange=${event => {
                  setReasoningEffort(event.target.value);
                  save({ reasoningEffort: event.target.value });
                }}
              >
                ${[...new Set(['default', ...efforts, reasoningEffort])].map(
                  value =>
                    html`<option
                      key=${value}
                      value=${value}
                      disabled=${value !== 'default' && !efforts.includes(value)}
                    >
                      ${effortNames[value] || value}
                    </option>`,
                )}
              </select>
              <span class="select-chevron"><${Icon} name="chevronDown" className="icon-sm" /></span>
            </span>
          </div>
        </div>`}

        ${['agent', 'auto'].includes(engine) &&
        showModel &&
        modelsError &&
        html`<p class="field-note">${t.modelsFailed}</p>`}
        ${engine === 'auto' && html`<p class="field-note">${t.autoHint(providerName)}</p>`}
      </section>

      <footer class="footer-bar">
        <div class="footer-left">
          <label class="footer-limit">
            <span>${t.limit}</span>
            <span class="footer-select">
              <select
                aria-label=${t.limitLabel}
                value=${String(limit)}
                disabled=${busy}
                onChange=${event => {
                  setLimit(Number(event.target.value));
                  save({ maxParagraphs: Number(event.target.value) });
                }}
              >
                ${[...new Set([50, 200, 500, limit])]
                  .sort((a, b) => a - b)
                  .map(value => html`<option key=${value} value=${String(value)}>${value} ${t.paragraphs}</option>`)}
              </select>
              <span class="select-chevron"><${Icon} name="chevronDown" className="icon-sm" /></span>
            </span>
          </label>
          <span class="footer-sep" aria-hidden="true">·</span>
          <label class="footer-toggle">
            <span>${t.floating}</span>
            <input
              type="checkbox"
              class="toggle-switch"
              aria-label=${t.floating}
              checked=${floating}
              disabled=${busy}
              onChange=${event => {
                const value = event.target.checked;
                setFloating(value);
                save({ floating: value, tabId });
              }}
            />
          </label>
        </div>

        ${(enabled || siteEnabled) &&
        html`<button
          type="button"
          class=${'button' + (changed ? ' primary' : '')}
          aria-label=${t.restart}
          disabled=${busy || tabId === null}
          onClick=${() => start(!siteEnabled)}
        >
          <${Icon} name="rotateCcw" className="icon-sm" />${changed ? t.apply : t.restartShort}
        </button>`}
      </footer>
    </main>`;
  }

  render(html`<${App} />`, document.getElementById('app'));
})();
