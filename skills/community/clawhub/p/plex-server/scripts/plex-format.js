'use strict';
/**
 * `format`: turns the JSON printed by `search` into readable chat text. Pure function, no I/O.
 *
 * Labels exist in Italian and English. Italian is the default because the skill was written for an
 * Italian household and existing setups expect it; choose English with `format --lang en` or
 * PLEX_FORMAT_LANG=en.
 */

const LABELS = {
  it: {
    noResults: (q) => `🔍 **${q}** — nessun risultato trovato.`,
    found: (q, n, icon) => `${icon} **${q}** — ${n} risultat${n !== 1 ? 'i' : 'o'} trovat${n !== 1 ? 'i' : 'o'}`,
    movie: 'Film', show: 'Serie TV', online: 'Plex Online',
    watched: (n) => `Visto ${n} volt${n !== 1 ? 'e' : 'a'}`,
    quality: 'Qualità', audio: 'Audio', subtitles: 'Sottotitoli', streaming: 'Disponibile in streaming'
  },
  en: {
    noResults: (q) => `🔍 **${q}** — no results found.`,
    found: (q, n, icon) => `${icon} **${q}** — ${n} result${n !== 1 ? 's' : ''} found`,
    movie: 'Movie', show: 'TV show', online: 'Plex Online',
    watched: (n) => `Watched ${n} time${n !== 1 ? 's' : ''}`,
    quality: 'Quality', audio: 'Audio', subtitles: 'Subtitles', streaming: 'Available to stream'
  }
};
const LANGS = Object.keys(LABELS);

const TYPE_EMOJI = { movie: '🎬', show: '📺', artist: '🎵', album: '💿', track: '🎧' };
const RES_EMOJI = { '4k': '📺', '1080': '🖥️', '720': '💻', '480': '📱', 'sd': '📱' };
// Numeric character references Plex leaves in some subtitle titles.
const decodeNumericRefs = (s) => String(s).replace(/&#(\d{2,5});/g, (_, n) => String.fromCodePoint(Number(n)));

function formatResults(input, lang = 'it') {
  const L = LABELS[lang] || LABELS.it;
  const query = input.query || '';
  const results = input.results || [];
  const streamingResults = results.filter(r => r.source === 'streaming');
  const lines = [];

  if (results.length === 0) {
    lines.push(L.noResults(query));
  } else {
    lines.push(L.found(query, results.length, TYPE_EMOJI[results[0]?.type] || '🎞️'));
    lines.push('');
  }

  for (const r of results) {
    const typeLabel = r.type === 'movie' ? L.movie : r.type === 'show' ? L.show : r.type;
    const sourceLabel = r.source === 'local' ? `📁 ${r.libraryTitle}` : `🌐 ${L.online}`;
    lines.push(`**${r.title}** (${r.year || '?'})`);
    lines.push(`- 🎞️ ${typeLabel} · ${sourceLabel}`);

    const details = [];
    if (r.duration) details.push(`⏱️ ${r.duration}`);
    if (r.genres?.length) details.push(`🏷️ ${r.genres.join(', ')}`);
    if (r.studio) details.push(`🏢 ${r.studio}`);
    if (r.contentRating) details.push(`🎬 ${r.contentRating}`);
    if (details.length) lines.push(`- ${details.join(' · ')}`);

    const ratings = [];
    if (r.rating) ratings.push(`⭐ ${r.rating}`);
    if (r.viewCount > 0) ratings.push(`👁️ ${L.watched(r.viewCount)}`);
    if (ratings.length) lines.push(`- ${ratings.join(' · ')}`);

    for (const med of r.media || []) {
      const qual = [];
      if (med.resolution) qual.push(`${RES_EMOJI[med.resolution] || '📺'} ${med.resolution.toUpperCase()}`);
      if (med.width && med.height) qual.push(`${med.width}×${med.height}`);
      if (med.videoCodec) qual.push(med.videoCodec.toUpperCase());
      if (med.bitrate) qual.push(med.bitrate);
      if (med.container) qual.push(med.container.toUpperCase());
      if (med.size) qual.push(med.size);
      lines.push(`- **📺 ${L.quality}:** ${qual.join(' · ')}`);
    }

    if (r.audioLanguages?.length) {
      const audio = r.audioLanguages.map(a => a.displayTitle || `${a.language} (${a.codec})`);
      lines.push(`- **🔊 ${L.audio}:** ${audio.join(' · ')}`);
    }

    if (r.subtitleLanguages?.length) {
      const subs = [...new Set(r.subtitleLanguages.map(s => decodeNumericRefs(s.displayTitle || s.language)))];
      lines.push(`- **💬 ${L.subtitles}:** ${subs.join(' · ')}`);
    }

    if (r.summary) lines.push(`- 📝 ${r.summary}`);
    lines.push('');
  }

  if (streamingResults.length > 0) {
    lines.push(`🌐 **${L.streaming}:** ${streamingResults.map(r => r.title).join(', ')}`);
    lines.push('');
  }
  return lines.join('\n');
}

module.exports = { formatResults, LANGS };
