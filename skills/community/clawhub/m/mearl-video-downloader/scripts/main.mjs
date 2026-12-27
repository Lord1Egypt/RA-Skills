import { inspectDependencies, setupDependencies } from './deps.mjs';
import { downloadPageMedia, extractFromActivePage } from './page-extractor.mjs';
import { readState, removeHistory, updateSettings } from './store.mjs';
import { downloadVideo, inspectVideo, revealFile } from './ytdlp.mjs';

export const name = 'video';
export const description = '通过本地 yt-dlp 与 ffmpeg 下载 Bilibili、抖音、Instagram、YouTube 等平台视频';

export const toolbox = {
  version: 1,
  displayMode: 'both',
  title: '视频下载',
  description: '通过本地 yt-dlp 下载 B站、抖音、Instagram、YouTube 等视频与音频',
  icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>',
  locales: {
    en: {
      title: 'Video Downloader',
      description: 'Download videos and audio from Bilibili, Douyin, Instagram, YouTube and more via yt-dlp',
    },
  },
  permissions: ['cookies.read'],
  page: {
    type: 'sandbox',
    runtime: 'preact',
    entry: 'assets/toolbox/index.html',
    commands: [
      'status',
      'setup',
      'info',
      'download',
      'state-get',
      'settings-save',
      'history-remove',
      'reveal',
    ],
  },
  order: 98,
};

export default function register(app) {
  app.command(
    'status',
    async () => inspectDependencies(),
    '检查本地 yt-dlp 和 ffmpeg 安装状态',
  );

  app.command(
    'setup [target]',
    async (input, context) => {
      const target = typeof input?.target === 'string' ? input.target : 'all';
      return setupDependencies(target, message => app.progress(message), context?.signal);
    },
    '一键安装缺失的 yt-dlp 或 ffmpeg（target: all | yt-dlp | ffmpeg）',
  );

  const readBrowserCookies = domains => app.invoke('plugin_read_cookies', { domains });

  app.command(
    'info <url>',
    async input => {
      try {
        return await inspectVideo(input.url, {
          cookieBrowser: input.cookieBrowser,
          readCookies: readBrowserCookies,
        });
      } catch (ytdlpError) {
        if (Number.isInteger(input?.tabId) && input.tabId > 0) {
          try {
            const pageInfo = await extractFromActivePage(app.invoke, input.tabId, input.url);
            if (pageInfo) return pageInfo;
          } catch {
            // Fall through to report the primary error if page extraction is unavailable.
          }
        }
        throw ytdlpError;
      }
    },
    '解析视频标题、作者与可用清晰度',
  );

  app.command(
    'download <url>',
    async (input, context) => {
      const progress = message => app.progress(message);
      if (input?.pageMedia?.videoUrl) {
        try {
          return await downloadPageMedia(
            input,
            {
              url: input.url,
              title: input.title,
              platform: input.platform,
              qualities: input.qualities,
              pageMedia: input.pageMedia,
            },
            progress,
            context?.signal,
          );
        } catch (cachedError) {
          if (context?.signal?.aborted) throw cachedError;
          if (Number.isInteger(input?.tabId) && input.tabId > 0) {
            const refreshed = await extractFromActivePage(app.invoke, input.tabId, input.url).catch(() => null);
            if (refreshed) {
              return downloadPageMedia(input, refreshed, progress, context?.signal);
            }
          }
          throw cachedError;
        }
      }
      try {
        return await downloadVideo(
          { ...input, readCookies: readBrowserCookies },
          progress,
          context?.signal,
        );
      } catch (ytdlpError) {
        if (!context?.signal?.aborted && Number.isInteger(input?.tabId) && input.tabId > 0) {
          progress('Extracting active page media stream...');
          const pageInfo = await extractFromActivePage(app.invoke, input.tabId, input.url).catch(() => null);
          if (pageInfo) {
            return downloadPageMedia(input, pageInfo, progress, context?.signal);
          }
        }
        throw ytdlpError;
      }
    },
    '下载视频或音频到本地目录',
  );

  app.toolboxCommand('state-get', async () => readState(), '读取下载器偏好与历史记录');
  app.toolboxCommand(
    'settings-save',
    async input => ({ settings: updateSettings(input) }),
    '保存下载目录、Cookie 来源与字幕偏好',
  );
  app.toolboxCommand(
    'history-remove',
    async input => ({ history: removeHistory(input?.id) }),
    '移除单条下载历史记录',
  );
  app.toolboxCommand(
    'reveal',
    async input => revealFile(input?.filePath),
    '在系统文件管理器中显示已下载文件',
  );
}
