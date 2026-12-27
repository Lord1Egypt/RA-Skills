(async () => {
  const ctx = await window.mearl.ready();
  const { html, render, useEffect, useMemo, useRef, useState } = window.mearl.ui;

  const COPY = {
    zh: {
      urlPlaceholder: '粘贴 Bilibili、抖音、Instagram、YouTube 等视频链接…',
      currentTab: '填入当前标签页链接',
      paste: '从剪贴板粘贴',
      clear: '清空',
      parse: '解析',
      parsing: '解析中',
      download: '下载',
      downloading: '下载中',
      cancel: '取消',
      modeVideo: '视频',
      modeAudio: '仅音频',
      bestQuality: '最佳画质',
      depsTitle: '需要安装运行依赖',
      depsHint: '下载依赖本地 yt-dlp，合并高清音视频与提取 MP3 依赖 ffmpeg。',
      installAll: '一键安装全部',
      installing: '安装中…',
      install: '一键安装',
      copyCmd: '复制命令',
      cmdCopied: '安装命令已复制，请在终端运行',
      updateYtdlp: '更新 yt-dlp',
      installed: '已就绪',
      missing: '未安装',
      recheck: '刷新检测',
      ytdlpDesc: '开源视频解析与下载引擎',
      ffmpegDesc: '高清音视频合并 / MP3 转码',
      cookie: 'Cookie',
      cookieNone: '不使用',
      cookieHint: 'B站高画质、抖音、Instagram 遇登录限制时，选择已登录的浏览器',
      subtitles: '同步字幕',
      saveTo: '保存目录',
      historyTitle: '最近下载',
      reveal: '在文件夹中显示',
      copyPath: '复制路径',
      copied: '路径已复制',
      remove: '移除记录',
      downloadDone: '下载完成',
      downloadCancelled: '已取消下载',
      setupDone: '依赖安装完成',
      setupCancelled: '已取消安装',
      noActiveTab: '当前没有可读取的网页标签页',
      clipboardEmpty: '剪贴板中没有文本链接',
      hasSubtitles: '含字幕',
      pageSource: '当前页直取',
      disclaimer: '仅限个人学习与合法授权内容备份',
    },
    en: {
      urlPlaceholder: 'Paste a Bilibili, Douyin, Instagram, YouTube video URL…',
      currentTab: 'Use active tab URL',
      paste: 'Paste from clipboard',
      clear: 'Clear',
      parse: 'Inspect',
      parsing: 'Inspecting',
      download: 'Download',
      downloading: 'Downloading',
      cancel: 'Cancel',
      modeVideo: 'Video',
      modeAudio: 'Audio MP3',
      bestQuality: 'Best',
      depsTitle: 'Dependencies required',
      depsHint: 'Local yt-dlp handles extraction; ffmpeg merges HD streams and converts MP3.',
      installAll: 'Install missing',
      installing: 'Installing…',
      install: 'Install',
      copyCmd: 'Copy command',
      cmdCopied: 'Install command copied — run it in Terminal',
      updateYtdlp: 'Update yt-dlp',
      installed: 'Ready',
      missing: 'Missing',
      recheck: 'Refresh',
      ytdlpDesc: 'Open-source video downloader',
      ffmpegDesc: 'HD stream merge & MP3 conversion',
      cookie: 'Cookies',
      cookieNone: 'None',
      cookieHint: 'Pick a signed-in browser when Bilibili HD, Douyin or Instagram requires login',
      subtitles: 'Subtitles',
      saveTo: 'Save to',
      historyTitle: 'Recent downloads',
      reveal: 'Reveal in folder',
      copyPath: 'Copy path',
      copied: 'Path copied',
      remove: 'Remove',
      downloadDone: 'Download complete',
      downloadCancelled: 'Download cancelled',
      setupDone: 'Dependencies ready',
      setupCancelled: 'Installation cancelled',
      noActiveTab: 'No active HTTP(S) tab found',
      clipboardEmpty: 'No URL text found in clipboard',
      hasSubtitles: 'Subtitles',
      pageSource: 'Page stream',
      disclaimer: 'Personal study & authorized backups only',
    },
  };

  const PLATFORMS = [
    { re: /(^|\.)bilibili\.com$|(^|\.)b23\.tv$/i, name: 'Bilibili' },
    { re: /(^|\.)douyin\.com$|(^|\.)iesdouyin\.com$/i, name: '抖音' },
    { re: /(^|\.)instagram\.com$/i, name: 'Instagram' },
    { re: /(^|\.)youtube\.com$|(^|\.)youtu\.be$/i, name: 'YouTube' },
    { re: /(^|\.)tiktok\.com$/i, name: 'TikTok' },
    { re: /(^|\.)x\.com$|(^|\.)twitter\.com$/i, name: 'X' },
    { re: /(^|\.)xiaohongshu\.com$|(^|\.)xhslink\.com$/i, name: '小红书' },
    { re: /(^|\.)vimeo\.com$/i, name: 'Vimeo' },
  ];

  function detectPlatform(raw) {
    try {
      const host = new URL(raw.trim()).hostname;
      return PLATFORMS.find(p => p.re.test(host))?.name || '';
    } catch {
      return '';
    }
  }

  function shortDirName(fullPath) {
    if (!fullPath) return '…';
    const parts = fullPath.replace(/[\\/]+$/, '').split(/[\\/]/);
    return parts.at(-1) || fullPath;
  }

  function formatDuration(sec) {
    if (!Number.isFinite(sec) || sec <= 0) return '';
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = Math.floor(sec % 60);
    const pad = n => String(n).padStart(2, '0');
    return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return '';
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`;
  }

  function formatProgress(progress, fallback = '') {
    if (!progress) return fallback;
    if (typeof progress === 'string') return progress;
    if (typeof progress.message === 'string' && progress.message) return progress.message;
    return fallback;
  }

  function parsePercent(progress) {
    if (progress && typeof progress === 'object' && Number.isFinite(progress.percent)) {
      return Math.min(100, Math.max(0, Number(progress.percent)));
    }
    const text = formatProgress(progress);
    const match = text.match(/(\d+(?:\.\d+)?)%/);
    return match ? Math.min(100, Math.max(0, Number(match[1]))) : null;
  }

  function Icon({ name, className = 'icon' }) {
    const common = {
      class: className,
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      'stroke-width': '2',
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
      'aria-hidden': 'true',
    };
    switch (name) {
      case 'download':
        return html`<svg ...${common}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>`;
      case 'search':
        return html`<svg ...${common}><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>`;
      case 'globe':
        return html`<svg ...${common}><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>`;
      case 'clipboard':
        return html`<svg ...${common}><rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>`;
      case 'x':
        return html`<svg ...${common}><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>`;
      case 'film':
        return html`<svg ...${common}><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18"/><path d="M17 3v18"/><path d="M3 12h18"/></svg>`;
      case 'music':
        return html`<svg ...${common}><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`;
      case 'folder':
        return html`<svg ...${common}><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg>`;
      case 'copy':
        return html`<svg ...${common}><rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>`;
      case 'trash':
        return html`<svg ...${common}><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/></svg>`;
      case 'refresh':
        return html`<svg ...${common}><path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/></svg>`;
      case 'loader':
        return html`<svg ...${common}><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`;
      default:
        return null;
    }
  }

  const isCancelledError = err => {
    const code = String(err?.code || '').toUpperCase();
    if (
      code === 'PLUGIN_EXECUTION_CANCELLED' ||
      code === 'CANCELLED' ||
      code === 'TASK_CANCELLED'
    ) {
      return true;
    }
    return /plugin execution cancelled/i.test(err?.message || String(err || ''));
  };

  const notifyError = err => {
    const message = err?.message || String(err || '');
    if (!message) return;
    void window.mearl.invoke('host.toast', { message, type: 'error' });
  };

  function App() {
    const [locale, setLocale] = useState(ctx.locale || 'zh-CN');
    const isZh = String(locale).toLowerCase().startsWith('zh');
    const L = isZh ? COPY.zh : COPY.en;

    const [deps, setDeps] = useState(null);
    const [checkingDeps, setCheckingDeps] = useState(true);
    const [setupTask, setSetupTask] = useState(null);

    const [url, setUrl] = useState('');
    const [info, setInfo] = useState(null);
    const [inspecting, setInspecting] = useState(false);

    const [mode, setMode] = useState('video');
    const [videoQuality, setVideoQuality] = useState('best');
    const [downloadSubtitles, setDownloadSubtitles] = useState(false);
    const [settings, setSettings] = useState({ outputDir: '', cookieBrowser: 'none', subtitles: false });
    const [history, setHistory] = useState([]);

    const [downloadTask, setDownloadTask] = useState(null);

    const mountedRef = useRef(true);
    const unmountAbortRef = useRef(null);
    const inspectSeqRef = useRef(0);
    const detectedPlatform = useMemo(() => detectPlatform(url), [url]);

    useEffect(() => {
      mountedRef.current = true;
      const controller = new AbortController();
      unmountAbortRef.current = controller;
      const unsub = window.mearl.onContextChange?.(next => {
        if (next?.locale) setLocale(next.locale);
      });
      return () => {
        mountedRef.current = false;
        controller.abort();
        unsub?.();
      };
    }, []);

    const refreshDeps = async () => {
      setCheckingDeps(true);
      try {
        const status = await window.mearl.invoke('status', {});
        if (mountedRef.current) setDeps(status);
      } catch (err) {
        if (mountedRef.current) notifyError(err);
      } finally {
        if (mountedRef.current) setCheckingDeps(false);
      }
    };

    const refreshState = async () => {
      try {
        const data = await window.mearl.invoke('state-get', {});
        if (!mountedRef.current) return;
        if (data?.settings) setSettings(data.settings);
        if (Array.isArray(data?.history)) setHistory(data.history);
      } catch {
        // Ignore initial state read failures.
      }
    };

    const attachSetupTask = async (taskId, target, initialProgress) => {
      const signal = unmountAbortRef.current?.signal;
      setSetupTask({
        taskId,
        target,
        message: formatProgress(initialProgress, L.installing),
        percent: parsePercent(initialProgress),
      });
      try {
        const result = await window.mearl.waitTask(taskId, {
          timeoutMs: 10 * 60 * 1000,
          signal,
          onProgress: progress => {
            if (!mountedRef.current) return;
            setSetupTask(prev =>
              prev
                ? {
                    ...prev,
                    message: formatProgress(progress, L.installing),
                    percent: parsePercent(progress),
                  }
                : null,
            );
          },
        });
        if (!mountedRef.current) return;
        if (result?.status) setDeps(result.status);
        else await refreshDeps();
        void window.mearl.invoke('host.toast', { message: L.setupDone, type: 'success' });
      } catch (err) {
        if (signal?.aborted || !mountedRef.current) return;
        if (isCancelledError(err)) {
          void window.mearl.invoke('host.toast', { message: L.setupCancelled, type: 'info' });
          return;
        }
        notifyError(err);
      } finally {
        if (mountedRef.current) {
          setSetupTask(null);
          void refreshDeps();
        }
      }
    };

    const attachDownloadTask = async (taskId, initialProgress) => {
      const signal = unmountAbortRef.current?.signal;
      setDownloadTask({
        taskId,
        message: formatProgress(initialProgress, L.downloading),
        percent: parsePercent(initialProgress),
      });
      try {
        await window.mearl.waitTask(taskId, {
          timeoutMs: 30 * 60 * 1000,
          signal,
          onProgress: progress => {
            if (!mountedRef.current) return;
            setDownloadTask(prev =>
              prev
                ? {
                    ...prev,
                    message: formatProgress(progress, L.downloading),
                    percent: parsePercent(progress),
                  }
                : null,
            );
          },
        });
        if (!mountedRef.current) return;
        await refreshState();
        void window.mearl.invoke('host.toast', { message: L.downloadDone, type: 'success' });
      } catch (err) {
        if (signal?.aborted || !mountedRef.current) return;
        if (isCancelledError(err)) {
          void window.mearl.invoke('host.toast', { message: L.downloadCancelled, type: 'info' });
          return;
        }
        notifyError(err);
      } finally {
        if (mountedRef.current) setDownloadTask(null);
      }
    };

    useEffect(() => {
      void refreshDeps();
      void refreshState();
      void window.mearl
        .invoke('host.tab.active', {})
        .then(tab => {
          if (!mountedRef.current || !tab?.url) return;
          if (detectPlatform(tab.url)) {
            setUrl(prev => prev || tab.url);
          }
        })
        .catch(() => {});
      if (typeof window.mearl.listTasks === 'function') {
        void window.mearl
          .listTasks({ activeOnly: true })
          .then(result => {
            if (!mountedRef.current) return;
            const tasks = Array.isArray(result?.tasks) ? result.tasks : [];
            const activeSetup = tasks.find(t => t?.command === 'setup');
            if (activeSetup) {
              const id = activeSetup.taskId || activeSetup.id;
              if (id) void attachSetupTask(id, 'all', activeSetup.progress);
            }
            const activeDownload = tasks.find(t => t?.command === 'download');
            if (activeDownload) {
              const id = activeDownload.taskId || activeDownload.id;
              if (id) void attachDownloadTask(id, activeDownload.progress);
            }
          })
          .catch(() => {});
      }
    }, []);

    const fillCurrentTab = async () => {
      try {
        const tab = await window.mearl.invoke('host.tab.active', {});
        if (!tab?.url) {
          void window.mearl.invoke('host.toast', { message: L.noActiveTab, type: 'info' });
          return;
        }
        setUrl(tab.url);
        setInfo(null);
      } catch (err) {
        notifyError(err);
      }
    };

    const pasteClipboard = async () => {
      try {
        const clip = await window.mearl.invoke('host.clipboard.read', {});
        const text = clip?.type === 'text' ? String(clip.data || '').trim() : '';
        if (!text) {
          void window.mearl.invoke('host.toast', { message: L.clipboardEmpty, type: 'info' });
          return;
        }
        setUrl(text);
        setInfo(null);
      } catch (err) {
        notifyError(err);
      }
    };

    const runSetup = async target => {
      if (setupTask) return;
      try {
        const started = await window.mearl.invoke('host.task.start', {
          command: 'setup',
          input: { target },
          executionTimeoutMs: 10 * 60 * 1000,
        });
        await attachSetupTask(started.taskId, target, null);
      } catch (err) {
        if (mountedRef.current) notifyError(err);
      }
    };

    const cancelTask = async taskId => {
      if (!taskId) return;
      try {
        await window.mearl.invoke('host.task.cancel', { taskId });
      } catch {
        // Ignore cancel failures.
      }
    };

    const saveSettings = async patch => {
      const merged = { ...settings, ...patch };
      setSettings(merged);
      try {
        const res = await window.mearl.invoke('settings-save', patch);
        if (mountedRef.current && res?.settings) setSettings(res.settings);
      } catch (err) {
        if (mountedRef.current) notifyError(err);
      }
    };

    const chooseOutputDir = async () => {
      try {
        const dir = await window.mearl.invoke('host.directory.select', {});
        if (dir) await saveSettings({ outputDir: dir });
      } catch (err) {
        notifyError(err);
      }
    };

    const resolveMatchingTabId = async targetUrl => {
      try {
        const tab = await window.mearl.invoke('host.tab.active', {});
        if (tab?.url === targetUrl && Number.isInteger(tab.tabId)) return tab.tabId;
      } catch {
        // Ignore tab lookup failure.
      }
      return undefined;
    };

    const handleInspect = async () => {
      const targetUrl = url.trim();
      if (!targetUrl || inspecting) return;
      const seq = ++inspectSeqRef.current;
      setInspecting(true);
      try {
        const tabId = await resolveMatchingTabId(targetUrl);
        const result = await window.mearl.invoke('info', {
          url: targetUrl,
          tabId,
        });
        if (!mountedRef.current || inspectSeqRef.current !== seq) return;
        setInfo(result);
        setVideoQuality('best');
        setDownloadSubtitles(false);
      } catch (err) {
        if (mountedRef.current && inspectSeqRef.current === seq) {
          setInfo(null);
          notifyError(err);
        }
      } finally {
        if (mountedRef.current && inspectSeqRef.current === seq) setInspecting(false);
      }
    };

    const handleDownload = async () => {
      const targetUrl = url.trim();
      if (!targetUrl || downloadTask) return;
      const selectedQuality = mode === 'audio' ? 'audio' : videoQuality;
      const activeInfo =
        info && (info.url === targetUrl || info.pageMedia?.pageUrl === targetUrl) ? info : null;
      try {
        const tabId = await resolveMatchingTabId(targetUrl);
        const started = await window.mearl.invoke('host.task.start', {
          command: 'download',
          input: {
            url: targetUrl,
            tabId,
            title: activeInfo?.title,
            platform: activeInfo?.platform,
            qualities: activeInfo?.qualities,
            pageMedia: activeInfo?.pageMedia,
            quality: selectedQuality,
            outputDir: settings.outputDir,
            subtitles: Boolean(activeInfo?.hasSubtitles && downloadSubtitles),
          },
          executionTimeoutMs: 30 * 60 * 1000,
        });
        await attachDownloadTask(started.taskId, null);
      } catch (err) {
        if (mountedRef.current) notifyError(err);
      }
    };

    const handleReveal = async filePath => {
      try {
        await window.mearl.invoke('reveal', { filePath });
      } catch (err) {
        notifyError(err);
      }
    };

    const handleCopyPath = async filePath => {
      try {
        await window.mearl.invoke('host.clipboard.writeText', { text: filePath });
        void window.mearl.invoke('host.toast', { message: L.copied, type: 'success' });
      } catch (err) {
        notifyError(err);
      }
    };

    const handleRemoveHistory = async id => {
      try {
        const res = await window.mearl.invoke('history-remove', { id });
        if (mountedRef.current && Array.isArray(res?.history)) setHistory(res.history);
      } catch {
        // Ignore history removal failure.
      }
    };

    const copyInstallCommand = async pkg => {
      const cmd =
        deps?.platform === 'win32'
          ? pkg === 'ffmpeg'
            ? 'winget install -e --id Gyan.FFmpeg'
            : 'winget install -e --id yt-dlp.yt-dlp'
          : deps?.platform === 'linux'
            ? `sudo apt install ${pkg}`
            : `brew install ${pkg}`;
      try {
        await window.mearl.invoke('host.clipboard.writeText', { text: cmd });
        void window.mearl.invoke('host.toast', { message: L.cmdCopied, type: 'info' });
      } catch (err) {
        notifyError(err);
      }
    };

    const missingAny = deps && (!deps.ytdlp.installed || !deps.ffmpeg.installed);
    const canInstallAny = Boolean(
      deps && ((!deps.ytdlp.installed && deps.ytdlp.canAutoInstall) || (!deps.ffmpeg.installed && deps.ffmpeg.canAutoInstall)),
    );
    const canDownload = Boolean(deps?.ytdlp?.installed && url.trim() && !downloadTask && !setupTask);
    const qualityOptions = info?.qualities?.length
      ? [{ id: 'best', label: L.bestQuality }, ...info.qualities.slice(0, 5)]
      : [
          { id: 'best', label: L.bestQuality },
          { id: '1080p', label: '1080p' },
          { id: '720p', label: '720p' },
        ];

    return html`
      <div class="app-shell">
        ${deps && missingAny && html`
          <section class="card deps-card">
            <div class="deps-header">
              <div>
                <h2 class="deps-title">${L.depsTitle}</h2>
                <p class="deps-subtitle">${L.depsHint}</p>
              </div>
              <div class="row">
                ${canInstallAny && html`
                  <button
                    type="button"
                    class="btn btn-primary btn-sm"
                    disabled=${Boolean(setupTask)}
                    onClick=${() => runSetup('all')}
                  >
                    ${setupTask
                      ? html`<${Icon} name="loader" className="icon-sm spin" /> ${L.installing}`
                      : html`<${Icon} name="download" className="icon-sm" /> ${L.installAll}`}
                  </button>
                `}
                <button
                  type="button"
                  class="icon-btn"
                  title=${L.recheck}
                  aria-label=${L.recheck}
                  disabled=${checkingDeps || Boolean(setupTask)}
                  onClick=${refreshDeps}
                >
                  <${Icon} name="refresh" className=${`icon-sm ${checkingDeps ? 'spin' : ''}`} />
                </button>
              </div>
            </div>

            <div class="dep-grid">
              <div class="dep-tile">
                <div class="truncate">
                  <div class="row">
                    <span class=${`status-dot ${deps.ytdlp.installed ? 'ok' : 'warn'}`} />
                    <span class="dep-name">yt-dlp</span>
                    <span class=${`badge ${deps.ytdlp.installed ? 'badge-ok' : 'badge-warn'}`}>
                      ${deps.ytdlp.installed ? deps.ytdlp.version || L.installed : L.missing}
                    </span>
                  </div>
                  <div class="dep-desc truncate">${L.ytdlpDesc}</div>
                </div>
                ${!deps.ytdlp.installed && (deps.ytdlp.canAutoInstall
                  ? html`
                      <button
                        type="button"
                        class="btn btn-sm"
                        disabled=${Boolean(setupTask)}
                        onClick=${() => runSetup('yt-dlp')}
                      >
                        ${L.install}
                      </button>
                    `
                  : html`
                      <button
                        type="button"
                        class="btn btn-sm"
                        onClick=${() => copyInstallCommand('yt-dlp')}
                      >
                        ${L.copyCmd}
                      </button>
                    `)}
              </div>

              <div class="dep-tile">
                <div class="truncate">
                  <div class="row">
                    <span class=${`status-dot ${deps.ffmpeg.installed ? 'ok' : 'warn'}`} />
                    <span class="dep-name">ffmpeg</span>
                    <span class=${`badge ${deps.ffmpeg.installed ? 'badge-ok' : 'badge-warn'}`}>
                      ${deps.ffmpeg.installed ? deps.ffmpeg.version || L.installed : L.missing}
                    </span>
                  </div>
                  <div class="dep-desc truncate">${L.ffmpegDesc}</div>
                </div>
                ${!deps.ffmpeg.installed && (deps.ffmpeg.canAutoInstall
                  ? html`
                      <button
                        type="button"
                        class="btn btn-sm"
                        disabled=${Boolean(setupTask)}
                        onClick=${() => runSetup('ffmpeg')}
                      >
                        ${L.install}
                      </button>
                    `
                  : html`
                      <button
                        type="button"
                        class="btn btn-sm"
                        onClick=${() => copyInstallCommand('ffmpeg')}
                      >
                        ${L.copyCmd}
                      </button>
                    `)}
              </div>
            </div>

            ${setupTask && html`
              <div class="progress-box">
                <div class="row-between">
                  <span class="progress-label truncate">${setupTask.message}</span>
                  <button
                    type="button"
                    class="btn btn-sm btn-ghost"
                    onClick=${() => cancelTask(setupTask.taskId)}
                  >
                    ${L.cancel}
                  </button>
                </div>
                <div class="progress-track">
                  <div
                    class=${`progress-fill ${setupTask.percent === null ? 'indeterminate' : ''}`}
                    style=${setupTask.percent !== null ? { width: `${setupTask.percent}%` } : undefined}
                  />
                </div>
              </div>
            `}
          </section>
        `}

        <section class="section-block">
          <div class="url-bar">
            ${detectedPlatform && html`<span class="platform-chip">${detectedPlatform}</span>`}
            <input
              type="url"
              class="url-input"
              value=${url}
              placeholder=${L.urlPlaceholder}
              onInput=${e => {
                const next = e.target.value;
                setUrl(next);
                if (info && info.url !== next.trim() && info.pageMedia?.pageUrl !== next.trim()) {
                  setInfo(null);
                }
              }}
              onKeyDown=${e => {
                if (e.key === 'Enter' && deps?.ytdlp?.installed) void handleInspect();
              }}
            />
            ${url && html`
              <button
                type="button"
                class="icon-btn"
                title=${L.clear}
                aria-label=${L.clear}
                onClick=${() => {
                  setUrl('');
                  setInfo(null);
                }}
              >
                <${Icon} name="x" className="icon-sm" />
              </button>
            `}
            <button
              type="button"
              class="icon-btn"
              title=${L.paste}
              aria-label=${L.paste}
              onClick=${pasteClipboard}
            >
              <${Icon} name="clipboard" className="icon-sm" />
            </button>
            <button
              type="button"
              class="icon-btn"
              title=${L.currentTab}
              aria-label=${L.currentTab}
              onClick=${fillCurrentTab}
            >
              <${Icon} name="globe" className="icon-sm" />
            </button>
            <button
              type="button"
              class="btn btn-sm"
              disabled=${!deps?.ytdlp?.installed || !url.trim() || inspecting || Boolean(downloadTask)}
              onClick=${handleInspect}
            >
              <${Icon} name=${inspecting ? 'loader' : 'search'} className=${`icon-sm ${inspecting ? 'spin' : ''}`} />
              <span>${inspecting ? L.parsing : L.parse}</span>
            </button>
            <button
              type="button"
              class="btn btn-primary btn-sm"
              disabled=${!canDownload}
              onClick=${handleDownload}
            >
              <${Icon} name=${downloadTask ? 'loader' : 'download'} className=${`icon-sm ${downloadTask ? 'spin' : ''}`} />
              <span>${downloadTask ? L.downloading : L.download}</span>
            </button>
          </div>

          <div class="controls-row">
            <div class="segmented" role="tablist">
              <button
                type="button"
                role="tab"
                aria-selected=${mode === 'video'}
                class=${`seg-btn ${mode === 'video' ? 'active' : ''}`}
                onClick=${() => setMode('video')}
              >
                <${Icon} name="film" className="icon-sm" />
                <span>${L.modeVideo}</span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected=${mode === 'audio'}
                class=${`seg-btn ${mode === 'audio' ? 'active' : ''}`}
                onClick=${() => setMode('audio')}
              >
                <${Icon} name="music" className="icon-sm" />
                <span>${L.modeAudio}</span>
              </button>
            </div>

            ${mode === 'video' && html`
              <div class="quality-pills">
                ${qualityOptions.map(
                  opt => html`
                    <button
                      key=${opt.id}
                      type="button"
                      class=${`pill ${videoQuality === opt.id ? 'active' : ''}`}
                      title=${opt.approxBytes ? `~${formatBytes(opt.approxBytes)}` : undefined}
                      onClick=${() => setVideoQuality(opt.id)}
                    >
                      ${opt.label}${opt.fps >= 50 ? ` ${opt.fps}fps` : ''}
                    </button>
                  `,
                )}
              </div>
            `}
          </div>

          ${info && html`
            <div class="preview-card">
              <div class="preview-body">
                <div class="preview-title truncate" title=${info.title}>${info.title}</div>
                <div class="preview-meta">
                  ${info.uploader && html`<span class="truncate">${info.uploader}</span>`}
                  ${info.duration && html`<span class=${info.uploader ? 'meta-dot' : ''}>${formatDuration(info.duration)}</span>`}
                  ${info.qualities?.[0] && html`<span class="meta-dot">${info.qualities[0].label}</span>`}
                  ${info.sourceMode === 'page' && html`<span class="badge">${L.pageSource}</span>`}
                </div>
              </div>
              ${info.hasSubtitles && html`
                <label class="pref-check">
                  <input
                    type="checkbox"
                    checked=${downloadSubtitles}
                    onChange=${e => setDownloadSubtitles(e.target.checked)}
                  />
                  <span>${L.subtitles}</span>
                </label>
              `}
            </div>
          `}

          ${downloadTask && html`
            <div class="progress-box">
              <div class="row-between">
                <span class="progress-label truncate">${downloadTask.message}</span>
                <button
                  type="button"
                  class="btn btn-sm btn-ghost"
                  onClick=${() => cancelTask(downloadTask.taskId)}
                >
                  ${L.cancel}
                </button>
              </div>
              <div class="progress-track">
                <div
                  class=${`progress-fill ${downloadTask.percent === null ? 'indeterminate' : ''}`}
                  style=${downloadTask.percent !== null ? { width: `${downloadTask.percent}%` } : undefined}
                />
              </div>
            </div>
          `}
        </section>

        ${history.length > 0 && html`
          <section class="section-block history-section">
            <div class="section-header">
              <span>${L.historyTitle}</span>
              <span>${history.length}</span>
            </div>
            <ul class="history-list">
              ${history.map(
                item => html`
                  <li key=${item.id} class="history-item">
                    <div class="history-icon">
                      <${Icon} name=${item.quality === 'audio' ? 'music' : 'film'} />
                    </div>
                    <div class="history-body">
                      <span class="history-title truncate" title=${item.title}>${item.title}</span>
                      <div class="history-meta">
                        ${item.platform && html`<span>${item.platform}</span>`}
                        ${item.quality && html`<span class=${item.platform ? 'meta-dot' : ''}>${item.quality}</span>`}
                        ${item.sizeBytes && html`<span class="meta-dot">${formatBytes(item.sizeBytes)}</span>`}
                      </div>
                    </div>
                    <div class="history-actions">
                      <button
                        type="button"
                        class="icon-btn"
                        title=${L.reveal}
                        aria-label=${L.reveal}
                        onClick=${() => handleReveal(item.filePath)}
                      >
                        <${Icon} name="folder" className="icon-sm" />
                      </button>
                      <button
                        type="button"
                        class="icon-btn"
                        title=${L.copyPath}
                        aria-label=${L.copyPath}
                        onClick=${() => handleCopyPath(item.filePath)}
                      >
                        <${Icon} name="copy" className="icon-sm" />
                      </button>
                      <button
                        type="button"
                        class="icon-btn danger"
                        title=${L.remove}
                        aria-label=${L.remove}
                        onClick=${() => handleRemoveHistory(item.id)}
                      >
                        <${Icon} name="trash" className="icon-sm" />
                      </button>
                    </div>
                  </li>
                `,
              )}
            </ul>
          </section>
        `}

        <footer class="footer-bar">
          <div class="footer-left">
            <button
              type="button"
              class="footer-dir"
              title=${`${L.saveTo}: ${settings.outputDir || ''}`}
              onClick=${chooseOutputDir}
            >
              <${Icon} name="folder" className="icon-sm" />
              <span class="truncate">${shortDirName(settings.outputDir)}</span>
            </button>
            ${deps && !missingAny && html`
              <span class="footer-sep" aria-hidden="true">·</span>
              <div class="env-pill">
                <span class="status-dot ok" />
                <span>yt-dlp ${deps.ytdlp.version || ''} · ffmpeg ${deps.ffmpeg.version || ''}</span>
                ${deps.ytdlp.managed && html`
                  <button
                    type="button"
                    class="btn btn-sm btn-ghost"
                    disabled=${Boolean(setupTask)}
                    onClick=${() => runSetup('yt-dlp')}
                  >
                    ${setupTask ? L.installing : L.updateYtdlp}
                  </button>
                `}
                <button
                  type="button"
                  class="icon-btn"
                  title=${L.recheck}
                  aria-label=${L.recheck}
                  disabled=${checkingDeps || Boolean(setupTask)}
                  onClick=${refreshDeps}
                >
                  <${Icon} name="refresh" className=${`icon-sm ${checkingDeps ? 'spin' : ''}`} />
                </button>
              </div>
            `}
          </div>
          <span>${L.disclaimer}</span>
        </footer>
      </div>
    `;
  }

  render(html`<${App} />`, document.getElementById('app'));
})();
