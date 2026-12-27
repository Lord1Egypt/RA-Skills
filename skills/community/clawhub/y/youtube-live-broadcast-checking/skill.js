const store = require('./store');
const provider = require('./provider');

function getDefaults(params = {}) {
  return {
    timezone: params.timezone || process.env.TZ || 'UTC',
    locale: params.locale || (process.env.OPENCLAW_LOCALE || 'en')
  };
}

function envelope(status, params, data = {}) {
  const { timezone, locale } = getDefaults(params);
  const storageError = store.getStorageError();
  if (storageError && status !== 'STORAGE_CORRUPT') status = 'STORAGE_CORRUPT';
  return {
    status,
    checkedAt: provider.isoCheckedAt(timezone),
    timezone,
    locale,
    source: 'youtube-public-rss-and-pages',
    stale: false,
    ...data,
    errors: data.errors || (storageError ? [storageError] : [])
  };
}

function formatBroadcastTime(value, timezone) {
  if (!value) return 'unknown time';
  try {
    return new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23',
      timeZoneName: 'short'
    }).format(new Date(value));
  } catch {
    return value;
  }
}

function buildDisplayText(channels, params) {
  const { timezone, locale } = getDefaults(params);
  const checked = provider.isoCheckedAt(timezone);
  const parts = [];
  for (const channel of channels) {
    const identity = [channel.channelName, channel.handle].filter(Boolean).join(' ');
    const label = identity || channel.channelId || 'Unknown channel';
    if (locale === 'zh-HK') {
      parts.push(`${label}：`);
      if (channel.live) {
        parts.push(`正在直播「${channel.live.title || '未命名直播'}」，開始時間 ${formatBroadcastTime(channel.live.actualStartTime, timezone)}，${channel.live.videoUrl}`);
      } else {
        parts.push('在已檢查的公開來源中未找到已確認的目前直播。');
      }
      if (channel.upcoming?.length) {
        const next = channel.upcoming[0];
        parts.push(`下次已確認節目「${next.title || '未命名節目'}」，預定時間 ${formatBroadcastTime(next.scheduledStartTime, timezone)}，${next.videoUrl}`);
      } else {
        parts.push('在已檢查的公開來源中未找到已確認的即將開始節目。');
      }
    } else {
      parts.push(`${label}:`);
      if (channel.live) {
        parts.push(`Currently live: "${channel.live.title || 'Untitled broadcast'}", started ${formatBroadcastTime(channel.live.actualStartTime, timezone)}, ${channel.live.videoUrl}`);
      } else {
        parts.push('No confirmed current live broadcast found in the checked public sources.');
      }
      if (channel.upcoming?.length) {
        const next = channel.upcoming[0];
        parts.push(`Next upcoming: "${next.title || 'Untitled broadcast'}", scheduled ${formatBroadcastTime(next.scheduledStartTime, timezone)}, ${next.videoUrl}`);
      } else {
        parts.push('No confirmed upcoming broadcast found in the checked public sources.');
      }
    }
    const uncertainty = [...(channel.errors || []), ...(channel.error ? [channel.error] : [])];
    if (uncertainty.length) {
      const message = locale === 'zh-HK'
        ? `不確定性：${uncertainty.map(error => error.code).join(', ')}`
        : `Uncertainty: ${uncertainty.map(error => error.code).join(', ')}`;
      parts.push(message);
    }
    const warnings = channel.warnings || [];
    if (warnings.length) {
      parts.push(warnings.map(warning => warning.message).join(' '));
    }
  }
  parts.push(locale === 'zh-HK'
    ? `檢查時間：${checked}（${timezone}）。`
    : `Checked ${checked} (${timezone}).`);
  return parts.join(' ');
}

async function resolve(params) {
  const identifier = params.channel_id || params.identifier;
  if (params.confirm_channel_id && params.channel_id) {
    const alias = provider.normalizeName(params.channel_id);
    store.setAlias(alias, params.confirm_channel_id);
  }
  return provider.resolveChannel(identifier);
}

async function addChannel(params) {
  if (!params.channel_id) return envelope('INVALID_INPUT', params, { errors: [{ code: 'INVALID_INPUT', message: 'channel_id is required' }] });
  if (params.confirm_channel_id) {
    store.setAlias(provider.normalizeName(params.channel_id), params.confirm_channel_id);
  }
  const resolved = await resolve(params);
  if (resolved.status) {
    if (resolved.status === 'AMBIGUOUS_CHANNEL') return envelope(resolved.status, params, { query: resolved.query, candidates: resolved.candidates });
    return envelope(resolved.status, params, { errors: [{ code: resolved.status, message: resolved.message || 'Channel could not be resolved' }] });
  }
  if (!provider.isChannelId(resolved.channelId)) return envelope('CHANNEL_NOT_FOUND', params, { errors: [{ code: 'CHANNEL_NOT_FOUND', message: 'No valid channel ID was resolved' }] });
  if (!resolved.channelName) {
    try {
      const rss = await provider.getRssCandidates(resolved.channelId);
      if (Array.isArray(rss) && rss.length) {
        const handleResponse = resolved.handle ? null : null;
        resolved.channelName = 'YouTube Channel';
      }
    } catch {}
  }
  const alreadyPresent = Boolean(store.findChannel(resolved.channelId));
  const saved = store.addChannel({
    id: resolved.channelId,
    channelId: resolved.channelId,
    handle: resolved.handle,
    name: resolved.channelName || 'YouTube Channel',
    added_at: new Date().toISOString(),
    last_verified_at: null
  });
  if (!saved && store.getStorageError()) return envelope('STORAGE_CORRUPT', params, { errors: [store.getStorageError()] });
  return envelope('OK', params, {
    data: {
      id: resolved.channelId,
      name: resolved.channelName || 'YouTube Channel',
      status: alreadyPresent ? 'unchanged' : 'added'
    }
  });
}

async function removeChannel(params) {
  if (!params.channel_id) return envelope('INVALID_INPUT', params, { errors: [{ code: 'INVALID_INPUT', message: 'channel_id is required' }] });
  const resolved = await resolve(params);
  if (resolved.status) return envelope(resolved.status, params, { errors: [{ code: resolved.status, message: resolved.message || 'Channel could not be resolved' }] });
  const removed = store.removeChannelById(resolved.channelId);
  return envelope('OK', params, { data: { removed } });
}

async function listChannels(params) {
  return envelope('OK', params, { channels: store.getWatchlist(), data: { channels: store.getWatchlist() } });
}

async function resolveChannelId(params) {
  if (!params.channel_id && !params.identifier) return envelope('INVALID_INPUT', params, { errors: [{ code: 'INVALID_INPUT', message: 'channel_id is required' }] });
  if (params.confirm_channel_id) {
    store.setAlias(provider.normalizeName(params.channel_id), params.confirm_channel_id);
  }
  const resolved = await resolve(params);
  if (resolved.status) {
    if (resolved.status === 'AMBIGUOUS_CHANNEL') return envelope(resolved.status, params, { query: resolved.query, candidates: resolved.candidates });
    return envelope(resolved.status, params, { errors: [{ code: resolved.status, message: resolved.message || 'Channel could not be resolved' }] });
  }
  return envelope('OK', params, { data: resolved });
}

async function checkOne(identifier, params) {
  const resolved = await provider.resolveChannel(identifier);
  if (resolved.status) {
    return {
      status: resolved.status,
      channelId: null,
      handle: null,
      channelName: null,
      live: null,
      upcoming: [],
      error: { code: resolved.status, message: resolved.message || 'Channel could not be resolved' }
    };
  }
  const result = await provider.getChannelStatus(resolved, {
    forceRefresh: Boolean(params.forceRefresh),
    includeAllUpcoming: Boolean(params.include_all_upcoming)
  });
  if (result.status && result.status !== 'OK' && result.status !== 'PARTIAL_FAILURE') {
    return {
      status: result.status,
      channelId: resolved.channelId,
      handle: resolved.handle,
      channelName: resolved.channelName || store.findChannel(resolved.channelId)?.name || null,
      live: null,
      upcoming: [],
      error: { code: result.status, message: result.message }
    };
  }
  const warnings = [
    ...(result.live ? [provider.detectTitleTimeConflict(result.live.title, result.live.actualStartTime, getDefaults(params).timezone)].filter(Boolean) : []),
    ...result.upcoming.flatMap(item => [provider.detectTitleTimeConflict(item.title, item.scheduledStartTime, getDefaults(params).timezone)].filter(Boolean))
  ];
  return {
    status: result.status || 'OK',
    channelId: resolved.channelId,
    handle: resolved.handle,
    channelName: resolved.channelName || store.findChannel(resolved.channelId)?.name || null,
    live: result.live,
    upcoming: result.upcoming,
    warnings,
    errors: result.errors || [],
    verification: result.verification || null,
    error: result.status === 'PARTIAL_FAILURE'
      ? { code: 'PARTIAL_FAILURE', message: 'One or more public sources or candidate verifications were incomplete' }
      : null
  };
}

async function checkFullStatus(params = {}) {
  const { timezone, locale } = getDefaults(params);
  let identifiers = params.channel_ids;
  if (!Array.isArray(identifiers) || identifiers.length === 0) {
    identifiers = store.getWatchlist().map(channel => channel.handle || channel.id);
  }
  if (!identifiers.length) {
    return envelope('NO_CONFIRMED_LIVE_OR_UPCOMING_FOUND', params, {
      displayText: locale === 'zh-HK'
        ? '此 watchlist 暫時沒有頻道；暫未在已檢查的公開來源中找到直播或即將開始的節目。'
        : 'The watchlist is empty; no confirmed live/upcoming broadcast was found in the checked public sources.',
      channels: [],
      nextReminderAt: null
    });
  }
  const channels = [];
  for (const identifier of identifiers) channels.push(await checkOne(identifier, params));
  const errors = channels.flatMap(channel =>
    (channel.errors && channel.errors.length
      ? channel.errors.map(error => ({ channelId: channel.channelId, ...error }))
      : channel.error ? [{ channelId: channel.channelId, ...channel.error }] : [])
  );
  const warnings = channels.flatMap(channel => (channel.warnings || []).map(warning => ({ channelId: channel.channelId, ...warning })));
  const upcoming = channels.flatMap(channel => channel.upcoming.map(item => ({
    ...item,
    channelId: channel.channelId,
    channelName: channel.channelName
  }))).sort((a, b) => new Date(a.scheduledStartTime) - new Date(b.scheduledStartTime));

  let status = 'OK';
  if (errors.length && channels.length === errors.length) status = 'PARTIAL_FAILURE';
  else if (errors.length) status = 'PARTIAL_FAILURE';
  else if (!channels.some(channel => channel.live) && !upcoming.length) status = 'NO_CONFIRMED_LIVE_OR_UPCOMING_FOUND';

  let nextReminderAt = null;
  if (upcoming.length) {
    const earliest = new Date(upcoming[0].scheduledStartTime).getTime();
    nextReminderAt = provider.isoCheckedAt(timezone);
    const reminder = new Date(earliest - 15 * 60 * 1000);
    nextReminderAt = reminder.toISOString();
  }
  const displayText = buildDisplayText(channels, params);
  return envelope(status, params, { displayText, channels, nextReminderAt, warnings, errors });
}

async function getNextBroadcast(params) {
  if (!params.channel_id) return envelope('INVALID_INPUT', params, { errors: [{ code: 'INVALID_INPUT', message: 'channel_id is required' }] });
  const result = await checkOne(params.channel_id, params);
  if (result.error && result.status !== 'PARTIAL_FAILURE') return envelope(result.status, params, { channel: result, displayText: buildDisplayText([result], params), errors: [result.error] });
  if (!result.upcoming.length && !result.live) {
    return envelope('NO_CONFIRMED_LIVE_OR_UPCOMING_FOUND', params, {
      channel: result,
      displayText: buildDisplayText([result], params),
      data: { live: null, nextUpcoming: null },
      warnings: result.warnings || []
    });
  }
  return envelope(result.status === 'PARTIAL_FAILURE' ? 'PARTIAL_FAILURE' : 'OK', params, {
    channel: result,
    displayText: buildDisplayText([result], params),
    data: { live: result.live, nextUpcoming: result.upcoming[0] || null },
    warnings: result.warnings || [],
    errors: result.errors || []
  });
}

async function getLiveBroadcast(params) {
  if (!params.channel_id) return envelope('INVALID_INPUT', params, { errors: [{ code: 'INVALID_INPUT', message: 'channel_id is required' }] });
  const result = await checkOne(params.channel_id, params);
  if (result.error && result.status !== 'PARTIAL_FAILURE') return envelope(result.status, params, { channel: result, displayText: buildDisplayText([result], params), errors: [result.error] });
  if (!result.live) {
    return envelope(result.status === 'PARTIAL_FAILURE' ? 'PARTIAL_FAILURE' : 'NOT_LIVE', params, {
      channel: result,
      displayText: buildDisplayText([result], params),
      data: null,
      errors: result.errors || []
    });
  }
  return envelope(result.status === 'PARTIAL_FAILURE' ? 'PARTIAL_FAILURE' : 'OK', params, {
    channel: result,
    displayText: buildDisplayText([result], params),
    data: result.live,
    errors: result.errors || []
  });
}

async function checkUpcomingBroadcasts(params) {
  return checkFullStatus(params);
}

async function setupStatus(params = {}) {
  const defaults = getDefaults(params);
  const result = await provider.setupStatus(defaults.timezone);
  return { ...result, locale: defaults.locale };
}

async function checkLiveStatus() {
  return envelope('NOT_LIVE', {}, {
    displayText: 'check_live_status is deprecated. Use get_live_broadcast or check_full_status.',
    errors: [{ code: 'DEPRECATED', message: 'check_live_status is deprecated' }]
  });
}

module.exports = {
  tools: {
    add_channel: addChannel,
    remove_channel: removeChannel,
    list_channels: listChannels,
    get_next_broadcast: getNextBroadcast,
    check_upcoming_broadcasts: checkUpcomingBroadcasts,
    get_live_broadcast: getLiveBroadcast,
    resolve_channel_id: resolveChannelId,
    check_full_status: checkFullStatus,
    setup_status: setupStatus,
    check_live_status: checkLiveStatus
  }
};
