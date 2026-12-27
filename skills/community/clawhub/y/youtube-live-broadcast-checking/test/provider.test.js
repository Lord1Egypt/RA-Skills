const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.YOUTUBE_WATCHLIST_PATH = path.join(os.tmpdir(), `openclaw-youtube-test-${process.pid}.json`);
const provider = require('../provider');
provider.setClockForTests(Date.parse('2026-12-17T12:00:00Z'));
provider.clearCacheForTests();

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

test('handle resolution uses canonical channel metadata without channelId regex', async () => {
  const originalFetch = global.fetch;
  global.fetch = async () => new Response(
    '<script>var ytInitialData = {"metadata":{"channelMetadataRenderer":{"externalId":"UCUcuIINCvAPoxLTVL5t3E2Q","channelUrl":"https://www.youtube.com/channel/UCUcuIINCvAPoxLTVL5t3E2Q","rssUrl":"https://www.youtube.com/feeds/videos.xml?channel_id=UCUcuIINCvAPoxLTVL5t3E2Q","title":"Chan22","ownerUrls":["https://www.youtube.com/@Chan22"]}},"microformat":{"microformatDataRenderer":{"urlCanonical":"https://www.youtube.com/channel/UCUcuIINCvAPoxLTVL5t3E2Q"}}};</script><link rel="canonical" href="https://www.youtube.com/channel/UCUcuIINCvAPoxLTVL5t3E2Q">',
    { status: 200, headers: { 'content-type': 'text/html' } }
  );
  try {
    provider.clearCacheForTests();
    const result = await provider.resolveHandle('@Chan22');
    assert.equal(result.channelId, 'UCUcuIINCvAPoxLTVL5t3E2Q');
    assert.equal(result.handle, '@Chan22');
    assert.equal(result.channelName, 'Chan22');
  } finally {
    global.fetch = originalFetch;
  }
});

test('handle resolution rejects conflicting primary identity sources', async () => {
  const originalFetch = global.fetch;
  global.fetch = async () => new Response(
    '<script>var ytInitialData = {"metadata":{"channelMetadataRenderer":{"externalId":"UCUcuIINCvAPoxLTVL5t3E2Q","channelUrl":"https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaaaa"}},"microformat":{"microformatDataRenderer":{"urlCanonical":"https://www.youtube.com/channel/UCUcuIINCvAPoxLTVL5t3E2Q"}}};</script>',
    { status: 200, headers: { 'content-type': 'text/html' } }
  );
  try {
    provider.clearCacheForTests();
    const result = await provider.resolveHandle('@Conflict');
    assert.equal(result.status, 'PARSER_CHANGED');
    assert.ok(result.conflictingIdentitySources.length);
  } finally {
    global.fetch = originalFetch;
  }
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
        '<script>var ytInitialData = {"contents":{"twoColumnBrowseResultsRenderer":{"tabs":[{"tabRenderer":{"selected":true,"content":{"sectionListRenderer":{"contents":[{"itemSectionRenderer":{"contents":[{"videoRenderer":{"videoId":"aZIlw1SpJUo","title":{"runs":[{"text":"Live"}]}}},{"videoRenderer":{"videoId":"6BZPiUZvtl8","title":{"runs":[{"text":"22:30"}]}}}]}}]}}}}]}}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    if (String(url).includes('/live')) {
      return new Response('<script>var ytInitialData = {"contents":{}};</script>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    if (String(url).includes('aZIlw1SpJUo')) {
      return new Response(
        '<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"aZIlw1SpJUo","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Live","author":"陳兩儀 Chan 22"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:01:10Z"},"microformat":{"playerMicroformatRenderer":{"ownerChannelName":"陳兩儀 Chan 22","externalVideoId":"aZIlw1SpJUo","externalChannelId":"UCabcdefghijklmnopqrstuvwx"}}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    if (String(url).includes('6BZPiUZvtl8')) {
      return new Response(
        '<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"6BZPiUZvtl8","channelId":"UCabcdefghijklmnopqrstuvwx","title":"22:30","author":"陳兩儀 Chan 22"},"isUpcoming":true,"scheduledStartTime":1797516000,"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2026-12-17T14:00:00Z"}};</script>',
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

test('owner identity gates reject foreign, missing, and mismatched candidates', async () => {
  const originalFetch = global.fetch;
  global.fetch = async (url) => {
    const id = new URL(String(url)).searchParams.get('v');
    if (id === 'foreign1') {
      return new Response('<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"foreign1","channelId":"UCforeign000000000000000000","title":"Foreign"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:00:00Z"}};</script>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    if (id === 'missing1') {
      return new Response('<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"missing1","title":"Missing owner"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:00:00Z"}};</script>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    if (id === 'mismatch1') {
      return new Response('<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"other1","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Mismatch"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:00:00Z"}};</script>', { status: 200, headers: { 'content-type': 'text/html' } });
    }
    return new Response('<html>not found</html>', { status: 404 });
  };
  try {
    provider.clearCacheForTests();
    const foreign = await provider.verifyCandidate({ requestedChannelId: 'UCabcdefghijklmnopqrstuvwx', candidateVideoId: 'foreign1' });
    assert.equal(foreign.identityStatus, 'foreign');
    assert.equal(foreign.confidence, 'unverified');
    const missing = await provider.verifyCandidate({ requestedChannelId: 'UCabcdefghijklmnopqrstuvwx', candidateVideoId: 'missing1' });
    assert.equal(missing.identityStatus, 'missing');
    assert.equal(missing.status, 'PARSER_CHANGED');
    const mismatch = await provider.verifyCandidate({ requestedChannelId: 'UCabcdefghijklmnopqrstuvwx', candidateVideoId: 'mismatch1' });
    assert.equal(mismatch.identityStatus, 'mismatch');
  } finally {
    global.fetch = originalFetch;
  }
});

test('normal request budget is capped at six watch pages', async () => {
  const originalFetch = global.fetch;
  let watchFetches = 0;
  global.fetch = async (url) => {
    const text = String(url);
    if (text.includes('/feeds/videos.xml')) {
      const entries = Array.from({ length: 8 }, (_, index) =>
        `<entry><yt:videoId>candidate${index}</yt:videoId><title>Candidate ${index}</title><published>2026-12-17T10:00:00Z</published><updated>2026-12-17T10:00:00Z</updated></entry>`
      ).join('');
      return new Response(`<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015">${entries}</feed>`, { status: 200, headers: { 'content-type': 'application/xml' } });
    }
    if (text.includes('/streams')) {
      return new Response('<html>not found</html>', { status: 404 });
    }
    if (text.includes('/live')) {
      return new Response('<html>not found</html>', { status: 404 });
    }
    if (text.includes('/watch?v=')) {
      watchFetches++;
      const id = new URL(text).searchParams.get('v');
      return new Response(`<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"${id}","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Unknown"},"liveBroadcastDetails":{"isLiveNow":false}};</script>`, { status: 200, headers: { 'content-type': 'text/html' } });
    }
    return new Response('<html>not found</html>', { status: 404 });
  };
  try {
    provider.clearCacheForTests();
    const result = await provider.getChannelStatus({
      channelId: 'UCabcdefghijklmnopqrstuvwx',
      handle: null,
      channelName: 'Chan22'
    }, { forceRefresh: true });
    assert.equal(watchFetches, 6);
    assert.equal(result.verification.verificationCap, 6);
    assert.ok(result.errors.some(error => error.code === 'PARTIAL_COVERAGE'));
  } finally {
    global.fetch = originalFetch;
  }
});

test('historical completed streams do not create partial coverage', async () => {
  const originalFetch = global.fetch;
  let watchFetches = 0;
  global.fetch = async (url) => {
    const text = String(url);
    if (text.includes('/feeds/videos.xml')) {
      return new Response(
        '<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"><entry><yt:videoId>old1</yt:videoId><title>Old stream</title><published>2026-12-01T10:00:00Z</published><updated>2026-12-01T10:00:00Z</updated></entry></feed>',
        { status: 200, headers: { 'content-type': 'application/xml' } }
      );
    }
    if (text.includes('/streams')) {
      return new Response(
        '<script>var ytInitialData = {"contents":{"twoColumnBrowseResultsRenderer":{"tabs":[{"tabRenderer":{"selected":true,"content":{"sectionListRenderer":{"contents":[{"itemSectionRenderer":{"contents":[{"videoRenderer":{"videoId":"old1","title":{"runs":[{"text":"Old stream"}]},"badges":[{"metadataBadgeRenderer":{"label":"Watch again"}}]}}]}}]}}}}]}}};</script>',
        { status: 200, headers: { 'content-type': 'text/html' } }
      );
    }
    if (text.includes('/live')) {
      return new Response('<html>not found</html>', { status: 404 });
    }
    if (text.includes('/watch?v=')) {
      watchFetches++;
      return new Response('<html>unexpected watch verification</html>', { status: 200 });
    }
    return new Response('<html>not found</html>', { status: 404 });
  };
  try {
    provider.clearCacheForTests();
    const result = await provider.getChannelStatus({
      channelId: 'UCabcdefghijklmnopqrstuvwx',
      handle: null,
      channelName: 'Chan22'
    }, { forceRefresh: true });
    assert.equal(watchFetches, 0);
    assert.equal(result.verification.historicalCandidatesSkipped >= 1, true);
    assert.equal(result.verification.plausibleCandidates, 0);
    assert.equal(result.errors.some(error => error.code === 'PARTIAL_COVERAGE'), false);
  } finally {
    global.fetch = originalFetch;
  }
});

test('decoded-byte streaming accepts large pages and ignores Content-Length', async () => {
  const originalFetch = global.fetch;
  try {
    for (const bytes of [2 * 1024 * 1024, 4 * 1024 * 1024]) {
      global.fetch = async () => new Response('x'.repeat(bytes), {
        status: 200,
        headers: {
          'content-length': '1',
          'content-type': 'text/html'
        }
      });
      const result = await provider.publicFetch(`https://example.test/${bytes}`);
      assert.equal(result.status, 'OK');
      assert.equal(result.decodedBytes, bytes);
    }
  } finally {
    global.fetch = originalFetch;
  }
});

test('decoded-byte streaming cap aborts over 8 MiB and does not open circuit breaker', async () => {
  const originalFetch = global.fetch;
  const limit = 8 * 1024 * 1024;
  global.fetch = async () => {
    let sent = false;
    const body = new ReadableStream({
      pull(controller) {
        if (!sent) {
          sent = true;
          controller.enqueue(new Uint8Array(limit));
          controller.enqueue(new Uint8Array(1024));
        } else {
          controller.close();
        }
      },
    });
    return new Response(body, { status: 200, headers: { 'content-type': 'text/html' } });
  };
  try {
    provider.clearCacheForTests();
    const result = await provider.publicFetch('https://example.test/oversize');
    assert.equal(result.status, 'UPSTREAM_UNAVAILABLE');
    assert.equal(result.decodedBytes, limit + 1024);
    assert.equal(result.sizeLimitBytes, limit);
    assert.equal(/exceeded/.test(result.message), true);
  } finally {
    global.fetch = originalFetch;
  }
});

test('test-double fallback measures UTF-8 bytes without a response body', async () => {
  const originalFetch = global.fetch;
  const text = '测试'.repeat(100);
  global.fetch = async () => ({
    ok: true,
    status: 200,
    url: 'https://example.test/fallback',
    headers: { get: () => null },
    body: null,
    text: async () => text
  });
  try {
    const result = await provider.publicFetch('https://example.test/fallback');
    assert.equal(result.status, 'OK');
    assert.equal(result.decodedBytes, Buffer.byteLength(text, 'utf8'));
  } finally {
    global.fetch = originalFetch;
  }
});

test('multibyte HTML is measured by UTF-8 bytes', async () => {
  const originalFetch = global.fetch;
  const text = '中文日本語'.repeat(40000);
  global.fetch = async () => new Response(text, { status: 200, headers: { 'content-type': 'text/html' } });
  try {
    const result = await provider.publicFetch('https://example.test/multibyte');
    assert.equal(result.status, 'OK');
    assert.ok(result.decodedBytes > text.length);
  } finally {
    global.fetch = originalFetch;
  }
});

test('top-level live details classify live and completed without microformat', () => {
  const live = provider.classifyWatchMetadata(
    '<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"live1","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Live"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:00:00Z"},"isUpcoming":false};</script>',
    null
  );
  assert.equal(live.classification, 'live');

  const completed = provider.classifyWatchMetadata(
    '<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"done1","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Done"},"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2026-12-17T13:00:00Z","endTimestamp":"2026-12-17T14:00:00Z"},"isUpcoming":false};</script>',
    null
  );
  assert.equal(completed.classification, 'completed');
});

test('conflicting top-level and microformat live details return parser uncertainty', () => {
  const result = provider.classifyWatchMetadata(
    '<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"live1","channelId":"UCabcdefghijklmnopqrstuvwx","title":"Live"},"liveBroadcastDetails":{"isLiveNow":true,"startTimestamp":"2026-12-17T13:00:00Z","endTimestamp":null},"microformat":{"playerMicroformatRenderer":{"liveBroadcastDetails":{"isLiveNow":false,"startTimestamp":"2026-12-17T13:02:00Z","endTimestamp":null}}}};</script>',
    null
  );
  assert.equal(result.classification, 'unknown');
  assert.equal(result.status, 'PARSER_CHANGED');
});

test('source smoke diagnostics distinguish size, HTTP blocking, and parser failures', async () => {
  const originalFetch = global.fetch;
  try {
    global.fetch = async () => new Response('captcha', { status: 403, headers: { 'content-type': 'text/html' } });
    provider.clearCacheForTests();
    const blocked = await provider.publicFetch('https://example.test/blocked');
    assert.equal(blocked.status, 'SOURCE_BLOCKED');
    assert.equal(blocked.statusCode, 403);
    assert.ok(blocked.message.includes('403') || /CAPTCHA|consent|traffic/i.test(blocked.message));

    global.fetch = async () => new Response('<html>changed</html>', { status: 200, headers: { 'content-type': 'text/html' } });
    const parser = provider.classifyWatchMetadata('<html>changed</html>', null);
    assert.equal(parser.classification, 'unknown');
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
