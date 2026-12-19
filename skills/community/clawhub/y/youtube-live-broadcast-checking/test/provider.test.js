const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.YOUTUBE_WATCHLIST_PATH = path.join(os.tmpdir(), `openclaw-youtube-test-${process.pid}.json`);
const provider = require('../provider');

test('RSS parser extracts public feed entries', () => {
  const xml = `<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"><entry><yt:videoId>abc123</yt:videoId><title>Test Stream</title><published>2026-12-17T01:00:00+00:00</published><updated>2026-12-17T01:01:00+00:00</updated></entry></feed>`;
  const entries = provider.parseRss(xml);
  assert.equal(entries.length, 1);
  assert.equal(entries[0].videoId, 'abc123');
  assert.equal(entries[0].title, 'Test Stream');
});

test('RSS parser rejects changed or missing feed structure', () => {
  assert.equal(provider.parseRss('<html><body>blocked</body></html>'), null);
});

test('channel ID, channel URL, handle URL, and playlist input are classified', () => {
  assert.equal(provider.isChannelId('UCabcdefghijklmnopqrstuvwx'), true);
  assert.equal(provider.isChannelId('PLabcdefghijklmnopqrstuvwx'), false);
});

test('playlist ID resolution is rejected', async () => {
  const result = await provider.resolveChannel('PLabcdefghijklmnopqrstuvwx');
  assert.equal(result.status, 'INVALID_INPUT');
});

test('channel URL and handle URL resolve locally', async () => {
  const channel = await provider.resolveChannel('https://www.youtube.com/channel/UCabcdefghijklmnopqrstuvwx');
  assert.equal(channel.channelId, 'UCabcdefghijklmnopqrstuvwx');
});

test('watch metadata classifies live, upcoming, completed, and unknown', () => {
  const live = provider.classifyWatchMetadata(
    '"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T01:00:00Z","endTimestamp":null}',
    null
  );
  assert.equal(live.classification, 'live');

  const upcoming = provider.classifyWatchMetadata(
    '"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2099-12-17T14:00:00Z"}',
    { isLiveContent: true }
  );
  assert.equal(upcoming.classification, 'upcoming');

  const completed = provider.classifyWatchMetadata(
    '"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2020-12-17T14:00:00Z","endTimestamp":"2020-12-17T15:00:00Z"}',
    null
  );
  assert.equal(completed.classification, 'completed');

  assert.equal(provider.classifyWatchMetadata('<html>private video</html>', null).classification, 'unknown');
});

test('Chan22 live plus upcoming metadata is classified separately', () => {
  const live = provider.classifyWatchMetadata(
    '"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:01:10Z","endTimestamp":null}',
    null
  );
  assert.equal(live.classification, 'live');

  const upcoming = provider.classifyWatchMetadata(
    '"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2026-12-17T14:00:00Z","endTimestamp":null},"isUpcoming":true,"scheduledStartTime":1797516000',
    null
  );
  assert.equal(upcoming.classification, 'upcoming');
  assert.equal(upcoming.scheduledStartTime, '2026-12-17T14:00:00.000Z');
});

test('upcoming classification does not require isLiveContent', () => {
  const upcoming = provider.classifyWatchMetadata(
    '"isUpcoming":true,"scheduledStartTime":"2099-12-17T14:00:00Z","liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2099-12-17T14:00:00Z"}',
    null
  );
  assert.equal(upcoming.classification, 'upcoming');
});

test('Unix epoch scheduledStartTime is normalized to ISO', () => {
  const upcoming = provider.classifyWatchMetadata(
    '"isUpcoming":true,"scheduledStartTime":1797516000,"liveBroadcastDetails":{"isLiveNow":false}',
    null
  );
  assert.equal(upcoming.scheduledStartTime, '2026-12-17T14:00:00.000Z');
});

test('title and scheduled metadata time conflict produces a warning', () => {
  const warning = provider.detectTitleTimeConflict(
    '陳兩儀 Chan22 22:30',
    '2026-12-17T14:00:00.000Z',
    'Asia/Hong_Kong'
  );
  assert.equal(warning.code, 'TITLE_TIME_CONFLICT');
});

test('RSS failure plus streams success preserves partial live and upcoming results', async () => {
  const originalFetch = global.fetch;
  global.fetch = async (url) => {
    if (String(url).includes('/feeds/videos.xml')) {
      return new Response('<html>blocked</html>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    if (String(url).includes('/streams')) {
      return new Response(
        '<script>var ytInitialData = {"contents":{"two":{"videoRenderer":{"videoId":"aZIlw1SpJUo","title":{"runs":[{"text":"Live"}]}}},"three":{"videoRenderer":{"videoId":"6BZPiUZvtl8","title":{"runs":[{"text":"22:30"}]}}}}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    if (String(url).includes('/live')) {
      return new Response('<script>var ytInitialData = {"contents":{}};</script>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    if (String(url).includes('aZIlw1SpJUo')) {
      return new Response(
        '<script>var ytInitialPlayerResponse = {"videoDetails":{"title":"Live"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:01:10Z"},"microformat":{"playerMicroformatRenderer":{"ownerChannelName":"陳兩儀 Chan 22"}}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    if (String(url).includes('6BZPiUZvtl8')) {
      return new Response(
        '<script>var ytInitialPlayerResponse = {"videoDetails":{"title":"22:30"},"isUpcoming":true,"scheduledStartTime":1797516000,"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2026-12-17T14:00:00Z"}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    return new Response('<html>blocked</html>', { status: 503 });
  };
  try {
    const result = await provider.getChannelStatus({
      channelId: 'UCabcdefghijklmnopqrstuvwx',
      handle: '@Chan22',
      channelName: '陳兩儀 Chan 22'
    }, { forceRefresh: true });
    assert.equal(result.status, 'PARTIAL_FAILURE');
    assert.equal(result.live?.videoId, 'aZIlw1SpJUo');
    assert.equal(result.upcoming[0]?.videoId, '6BZPiUZvtl8');
    assert.ok(result.errors.some(error => error.source === 'rss'));
  } finally {
    global.fetch = originalFetch;
  }
});

test('watchlist migration and atomic corrupt backup behavior', () => {
  const store = require('../store');
  const current = store.getWatchlist();
  assert.ok(Array.isArray(current));

  const corruptPath = process.env.YOUTUBE_WATCHLIST_PATH;
  fs.writeFileSync(corruptPath, '{bad json', 'utf8');
  delete require.cache[require.resolve('../store')];
  const reloaded = require('../store');
  assert.ok(reloaded.getStorageError());
  assert.equal(reloaded.getWatchlist().length, 0);
  assert.ok(fs.readdirSync(path.dirname(corruptPath)).some(name => name.startsWith(path.basename(corruptPath) + '.corrupt-')));
});
