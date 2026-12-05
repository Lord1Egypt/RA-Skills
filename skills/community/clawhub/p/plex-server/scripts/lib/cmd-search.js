'use strict';
/**
 * `search` (query plus per-item metadata from the Plex server) and `format` (turns the JSON that
 * `search` prints into readable text, see ../plex-format.js). Handlers take (args, config).
 */
const { formatResults, LANGS } = require('../plex-format');
const { plexApi } = require('./plex-http');

// Audio and subtitle tracks from a /library/metadata/<id> XML response.
function parseStreams(xml) {
  const streamRegex = /<Stream[^>]*streamType="(\d+)"[^>]*codec="([^"]+)"[^>]*language="([^"]+)"[^>]*displayTitle="([^"]*)"[^>]*>/g;
  let smatch;
  const streams = { audio: [], subtitles: [] };
  while ((smatch = streamRegex.exec(xml)) !== null) {
    if (smatch[1] === '2') {
      streams.audio.push({ codec: smatch[2], language: smatch[3], displayTitle: smatch[4] });
    } else if (smatch[1] === '3') {
      streams.subtitles.push({ codec: smatch[2], language: smatch[3], displayTitle: smatch[4] });
    }
  }
  return streams;
}

// Add quality, genre and track details for one local item. Failures leave `base` as it is.
async function enrich(base, ratingKey) {
  try {
    const metaResult = await plexApi(`/library/metadata/${ratingKey}`);
    const meta = JSON.parse(metaResult.stdout);
    const m = meta.MediaContainer?.Metadata?.[0];
    if (!m) return;
    base.duration = m.duration ? `${Math.round(m.duration / 60000)} min` : null;
    base.studio = m.studio;
    base.contentRating = m.contentRating;
    base.rating = m.rating;
    base.originallyAvailableAt = m.originallyAvailableAt;
    base.viewCount = m.viewCount;
    if (m.Genre?.length) {
      base.genres = m.Genre.map(g => g.tag);
    }
    if (m.Media?.length) {
      base.media = m.Media.map(med => ({
        resolution: med.videoResolution,
        width: med.width,
        height: med.height,
        videoCodec: med.videoCodec,
        audioCodec: med.audioCodec,
        audioChannels: med.audioChannels,
        container: med.container,
        bitrate: med.bitrate ? `${Math.round(med.bitrate / 1000)} Mbps` : null,
        file: med.Part?.[0]?.file?.split('/').pop() || null,
        size: med.Part?.[0]?.size ? `${(med.Part[0].size / 1024 / 1024 / 1024).toFixed(1)} GB` : null
      }));
    }

    // Fetch XML for stream details (languages)
    try {
      const xmlResult = await plexApi(`/library/metadata/${ratingKey}`, 'GET', true);
      const streams = parseStreams(xmlResult.stdout);
      if (streams.audio.length) base.audioLanguages = streams.audio;
      if (streams.subtitles.length) base.subtitleLanguages = streams.subtitles;
    } catch (_) { /* skip stream details */ }
  } catch (_) { /* skip metadata enrichment */ }
}

async function search(args) {
  const query = args.join(' ');
  if (!query) {
    console.error('Usage: search <query>');
    process.exit(1);
  }
  // Free text, URL-encoded below; still bounded and free of control characters.
  if (!query.trim() || query.length > 200 || /[\u0000-\u001f\u007f]/.test(query)) {
    console.error('Error: the search query must be 1-200 characters of plain text.');
    process.exit(1);
  }
  const result = await plexApi(`/search?query=${encodeURIComponent(query)}`);
  try {
    const data = JSON.parse(result.stdout);
    const items = data.MediaContainer?.Metadata || [];

    // Fetch full metadata for each local result to get quality, audio, etc.
    const results = [];
    for (const r of items) {
      const isLocal = !!r.librarySectionTitle;
      const base = {
        title: r.title,
        type: r.type,
        year: r.year,
        source: isLocal ? 'local' : 'streaming',
        libraryTitle: r.librarySectionTitle || 'Plex Online / Streaming',
        summary: r.summary?.slice(0, 200)
      };

      // Get detailed metadata for local items. ratingKey comes from the server's response
      // and goes into a request path: digits only.
      if (isLocal && /^\d{1,12}$/.test(String(r.ratingKey ?? ''))) {
        await enrich(base, r.ratingKey);
      }
      results.push(base);
    }
    console.log(JSON.stringify({ query, count: results.length, results }, null, 2));
  } catch (_) {
    console.log(JSON.stringify({ query, count: 0, results: [] }));
  }
}

async function format(args) {
  // Read the JSON printed by `search` from stdin and print readable text (see plex-format.js).
  let lang = process.env.PLEX_FORMAT_LANG || 'it';
  if (args.length === 2 && args[0] === '--lang') lang = args[1];
  else if (args.length) {
    console.error(`Usage: format [--lang ${LANGS.join('|')}]`);
    process.exit(2);
  }
  if (!LANGS.includes(lang)) {
    console.error(`format: the language must be one of ${LANGS.join(', ')} (--lang or PLEX_FORMAT_LANG).`);
    process.exit(2);
  }
  const chunks = [];
  process.stdin.setEncoding('utf8');
  for await (const chunk of process.stdin) chunks.push(chunk);
  console.log(formatResults(JSON.parse(chunks.join('')), lang));
}

module.exports = { search, format, parseStreams };
