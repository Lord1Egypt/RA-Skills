#!/usr/bin/env node
'use strict';

/**
 * Uses an explicitly configured yt-dlp executable with a verified digest.
 * and array args to prevent command injection. Never passes user-controlled
 * strings as the command argument.
 */

/**
 * clip — Extract media from social media URLs
 * Uses yt-dlp to download images, videos, and GIFs from 1000+ sites
 * Downloads locally; a separate approved operation can publish a saved clip.
 */

const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('node:os');
const { createHash } = require('node:crypto');

// ── Config ────────────────────────────────────────────────────────────────────

const MAX_DIRECT_SEND = 50 * 1024 * 1024; // 50MB — Telegram bot API limit

// ── Args ──────────────────────────────────────────────────────────────────────

const args = process.argv.slice(2);
const url = args.find(a => !a.startsWith('--'));
const outputDir = path.resolve(args.find(a => a.startsWith('--output-dir='))?.slice(13) ||
  path.join(os.homedir(), '.openclaw', 'clip-media'));
const showTitle = args.includes('--title');
const showInfo = args.includes('--info');
const listSites = args.includes('--list-sites');
const listTypes = args.includes('--list-types') && url;
const testMode = args.includes('--test');
const noUpload = args.includes('--no-upload');
const confirmUpload = args.includes('--confirm-upload');
const cloudProvider = args.find(a => a.startsWith('--cloud='))?.split('=')[1] || null;
const uploadFile = args.find(a => a.startsWith('--upload-file='))?.slice(14);
const directSend = !args.includes('--no-direct-send');

if (args.some(arg => /^--cookies(?:-from-browser)?(?:=|$)/.test(arg))) {
  console.error('Browser and cookie-file credentials are not supported');
  process.exit(1);
}
if (uploadFile) {
  if (url || noUpload || !confirmUpload || !['tmpfiles', 'transfer'].includes(cloudProvider)) {
    console.error('Usage: --upload-file=<local clip> --cloud=tmpfiles|transfer --confirm-upload');
    process.exit(1);
  }
  uploadClip(uploadFile, cloudProvider).catch(error => { console.error(error.message); process.exitCode = 1; });
} else {
if (args.includes('--upload') || confirmUpload || cloudProvider) {
  console.error('Downloads are local. Approve a specific downloaded file with --upload-file in a separate command.');
  process.exit(1);
}
if (!url && !listSites) {
  console.error('Usage: extract.js <url> [--output-dir=<dir>] [--title] [--info] [--test]');
  console.error('       extract.js --list-sites');
  console.error('       extract.js --list-types <url>');
  process.exit(1);
}
if (url) {
  const target = new URL(url);
  if (!['http:', 'https:'].includes(target.protocol) || target.username || target.password) {
    console.error('Use a public HTTP(S) media URL without embedded credentials');
    process.exit(1);
  }
}

if (listSites) {
  try {
    const output = runDownloader(['--list-extractors']);
    const sites = output.trim().split('\n').filter(s => s.trim());
    const total = sites.length;

    // Known platform categories for organized display
    const categories = {
      '🎬 Video Platforms': [
        'youtube', 'tiktok', 'twitch', 'vimeo', 'dailymotion', 'facebook',
        'instagram', 'twitter', 'reddit', 'rumble', 'odysee', 'lbry',
        'peertube', 'bilibili', 'niconico', 'dlive', 'kick', 'trovo',
        'caffeine', 'mixch', 'showroom', 'openrec', 'chaturbate', 'cam4',
        'camsoda', 'bongacams', 'fux', 'stripchat', 'teevio', 'goodgame',
        'livestream', 'youtube', 'tiktok', 'twitch', 'vimeo', 'dailymotion',
        'facebook', 'instagram', 'twitter', 'reddit', 'rumble', 'odysee',
        'peertube', 'bilibili', 'niconico', 'dlive', 'kick', 'trovo',
        'caffeine', 'mixch', 'showroom', 'openrec', 'chaturbate', 'cam4',
        'camsoda', 'bongacams', 'fux', 'stripchat', 'teevio', 'goodgame',
        'livestream'
      ],
      '📸 Photo & Image': [
        'imgur', 'pinterest', 'flickr', 'tumblr', '9gag', 'deviantart',
        'unsplash', 'pexels', 'pixabay', 'giphy', 'redgifs', 'scrolller',
        'instagram', 'twitter', 'reddit', 'tumblr', 'imgur', 'pinterest',
        'flickr', 'deviantart', 'unsplash', 'pexels', 'pixabay', 'giphy',
        'redgifs', 'scrolller'
      ],
      '🎵 Music & Audio': [
        'soundcloud', 'spotify', 'bandcamp', 'soundgasm', 'vocaroo', 'audius',
        'audiomack', 'mixcloud', 'jamendo', 'idagio', 'qqmusic', 'jiosaavn',
        'zingmp3', 'yandexmusic', 'lastfm', 'soundcloud', 'bandcamp',
        'soundgasm', 'vocaroo', 'audius', 'audiomack', 'mixcloud', 'jamendo',
        'idagio', 'qqmusic', 'jiosaavn', 'zingmp3', 'yandexmusic'
      ],
      '💬 Social Media': [
        'facebook', 'instagram', 'twitter', 'reddit', 'tumblr', 'linkedin',
        'tiktok', 'bluesky', 'mastodon', 'gab', 'gettr', 'parler',
        'truthsocial', 'weibo', 'telegram', 'facebook', 'instagram',
        'twitter', 'reddit', 'tumblr', 'linkedin', 'tiktok', 'bluesky',
        'mastodon', 'gab', 'gettr', 'parler', 'truthsocial', 'weibo',
        'telegram'
      ],
      '📺 Streaming & VOD': [
        'netflix', 'hulu', 'hbomax', 'disney', 'amazon', 'appletv',
        'paramount', 'peacock', 'crunchyroll', 'hidive', 'funimation',
        'crave', 'pluto', 'tubi', 'crackle', 'freevee', 'rakuten',
        'mbc', 'sbs', 'tving', 'wavve', 'tver', 'niconico', 'abematv',
        'dmm', 'globo', 'globoplay', 'canalplus', 'canal13', 'caracol',
        'rti', 'telefe', 'eltrece'
      ],
      '📰 News & Broadcasting': [
        'cnn', 'bbc', 'aljazeera', 'rt', 'cgtn', 'nhk', 'arte', 'dw',
        'francetv', 'raiprime', 'rtve', 'nrk', 'svt', 'yle', 'cbcgem',
        'itv', 'skynews', 'foxnews', 'cbsnews', 'nbcnews', 'espn',
        'nbcsports', 'foxsports', 'discoveryplus', 'history', 'natgeo',
        'sciencechannel'
      ],
      '🎓 Education': [
        'khanacademy', 'coursera', 'udemy', 'frontendmasters', 'pluralsight',
        'lynda', 'linkedinlearning', 'egghead', 'laracasts', 'skillshare',
        'edx', 'safari', 'teachable', 'mitocw', 'ted', 'bigthink',
        'digitalconcerthall'
      ],
      '🎙️ Podcasts': [
        'applemusic', 'applepodcasts', 'spotify', 'googlepodcasts', 'stitcher',
        'simplecast', 'art19', 'megaphone', 'podomatic', 'podbay', 'podchaser',
        'radiofrance', 'npr', 'bbcradio', 'iheartradio', 'tunein', 'radiko',
        'polskieradio'
      ],
      '🌍 Regional': [
        'bilibili', 'douyin', 'xiaohongshu', 'kuaishou', 'youku', 'iqiyi',
        'tencentvideo', 'sohu', 'tudou', 'niconico', 'abematv', 'tver',
        'dmm', 'giao', 'mangotv', 'iqcom', 'viu', 'viki', 'ondemandkorea',
        'trueid', 'zee5', 'sonyliv', 'jiosaavn', 'hungama', 'tarangplus',
        'mxplayer', 'arirang', 'sbs', 'tving', 'wavve', 'chzzk', 'naver',
        'nrk', 'dr', 'svt', 'yle', 'tv2', 'prosieben', 'rtl', 'zdf',
        'arte', 'francetv', 'tf1', 'rai', 'mediaset', 'rtp', 'globo',
        'canalplus', 'canal13', 'caracol', 'rti', 'telefe', 'eltrece'
      ],
      '🔗 Cloud & File Sharing': [
        'googledrive', 'dropbox', 'onedrive', 'sharepoint', 'gofile',
        'streamable', 'vidyard', 'wistia', 'sproutvideo', 'vimeo',
        'cloudflarestream', 'mux', 'piksel', 'brightcove', 'jwplatform',
        'uplynk', 'nexx', 'glomex', 'bunnycdn', 'filemoon', 'vidflex'
      ],
      '👤 Personal & User Content': [
        'youtube', 'instagram', 'twitter', 'tiktok', 'reddit', 'tumblr',
        'flickr', 'deviantart', 'soundcloud', 'bandcamp', 'mixcloud',
        'patreon', 'onlyfans', 'fanvue', 'fansly'
      ],
      '🎲 Niche & Alternative': [
        'bitchute', 'gab', 'gettr', 'parler', 'truthsocial', 'rumble',
        'odysee', 'peertube', 'voicy', 'freesound', 'freespeech',
        'newgrounds', 'gamespot', 'gamejolt', 'rokfin', 'minds',
        'worldstarhiphop', 'tmz', 'dailymail', 'buzzfeed', 'voxmedia',
        'insider', 'businessinsider', 'thesun', 'dailywire', 'theintercept',
        'democracynow', 'theguardian', 'nytimes', 'washingtonpost',
        'lemonde', 'elpais', 'ilpost', 'internazionale', 'expressen',
        'dagbladet', 'huffpost', 'inc', 'weatherchannel'
      ],
      '🏛️ Government & Public': [
        'cspan', 'senategov', 'europarl', 'parliamentlive', 'sangiin',
        'folketinget', 'bundesliga', 'wimbledon', 'pgatour', 'nrlltv',
        'mlb', 'mlbtv', 'espnsports', 'nbcsports', 'foxsports',
        'tennistv', 'masters'
      ],
      '🧩 Other': [
        'generic', 'html5', 'archive', 'internetarchive', 'webarchive',
        'slideshare', 'slidelive'
      ]
    };

    // Build lookup: extractor name → category
    const nameToCategory = {};
    for (const [cat, names] of Object.entries(categories)) {
      for (const name of names) {
        nameToCategory[name] = cat;
      }
    }

    // Group sites by category
    const byCategory = {};
    for (const cat of Object.keys(categories)) {
      byCategory[cat] = [];
    }

    const uncategorized = [];
    for (const site of sites) {
      const cleanName = site.replace(/\s*\(CURRENTLY BROKEN\)/g, '').trim().toLowerCase();
      const matchName = cleanName.split(':')[0].toLowerCase();
      if (nameToCategory[matchName] || nameToCategory[cleanName]) {
        const cat = nameToCategory[matchName] || nameToCategory[cleanName];
        byCategory[cat].push(site);
      } else {
        uncategorized.push(site);
      }
    }

    console.log(`yt-dlp supports ${total} extractors (\u2705 working + broken marked)`);
    console.log('');

    let shown = 0;
    for (const [cat, sitesInCat] of Object.entries(byCategory)) {
      if (sitesInCat.length === 0) continue;
      const sorted = sitesInCat.sort();
      console.log(`${cat} (${sorted.length}):`);
      const maxShow = Math.min(sorted.length, 30);
      for (let i = 0; i < maxShow; i++) {
        console.log(`  • ${sorted[i]}`);
      }
      if (sorted.length > maxShow) {
        console.log(`  ... and ${sorted.length - maxShow} more`);
      }
      console.log('');
      shown += sorted.length;
    }

    if (uncategorized.length > 0) {
      console.log(`📦 Other / Uncategorized (${uncategorized.length}):`);
      const maxShow = Math.min(uncategorized.length, 30);
      for (let i = 0; i < maxShow; i++) {
        console.log(`  • ${uncategorized[i]}`);
      }
      if (uncategorized.length > maxShow) {
        console.log(`  ... and ${uncategorized.length - maxShow} more`);
      }
      console.log('');
      shown += uncategorized.length;
    }

    console.log(`Total categorized: ${shown} / ${total}`);
    console.log('');
    console.log('💡 Tip: To test if a specific URL is supported, run:');
    console.log('   node extract.js --list-types <url>');
    console.log('');
    console.log('📋 Top 50 most commonly used:');
    console.log('   YouTube, TikTok, Instagram, X/Twitter, Facebook, Reddit,');
    console.log('   Twitch, Vimeo, Dailymotion, Rumble, SoundCloud, Bandcamp,');
    console.log('   Pinterest, Imgur, Tumblr, Flickr, LinkedIn, Bluesky, Telegram,');
    console.log('   Kick, Odysee, PeerTube, Bilibili, Niconico, Weibo, CNN, BBC,');
    console.log('   Al Jazeera, TED, Khan Academy, Udemy, Coursera, Netflix,');
    console.log('   HBO Max, Disney+, Amazon Prime, Apple TV+, Crunchyroll,');
    console.log('   HiDive, Tubi, Google Drive, Dropbox, Streamable, Wistia,');
    console.log('   Giphy, RedGifs, 9GAG, DeviantArt');

  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
  process.exit(process.exitCode || 0);
}
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function runDownloader(args) {
  const binary = process.env.CLIP_MEDIA_YTDLP;
  const digest = process.env.CLIP_MEDIA_YTDLP_SHA256;
  if (!binary || !path.isAbsolute(binary) || !/^[a-f0-9]{64}$/.test(digest ?? '')) {
    throw new Error('Configure an absolute verified yt-dlp executable and SHA-256 digest');
  }
  const executable = fs.realpathSync(binary);
  const actual = createHash('sha256').update(fs.readFileSync(executable)).digest('hex');
  if (actual !== digest) throw new Error('yt-dlp executable digest does not match');
  const env = { ...process.env };
  for (const key of Object.keys(env)) {
    if (/^(PYTHON|NODE_OPTIONS$|LD_|DYLD_)/i.test(key)) delete env[key];
  }
  return execFileSync(executable, ['--ignore-config', '--no-plugin-dirs', '--no-remote-components',
    '--no-playlist', ...args], { cwd: os.homedir(), env, encoding: 'utf8', timeout: 120000, maxBuffer: 4 * 1024 * 1024 });
}

function ensureDir(dir) {
  let existing = dir;
  while (!fs.existsSync(existing)) existing = path.dirname(existing);
  if (path.relative(existing, fs.realpathSync(existing))) throw new Error('Linked output directory is not supported');
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
}

// ── Cloud Upload ──────────────────────────────────────────────────────────────

async function uploadClip(file, provider) {
  const absolute = path.resolve(file);
  const relative = path.relative(outputDir, absolute);
  if (!/^clip-[\w-]+[\\/]media\.[a-z0-9]{1,10}$/i.test(relative) ||
      path.relative(absolute, fs.realpathSync(absolute))) {
    throw new Error('Select an exact downloaded clip from the configured output directory');
  }
  const stat = fs.lstatSync(absolute);
  if (!stat.isFile() || stat.nlink !== 1 || stat.size > MAX_DIRECT_SEND) {
    throw new Error('Only regular clip files up to 50 MiB can be uploaded');
  }
  const blob = await fs.openAsBlob(absolute);
  const multipart = provider === 'tmpfiles';
  const host = multipart ? 'tmpfiles.org' : 'transfer.sh';
  const filename = path.basename(absolute);
  const form = new FormData();
  form.set('file', blob, filename);
  console.error(`Publishing ${absolute} to ${host}; anyone with the link may be able to access it.`);
  const response = await fetch(`https://${host}/${multipart ? 'api/v1/upload' : filename}`, {
    method: multipart ? 'POST' : 'PUT', body: multipart ? form : blob,
    redirect: 'error', signal: AbortSignal.timeout(120000)
  });
  if (!response.ok) throw new Error(`Upload to ${host} failed (HTTP ${response.status})`);
  const chunks = [];
  let total = 0;
  for await (const chunk of response.body) {
    total += chunk.length;
    if (total > 65536) throw new Error('Upload response is too large');
    chunks.push(chunk);
  }
  const output = Buffer.concat(chunks).toString('utf8').trim();
  const link = new URL(multipart ? JSON.parse(output).data.url : output);
  if (link.hostname !== host || !['http:', 'https:'].includes(link.protocol) ||
      link.username || link.password || link.port) throw new Error('Upload returned an unexpected link');
  link.protocol = 'https:';
  console.log(`Link: ${link.href}`);
}

// ── List types for a URL ──────────────────────────────────────────────────────

if (!uploadFile && listTypes) {
  try {
    const output = runDownloader(['--dump-single-json', '--skip-download', '--flat-playlist', '--playlist-end', '1', '--', url]);
    if (!output || !output.trim()) {
      console.error('Platform returned no public media.');
      process.exit(1);
    }
    const info = JSON.parse(output);

    if (info._type === 'playlist' && (!info.entries || info.entries.length === 0)) {
      console.log(`URL type: ${info.extractor_key || 'unknown'} (playlist with no entries)`);
      console.log('Hint: This platform may require authentication for full access.');
    } else if (info._type === 'url' || info._type === 'url_matched') {
      console.log(`URL type: ${info.extractor_key || 'unknown'}`);
      console.log(`Title: ${info.title || 'unknown'}`);
      console.log(`Format: ${info.ext || 'unknown'}`);
      if (info.duration) {
        const dur = `${Math.floor(info.duration / 60)}:${String(info.duration % 60).padStart(2, '0')}`;
        console.log(`Duration: ${dur}`);
      }
      if (info.filesize) {
        console.log(`Estimated size: ${(info.filesize / 1048576).toFixed(1)} MB`);
      }
    } else {
      console.log(`URL type: ${info._type} (${info.extractor_key || 'unknown'})`);
      if (info.title) console.log(`Title: ${info.title}`);
    }
  } catch (e) {
    console.error(`Error analyzing URL: ${e.message}`);
  }
  process.exit(process.exitCode || 0);
}

// ── Extract media ─────────────────────────────────────────────────────────────

if (!uploadFile) {
let info;
try {
  info = JSON.parse(runDownloader(['--skip-download', '-J', '--no-warnings', '--flat-playlist', '--playlist-end', '1', '--', url]));
} catch (e) {
  // Parse stderr for the actual error message
  const stderr = e.stderr ? e.stderr.toString() : '';
  const match = stderr.match(/ERROR:\s*\[([^\]]+)\]\s*(.+)$/m);
  if (match) {
    const platform = match[1];
    const msg = match[2].trim();
    console.error(`❌ ${platform} error: ${msg}`);
  } else {
    console.error(`❌ Failed to analyze URL: ${e.message}`);
  }
  process.exit(1);
}

if (!info || typeof info !== 'object') {
  console.error('❌ Could not determine URL type. Is the URL valid?');
  process.exit(1);
}

// Check for empty playlists (common with Instagram/X without cookies)
if (info._type === 'playlist' && (!info.entries || info.entries.length === 0)) {
  console.error(`❌ ${info.extractor_key || 'Platform'} returned empty playlist.`);
  console.error('   This platform may require authentication cookies.');
  process.exit(1);
}

const title = info.title || info.fulltitle || info.id || 'unknown';
const duration = info.duration ? `${Math.floor(info.duration / 60)}:${String(info.duration % 60).padStart(2, '0')}` : null;
const filesize = info.filesize ? `${(info.filesize / 1048576).toFixed(1)} MB` : null;

if (showInfo) {
  console.log(JSON.stringify(info, null, 2));
  process.exit(0);
}

if (showTitle) {
  let summary = `Title: ${title}`;
  if (duration) summary += `\nDuration: ${duration}`;
  if (filesize) summary += `\nSize: ${filesize}`;
  if (info.description) summary += `\nDescription: ${info.description.substring(0, 200)}`;
  console.log(summary);
  process.exit(0);
}

// Download the media
{
  try {
    if (testMode) {
      console.log(`Would save a local clip under: ${outputDir}`);
      console.log(`Title: ${title}`);
      if (duration) console.log(`Duration: ${duration}`);
      if (filesize) console.log(`Size: ${filesize}`);
      process.exit(0);
    }

    console.log(`Downloading: ${title}`);
    ensureDir(outputDir);
    const clipDir = fs.mkdtempSync(path.join(outputDir, 'clip-'));
    const template = path.join(clipDir.replace(/%/g, '%%'), 'media.%(ext)s');
    runDownloader(['-o', template, '--playlist-end', '1', '--restrict-filenames', '--no-overwrites',
      '--no-warnings', '--prefer-free-formats', '--', url]);
    const files = fs.readdirSync(clipDir, { withFileTypes: true })
      .filter(entry => entry.isFile() && /^media\.[a-z0-9]{1,10}$/i.test(entry.name));
    if (files.length !== 1) throw new Error(`Expected one downloaded media file in ${clipDir}`);
    const downloaded = path.join(clipDir, files[0].name);
    const stat = fs.lstatSync(downloaded);
    console.log(`Downloaded locally: ${downloaded}`);
    console.log(`Size: ${(stat.size / 1048576).toFixed(1)} MB`);
    if (directSend && stat.size <= MAX_DIRECT_SEND) console.log('This file is small enough to attach to chat.');
  } catch (e) {
    const stderr = e.stderr ? e.stderr.toString() : '';
    const match = stderr.match(/ERROR:\s*\[([^\]]+)\]\s*(.+)$/m);
    if (match) {
      console.error(`❌ ${match[1]} error: ${match[2].trim()}`);
    } else {
      console.error(`❌ Download failed: ${e.message}`);
    }
    process.exit(1);
  }
}
}
