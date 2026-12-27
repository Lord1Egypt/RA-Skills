const fs = require('fs');
const store = require('./store');

const MAX_RESPONSE_BYTES = 8 * 1024 * 1024;
const TIMEOUT_MS = 10000;
const MAX_CONCURRENT = 2;
const CIRCUIT_MS = 30 * 60 * 1000;
let activeRequests = 0;
let requestQueue = [];
let circuitUntil = 0;
const cache = new Map();
let testNow = null;
let testSpacingMs = 0;

function now() { return testNow === null ? Date.now() : testNow(); }
function setClockForTests(value) {
  testNow = typeof value === 'number' ? () => value : (typeof value === 'function' ? value : null);
}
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
    return {
      status: 'SOURCE_BLOCKED',
      blocked: true,
      finalUrl: url,
      decodedBytes: 0,
      sizeLimitBytes: MAX_RESPONSE_BYTES,
      message: 'YouTube public source circuit breaker is open'
    };
  }
  const release = await acquire();
  let decodedBytes = 0;
  const finalUrl = url;
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    let response;
    try {
      response = await fetch(url, {
        ...options,
        signal: controller.signal,
        headers: {
          'User-Agent': 'openclaw-youtube-live-checker/2.0.2',
          Accept: 'application/xml,text/html;q=0.9,*/*;q=0.8',
          ...(options.headers || {})
        }
      });
    } finally {
      clearTimeout(timer);
    }
    const responseFinalUrl = response.url || url;
    let text = '';
    let sizeExceeded = false;

    if (response.body && typeof response.body.getReader === 'function') {
      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      const chunks = [];
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunkBytes = value instanceof Uint8Array
            ? value
            : new TextEncoder().encode(String(value));
          decodedBytes += chunkBytes.byteLength;
          if (decodedBytes > MAX_RESPONSE_BYTES) {
            sizeExceeded = true;
            try { await reader.cancel(); } catch {}
            break;
          }
          chunks.push(decoder.decode(chunkBytes, { stream: true }));
        }
        chunks.push(decoder.decode());
        text = chunks.join('');
      } catch (err) {
        try { await reader.cancel(); } catch {}
        if (err.name === 'AbortError') {
          return {
            status: 'UPSTREAM_UNAVAILABLE',
            blocked: false,
            finalUrl: responseFinalUrl,
            statusCode: response.status,
            decodedBytes,
            sizeLimitBytes: MAX_RESPONSE_BYTES,
            message: 'YouTube public source timed out'
          };
        }
        throw err;
      }
    } else {
      text = await response.text();
      const utf8Bytes = typeof Buffer !== 'undefined'
        ? Buffer.byteLength(text, 'utf8')
        : new TextEncoder().encode(text).byteLength;
      decodedBytes = utf8Bytes;
      sizeExceeded = decodedBytes > MAX_RESPONSE_BYTES;
    }

    if (sizeExceeded) {
      return {
        status: 'UPSTREAM_UNAVAILABLE',
        blocked: false,
        finalUrl: responseFinalUrl,
        statusCode: response.status,
        decodedBytes,
        sizeLimitBytes: MAX_RESPONSE_BYTES,
        message: `YouTube response exceeded the ${MAX_RESPONSE_BYTES}-byte decoded-size limit`
      };
    }
    if ([403, 429].includes(response.status) || blockedResponse(response.status, text)) {
      circuitUntil = now() + CIRCUIT_MS;
      const blockedByHttp = [403, 429].includes(response.status);
      const probe = String(text).slice(0, 200000).toLowerCase();
      let reason = blockedByHttp ? `YouTube returned HTTP ${response.status}` : 'YouTube returned a CAPTCHA, consent, or unusual-traffic page';
      if (!blockedByHttp) {
        if (probe.includes('consent.youtube.com') || probe.includes('before you continue')) reason = 'YouTube returned a consent page';
        else if (probe.includes('captcha')) reason = 'YouTube returned a CAPTCHA page';
        else if (probe.includes('unusual traffic')) reason = 'YouTube reported unusual traffic';
      }
      return {
        status: 'SOURCE_BLOCKED',
        blocked: true,
        finalUrl: responseFinalUrl,
        statusCode: response.status,
        decodedBytes,
        sizeLimitBytes: MAX_RESPONSE_BYTES,
        message: reason
      };
    }
    if (!response.ok) {
      return {
        status: 'UPSTREAM_UNAVAILABLE',
        blocked: false,
        finalUrl: responseFinalUrl,
        statusCode: response.status,
        decodedBytes,
        sizeLimitBytes: MAX_RESPONSE_BYTES,
        message: `YouTube returned HTTP ${response.status}`
      };
    }
    return {
      status: 'OK',
      text,
      finalUrl: responseFinalUrl,
      statusCode: response.status,
      decodedBytes,
      sizeLimitBytes: MAX_RESPONSE_BYTES,
      headers: {
        etag: response.headers.get('etag'),
        lastModified: response.headers.get('last-modified')
      }
    };
  } catch (err) {
    if (err.name === 'AbortError') return {
      status: 'UPSTREAM_UNAVAILABLE',
      blocked: false,
      finalUrl,
      decodedBytes,
      sizeLimitBytes: MAX_RESPONSE_BYTES,
      message: 'YouTube public source timed out'
    };
    return {
      status: 'UPSTREAM_UNAVAILABLE',
      blocked: false,
      finalUrl,
      decodedBytes,
      sizeLimitBytes: MAX_RESPONSE_BYTES,
      message: err.message
    };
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
  if (response.status !== 'OK') return {
    ...response,
    source: 'resolve',
    statusCode: response.statusCode ?? null,
    finalUrl: response.finalUrl ?? null,
    decodedBytes: response.decodedBytes ?? null,
    sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES
  };
  const initialData = parseInitialData(response.text);
  if (!initialData) {
    return {
      status: 'PARSER_CHANGED',
      source: 'resolve',
      statusCode: response.statusCode ?? null,
      finalUrl: response.finalUrl ?? null,
      decodedBytes: response.decodedBytes ?? null,
      sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES,
      presentIdentityFields: [],
      conflictingIdentitySources: [],
      message: 'Channel handle page did not contain ytInitialData; canonical channel metadata is unavailable'
    };
  }

  const metadata = initialData.metadata?.channelMetadataRenderer ||
    walk(initialData, value => value.channelMetadataRenderer)[0]?.channelMetadataRenderer ||
    null;
  const microformat = initialData.microformat?.microformatDataRenderer ||
    walk(initialData, value => value.microformatDataRenderer)[0]?.microformatDataRenderer ||
    null;
  const extractChannelId = value => {
    const match = String(value || '').match(/(?:youtube\.com\/(?:channel\/|@[^/?#]+\/?channel\/))?(UC[\w-]{20,})/i);
    return match?.[1] || null;
  };
  const extractChannelIdFromUrl = value => String(value || '').match(/(?:channel\/|[?&]channel_id=)(UC[\w-]{20,})/i)?.[1] || null;

  const sources = [];
  if (metadata?.externalId) sources.push({ source: 'externalId', id: extractChannelId(metadata.externalId) });
  if (metadata?.channelUrl) sources.push({ source: 'channelUrl', id: extractChannelIdFromUrl(metadata.channelUrl) });
  if (microformat?.urlCanonical) sources.push({ source: 'urlCanonical', id: extractChannelIdFromUrl(microformat.urlCanonical) });
  const canonicalMatch = response.text.match(/<link[^>]+rel=["']canonical["'][^>]+href=["']([^"']+)["']/i)?.[1] ||
    response.text.match(/<link[^>]+href=["']([^"']+)["'][^>]+rel=["']canonical["']/i)?.[1];
  if (canonicalMatch) sources.push({ source: 'canonicalLink', id: extractChannelIdFromUrl(canonicalMatch) });
  if (metadata?.rssUrl) sources.push({ source: 'rssUrl', id: extractChannelIdFromUrl(metadata.rssUrl) });

  const presentIdentityFields = sources.map(item => item.source).filter((value, index, all) => all.indexOf(value) === index);
  const validSources = sources.filter(item => item.id && isChannelId(item.id));
  const uniqueIds = [...new Set(validSources.map(item => item.id))];
  if (uniqueIds.length > 1) {
    return {
      status: 'PARSER_CHANGED',
      source: 'resolve',
      statusCode: response.statusCode ?? null,
      finalUrl: response.finalUrl ?? null,
      decodedBytes: response.decodedBytes ?? null,
      sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES,
      presentIdentityFields,
      conflictingIdentitySources: validSources.map(item => `${item.source}:${item.id}`),
      message: 'Handle page contains conflicting channel identity sources'
    };
  }
  if (!validSources.length) {
    return {
      status: 'CHANNEL_RESOLUTION_FAILED',
      source: 'resolve',
      statusCode: response.statusCode ?? null,
      finalUrl: response.finalUrl ?? null,
      decodedBytes: response.decodedBytes ?? null,
      sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES,
      presentIdentityFields,
      conflictingIdentitySources: [],
      message: 'No validated channel ID was found in canonical channel metadata'
    };
  }

  const id = uniqueIds[0];
  const ownerUrlHandle = Array.isArray(metadata?.ownerUrls)
    ? metadata.ownerUrls.map(value => String(value)).find(value => value.includes('/@'))?.match(/\/(@[^/?#]+)/)?.[1]
    : null;
  const resolvedHandle = ownerUrlHandle ? ownerUrlHandle : (metadata?.canonicalBaseUrl ?
    (metadata.canonicalBaseUrl.startsWith('@') ? metadata.canonicalBaseUrl : `@${metadata.canonicalBaseUrl.replace(/^\/?@/, '')}`) :
    `@${clean}`);
  const result = {
    channelId: id,
    handle: resolvedHandle.startsWith('@') ? resolvedHandle : `@${resolvedHandle.replace(/^@/, '')}`,
    channelName: metadata?.title || null
  };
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
  const browse = initialData.contents?.twoColumnBrowseResultsRenderer;
  const tabs = browse?.tabs;
  const selectedTab = Array.isArray(tabs)
    ? tabs.map(tab => tab.tabRenderer).find(tab => tab?.selected === true) || null
    : null;
  if (!selectedTab) return { status: 'PARSER_CHANGED', message: 'Selected streams tab could not be identified' };

  const sectionContents = selectedTab.content?.sectionListRenderer?.contents ||
    selectedTab.content?.richGridRenderer?.contents ||
    [];
  const candidates = [];
  function collectFromGrid(value) {
    if (!value || typeof value !== 'object') return;
    if (value.videoRenderer) {
      const r = value.videoRenderer;
      if (r.videoId) candidates.push({
        videoId: r.videoId,
        title: r.title?.runs?.map(x => x.text).join('') || r.title?.simpleText || null,
        thumbnailUrl: r.thumbnail?.thumbnails?.at(-1)?.url || null,
        badges: r.badges || r.badge || []
      });
    }
    if (value.lockupViewModel?.contentId) {
      const lockup = value.lockupViewModel;
      candidates.push({
        videoId: lockup.contentId,
        title: lockup.metadata?.title?.content || lockup.metadata?.title?.simpleText || null,
        thumbnailUrl: lockup.contentImage?.sources?.at(-1)?.url || null,
        badges: lockup.badges || []
      });
    }
    for (const child of Object.values(value)) {
      if (child && typeof child === 'object') collectFromGrid(child);
    }
  }
  for (const section of sectionContents) {
    if (section.itemSectionRenderer?.contents) {
      for (const item of section.itemSectionRenderer.contents) collectFromGrid(item);
    } else if (section.richGridRenderer?.contents) {
      for (const item of section.richGridRenderer.contents) collectFromGrid(item);
    } else if (section.gridRenderer?.items) {
      for (const item of section.gridRenderer.items) collectFromGrid(item);
    } else {
      collectFromGrid(section);
    }
  }
  const deduped = [...new Map(candidates.map(item => [item.videoId, item])).values()];
  candidates.splice(0, candidates.length, ...deduped);
  if (!candidates.length) return { status: 'PARSER_CHANGED', message: 'Streams tab had no recognized lockup/video entries' };
  cacheSet(key, candidates, 10 * 60 * 1000);
  return candidates;
}

function extractAssignedJsonObject(html, assignmentName) {
  const text = String(html || '');
  const marker = text.indexOf(assignmentName);
  if (marker < 0) return null;
  const brace = text.indexOf('{', marker);
  if (brace < 0) return null;
  let depth = 0;
  let inString = false;
  let escaped = false;
  for (let i = brace; i < text.length; i++) {
    const char = text[i];
    if (inString) {
      if (escaped) escaped = false;
      else if (char === '\\') escaped = true;
      else if (char === '"') inString = false;
      continue;
    }
    if (char === '"') inString = true;
    else if (char === '{') depth++;
    else if (char === '}') {
      depth--;
      if (depth === 0) {
        try { return JSON.parse(text.slice(brace, i + 1)); } catch { return null; }
      }
    }
  }
  return null;
}

function parseInitialPlayerResponse(html) {
  const text = String(html || '');
  const assigned = extractAssignedJsonObject(text, 'ytInitialPlayerResponse');
  if (assigned) return assigned;
  if (/^"?\{/.test(text.trim())) {
    try { return JSON.parse(text.trim().replace(/^"(.+)"$/, '$1')); } catch {}
  }
  return null;
}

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

function classifyWatchMetadata(html, initialData = null) {
  const player = parseInitialPlayerResponse(html);
  const text = String(html || '');
  let parserError = null;
  let liveDetails = null;
  let isLiveContent = null;
  let isUpcoming = null;
  let scheduledStartTime = null;
  let title = null;
  let channelName = null;
  let channelId = null;
  let primaryVideoId = null;
  let concurrentViewers = null;

  if (player) {
    const details = player.videoDetails || null;
    const microformat = player.microformat?.playerMicroformatRenderer || null;
    const topLive = player.liveBroadcastDetails || null;
    const microLive = microformat?.liveBroadcastDetails || null;
    primaryVideoId = details?.videoId || null;
    channelId = details?.channelId || null;
    title = details?.title || microformat?.title?.simpleText || null;
    channelName = details?.author || microformat?.ownerChannelName || null;
    isLiveContent = typeof details?.isLiveContent === 'boolean' ? details.isLiveContent : null;

    if (typeof details?.isUpcoming === 'boolean' && typeof player.isUpcoming === 'boolean' &&
        details.isUpcoming !== player.isUpcoming) {
      parserError = 'PARSER_CHANGED';
    }
    if (typeof details?.isUpcoming === 'boolean') isUpcoming = details.isUpcoming;
    else if (typeof player.isUpcoming === 'boolean') isUpcoming = player.isUpcoming;

    const offlineSlate = player.playabilityStatus?.liveStreamability?.liveStreamabilityRenderer
      ?.offlineSlate?.liveStreamOfflineSlateRenderer?.scheduledStartTime;
    const scheduledSources = [
      player.scheduledStartTime,
      offlineSlate,
      isUpcoming === true ? microformat?.liveBroadcastDetails?.startTimestamp : null
    ].filter(value => value !== null && value !== undefined);
    if (scheduledSources.length) {
      const normalizedSources = scheduledSources.map(normalizeTimestamp).filter(Boolean);
      if (normalizedSources.length) {
        scheduledStartTime = normalizedSources[0];
        for (const normalized of normalizedSources) {
          if (Math.abs(new Date(normalized).getTime() - new Date(normalizedSources[0]).getTime()) > 60 * 1000) {
            parserError = 'PARSER_CHANGED';
            break;
          }
        }
      }
    }

    liveDetails = topLive || microLive || null;
    if (topLive && microLive) {
      if (typeof topLive.isLiveNow === 'boolean' && typeof microLive.isLiveNow === 'boolean' &&
          topLive.isLiveNow !== microLive.isLiveNow) parserError = 'PARSER_CHANGED';
      for (const field of ['startTimestamp', 'endTimestamp']) {
        const top = normalizeTimestamp(topLive[field]);
        const micro = normalizeTimestamp(microLive[field]);
        if (top && micro && Math.abs(new Date(top).getTime() - new Date(micro).getTime()) > 60 * 1000) {
          parserError = 'PARSER_CHANGED';
        }
      }
    }
    if (liveDetails) {
      liveDetails = {
        ...microLive,
        ...topLive,
        startTimestamp: normalizeTimestamp(topLive?.startTimestamp || microLive?.startTimestamp),
        endTimestamp: normalizeTimestamp(topLive?.endTimestamp || microLive?.endTimestamp)
      };
    }

    if (microformat?.externalVideoId && microformat.externalVideoId !== primaryVideoId) parserError = 'PARSER_CHANGED';
    if (microformat?.externalChannelId && microformat.externalChannelId !== channelId) parserError = 'PARSER_CHANGED';
  } else {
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
    const videoIdMatch = text.match(/"videoId"\s*:\s*"([^"]+)"/);
    const channelIdMatch = text.match(/"channelId"\s*:\s*"([^"]+)"/);
    primaryVideoId = videoIdMatch?.[1] || null;
    channelId = channelIdMatch?.[1] || null;
  }

  const normalizedScheduledStart = normalizeTimestamp(scheduledStartTime);
  const normalizedLiveStart = normalizeTimestamp(liveDetails?.startTimestamp);
  const normalizedEnd = normalizeTimestamp(liveDetails?.endTimestamp);

  let classification = 'unknown';
  if (parserError) classification = 'unknown';
  else if (liveDetails?.isLiveNow === true) classification = 'live';
  else if (normalizedEnd) classification = 'completed';
  else {
    const start = normalizedScheduledStart ? new Date(normalizedScheduledStart) :
      (normalizedLiveStart ? new Date(normalizedLiveStart) : null);
    if (isUpcoming === true && start && start.getTime() > now() && liveDetails?.isLiveNow !== true) classification = 'upcoming';
    else if (isUpcoming === true && start && start.getTime() <= now()) classification = 'completed';
    else if (isUpcoming === false && liveDetails?.isLiveNow === false && start && start.getTime() > now()) classification = 'upcoming';
    else if (liveDetails?.isLiveNow === false && start && start.getTime() <= now()) classification = 'completed';
    else if (!isUpcoming && liveDetails?.isLiveNow === false && start && start.getTime() > now() && isLiveContent !== false) classification = 'upcoming';
  }
  return {
    classification,
    status: parserError || undefined,
    liveDetails: liveDetails ? {
      ...liveDetails,
      startTimestamp: normalizedLiveStart,
      endTimestamp: normalizedEnd
    } : null,
    isUpcoming,
    scheduledStartTime: normalizedScheduledStart,
    isLiveContent,
    primaryVideoId,
    ownerChannelId: channelId,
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

async function verifyCandidate(input) {
  const options = typeof input === 'string' ? { requestedChannelId: null, candidateVideoId: input } : (input || {});
  const requestedChannelId = options.requestedChannelId || null;
  const candidateVideoId = options.candidateVideoId || null;
  const base = {
    requestedChannelId,
    candidateVideoId,
    primaryVideoId: null,
    ownerChannelId: null,
    ownerChannelName: null,
    identityStatus: 'missing',
    classification: 'unknown',
    confidence: 'unverified',
    title: null,
    scheduledStartTime: null,
    actualStartTime: null,
    endTime: null,
    concurrentViewers: null,
    statusCode: null,
    finalUrl: null,
    decodedBytes: null,
    sizeLimitBytes: MAX_RESPONSE_BYTES
  };
  if (!candidateVideoId) return { ...base, status: 'PARSER_CHANGED', message: 'Candidate video ID is missing' };

  const key = `verify:v2:${requestedChannelId || 'unknown'}:${candidateVideoId}`;
  const cached = cacheGet(key);
  if (cached) {
    if (cached.requestedChannelId === requestedChannelId &&
        cached.candidateVideoId === candidateVideoId &&
        cached.primaryVideoId &&
        cached.ownerChannelId &&
        ((cached.identityStatus === 'verified') || (cached.identityStatus === 'foreign') || (cached.identityStatus === 'mismatch'))) {
      if (options.forceRefresh && cached.classification !== 'completed') cache.delete(key);
      else return cached;
    }
  }

  const response = await publicFetch(`https://www.youtube.com/watch?v=${encodeURIComponent(candidateVideoId)}`);
  if (response.status !== 'OK') return {
    ...base,
    status: response.status,
    message: response.message,
    statusCode: response.statusCode ?? null,
    finalUrl: response.finalUrl || null,
    decodedBytes: response.decodedBytes ?? null,
    sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES
  };
  const classified = classifyWatchMetadata(response.text, parseInitialData(response.text));
  if (classified.status) {
    return {
      ...base,
      primaryVideoId: classified.primaryVideoId,
      ownerChannelId: classified.ownerChannelId,
      ownerChannelName: classified.channelName,
      identityStatus: classified.primaryVideoId && classified.primaryVideoId !== candidateVideoId ? 'mismatch' :
        (classified.ownerChannelId && requestedChannelId && classified.ownerChannelId !== requestedChannelId ? 'foreign' :
          (!classified.primaryVideoId || !classified.ownerChannelId ? 'missing' : 'verified')),
      confidence: 'unverified',
      classification: 'unknown',
      status: classified.status,
      message: 'Primary watch-page metadata was missing or contradictory',
      statusCode: response.statusCode ?? null,
      finalUrl: response.finalUrl || null,
      decodedBytes: response.decodedBytes ?? null,
      sizeLimitBytes: response.sizeLimitBytes ?? MAX_RESPONSE_BYTES,
      title: classified.title,
      scheduledStartTime: classified.scheduledStartTime,
      actualStartTime: classified.liveDetails?.startTimestamp || null,
      endTime: classified.liveDetails?.endTimestamp || null,
      concurrentViewers: classified.concurrentViewers
    };
  }

  const primaryVideoId = classified.primaryVideoId;
  const ownerChannelId = classified.ownerChannelId;
  let identityStatus = 'missing';
  if (primaryVideoId && ownerChannelId) {
    if (primaryVideoId !== candidateVideoId) identityStatus = 'mismatch';
    else if (requestedChannelId && ownerChannelId !== requestedChannelId) identityStatus = 'foreign';
    else identityStatus = 'verified';
  }
  const result = {
    ...base,
    primaryVideoId,
    ownerChannelId,
    ownerChannelName: classified.channelName,
    identityStatus,
    classification: classified.classification,
    confidence: identityStatus === 'verified' ? 'confirmed' : 'unverified',
    title: classified.title,
    scheduledStartTime: classified.scheduledStartTime,
    actualStartTime: classified.liveDetails?.startTimestamp || null,
    endTime: classified.liveDetails?.endTimestamp || null,
    concurrentViewers: classified.concurrentViewers
  };
  if (identityStatus === 'verified') {
    if (classified.classification === 'live' || classified.classification === 'upcoming') {
      cacheSet(key, result, 60 * 1000);
    } else if (classified.classification === 'completed') {
      cacheSet(key, result, 7 * 24 * 60 * 60 * 1000);
    }
  }
  if (!primaryVideoId || !ownerChannelId) {
    result.status = 'PARSER_CHANGED';
    result.message = 'Primary video identity is missing';
  }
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
      const player = parseInitialPlayerResponse(response.text);
      const identifiers = [];
      if (player?.videoDetails?.videoId) identifiers.push(player.videoDetails.videoId);
      const currentVideoId = initialData?.currentVideoEndpoint?.watchEndpoint?.videoId;
      if (currentVideoId) identifiers.push(currentVideoId);
      const canonicalRel = response.text.match(/<link[^>]+rel=["']canonical["'][^>]+href=["']https:\/\/(?:www\.)?youtube\.com\/watch\?v=([^"'&]+)/i)?.[1];
      const canonicalHref = response.text.match(/<link[^>]+href=["']https:\/\/(?:www\.)?youtube\.com\/watch\?v=([^"'&]+)["'][^>]+rel=["']canonical["']/i)?.[1];
      const canonical = canonicalRel || canonicalHref;
      if (canonical) identifiers.push(canonical);
      const finalUrlVideoId = response.finalUrl?.match(/[?&]v=([^&#]+)/)?.[1];
      if (finalUrlVideoId) identifiers.push(finalUrlVideoId);
      const unique = [...new Set(identifiers)];
      if (!unique.length) return { status: 'PARSER_CHANGED', message: 'Primary live-tab video could not be identified' };
      if (unique.length > 1) return { status: 'PARSER_CHANGED', message: 'Conflicting primary live-tab video identifiers' };
      const videoId = unique[0];
      return [{
        videoId,
        title: player?.videoDetails?.title || null,
        thumbnailUrl: null,
        badges: [],
        sources: ['live'],
        liveHint: true
      }];
    })();
  }
  const [rss, streams, liveTab] = await Promise.all([rssPromise, streamsPromise, livePromise]);
  const errors = [];
  if (rss.status && rss.status !== 'OK') errors.push({
    code: rss.status,
    message: rss.message || 'RSS source failed',
    source: 'rss',
    statusCode: rss.statusCode ?? null,
    finalUrl: rss.finalUrl ?? null,
    decodedBytes: rss.decodedBytes ?? null,
    sizeLimitBytes: rss.sizeLimitBytes ?? null
  });
  if (streams.status && streams.status !== 'OK') errors.push({
    code: streams.status,
    message: streams.message || 'Streams source failed',
    source: 'streams',
    statusCode: streams.statusCode ?? null,
    finalUrl: streams.finalUrl ?? null,
    decodedBytes: streams.decodedBytes ?? null,
    sizeLimitBytes: streams.sizeLimitBytes ?? null
  });
  if (liveTab?.status && liveTab.status !== 'OK') errors.push({
    code: liveTab.status,
    message: liveTab.message || 'Live source failed',
    source: 'live',
    statusCode: liveTab.statusCode ?? null,
    finalUrl: liveTab.finalUrl ?? null,
    decodedBytes: liveTab.decodedBytes ?? null,
    sizeLimitBytes: liveTab.sizeLimitBytes ?? null
  });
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
  const RSS_PLAUSIBILITY_MS = 48 * 60 * 60 * 1000;
  const historicalBadgePattern = /watch again|watched|ended|completed|replay|premiere replay|views/i;
  const liveUpcomingBadgePattern = /live now|is live|upcoming|scheduled|premiere|starting soon/i;
  for (const candidate of map.values()) {
    const badgeText = JSON.stringify(candidate.badges || []);
    const titleText = String(candidate.title || '');
    const hasLiveUpcomingHint = candidate.liveHint ||
      liveUpcomingBadgePattern.test(badgeText) ||
      /\blive now\b|\bstarting soon\b|\bupcoming\b|\bscheduled\b|\blive\b|(?:^|\D)\d{1,2}[:：]\d{2}(?:\D|$)/i.test(titleText);
    const publishedTime = Date.parse(candidate.published || 0);
    const recentRss = candidate.sources?.includes('rss') &&
      Number.isFinite(publishedTime) &&
      publishedTime >= now() - RSS_PLAUSIBILITY_MS &&
      publishedTime <= now() + 7 * 24 * 60 * 60 * 1000;
    const bothAndNearStreamsTop = candidate.sources?.includes('rss') &&
      candidate.sources?.includes('streams') &&
      (candidate.streamsIndex ?? Number.MAX_SAFE_INTEGER) < 10;
    const completedPresentation = historicalBadgePattern.test(badgeText) && !hasLiveUpcomingHint;
    candidate.plausible = Boolean(hasLiveUpcomingHint || recentRss || bothAndNearStreamsTop) &&
      !completedPresentation;
  }
  const allCandidates = [...map.values()];
  const plausibleCandidates = allCandidates.filter(candidate => candidate.plausible);
  const historicalCandidatesSkipped = allCandidates.filter(candidate => !candidate.plausible).length;
  const candidates = plausibleCandidates.sort((a, b) => {
    const badgeText = value => JSON.stringify(value.badges || []).toLowerCase();
    const liveBadge = value => value.liveHint || /live now|is live|live/.test(badgeText(value)) ? 1 : 0;
    const upcomingBadge = value => /upcoming|scheduled|premiere/.test(badgeText(value)) ? 1 : 0;
    const liveDiff = liveBadge(b) - liveBadge(a);
    if (liveDiff) return liveDiff;
    const upcomingDiff = upcomingBadge(b) - upcomingBadge(a);
    if (upcomingDiff) return upcomingDiff;
    const bothSourcesDiff = (b.sources.includes('rss') && b.sources.includes('streams') ? 1 : 0) -
      (a.sources.includes('rss') && a.sources.includes('streams') ? 1 : 0);
    if (bothSourcesDiff) return bothSourcesDiff;
    const publishedDiff = Date.parse(b.published || 0) - Date.parse(a.published || 0);
    if (!Number.isNaN(publishedDiff) && publishedDiff) return publishedDiff;
    return (a.streamsIndex ?? Number.MAX_SAFE_INTEGER) - (b.streamsIndex ?? Number.MAX_SAFE_INTEGER);
  });
  const verificationCap = options.includeAllUpcoming ? 20 : 6;
  const capped = candidates.length > verificationCap;
  const selectedCandidates = candidates.slice(0, verificationCap);
  const live = [];
  const upcoming = [];
  const candidateErrors = [];
  let foreignCandidatesDiscarded = 0;
  let mismatches = 0;
  let missingIdentity = 0;
  let candidatesVerified = 0;
  let stoppedEarly = false;
  for (const candidate of selectedCandidates) {
    if (options.forceRefresh) cache.delete(`verify:v2:${channel.channelId}:${candidate.videoId}`);
    candidatesVerified++;
    const result = await verifyCandidate({
      requestedChannelId: channel.channelId,
      candidateVideoId: candidate.videoId,
      forceRefresh: Boolean(options.forceRefresh)
    });
    if (testSpacingMs > 0) await new Promise(resolve => setTimeout(resolve, testSpacingMs));
    if (result.status) {
      candidateErrors.push({
        code: result.status,
        message: result.message || 'Candidate watch-page verification failed',
        videoId: candidate.videoId,
        source: 'watch',
        statusCode: result.statusCode ?? null,
        finalUrl: result.finalUrl ?? null,
        decodedBytes: result.decodedBytes ?? null,
        sizeLimitBytes: result.sizeLimitBytes ?? null
      });
      if (result.identityStatus === 'foreign') foreignCandidatesDiscarded++;
      if (result.identityStatus === 'mismatch') mismatches++;
      if (result.identityStatus === 'missing') missingIdentity++;
      continue;
    }
    if (result.classification === 'unknown') {
      candidateErrors.push({ code: 'PARSER_CHANGED', message: 'Candidate watch-page metadata was missing or contradictory', videoId: candidate.videoId, source: 'watch' });
      continue;
    }
    if (result.identityStatus === 'foreign') {
      foreignCandidatesDiscarded++;
      continue;
    }
    if (result.identityStatus === 'mismatch') {
      mismatches++;
      candidateErrors.push({ code: 'PARSER_CHANGED', message: 'Candidate watch-page primary video ID mismatch', videoId: candidate.videoId, source: 'watch' });
      continue;
    }
    if (result.identityStatus === 'missing') {
      missingIdentity++;
      candidateErrors.push({ code: 'PARSER_CHANGED', message: 'Candidate watch-page owner identity missing', videoId: candidate.videoId, source: 'watch' });
      continue;
    }
    if (result.classification === 'live') {
      live.push({
        videoId: candidate.videoId,
        title: result.title || candidate.title,
        actualStartTime: result.actualStartTime,
        concurrentViewers: result.concurrentViewers,
        videoUrl: `https://www.youtube.com/watch?v=${candidate.videoId}`,
        thumbnailUrl: candidate.thumbnailUrl,
        ownerChannelId: result.ownerChannelId,
        ownerChannelName: result.ownerChannelName,
        requestedChannelId: channel.channelId,
        channelName: channel.channelName || null,
        handle: channel.handle || null,
        confidence: 'confirmed'
      });
    }
    if (result.classification === 'upcoming') {
      upcoming.push({
        videoId: candidate.videoId,
        title: result.title || candidate.title,
        scheduledStartTime: result.scheduledStartTime || result.actualStartTime,
        startsInMinutes: (result.scheduledStartTime || result.actualStartTime)
          ? Math.max(0, Math.round((new Date(result.scheduledStartTime || result.actualStartTime).getTime() - now()) / 60000))
          : null,
        videoUrl: `https://www.youtube.com/watch?v=${candidate.videoId}`,
        thumbnailUrl: candidate.thumbnailUrl,
        ownerChannelId: result.ownerChannelId,
        ownerChannelName: result.ownerChannelName,
        requestedChannelId: channel.channelId,
        channelName: channel.channelName || null,
        handle: channel.handle || null,
        confidence: 'confirmed'
      });
    }
    if (!options.includeAllUpcoming && live.length && upcoming.length) {
      stoppedEarly = true;
      break;
    }
  }
  upcoming.sort((a, b) => new Date(a.scheduledStartTime) - new Date(b.scheduledStartTime));
  if (capped && !stoppedEarly) {
    const remaining = candidates.length - candidatesVerified;
    candidateErrors.push({
      code: 'PARTIAL_COVERAGE',
      message: `Candidate verification coverage was exhausted at ${verificationCap} watch pages`,
      source: 'candidate-selection',
      candidatesFound: allCandidates.length,
      plausibleCandidates: plausibleCandidates.length,
      historicalCandidatesSkipped,
      candidatesVerified,
      foreignCandidatesDiscarded,
      remainingPlausibleCandidates: remaining
    });
  }
  const allErrors = [...errors, ...candidateErrors];
  return {
    live: live[0] || null,
    upcoming,
    errors: allErrors,
    status: allErrors.length ? 'PARTIAL_FAILURE' : 'OK',
    verification: {
      candidatesFound: allCandidates.length,
      plausibleCandidates: plausibleCandidates.length,
      historicalCandidatesSkipped,
      candidatesVerified,
      verificationCap,
      truncated: capped,
      foreignCandidatesDiscarded,
      missingIdentity,
      mismatches
    }
  };
}

async function setupStatus(timezone = 'UTC') {
  const rss = await publicFetch('https://www.youtube.com/feeds/videos.xml?channel_id=UCUcuIINCvAPoxLTVL5t3E2Q');
  const streams = await publicFetch('https://www.youtube.com/@Chan22/streams');
  const streamsInitialData = streams.status === 'OK' ? parseInitialData(streams.text) : null;
  const watchProbe = await publicFetch('https://www.youtube.com/watch?v=dQw4w9WgXcQ');
  const watchProbePlayer = watchProbe.status === 'OK' ? parseInitialPlayerResponse(watchProbe.text) : null;
  const watchClassifierOk = Boolean(watchProbePlayer);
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
    scopedStreamsParserOk: streams.status === 'OK' && Boolean(streamsInitialData?.contents?.twoColumnBrowseResultsRenderer),
    primaryPlayerParserOk: watchClassifierOk,
    watchPageClassifierOk: watchClassifierOk,
    smokeTestChannel: 'Chan22',
    smokeTestRole: 'smoke-test',
    cacheEntryCount: cache.size,
    cacheOk: true,
    circuitBreakerOpen: now() < circuitUntil,
    circuitBreakerUntil: now() < circuitUntil ? new Date(circuitUntil).toISOString() : null,
    watchlistPathWritable: watchlistWritable,
    lastSuccessfulCheckAt: null,
    checkedAt: isoCheckedAt(timezone),
    timezone
  };
}

module.exports = {
  MAX_RESPONSE_BYTES,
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
  parseInitialPlayerResponse,
  isoCheckedAt,
  publicFetch,
  setClockForTests,
  setRequestSpacingForTests(value) {
    testSpacingMs = Number(value) || 0;
  },
  clearCacheForTests() {
    cache.clear();
    circuitUntil = 0;
  }
};
