import { execFile, spawn } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { promisify } from 'node:util';
import { buildAugmentedPath, findWorkingExecutable } from './deps.mjs';
import { appendHistory, normalizeCookieBrowser, pluginDataDir, readState } from './store.mjs';

const execFileAsync = promisify(execFile);

const KNOWN_PLATFORMS = [
  { pattern: /(^|\.)bilibili\.com$|(^|\.)b23\.tv$/i, label: 'Bilibili' },
  { pattern: /(^|\.)douyin\.com$|(^|\.)iesdouyin\.com$/i, label: '抖音' },
  { pattern: /(^|\.)instagram\.com$/i, label: 'Instagram' },
  { pattern: /(^|\.)youtube\.com$|(^|\.)youtu\.be$/i, label: 'YouTube' },
  { pattern: /(^|\.)tiktok\.com$/i, label: 'TikTok' },
  { pattern: /(^|\.)x\.com$|(^|\.)twitter\.com$/i, label: 'X' },
  { pattern: /(^|\.)xiaohongshu\.com$|(^|\.)xhslink\.com$/i, label: '小红书' },
  { pattern: /(^|\.)vimeo\.com$/i, label: 'Vimeo' },
];

export function normalizeVideoUrl(parsed) {
  // Douyin web feeds (e.g. /jingxuan, /search, /user) open videos via ?modal_id=<id>,
  // while yt-dlp expects the canonical /video/<id> URL.
  if (/(^|\.)douyin\.com$/i.test(parsed.hostname)) {
    const modalId = parsed.searchParams.get('modal_id');
    if (modalId && /^\d{6,30}$/.test(modalId)) {
      return `https://www.douyin.com/video/${modalId}`;
    }
  }
  return parsed.href;
}

export function validateVideoUrl(raw) {
  if (typeof raw !== 'string') throw new Error('Please provide a valid HTTP(S) video URL.');
  const trimmed = raw.trim();
  if (!trimmed || trimmed.length > 4096 || /[\s\x00-\x1f\x7f]/.test(trimmed) || trimmed.startsWith('-')) {
    throw new Error('Invalid video URL.');
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new Error('Invalid video URL.');
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error('Only HTTP and HTTPS video URLs are supported.');
  }
  return normalizeVideoUrl(parsed);
}

export function detectPlatform(url) {
  try {
    const host = new URL(url).hostname;
    for (const item of KNOWN_PLATFORMS) {
      if (item.pattern.test(host)) return item.label;
    }
    return host.replace(/^www\./i, '');
  } catch {
    return '';
  }
}

export function isLikelyVideoPage(url) {
  if (typeof url !== 'string') return false;
  try {
    const host = new URL(url).hostname;
    return KNOWN_PLATFORMS.some(item => item.pattern.test(host));
  } catch {
    return false;
  }
}

export function summarizeQualities(formats) {
  if (!Array.isArray(formats)) return [];
  const byHeight = new Map();
  for (const fmt of formats) {
    const height = Number(fmt?.height);
    if (!Number.isFinite(height) || height < 144) continue;
    if (fmt.vcodec === 'none') continue;
    const size = Number(fmt.filesize || fmt.filesize_approx || 0);
    const fps = Number(fmt.fps || 0);
    const prev = byHeight.get(height);
    if (!prev || size > prev.size || fps > prev.fps) {
      byHeight.set(height, { height, fps: Math.round(fps) || undefined, size: size || undefined });
    }
  }
  return [...byHeight.values()]
    .sort((a, b) => b.height - a.height)
    .map(item => ({
      id: `${item.height}p`,
      height: item.height,
      label: item.height >= 2160 ? `${item.height}p (4K)` : item.height >= 1440 ? `${item.height}p (2K)` : `${item.height}p`,
      fps: item.fps,
      approxBytes: item.size,
    }));
}

export function parseProgressLine(line) {
  const downloadMatch = line.match(
    /\[download\]\s+(\d+(?:\.\d+)?)%(?:\s+of\s+~?(\S+))?(?:\s+at\s+(\S+))?(?:\s+ETA\s+(\S+))?/i,
  );
  if (downloadMatch) {
    return {
      stage: 'downloading',
      percent: Math.min(100, Math.max(0, Number(downloadMatch[1]))),
      total: downloadMatch[2] || undefined,
      speed: downloadMatch[3] || undefined,
      eta: downloadMatch[4] || undefined,
    };
  }
  if (/\[Merger\]|\[Fixup|\[ExtractAudio\]/i.test(line)) {
    return { stage: 'merging', percent: 100 };
  }
  if (/has already been downloaded/i.test(line)) {
    return { stage: 'exists', percent: 100 };
  }
  return null;
}

export function buildFormatArgs(quality = 'best', hasFfmpeg = true) {
  if (quality === 'audio') {
    return hasFfmpeg
      ? ['-f', 'bestaudio/best', '-x', '--audio-format', 'mp3', '--audio-quality', '0']
      : ['-f', 'bestaudio/best'];
  }
  const heightMatch = typeof quality === 'string' ? quality.match(/^(\d{3,4})p$/) : null;
  if (heightMatch) {
    const h = heightMatch[1];
    if (hasFfmpeg) {
      return [
        '-f',
        `bestvideo[height<=${h}]+bestaudio/best[height<=${h}]/best`,
        '--merge-output-format',
        'mp4',
      ];
    }
    return ['-f', `best[height<=${h}]/best`];
  }
  return hasFfmpeg
    ? ['-f', 'bestvideo+bestaudio/best', '--merge-output-format', 'mp4']
    : ['-f', 'best'];
}

export function isTwitterUrl(url) {
  try {
    return /(^|\.)x\.com$|(^|\.)twitter\.com$/i.test(new URL(url).hostname);
  } catch {
    return false;
  }
}

const TWO_LABEL_PUBLIC_SUFFIXES = new Set([
  'co.uk',
  'org.uk',
  'gov.uk',
  'ac.uk',
  'com.cn',
  'net.cn',
  'org.cn',
  'gov.cn',
  'edu.cn',
  'com.hk',
  'com.tw',
  'com.au',
  'com.sg',
  'co.jp',
  'ne.jp',
  'or.jp',
  'co.kr',
  'com.br',
]);

export function resolveCookieDomains(url) {
  let host = '';
  try {
    host = new URL(url).hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return [];
  }
  if (!host || !host.includes('.')) return [];
  if (host === 'x.com' || host.endsWith('.x.com') || host === 'twitter.com' || host.endsWith('.twitter.com')) {
    return ['x.com', 'twitter.com'];
  }
  const parts = host.split('.');
  const lastTwo = parts.slice(-2).join('.');
  const root =
    parts.length >= 3 && TWO_LABEL_PUBLIC_SUFFIXES.has(lastTwo)
      ? parts.slice(-3).join('.')
      : lastTwo;
  return [...new Set([host, root])];
}

export function formatNetscapeCookies(cookies) {
  const lines = ['# Netscape HTTP Cookie File'];
  for (const cookie of cookies || []) {
    if (!cookie || typeof cookie.name !== 'string' || typeof cookie.domain !== 'string') continue;
    const rawDomain = cookie.domain.trim();
    if (!rawDomain) continue;
    const includeSubdomains = rawDomain.startsWith('.') ? 'TRUE' : 'FALSE';
    const domain = cookie.httpOnly ? `#HttpOnly_${rawDomain}` : rawDomain;
    const path = typeof cookie.path === 'string' && cookie.path.startsWith('/') ? cookie.path : '/';
    const secure = cookie.secure ? 'TRUE' : 'FALSE';
    const expires =
      typeof cookie.expires === 'number' && Number.isFinite(cookie.expires) && cookie.expires > 0
        ? Math.floor(cookie.expires)
        : 0;
    const name = cookie.name.replace(/[\t\r\n]/g, '');
    const value = String(cookie.value ?? '').replace(/[\t\r\n]/g, '');
    if (!name) continue;
    lines.push([domain, includeSubdomains, path, secure, expires, name, value].join('\t'));
  }
  return `${lines.join('\n')}\n`;
}

function pruneStaleCookieFiles(dir) {
  const cutoff = Date.now() - 60 * 60 * 1000;
  try {
    for (const name of readdirSync(dir)) {
      if (!name.startsWith('cookies-') || !name.endsWith('.txt')) continue;
      const file = join(dir, name);
      try {
        if (statSync(file).mtimeMs < cutoff) rmSync(file, { force: true });
      } catch {
        // Ignore concurrent cleanup.
      }
    }
  } catch {
    // Ignore missing directory.
  }
}

async function withHostCookieFile(readCookies, url, run) {
  if (typeof readCookies !== 'function') return { used: false, permissionMissing: false };
  const domains = resolveCookieDomains(url);
  if (domains.length === 0) return { used: false, permissionMissing: false };
  let response;
  try {
    response = await readCookies(domains);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    if (/PLUGIN_PERMISSION_REQUIRED/i.test(message)) {
      return { used: false, permissionMissing: true };
    }
    return { used: false, permissionMissing: false };
  }
  const cookies = Array.isArray(response?.cookies) ? response.cookies : Array.isArray(response) ? response : [];
  if (cookies.length === 0) return { used: false, permissionMissing: false };
  const cookieDir = join(pluginDataDir(), 'tmp');
  mkdirSync(cookieDir, { recursive: true, mode: 0o700 });
  pruneStaleCookieFiles(cookieDir);
  const cookieFile = join(cookieDir, `cookies-${process.pid}-${randomUUID()}.txt`);
  try {
    writeFileSync(cookieFile, formatNetscapeCookies(cookies), { mode: 0o600, flag: 'wx' });
    const value = await run(cookieFile);
    return { used: true, permissionMissing: false, value };
  } finally {
    rmSync(cookieFile, { force: true });
  }
}

export function resolveCookieBrowser(cookieBrowser) {
  const normalized = normalizeCookieBrowser(cookieBrowser);
  if (normalized === 'none') return { browser: '', allowFallback: false };
  return { browser: normalized, allowFallback: true };
}

export function isCookieReadError(text) {
  return /(could not find .* cookies|could not copy .* cookie|failed to decrypt|dpapi|database is locked|permissionerror|operation not permitted|keychain|keyring|secretstorage|browser cookie)/i.test(
    String(text || ''),
  );
}

function commonArgs({ browser, ffmpegPath, extraArgs = [] }) {
  const args = ['--no-playlist', '--no-warnings'];
  if (browser) args.push('--cookies-from-browser', browser);
  if (ffmpegPath) args.push('--ffmpeg-location', dirname(ffmpegPath));
  if (extraArgs.length > 0) args.push(...extraArgs);
  return args;
}

function formatYtdlpError(raw, { hasCookieBrowser = false, permissionMissing = false } = {}) {
  const text = String(raw || '').trim();
  const errorLine =
    text
      .split(/\r?\n/)
      .reverse()
      .find(line => /ERROR:/i.test(line)) || text.split(/\r?\n/).at(-1) || 'yt-dlp failed';
  const cleaned = errorLine.replace(/^ERROR:\s*/i, '').trim();
  if (!hasCookieBrowser && /(fresh cookies|cookies-from-browser|sign in|login required|http error 412|http error 403|age-restricted|nsfw|rate-limit)/i.test(cleaned)) {
    return permissionMissing
      ? `${cleaned} — 该视频需要登录态，请点击顶部权限图标授权“读取浏览器完整 Cookie”，或在当前浏览器标签页打开该视频后重试。`
      : `${cleaned} — 该视频需要登录态，请先在当前浏览器标签页打开该视频页面后重试。`;
  }
  return cleaned;
}

export async function inspectVideo(rawUrl, options = {}) {
  const url = validateVideoUrl(rawUrl);
  const { path: ytdlpPath } = await findWorkingExecutable('yt-dlp', ['--version']);
  if (!ytdlpPath) throw new Error('yt-dlp is not installed. Run setup first.');
  const { path: ffmpegPath } = await findWorkingExecutable('ffmpeg', ['-version']);
  const { browser, allowFallback } = resolveCookieBrowser(options.cookieBrowser);

  const runInspect = async (activeBrowser, extraArgs = []) => {
    const args = [...commonArgs({ browser: activeBrowser, ffmpegPath, extraArgs }), '--dump-single-json', '--', url];
    const result = await execFileAsync(ytdlpPath, args, {
      timeout: 45_000,
      maxBuffer: 16 * 1024 * 1024,
      env: { ...process.env, PATH: buildAugmentedPath() },
    });
    return result.stdout;
  };

  let stdout;
  let activeBrowser = browser;
  let permissionMissing = false;
  let lastError;
  if (!activeBrowser && options.readCookies) {
    try {
      const cookieAttempt = await withHostCookieFile(options.readCookies, url, cookieFile =>
        runInspect('', ['--cookies', cookieFile]),
      );
      permissionMissing = cookieAttempt.permissionMissing;
      if (cookieAttempt.used) stdout = cookieAttempt.value;
    } catch (cookieError) {
      lastError = cookieError;
    }
  }
  if (stdout === undefined) {
    try {
      stdout = await runInspect(activeBrowser);
    } catch (error) {
      lastError = error;
      const stderr = error?.stderr || error?.message || '';
      if (activeBrowser && allowFallback && isCookieReadError(stderr)) {
        activeBrowser = '';
        try {
          stdout = await runInspect('');
        } catch (retryError) {
          lastError = retryError;
        }
      }
      if (stdout === undefined && !activeBrowser && isTwitterUrl(url)) {
        try {
          stdout = await runInspect('', ['--extractor-args', 'twitter:api=syndication']);
        } catch (syndicationError) {
          lastError = syndicationError;
        }
      }
    }
  }
  if (stdout === undefined) {
    throw new Error(
      formatYtdlpError(lastError?.stderr || lastError?.message, {
        hasCookieBrowser: Boolean(activeBrowser),
        permissionMissing,
      }),
    );
  }

  const data = JSON.parse(stdout);
  const thumbnail =
    typeof data.thumbnail === 'string' && /^https:\/\//i.test(data.thumbnail)
      ? data.thumbnail
      : undefined;

  return {
    url,
    id: String(data.id || ''),
    title: String(data.title || 'Untitled'),
    uploader: String(data.uploader || data.channel || ''),
    platform: detectPlatform(url) || String(data.extractor_key || ''),
    duration: Number.isFinite(Number(data.duration)) ? Number(data.duration) : undefined,
    thumbnail,
    qualities: summarizeQualities(data.formats),
    hasSubtitles: Boolean(
      (data.subtitles && Object.keys(data.subtitles).length > 0) ||
        (data.automatic_captions && Object.keys(data.automatic_captions).length > 0),
    ),
    hasFfmpeg: Boolean(ffmpegPath),
  };
}

export async function downloadVideo(input, onProgress, signal) {
  const url = validateVideoUrl(input?.url);
  const { path: ytdlpPath } = await findWorkingExecutable('yt-dlp', ['--version']);
  if (!ytdlpPath) throw new Error('yt-dlp is not installed. Run setup first.');
  const { path: ffmpegPath } = await findWorkingExecutable('ffmpeg', ['-version']);
  const state = readState();

  const outputDir = resolve(
    typeof input?.outputDir === 'string' && input.outputDir.trim()
      ? input.outputDir.trim()
      : state.settings.outputDir,
  );
  mkdirSync(outputDir, { recursive: true });

  const quality = typeof input?.quality === 'string' ? input.quality : 'best';
  const { browser, allowFallback } = resolveCookieBrowser(input?.cookieBrowser);
  const subtitles = Boolean(input?.subtitles);

  const marker = '__MEARL_FILEPATH__:';
  const runDownload = (activeBrowser, extraArgs = []) => {
    const args = [
      ...commonArgs({ browser: activeBrowser, ffmpegPath, extraArgs }),
      ...buildFormatArgs(quality, Boolean(ffmpegPath)),
      '--newline',
      '--progress',
      '--no-overwrites',
      '-o',
      joinOutputTemplate(outputDir),
      '--print',
      `after_move:${marker}%(filepath)s`,
    ];

    if (subtitles) {
      args.push('--write-subs', '--write-auto-subs', '--sub-langs', 'zh.*,en.*,all,-live_chat');
    }
    args.push('--', url);

    return new Promise((resolvePromise, rejectPromise) => {
      const child = spawn(ytdlpPath, args, {
        env: { ...process.env, PATH: buildAugmentedPath() },
        stdio: ['ignore', 'pipe', 'pipe'],
      });

      let detectedPath = '';
      const errors = [];

      const handleLines = (chunk, isStderr) => {
        for (const raw of chunk.toString('utf8').split(/\r?\n/)) {
          const line = raw.trim();
          if (!line) continue;
          if (line.startsWith(marker)) {
            detectedPath = line.slice(marker.length).trim();
            continue;
          }
          if (isStderr) {
            errors.push(line);
            if (errors.length > 12) errors.shift();
          }
          const progress = parseProgressLine(line);
          if (progress) {
            if (progress.stage === 'downloading') {
              const parts = [`${progress.percent.toFixed(1)}%`];
              if (progress.total) parts.push(progress.total);
              if (progress.speed) parts.push(progress.speed);
              if (progress.eta) parts.push(`ETA ${progress.eta}`);
              onProgress?.(`Downloading ${parts.join(' · ')}`);
            } else if (progress.stage === 'merging') {
              onProgress?.('Merging video and audio...');
            } else if (progress.stage === 'exists') {
              onProgress?.('File already exists');
            }
          }
        }
      };

      child.stdout.on('data', chunk => handleLines(chunk, false));
      child.stderr.on('data', chunk => handleLines(chunk, true));

      const onAbort = () => child.kill('SIGTERM');
      signal?.addEventListener('abort', onAbort, { once: true });

      child.on('error', error => {
        signal?.removeEventListener('abort', onAbort);
        rejectPromise(error);
      });
      child.on('close', code => {
        signal?.removeEventListener('abort', onAbort);
        if (signal?.aborted) {
          rejectPromise(new Error('Download cancelled'));
          return;
        }
        if (code === 0) {
          resolvePromise({ filePath: detectedPath });
        } else {
          rejectPromise(Object.assign(new Error(errors.join('\n') || `yt-dlp exited with ${code}`), { stderr: errors.join('\n') }));
        }
      });
    });
  };

  onProgress?.('Starting download...');

  let filePath = '';
  let downloaded = false;
  let activeBrowser = browser;
  let permissionMissing = false;
  let lastError;
  if (!activeBrowser && input?.readCookies) {
    try {
      const cookieAttempt = await withHostCookieFile(input.readCookies, url, cookieFile =>
        runDownload('', ['--cookies', cookieFile]),
      );
      permissionMissing = cookieAttempt.permissionMissing;
      if (cookieAttempt.used) {
        ({ filePath } = cookieAttempt.value);
        downloaded = true;
      }
    } catch (cookieError) {
      if (signal?.aborted) throw cookieError;
      lastError = cookieError;
    }
  }
  if (!downloaded) {
    try {
      ({ filePath } = await runDownload(activeBrowser));
      downloaded = true;
    } catch (error) {
      if (signal?.aborted) throw error;
      lastError = error;
      const stderr = error?.stderr || error?.message || '';
      if (activeBrowser && allowFallback && isCookieReadError(stderr)) {
        activeBrowser = '';
        onProgress?.('Retrying without browser cookies...');
        try {
          ({ filePath } = await runDownload(''));
          downloaded = true;
        } catch (retryError) {
          if (signal?.aborted) throw retryError;
          lastError = retryError;
        }
      }
      if (!downloaded && !activeBrowser && isTwitterUrl(url)) {
        onProgress?.('Retrying via X syndication API...');
        try {
          ({ filePath } = await runDownload('', ['--extractor-args', 'twitter:api=syndication']));
          downloaded = true;
        } catch (syndicationError) {
          if (signal?.aborted) throw syndicationError;
          lastError = syndicationError;
        }
      }
    }
  }
  if (!downloaded) {
    throw new Error(
      formatYtdlpError(lastError?.stderr || lastError?.message, {
        hasCookieBrowser: Boolean(activeBrowser),
        permissionMissing,
      }),
    );
  }

  let sizeBytes;
  if (filePath && existsSync(filePath)) {
    try {
      sizeBytes = statSync(filePath).size;
    } catch {
      // Ignore stat error.
    }
  }

  const record = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    url,
    title: typeof input?.title === 'string' && input.title.trim() ? input.title.trim() : filePath ? basename(filePath) : url,
    platform: detectPlatform(url),
    quality,
    filePath: filePath || outputDir,
    fileName: filePath ? basename(filePath) : '',
    outputDir,
    sizeBytes,
    downloadedAt: new Date().toISOString(),
  };
  appendHistory(record);
  return record;
}

function joinOutputTemplate(outputDir) {
  const escaped = outputDir.replace(/[\\/]+$/, '').replaceAll('%', '%%');
  return `${escaped}/%(title).120s [%(id)s].%(ext)s`;
}

export async function revealFile(filePath) {
  if (typeof filePath !== 'string' || !filePath.trim()) {
    throw new Error('Missing file path');
  }
  const target = resolve(filePath.trim());
  const state = readState();
  const allowedDir = resolve(state.settings.outputDir);
  const inHistory = state.history.some(item => resolve(item.filePath) === target);
  const inOutputDir = target === allowedDir || target.startsWith(`${allowedDir}/`) || target.startsWith(`${allowedDir}\\`);
  if (!inHistory && !inOutputDir) {
    throw new Error('Only downloaded files can be revealed.');
  }
  let revealTarget = target;
  if (!existsSync(revealTarget)) {
    const parent = dirname(revealTarget);
    if (parent === revealTarget || !existsSync(parent)) {
      throw new Error('File or folder no longer exists');
    }
    revealTarget = parent;
  }
  if (process.platform === 'darwin') {
    await execFileAsync('open', ['-R', revealTarget]);
  } else if (process.platform === 'win32') {
    await execFileAsync('explorer', [`/select,${revealTarget}`]);
  } else {
    await execFileAsync('xdg-open', [statSync(revealTarget).isDirectory() ? revealTarget : dirname(revealTarget)]);
  }
  return { ok: true, path: revealTarget };
}
