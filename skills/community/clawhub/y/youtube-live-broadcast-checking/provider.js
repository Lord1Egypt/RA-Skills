const fs = require('fs');
const store = require('./store');

const MAX_RESPONSE_BYTES = 3 * 1024 * 1024;
const TIMEOUT_MS = 10000;
const MAX_CONCURRENT = 2;
const CIRCUIT_MS = 30 * 60 * 1000;
let activeRequests = 0;
let requestQueue = [];
let circuitUntil = 0;
const cache = new Map();

function now() { return Date.now(); }
function checkedAt(timezone) {
  try {
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: timezone,
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
      hour12: false, timeZoneName: 'longOffset'
    }).format(new Date()).replace('GMT', 'UTC');
  } catch {
    return new Date().toISOString();
  }
}
function isoCheckedAt(timezone) {
  const date = new Date();
  try {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone, year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
    }).formatToParts(date).reduce((a, p) => { if (p.type !== 'literal') a[p.type] = p.value; return a; }, {});
    const offset = getTimeZoneOffset(timezone, date);
    const sign = offset >= 0 ? '+' : '-';
    const absolute = Math.abs(offset);
    const hh = String(Math.floor(absolute / 60)).padStart(2, '0');
    const mm = String(absolute % 60).padStart(2, '0');
    return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}${sign}${hh}:${mm}`;
  } catch {
    return date.toISOString();
  }
}
function getTimeZoneOffset(timezone, date) {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: timezone, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
  }).formatToParts(date).reduce((a, p) => { if (p.type !== 'literal') a[p.type] = p.value; return a; }, {});
  const asUtc = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour, +parts.minute, +parts.second);
  return Math.round((asUtc - date.getTime()) / 60000);
}

function normalizeName(value) {
  return String(value || '')
    .normalize('NFKC')
    .replace(/[^\p{L}\p{N}]+/gu, '')
    .toLowerCase();
}

function isChannelId(value) {
  return /^UC[\w-]{20,}$/i.test(String(value || '').trim());
}

function parseChannelUrl(value) {
  const text = String(value || '').trim();
  const channelMatch = text.match(/youtube\.com\/channel\/(UC[\w-]+)/i);
  if (channelMatch) return { channelId: channelMatch[1] };
  const handleMatch = text.match(/youtube\.com\/@([^/?#]+)/i);
  if (handleMatch) return { handle: `@${decodeURIComponent(handleMatch[1])}` };
  const streamsMatch = text.match(/youtube\.com\/(?:@([^/?#]+)|channel\/(UC[\w-]+))\/(?:streams|live|videos)/i);
  if (streamsMatch) return streamsMatch[2] ? { channelId: streamsMatch[2] } : { handle: `@${decodeURIComponent(streamsMatch[1])}` };
  if (/^@[\w.-]+$/u.test(text)) return { handle: text };
  return null;
}

async function acquire() {
  if (activeRequests < MAX_CONCURRENT) {
    activeRequests++;
    return () => {
      activeRequests--;
      const next = requestQueue.shift();
      if (next) next();
    };
  }
  await new Promise(resolve => requestQueue.push(resolve));
  activeRequests++;
  return () => {
    activeRequests--;
    const next = requestQueue.shift();
    if (next) next();
  };
}

function blockedResponse(status, text) {
  if ([403, 429].includes(status)) return true;
  const probe = String(text || '').slice(0, 200000).toLowerCase();
  return probe.includes('captcha') || probe.includes('consent.youtube.com') ||
    probe.includes('before you continue') || probe.includes('unusual traffic');
}

async function publicFetch(url, options = {}) {
  if (now() < circuitUntil) {
    return { status: 'SOURCE_BLOCKED', blocked: true, message: 'YouTube public source circuit breaker is open' };
  }
  const release = await acquire();
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    let response;
    try {
      response = await fetch(url, {
        ...options,
        signal: controller.signal,
        headers: {
          'User-Agent': 'openclaw-youtube-live-checker/2.0.1',
          Accept: 'application/xml,text/html;q=0.9,*/*;q=0.8',
          ...(options.headers || {})
        }
      });
    } finally {
      clearTimeout(timer);
    }
    const contentLength = Number(response.headers.get('content-length') || 0);
    if (contentLength > MAX_RESPONSE_BYTES) {
      return { status: 'SOURCE_BLOCKED', blocked: true, message: 'YouTube response exceeded size limit' };
    }
    const text = await response.text();
    if (text.length * 2 > MAX_RESPONSE_BYTES) {
      return { status: 'SOURCE_BLOCKED', blocked: true, message: 'YouTube response exceeded size limit' };
    }
    if (!response.ok || blockedResponse(response.status, text)) {
      circuitUntil = now() + CIRCUIT_MS;
      return { status: 'SOURCE_BLOCKED', blocked: true, statusCode: response.status, message: 'YouTube blocked or rate-limited automated public access' };
    }
    return {
      status: 'OK',
      text,
      headers: {
        etag: response.headers.get('etag'),
        lastModified: response.headers.get('last-modified')
      }
    };
  } catch (err) {
    if (err.name === 'AbortError') return { status: 'UPSTREAM_UNAVAILABLE', blocked: false, message: 'YouTube public source timed out' };
    return { status: 'UPSTREAM_UNAVAILABLE', blocked: false, message: err.message };
  } finally {
    release();
  }
}

function cacheGet(key) {
  const entry = cache.get(key);
  if (!entry) return null;
  if (now() <= entry.expiresAt) return entry.value;
  return null;
}
function cacheSet(key, value, ttlMs) {
  cache.set(key, { value, expiresAt: now() + ttlMs });
}

function parseInitialData(html) {
  const patterns = [
    /(?:var\s+)?ytInitialData\s*=\s*({.+?});<\/script>/s,
    /<script[^>]*>\s*window\["ytInitialData"\]\s*=\s*({.+?});<\/script>/s
  ];
  for (const pattern of patterns) {
    const match = html.match(pattern);
    if (match) {
      try { return JSON.parse(match[1]); } catch {}
    }
  }
  return null;
}

function walk(value, predicate, found = []) {
  if (!value || typeof value !== 'object') return found;
  if (predicate(value)) found.push(value);
  for (const child of Object.values(value)) walk(child, predicate, found);
  return found;
}

async function resolveHandle(handle) {
  const clean = handle.replace(/^@/, '');
  const key = `handle:${clean.toLowerCase()}`;
  const cached = cacheGet(key);
  if (cached) return { channelId: cached.channelId, handle: cached.handle || handle, channelName: cached.channelName || null };
  const response = await publicFetch(`https://www.youtube.com/@${encodeURIComponent(clean)}`);
  if (response.status !== 'OK') return response;
  const initialData = parseInitialData(response.text);
  const channelIdMatch = response.text.match(/"channelId":"(UC[\w-]+)"/);
  const canonicalMatch = response.text.match(/"canonicalBaseUrl":"\/(@[^"]+)"/);
  const id = channelIdMatch?.[1];
  const resolvedHandle = canonicalMatch ? `@${canonicalMatch[1].replace(/^@/, '')}` : `@${clean}`;
  if (!id) {
    if (!initialData) return { status: 'PARSER_CHANGED', message: 'Channel handle page did not contain canonical channel metadata' };
    return { status: 'CHANNEL_RESOLUTION_FAILED', message: 'Could not obtain channel ID from handle page' };
  }
  const result = { channelId: id, handle: resolvedHandle };
  cacheSet(key, result, 30 * 24 * 60 * 60 * 1000);
  return result;
}

function rankCandidates(query, candidates) {
  const q = normalizeName(query);
  const exactDuplicates = new Map();
  for (const candidate of candidates) {
    const nameKey = normalizeName(candidate.channelName);
    exactDuplicates.set(nameKey, (exactDuplicates.get(nameKey) || 0) + 1);
  }
  return candidates.map(candidate => {
    let score = 0;
    const name = normalizeName(candidate.channelName);
    const handle = normalizeName(candidate.handle);
    const description = normalizeName(candidate.descriptionSnippet);
    if (name === q) score += 100;
    if (handle === q) score += 100;
    const qTokens = q.match(/[\p{L}\p{N}]+/gu) || [];
    if (qTokens.length && qTokens.every(token => name.includes(token))) score += 30;
    if (name.startsWith(q) && q) score += 20;
    if (handle.includes(q) && q) score += 15;
    if (description.includes(q) && q) score += 10;
    const aliasId = store.getAliases()[q];
    if (aliasId === candidate.channelId) score += 500;
    const watchlist = store.findChannel(candidate.channelId);
    if (watchlist) score += 80;
    const bad = /(fan|clip|clips|精華|非官方|unofficial)/i;
    if (bad.test(candidate.channelName) && !bad.test(query)) score -= 40;
    return { ...candidate, score, duplicateNameCount: exactDuplicates.get(name) || 0 };
  }).sort((a, b) => b.score - a.score || a.channelName.localeCompare(b.channelName));
}

async function searchChannels(query) {
  const aliases = store.getAliases();
  const aliasId = aliases[normalizeName(query)];
  if (aliasId) return { channelId: aliasId, handle: null, channelName: null };
  const cached = cacheGet(`search:${normalizeName(query)}`);
  if (cached) return cached;
  const response = await publicFetch(`https://www.youtube.com/results?search_query=${encodeURIComponent(query)}&sp=EgIQAkIECAESAA%3D%3D`);
  if (response.status !== 'OK') return response;
  const initialData = parseInitialData(response.text);
  if (!initialData) return { status: 'PARSER_CHANGED', message: 'YouTube channel search page changed: ytInitialData missing' };
  const renderers = walk(initialData, value => value.channelRenderer);
  const candidates = renderers.map(value => {
    const r = value.channelRenderer;
    const channelId = r.channelId;
    const nameRuns = r.title?.runs || [];
    const channelName = nameRuns.map(run => run.text).join('');
    const handle = r.longBylineText?.runs?.[0]?.text || r.canonicalBaseUrl || r.navigationEndpoint?.browseEndpoint?.canonicalBaseUrl;
    const handleText = typeof handle === 'string'
      ? (handle.startsWith('@') ? handle : `@${handle.replace(/^\/?@/, '')}`)
      : null;
    const avatar = r.thumbnail?.thumbnails?.[r.thumbnail.thumbnails.length - 1]?.url || null;
    const descriptionSnippet = (r.descriptionSnippet?.runs || []).map(run => run.text).join('');
    return {
      channelId,
      channelName,
      handle: handleText,
      subscriberCountText: r.videoCountText?.simpleText || r.subscriberCountText?.simpleText || null,
      videoCountText: r.videoCountText?.simpleText || null,
      descriptionSnippet,
      avatar
    };
  }).filter(c => isChannelId(c.channelId));
  if (!candidates.length) return { status: 'CHANNEL_NOT_FOUND', candidates: [] };
  const ranked = rankCandidates(query, candidates).slice(0, 5);
  const top = ranked[0];
  const second = ranked[1];
  const exactTop = normalizeName(top.channelName) === normalizeName(query) ||
    normalizeName(top.handle) === normalizeName(query);
  const clearMargin = second ? top.score - second.score >= 20 : true;
  const duplicateName = top.duplicateNameCount > 1;
  if (exactTop && clearMargin && !duplicateName) {
    const result = { channelId: top.channelId, handle: top.handle, channelName: top.channelName };
    cacheSet(`search:${normalizeName(query)}`, result, 60 * 60 * 1000);
    return result;
  }
  cacheSet(`search:${normalizeName(query)}`, { status: 'AMBIGUOUS_CHANNEL', query, candidates: ranked }, 60 * 60 * 1000);
  return { status: 'AMBIGUOUS_CHANNEL', query, candidates: ranked };
}

async function resolveChannel(identifier) {
  if (!identifier || typeof identifier !== 'string') return { status: 'INVALID_INPUT', message: 'Channel identifier is required' };
  const trimmed = identifier.trim();
  const watchlistMatch = store.findChannel(trimmed);
  if (watchlistMatch) return { channelId: watchlistMatch.id, handle: watchlistMatch.handle, channelName: watchlistMatch.name };

  const aliasMatch = store.getAliases()[normalizeName(trimmed)];
  if (aliasMatch) {
    const watchlist = store.findChannel(aliasMatch);
    return { channelId: aliasMatch, handle: watchlist?.handle || null, channelName: watchlist?.name || null };
  }
  if (/^PL[\w-]+$/i.test(trimmed)) return { status: 'INVALID_INPUT', message: 'Playlist IDs are not channel IDs' };
  if (isChannelId(trimmed)) return { channelId: trimmed, handle: null, channelName: null };
  const parsedUrl = parseChannelUrl(trimmed);
  if (parsedUrl?.channelId) return { channelId: parsedUrl.channelId, handle: null, channelName: null };
  if (parsedUrl?.handle) return resolveHandle(parsedUrl.handle);
  return searchChannels(trimmed);
}

function parseRss(xml) {
  if (!xml.includes('<feed') && !xml.includes('<entry')) return null;
  const entries = [];
  const entryBlocks = xml.match(/<entry[\s\S]*?<\/entry>/g) || [];
  for (const block of entryBlocks) {
    const videoId = block.match(/<yt:videoId>([^<]+)<\/yt:videoId>/)?.[1];
    const title = block.match(/<title>([\s\S]*?)<\/title>/)?.[1]?.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1');
    const published = block.match(/<published>([^<]+)<\/published>/)?.[1];
    const updated = block.match(/<updated>([^<]+)<\/updated>/)?.[1];
    if (videoId) entries.push({
      videoId,
      title: title ? title.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>') : null,
      published,
      updated,
      thumbnailUrl: `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`
    });
  }
  return entries;
}

async function getRssCandidates(channelId) {
  const key = `rss:${channelId}`;
  const cached = cacheGet(key);
  if (cached) return cached;
  const response = await publicFetch(`https://www.youtube.com/feeds/videos.xml?channel_id=${encodeURIComponent(channelId)}`);
  if (response.status !== 'OK') return response;
  const entries = parseRss(response.text);
  if (!entries) return { status: 'PARSER_CHANGED', message: 'YouTube RSS feed structure changed or was not a feed' };
  cacheSet(key, entries, 10 * 60 * 1000);
  return entries;
}

async function getStreamsCandidates(channel) {
  const key = `streams:${channel.channelId}`;
  const cached = cacheGet(key);
  if (cached) return cached;
  const path = channel.handle
    ? `${channel.handle}/streams`
    : `channel/${channel.channelId}/streams`;
  const response = await publicFetch(`https://www.youtube.com/${path}`);
  if (response.status !== 'OK') return response;
  const initialData = parseInitialData(response.text);
  if (!initialData) return { status: 'PARSER_CHANGED', message: 'Streams tab ytInitialData is missing' };
  const candidates = [];
  for (const value of walk(initialData, v => v.videoRenderer || v.lockupViewModel)) {
    const r = value.videoRenderer;
    const lockup = value.lockupViewModel;
    const videoId = r?.videoId || lockup?.contentId;
    if (!videoId) continue;
    const title = r?.title?.runs?.map(x => x.text).join('') || lockup?.metadata?.title?.content || null;
    const thumbnail = r?.thumbnail?.thumbnails?.at(-1)?.url || lockup?.contentImage?.sources?.at(-1)?.url || null;
    const badges = r?.badges || [];
    candidates.push({ videoId, title, thumbnailUrl: thumbnail ? `https:${thumbnail}`.replace('https:https:', 'https:') : null, badges });
  }
  if (!candidates.length) return { status: 'PARSER_CHANGED', message: 'Streams tab had no recognized lockup/video entries' };
  cacheSet(key, candidates, 10 * 60 * 1000);
  return candidates;
}

function extractJsonObjects(html) {
  const objects = [];
  const patterns = [
    /(?:var\s+)?ytInitialPlayerResponse\s*=\s*({.+?});<\/script>/s,
    /"videoDetails":({.+?})\s*,\s*"microformat"/s,
    /"liveBroadcastDetails":\{[^}]+\}/g
  ];
  for (const pattern of patterns) {
    for (const match of html.match(pattern) || []) {
      try { objects.push(JSON.parse(match[1] || `{${match[0]}}`)); } catch {}
    }
  }
  return objects;
}

function classifyWatchMetadata(html, initialData = null) {
  let liveDetails = null;
  let isLiveContent = null;
  let isUpcoming = null;
  let scheduledStartTime = null;
  let title = null;
  let channelName = null;
  let concurrentViewers = null;

  for (const value of walk(initialData || {}, v =>
    v.liveBroadcastDetails || v.isLiveContent !== undefined || v.isUpcoming !== undefined ||
    v.scheduledStartTime !== undefined || v.videoDetails || v.microformat
  )) {
    if (value.liveBroadcastDetails) liveDetails = value.liveBroadcastDetails;
    if (typeof value.isLiveContent === 'boolean') isLiveContent = value.isLiveContent;
    if (typeof value.isUpcoming === 'boolean') isUpcoming = value.isUpcoming;
    if (value.scheduledStartTime !== undefined) scheduledStartTime = value.scheduledStartTime;
    if (value.videoDetails) {
      title = value.videoDetails.title || title;
      channelName = value.videoDetails.author || channelName;
      if (value.videoDetails.isLiveContent !== undefined) isLiveContent = value.videoDetails.isLiveContent;
    }
    if (value.microformat?.playerMicroformatRenderer) {
      const microformat = value.microformat.playerMicroformatRenderer;
      title = microformat.title?.simpleText || title;
      channelName = microformat.ownerChannelName || channelName;
      liveDetails = microformat.liveBroadcastDetails || liveDetails;
    }
  }

  const text = String(html || '');
  for (const match of text.matchAll(/"liveBroadcastDetails"\s*:\s*(\{[^{}]*\})/g)) {
    try { liveDetails = JSON.parse(match[1]) || liveDetails; } catch {}
  }
  for (const match of text.matchAll(/"(isUpcoming|isLiveContent)"\s*:\s*(true|false)/g)) {
    if (match[1] === 'isUpcoming') isUpcoming = match[2] === 'true';
    else isLiveContent = match[2] === 'true';
  }
  const scheduledIsoMatch = text.match(/"scheduledStartTime"\s*:\s*"([^"]+)"/);
  const scheduledEpochMatch = text.match(/"scheduledStartTime"\s*:\s*(\d+)/);
  if (scheduledIsoMatch) scheduledStartTime = scheduledIsoMatch[1];
  else if (scheduledEpochMatch) scheduledStartTime = scheduledEpochMatch[1];
  const startTimestampMatch = text.match(/"startTimestamp"\s*:\s*"([^"]+)"/);
  if (startTimestampMatch && !liveDetails?.startTimestamp) {
    liveDetails = { ...(liveDetails || {}), startTimestamp: startTimestampMatch[1] };
  }
  const endTimestampMatch = text.match(/"endTimestamp"\s*:\s*"([^"]+)"/);
  if (endTimestampMatch && !liveDetails?.endTimestamp) {
    liveDetails = { ...(liveDetails || {}), endTimestamp: endTimestampMatch[1] };
  }
  const channelNameMatch = text.match(/"ownerChannelName"\s*:\s*"([^"]+)"/);
  if (!channelName && channelNameMatch) channelName = channelNameMatch[1];
  if (!title) {
    const titleMatch = text.match(/"videoDetails"\s*:\s*\{[^}]*"title"\s*:\s*"([^"]+)"/);
    if (titleMatch) title = titleMatch[1];
  }
  if (!scheduledStartTime && liveDetails?.scheduledStartTime !== undefined) scheduledStartTime = liveDetails.scheduledStartTime;
  if (!scheduledStartTime && liveDetails?.startTimestamp) scheduledStartTime = liveDetails.startTimestamp;
  const concurrentMatch = text.match(/"concurrentViewers":"(\d+)"/);
  if (concurrentMatch) concurrentViewers = Number(concurrentMatch[1]);

  function normalizeTimestamp(value) {
    if (value === null || value === undefined || value === '') return null;
    if (/^\d+$/.test(String(value))) {
      const millis = Number(value) * (String(value).length <= 10 ? 1000 : 1);
      const date = new Date(millis);
      return Number.isNaN(date.getTime()) ? null : date.toISOString();
    }
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? null : date.toISOString();
  }
  const normalizedScheduledStart = normalizeTimestamp(scheduledStartTime);
  const normalizedLiveStart = normalizeTimestamp(liveDetails?.startTimestamp);
  const normalizedEnd = normalizeTimestamp(liveDetails?.endTimestamp);

  let classification = 'unknown';
  if (liveDetails?.isLiveNow === true) classification = 'live';
  else if (normalizedEnd) classification = 'completed';
  else {
    const start = normalizedScheduledStart ? new Date(normalizedScheduledStart) : (normalizedLiveStart ? new Date(normalizedLiveStart) : null);
    if (isUpcoming === true && start && start.getTime() > now() && liveDetails?.isLiveNow !== true && !normalizedEnd) {
      classification = 'upcoming';
    } else if (isUpcoming === true && start && start.getTime() <= now()) {
      classification = 'completed';
    } else if (isUpcoming === false && liveDetails?.isLiveNow === false && start && start.getTime() > now() && !normalizedEnd) {
      classification = 'upcoming';
    } else if (liveDetails?.isLiveNow === false && start && start.getTime() <= now()) {
      classification = 'completed';
    } else if (!isUpcoming && liveDetails?.isLiveNow === false && start && start.getTime() > now() && isLiveContent !== false) {
      classification = 'upcoming';
    }
  }
  return {
    classification,
    liveDetails: liveDetails ? {
      ...liveDetails,
      startTimestamp: normalizedLiveStart,
      endTimestamp: normalizedEnd
    } : null,
    isUpcoming,
    scheduledStartTime: normalizedScheduledStart,
    isLiveContent,
    title,
    channelName,
    concurrentViewers
  };
}

function detectTitleTimeConflict(title, scheduledStartTime, timezone = 'UTC') {
  if (!title || !scheduledStartTime) return null;
  const titleTime = String(title).match(/(?:^|[^0-9])([01]?\d|2[0-3]):([0-5]\d)(?:[^0-9]|$)/);
  if (!titleTime) return null;
  const titleMinutes = Number(titleTime[1]) * 60 + Number(titleTime[2]);
  const date = new Date(scheduledStartTime);
  if (Number.isNaN(date.getTime())) return null;
  let metadataMinutes;
  try {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23'
    }).formatToParts(date).reduce((result, part) => {
      result[part.type] = part.value;
      return result;
    }, {});
    metadataMinutes = Number(parts.hour) * 60 + Number(parts.minute);
  } catch {
    metadataMinutes = date.getUTCHours() * 60 + date.getUTCMinutes();
  }
  if (titleMinutes === metadataMinutes) return null;
  const titleText = `${titleTime[1].padStart(2, '0')}:${titleTime[2]}`;
  const metadataText = `${String(Math.floor(metadataMinutes / 60)).padStart(2, '0')}:${String(metadataMinutes % 60).padStart(2, '0')}`;
  return {
    code: 'TITLE_TIME_CONFLICT',
    message: `Title says ${titleText} ${timezone}, but YouTube scheduled metadata says ${metadataText} ${timezone}.`
  };
}

async function verifyCandidate(videoId) {
  const key = `verify:${videoId}`;
  const cached = cacheGet(key);
  if (cached) return cached;
  const response = await publicFetch(`https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`);
  if (response.status !== 'OK') return response;
  const initialData = parseInitialData(response.text);
  const classified = classifyWatchMetadata(response.text, initialData);
  const classification = classified.classification;
  const liveDetails = classified.liveDetails;
  const isLiveContent = classified.isLiveContent;
  const isUpcoming = classified.isUpcoming;
  const scheduledStartTime = classified.scheduledStartTime;
  const title = classified.title;
  const channelName = classified.channelName;
  const concurrentViewers = classified.concurrentViewers;
  const result = {
    classification,
    liveDetails: liveDetails || null,
    isLiveContent,
    isUpcoming,
    scheduledStartTime,
    title,
    channelName,
    concurrentViewers
  };
  if (classification === 'live') cacheSet(key, result, 60 * 1000);
  else if (classification === 'upcoming') cacheSet(key, result, 60 * 1000);
  else if (classification === 'completed') cacheSet(key, result, 7 * 24 * 60 * 60 * 1000);
  else cacheSet(key, result, 10 * 60 * 1000);
  return result;
}

async function getChannelStatus(channel, options = {}) {
  if (options.forceRefresh) {
    cache.delete(`rss:${channel.channelId}`);
    cache.delete(`streams:${channel.channelId}`);
  }
  const rssPromise = getRssCandidates(channel.channelId);
  const streamsPromise = getStreamsCandidates(channel);
  let livePromise = Promise.resolve([]);
  if (channel.handle) {
    livePromise = (async () => {
      const response = await publicFetch(`https://www.youtube.com/${channel.handle}/live`);
      if (response.status !== 'OK') return response;
      const initialData = parseInitialData(response.text);
      if (!initialData) return { status: 'PARSER_CHANGED', message: 'Live tab ytInitialData is missing' };
      const candidates = [];
      for (const value of walk(initialData, v => v.videoRenderer || v.lockupViewModel)) {
        const r = value.videoRenderer;
        const lockup = value.lockupViewModel;
        const videoId = r?.videoId || lockup?.contentId;
        if (!videoId) continue;
        candidates.push({
          videoId,
          title: r?.title?.runs?.map(x => x.text).join('') || lockup?.metadata?.title?.content || null,
          thumbnailUrl: r?.thumbnail?.thumbnails?.at(-1)?.url || lockup?.contentImage?.sources?.at(-1)?.url || null,
          badges: r?.badges || [],
          sources: ['live']
        });
      }
      return candidates;
    })();
  }
  const [rss, streams, liveTab] = await Promise.all([rssPromise, streamsPromise, livePromise]);
  const errors = [];
  if (rss.status && rss.status !== 'OK') errors.push({ code: rss.status, message: rss.message || 'RSS source failed', source: 'rss' });
  if (streams.status && streams.status !== 'OK') errors.push({ code: streams.status, message: streams.message || 'Streams source failed', source: 'streams' });
  if (liveTab?.status && liveTab.status !== 'OK') errors.push({ code: liveTab.status, message: liveTab.message || 'Live source failed', source: 'live' });
  const map = new Map();
  if (Array.isArray(rss)) {
    for (const item of rss) map.set(item.videoId, { ...item, sources: ['rss'], rssIndex: rss.indexOf(item) });
  }
  if (Array.isArray(streams)) {
    let streamsIndex = 0;
    for (const item of streams) {
    const existing = map.get(item.videoId);
      map.set(item.videoId, existing
        ? { ...existing, ...item, sources: [...new Set([...existing.sources, 'streams'])], streamsIndex }
        : { ...item, sources: ['streams'], streamsIndex });
      streamsIndex++;
    }
  }
  if (Array.isArray(liveTab)) {
    for (const item of liveTab) {
      const existing = map.get(item.videoId);
      map.set(item.videoId, existing
        ? { ...existing, ...item, sources: [...new Set([...existing.sources, 'live'])], liveHint: true }
        : { ...item, sources: ['live'], liveHint: true });
    }
  }
  const candidates = [...map.values()].sort((a, b) => {
    const hint = value => value.liveHint || /live now|live|premiere|scheduled/i.test(JSON.stringify(value.badges || [])) ? 1 : 0;
    const hintDiff = hint(b) - hint(a);
    if (hintDiff) return hintDiff;
    const sourceDiff = b.sources.length - a.sources.length;
    if (sourceDiff) return sourceDiff;
    const publishedDiff = Date.parse(b.published || 0) - Date.parse(a.published || 0);
    if (!Number.isNaN(publishedDiff) && publishedDiff) return publishedDiff;
    return (a.streamsIndex ?? Number.MAX_SAFE_INTEGER) - (b.streamsIndex ?? Number.MAX_SAFE_INTEGER);
  });
  const verificationCap = 40;
  const capped = candidates.length > verificationCap;
  const selectedCandidates = candidates.slice(0, verificationCap);
  const live = [];
  const upcoming = [];
  const candidateErrors = [];
  for (const candidate of selectedCandidates) {
    if (options.forceRefresh) cache.delete(`verify:${candidate.videoId}`);
    const result = await verifyCandidate(candidate.videoId);
    if (result.status) {
      candidateErrors.push({ code: result.status, message: result.message || 'Candidate watch-page verification failed', videoId: candidate.videoId, source: 'watch' });
      continue;
    }
    if (result.classification === 'unknown') {
      candidateErrors.push({ code: 'PARSER_CHANGED', message: 'Candidate watch-page metadata was missing or contradictory', videoId: candidate.videoId, source: 'watch' });
    }
    if (result.classification === 'live') {
      live.push({
        videoId: candidate.videoId,
        title: result.title || candidate.title,
        actualStartTime: result.liveDetails?.startTimestamp || null,
        concurrentViewers: result.concurrentViewers,
        videoUrl: `https://www.youtube.com/watch?v=${candidate.videoId}`,
        thumbnailUrl: candidate.thumbnailUrl,
        confidence: 'confirmed'
      });
    }
    if (result.classification === 'upcoming') {
      upcoming.push({
        videoId: candidate.videoId,
        title: result.title || candidate.title,
        scheduledStartTime: result.scheduledStartTime || result.liveDetails?.startTimestamp,
        startsInMinutes: (result.scheduledStartTime || result.liveDetails?.startTimestamp)
          ? Math.max(0, Math.round((new Date(result.scheduledStartTime || result.liveDetails.startTimestamp).getTime() - now()) / 60000))
          : null,
        videoUrl: `https://www.youtube.com/watch?v=${candidate.videoId}`,
        thumbnailUrl: candidate.thumbnailUrl,
        confidence: 'confirmed'
      });
    }
  }
  upcoming.sort((a, b) => new Date(a.scheduledStartTime) - new Date(b.scheduledStartTime));
  if (capped) candidateErrors.push({ code: 'PARTIAL_COVERAGE', message: `Candidate verification stopped at the ${verificationCap}-candidate coverage cap`, source: 'candidate-selection' });
  const allErrors = [...errors, ...candidateErrors];
  return {
    live: live[0] || null,
    upcoming,
    errors: allErrors,
    status: allErrors.length ? 'PARTIAL_FAILURE' : 'OK',
    verification: {
      candidatesFound: candidates.length,
      candidatesVerified: selectedCandidates.length,
      verificationCap,
      truncated: capped
    }
  };
}

async function setupStatus(timezone = 'UTC') {
  const rss = await publicFetch('https://www.youtube.com/feeds/videos.xml?channel_id=UCUcuIINCvAPoxLTVL5t3E2Q');
  const streams = await publicFetch('https://www.youtube.com/@Chan22/streams');
  const streamsInitialData = streams.status === 'OK' ? parseInitialData(streams.text) : null;
  const watchProbe = await publicFetch('https://www.youtube.com/watch?v=dQw4w9WgXcQ');
  const watchProbeInitialData = watchProbe.status === 'OK' ? parseInitialData(watchProbe.text) : null;
  const watchClassifierOk = watchProbe.status === 'OK' &&
    Boolean(watchProbeInitialData || /liveBroadcastDetails|videoDetails/.test(watchProbe.text));
  const storageError = store.getStorageError();
  let watchlistWritable = true;
  try {
    fs.mkdirSync(require('path').dirname(store.getStoragePath()), { recursive: true });
  } catch {
    watchlistWritable = false;
  }
  return {
    status: storageError ? 'STORAGE_CORRUPT' : (rss.status === 'OK' ? 'OK' : rss.status),
    apiKeyRequired: false,
    publicSourceReachable: rss.status === 'OK',
    rssParserOk: rss.status === 'OK' && Boolean(parseRss(rss.text)),
    streamsParserOk: streams.status === 'OK' && Boolean(streamsInitialData),
    watchPageClassifierOk: watchClassifierOk,
    smokeTestChannel: 'Chan22',
    circuitBreakerOpen: now() < circuitUntil,
    circuitBreakerUntil: now() < circuitUntil ? new Date(circuitUntil).toISOString() : null,
    watchlistPathWritable: watchlistWritable,
    lastSuccessfulCheckAt: null,
    checkedAt: isoCheckedAt(timezone),
    timezone
  };
}

module.exports = {
  isChannelId,
  normalizeName,
  resolveChannel,
  resolveHandle,
  getChannelStatus,
  getRssCandidates,
  getStreamsCandidates,
  verifyCandidate,
  classifyWatchMetadata,
  detectTitleTimeConflict,
  setupStatus,
  parseRss,
  parseInitialData,
  isoCheckedAt,
  publicFetch
};
