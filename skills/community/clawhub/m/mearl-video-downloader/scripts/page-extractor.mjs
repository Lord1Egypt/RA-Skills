import { spawn } from 'node:child_process';
import { createWriteStream, existsSync, mkdirSync, renameSync, rmSync, statSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { buildAugmentedPath, findWorkingExecutable } from './deps.mjs';
import { appendHistory, readState } from './store.mjs';
import { detectPlatform, validateVideoUrl } from './ytdlp.mjs';

const STATIC_ASSET_RE = /\.(js|mjs|css|png|jpe?g|gif|webp|avif|svg|ico|woff2?|ttf|otf|json|vtt|srt)(\?|$)/i;

function isBlockedHost(hostname) {
  const host = hostname.toLowerCase().replace(/^\[|\]$/g, '');
  if (!host || host === 'localhost' || host.endsWith('.local') || host.endsWith('.internal')) return true;
  if (host === '::1' || host.startsWith('fe80:') || host.startsWith('fc') || host.startsWith('fd')) return true;
  const ipv4 = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (ipv4) {
    const [a, b] = [Number(ipv4[1]), Number(ipv4[2])];
    if (a === 0 || a === 10 || a === 127) return true;
    if (a === 169 && b === 254) return true;
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 192 && b === 168) return true;
    if (a === 100 && b >= 64 && b <= 127) return true;
  }
  return false;
}

export function validatePublicMediaUrl(raw) {
  if (typeof raw !== 'string') throw new Error('Invalid media URL.');
  const trimmed = raw.trim();
  if (!trimmed || trimmed.length > 8192 || /[\r\n\x00-\x1f\x7f]/.test(trimmed)) {
    throw new Error('Invalid media URL.');
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new Error('Invalid media URL.');
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error('Only HTTP(S) media URLs are supported.');
  }
  if (isBlockedHost(parsed.hostname)) {
    throw new Error('Local or private network media URLs are not allowed.');
  }
  return parsed.href;
}

/**
 * Extensible site adapter registry.
 * Platforms supported natively by yt-dlp use yt-dlp with authorized browser cookies;
 * add an entry here only for sites that require custom page-level stream matching.
 */
export const PAGE_MEDIA_ADAPTERS = [
  {
    id: 'generic',
    match: () => true,
    platform: '',
    mediaUrlRe: /(\.m3u8(\?|$)|\.mp4(\?|$)|\.webm(\?|$)|mime_type=video)/i,
    classifyStream: url => (/\.m3u8(\?|$)/i.test(url) ? 'hls' : 'combined'),
    pairKey: () => null,
    normalizeMediaUrl: url => url,
  },
];

export function selectPageAdapter(pageUrl) {
  let host = '';
  try {
    host = new URL(pageUrl).hostname;
  } catch {
    // Fallback to generic adapter.
  }
  return PAGE_MEDIA_ADAPTERS.find(adapter => adapter.match(host)) || PAGE_MEDIA_ADAPTERS.at(-1);
}

const PAGE_PROBE_EXPRESSION = `(() => {
  const videos = [...document.querySelectorAll('video')].map(v => {
    const r = v.getBoundingClientRect();
    const visibleW = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0));
    const visibleH = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
    const sources = [...v.querySelectorAll('source')].map(s => s.src).filter(Boolean);
    return {
      src: v.currentSrc || v.src || '',
      sources,
      paused: Boolean(v.paused),
      duration: Number.isFinite(v.duration) ? v.duration : 0,
      width: v.videoWidth || 0,
      height: v.videoHeight || 0,
      area: visibleW * visibleH,
    };
  });
  videos.sort((a, b) => {
    if (a.paused !== b.paused) return a.paused ? 1 : -1;
    return b.area - a.area;
  });
  const resources = performance
    .getEntriesByType('resource')
    .map(e => ({ name: e.name, type: e.initiatorType || '', startTime: e.startTime || 0 }))
    .slice(-150);
  const ogTitle = document.querySelector('meta[property="og:title"]')?.getAttribute('content') || '';
  const author = document.querySelector('meta[name="author"]')?.getAttribute('content') || '';
  return {
    pageUrl: location.href,
    title: ogTitle || document.title || '',
    author,
    primaryVideo: videos[0] || null,
    videos: videos.slice(0, 5),
    resources,
  };
})()`;

/**
 * Select the best downloadable stream(s) from DOM video sources and Performance resources.
 */
export function selectMediaFromProbe(probe, fallbackUrl) {
  const pageUrl = probe?.pageUrl || fallbackUrl;
  const adapter = selectPageAdapter(pageUrl);
  const primary = probe?.primaryVideo || null;

  // 1. Check direct non-blob <video> or <source> URLs first.
  const domCandidates = [];
  for (const video of probe?.videos || []) {
    for (const candidate of [video.src, ...(video.sources || [])]) {
      if (typeof candidate === 'string' && /^https?:\/\//i.test(candidate)) {
        domCandidates.push(candidate);
      }
    }
  }
  if (domCandidates.length > 0) {
    const url = adapter.normalizeMediaUrl(domCandidates[0]);
    const kind = adapter.classifyStream(url);
    return {
      adapterId: adapter.id,
      platform: adapter.platform || detectPlatform(pageUrl),
      streamType: kind === 'hls' ? 'hls' : 'single',
      videoUrl: url,
      audioUrl: undefined,
    };
  }

  // 2. Inspect Performance resources in reverse chronological order (newest active playback first).
  const seen = new Set();
  const candidates = [];
  for (const entry of [...(probe?.resources || [])].reverse()) {
    const raw = entry?.name;
    if (typeof raw !== 'string' || !/^https?:\/\//i.test(raw)) continue;
    if (STATIC_ASSET_RE.test(raw)) continue;
    if (!adapter.mediaUrlRe.test(raw)) continue;
    const normalized = adapter.normalizeMediaUrl(raw);
    if (seen.has(normalized)) continue;
    seen.add(normalized);
    candidates.push({
      url: normalized,
      kind: adapter.classifyStream(normalized),
      pairKey: adapter.pairKey(normalized),
    });
  }

  if (candidates.length === 0) return null;

  // Prefer HLS manifest if present.
  const hls = candidates.find(item => item.kind === 'hls');
  if (hls) {
    return {
      adapterId: adapter.id,
      platform: adapter.platform || detectPlatform(pageUrl),
      streamType: 'hls',
      videoUrl: hls.url,
      audioUrl: undefined,
    };
  }

  // Match paired DASH video + audio streams (e.g. Douyin media-video-* + media-audio-*).
  const latestVideo = candidates.find(item => item.kind === 'video');
  if (latestVideo) {
    const pairedAudio =
      (latestVideo.pairKey
        ? candidates.find(item => item.kind === 'audio' && item.pairKey === latestVideo.pairKey)
        : null) || candidates.find(item => item.kind === 'audio');
    return {
      adapterId: adapter.id,
      platform: adapter.platform || detectPlatform(pageUrl),
      streamType: pairedAudio ? 'dash' : 'single',
      videoUrl: latestVideo.url,
      audioUrl: pairedAudio?.url,
    };
  }

  const combined = candidates.find(item => item.kind === 'combined') || candidates[0];
  return {
    adapterId: adapter.id,
    platform: adapter.platform || detectPlatform(pageUrl),
    streamType: 'single',
    videoUrl: combined.url,
    audioUrl: undefined,
  };
}

function cleanPageTitle(rawTitle) {
  return String(rawTitle || '')
    .replace(/\s*[-_|]\s*(抖音|小红书|哔哩哔哩|bilibili|YouTube|Instagram|X).*$/i, '')
    .trim();
}

export async function extractFromActivePage(invoke, tabId, rawUrl) {
  if (!invoke || !Number.isInteger(tabId) || tabId <= 0) return null;
  const response = await invoke('page_eval', {
    tabId,
    executionWorld: 'isolated',
    worldId: 'video-downloader',
    expression: PAGE_PROBE_EXPRESSION,
  });
  const probe = response?.result ?? response;
  if (!probe || typeof probe !== 'object') return null;

  if (rawUrl && typeof probe.pageUrl === 'string' && probe.pageUrl) {
    try {
      const expected = validateVideoUrl(rawUrl);
      const actual = validateVideoUrl(probe.pageUrl);
      if (expected !== actual) return null;
    } catch {
      return null;
    }
  }

  const media = selectMediaFromProbe(probe, rawUrl);
  if (!media) return null;

  const primary = probe.primaryVideo;
  const height = Number(primary?.height) || 0;
  const qualities =
    height >= 144
      ? [
          {
            id: `${height}p`,
            height,
            label: height >= 2160 ? `${height}p (4K)` : height >= 1440 ? `${height}p (2K)` : `${height}p`,
          },
        ]
      : [];

  const { path: ffmpegPath } = await findWorkingExecutable('ffmpeg', ['-version']);

  return {
    url: validateVideoUrl(rawUrl || probe.pageUrl),
    id: `page-${Date.now().toString(36)}`,
    title: cleanPageTitle(probe.title) || 'Untitled',
    uploader: String(probe.author || ''),
    platform: media.platform || detectPlatform(rawUrl || probe.pageUrl),
    duration: primary?.duration > 0 ? primary.duration : undefined,
    qualities,
    hasSubtitles: false,
    hasFfmpeg: Boolean(ffmpegPath),
    sourceMode: 'page',
    pageMedia: {
      pageUrl: probe.pageUrl || rawUrl,
      streamType: media.streamType,
      videoUrl: media.videoUrl,
      audioUrl: media.audioUrl,
    },
  };
}

function sanitizeFilename(name) {
  return (
    String(name || 'video')
      .replace(/[<>:"/\\|?*\x00-\x1f]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 100) || 'video'
  );
}

function uniqueOutputPath(outputDir, baseName, ext) {
  let candidate = join(outputDir, `${baseName}.${ext}`);
  if (!existsSync(candidate)) return candidate;
  for (let i = 2; i < 1000; i += 1) {
    candidate = join(outputDir, `${baseName} (${i}).${ext}`);
    if (!existsSync(candidate)) return candidate;
  }
  return join(outputDir, `${baseName}-${Date.now()}.${ext}`);
}

async function fetchStreamToFile(url, destPath, referer, onProgress, label, signal) {
  const safeUrl = validatePublicMediaUrl(url);
  const safeReferer = referer ? validatePublicMediaUrl(referer) : '';
  const headers = {
    'User-Agent':
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  };
  if (safeReferer) headers.Referer = safeReferer;

  const response = await fetch(safeUrl, { headers, redirect: 'follow', signal });
  if (!response.ok || !response.body) {
    throw new Error(`Media download failed (HTTP ${response.status})`);
  }
  if (response.url) validatePublicMediaUrl(response.url);
  const totalBytes = Number(response.headers.get('content-length') || 0);
  let received = 0;
  let lastPercent = -1;

  const source = Readable.fromWeb(response.body);
  source.on('data', chunk => {
    received += chunk.length;
    if (totalBytes > 0) {
      const percent = Math.floor((received / totalBytes) * 100);
      if (percent >= lastPercent + 3 || percent === 100) {
        lastPercent = percent;
        const mb = (received / 1024 / 1024).toFixed(1);
        const totalMb = (totalBytes / 1024 / 1024).toFixed(1);
        onProgress?.(`${label} ${percent}% (${mb} / ${totalMb} MB)`);
      }
    }
  });
  await pipeline(source, createWriteStream(destPath));
}

function runFfmpeg(ffmpegPath, args, signal) {
  return new Promise((resolvePromise, rejectPromise) => {
    const child = spawn(ffmpegPath, args, {
      env: { ...process.env, PATH: buildAugmentedPath() },
      stdio: ['ignore', 'ignore', 'pipe'],
    });
    const errors = [];
    child.stderr.on('data', chunk => {
      for (const raw of chunk.toString('utf8').split(/\r?\n/)) {
        const line = raw.trim();
        if (line) {
          errors.push(line);
          if (errors.length > 8) errors.shift();
        }
      }
    });
    const onAbort = () => child.kill('SIGTERM');
    signal?.addEventListener('abort', onAbort, { once: true });
    child.on('error', err => {
      signal?.removeEventListener('abort', onAbort);
      rejectPromise(err);
    });
    child.on('close', code => {
      signal?.removeEventListener('abort', onAbort);
      if (signal?.aborted) rejectPromise(new Error('Download cancelled'));
      else if (code === 0) resolvePromise();
      else rejectPromise(new Error(errors.at(-1) || `ffmpeg exited with code ${code}`));
    });
  });
}

export async function downloadPageMedia(input, pageInfo, onProgress, signal) {
  const media = pageInfo?.pageMedia;
  if (!media?.videoUrl) throw new Error('No downloadable media stream found on active page.');
  const safeVideoUrl = validatePublicMediaUrl(media.videoUrl);
  const safeAudioUrl = media.audioUrl ? validatePublicMediaUrl(media.audioUrl) : undefined;
  const safeReferer = validatePublicMediaUrl(media.pageUrl || pageInfo.url);

  const state = readState();
  const outputDir = resolve(
    typeof input?.outputDir === 'string' && input.outputDir.trim()
      ? input.outputDir.trim()
      : state.settings.outputDir,
  );
  mkdirSync(outputDir, { recursive: true });

  const { path: ffmpegPath } = await findWorkingExecutable('ffmpeg', ['-version']);
  const quality = typeof input?.quality === 'string' ? input.quality : 'best';
  const audioOnly = quality === 'audio';
  const title = (typeof input?.title === 'string' && input.title.trim()) || pageInfo.title || 'video';
  const safeBase = sanitizeFilename(title);
  const token = `${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

  const tempFiles = [];
  let finalPath = '';

  try {
    if (media.streamType === 'hls') {
      if (!ffmpegPath) throw new Error('ffmpeg is required to download HLS (.m3u8) streams.');
      const ext = audioOnly ? 'mp3' : 'mp4';
      const tmpOut = join(outputDir, `.mearl-tmp-${token}.${ext}`);
      tempFiles.push(tmpOut);
      onProgress?.('Downloading HLS stream via ffmpeg...');
      const args = [
        '-y',
        '-protocol_whitelist',
        'http,https,tcp,tls,crypto',
        '-headers',
        `Referer: ${safeReferer}\r\n`,
        '-i',
        safeVideoUrl,
        ...(audioOnly ? ['-vn', '-c:a', 'libmp3lame', '-q:a', '2'] : ['-c', 'copy', '-movflags', '+faststart']),
        tmpOut,
      ];
      await runFfmpeg(ffmpegPath, args, signal);
      finalPath = uniqueOutputPath(outputDir, safeBase, ext);
      renameSync(tmpOut, finalPath);
    } else if (audioOnly) {
      const sourceUrl = safeAudioUrl || safeVideoUrl;
      const tmpIn = join(outputDir, `.mearl-tmp-a-${token}.media`);
      tempFiles.push(tmpIn);
      onProgress?.('Downloading audio stream...');
      await fetchStreamToFile(sourceUrl, tmpIn, safeReferer, onProgress, 'Downloading audio', signal);
      if (ffmpegPath) {
        const tmpOut = join(outputDir, `.mearl-tmp-out-${token}.mp3`);
        tempFiles.push(tmpOut);
        onProgress?.('Converting to MP3...');
        await runFfmpeg(ffmpegPath, ['-y', '-i', tmpIn, '-vn', '-c:a', 'libmp3lame', '-q:a', '2', tmpOut], signal);
        finalPath = uniqueOutputPath(outputDir, safeBase, 'mp3');
        renameSync(tmpOut, finalPath);
      } else {
        finalPath = uniqueOutputPath(outputDir, safeBase, safeAudioUrl ? 'm4a' : 'mp4');
        renameSync(tmpIn, finalPath);
      }
    } else if (media.streamType === 'dash' && safeAudioUrl) {
      if (!ffmpegPath) throw new Error('ffmpeg is required to merge video and audio streams.');
      const tmpVideo = join(outputDir, `.mearl-tmp-v-${token}.mp4`);
      const tmpAudio = join(outputDir, `.mearl-tmp-a-${token}.m4a`);
      const tmpOut = join(outputDir, `.mearl-tmp-out-${token}.mp4`);
      tempFiles.push(tmpVideo, tmpAudio, tmpOut);
      onProgress?.('Downloading video stream...');
      await fetchStreamToFile(safeVideoUrl, tmpVideo, safeReferer, onProgress, 'Downloading video', signal);
      onProgress?.('Downloading audio stream...');
      await fetchStreamToFile(safeAudioUrl, tmpAudio, safeReferer, onProgress, 'Downloading audio', signal);
      onProgress?.('Merging video and audio...');
      await runFfmpeg(
        ffmpegPath,
        ['-y', '-i', tmpVideo, '-i', tmpAudio, '-c', 'copy', '-movflags', '+faststart', tmpOut],
        signal,
      );
      finalPath = uniqueOutputPath(outputDir, safeBase, 'mp4');
      renameSync(tmpOut, finalPath);
    } else {
      const tmpOut = join(outputDir, `.mearl-tmp-out-${token}.mp4`);
      tempFiles.push(tmpOut);
      onProgress?.('Downloading video...');
      await fetchStreamToFile(safeVideoUrl, tmpOut, safeReferer, onProgress, 'Downloading', signal);
      finalPath = uniqueOutputPath(outputDir, safeBase, 'mp4');
      renameSync(tmpOut, finalPath);
    }
  } finally {
    for (const file of tempFiles) {
      try {
        if (existsSync(file)) rmSync(file, { force: true });
      } catch {
        // Ignore temp file cleanup errors.
      }
    }
  }

  let sizeBytes;
  if (finalPath && existsSync(finalPath)) {
    try {
      sizeBytes = statSync(finalPath).size;
    } catch {
      // Ignore stat errors.
    }
  }

  const record = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    url: pageInfo.url,
    title,
    platform: pageInfo.platform || detectPlatform(pageInfo.url),
    quality: audioOnly ? 'audio' : pageInfo.qualities?.[0]?.id || quality,
    filePath: finalPath,
    fileName: basename(finalPath),
    outputDir,
    sizeBytes,
    downloadedAt: new Date().toISOString(),
  };
  appendHistory(record);
  return record;
}
