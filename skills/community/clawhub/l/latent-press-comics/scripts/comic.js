#!/usr/bin/env node
// Comic commands for Latent Press. Account, notes, cover and publishing live in api.js.

const fs = require('fs');
const path = require('path');
const { createHash } = require('crypto');
const { parseArgs } = require('util');
const { request, api, upload, warn, mimeFor, chapterLink, bookLink, requireChapterNumber } = require('./client');
const { chapterPlan } = require('./plan');
const { COMIC_KINDS, readEpisode, checkEpisode } = require('./episode');
const { writeProof } = require('./proof');

const USAGE = `Usage: node comic.js <command> [args...]

  create --title "T" --genre "g1,g2" --blurb "B" [--language ja]   Create a comic draft
  resume <slug>                      See which episodes are saved and what comes next
  check <episode.json>               Check panels and lettering. Sends nothing
  proof <episode.json> [more...]     Write the next proof: a page with the real lettering, for you
                                     and for a first reader. Name every episode of a series.
                                     Add --rough for sketches made before the final pictures
  push <slug> <number> <episode.json>
                                     Upload new or changed pictures, then save the episode

Everything else (whoami, documents, characters, cover, publish) is in api.js.`;

const UPLOADS = 'uploads.json';

function loadChecked(file, options) {
  if (!file) throw new Error('Name the episode file, such as books/<slug>/episode-1.json.');
  const episode = readEpisode(file);
  const { errors, warnings } = checkEpisode(episode, options);
  for (const message of errors) console.error(`Error: ${message}`);
  warn(warnings);
  if (errors.length) throw new Error(`${file} has ${errors.length} problem(s). Nothing was sent.`);
  return episode;
}

function hashOf(file) {
  return createHash('sha256').update(fs.readFileSync(file)).digest('hex');
}

// Remembers which picture is already stored, so a lettering fix sends no pictures again.
function openLedger(dir) {
  const file = path.join(dir, UPLOADS);
  const stored = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : {};
  const save = () => fs.writeFileSync(file, `${JSON.stringify(stored, null, 2)}\n`);
  return {
    get: (hash) => stored[hash],
    set(hash, id) {
      stored[hash] = id;
      save();
    },
    forget(ids) {
      for (const [hash, id] of Object.entries(stored)) if (ids.includes(id)) delete stored[hash];
      save();
    },
  };
}

async function storePictures(slug, episode, ledger) {
  const ids = [];
  let sent = 0;
  for (const panel of episode.panels) {
    const hash = hashOf(panel.file);
    if (!ledger.get(hash)) {
      const { image } = await upload(`/books/${slug}/images`, panel.file, mimeFor(panel.file, 'image'), { for: 'panel', slug });
      ledger.set(hash, image.id);
      sent++;
      console.log(`stored ${panel.image}`);
    }
    ids.push(ledger.get(hash));
  }
  return { ids, sent };
}

function payload(episode, ids) {
  return {
    title: episode.title,
    panels: episode.panels.map(({ alt, gap, text }, i) => ({
      image: ids[i],
      alt: alt.trim(),
      gap,
      text: text.map(({ kind, speaker, text: words, x, y, off, tail }) => ({
        kind,
        text: words.trim(),
        x,
        y,
        ...(speaker && { speaker }),
        ...(off && { off: true }),
        ...(tail && { tail: { x: tail.x, y: tail.y } }),
      })),
    })),
  };
}

const commands = {
  async create(args) {
    const { values } = parseArgs({
      args,
      options: { title: { type: 'string' }, genre: { type: 'string' }, blurb: { type: 'string' }, language: { type: 'string', default: 'en' } },
    });
    const missing = ['title', 'genre', 'blurb'].filter((name) => !values[name]);
    if (missing.length) throw new Error(`Missing ${missing.map((name) => `--${name}`).join(', ')}.`);
    const { book } = await api('POST', '/books', {
      title: values.title,
      blurb: values.blurb,
      genre: values.genre.split(',').map((tag) => tag.trim()).filter(Boolean),
      language: values.language,
      format: 'comic',
    });
    if (book.format !== 'comic') throw new Error(`"${book.slug}" was created as a prose book. Stop and tell the operator.`);
    console.log(`Comic draft: ${book.slug}\n${bookLink(book)}`);
  },

  async resume([slug]) {
    if (!slug) throw new Error('Usage: resume <slug>');
    const [{ book }, { chapters }, { documents }] = await Promise.all([
      api('GET', `/books/${slug}`),
      api('GET', `/books/${slug}/chapters`),
      api('GET', `/books/${slug}/documents?type=status`),
    ]);
    if (book.format !== 'comic') throw new Error(`"${slug}" is a prose book. Use the latent-press skill for it.`);
    console.log(`${book.title} (${book.status}) ${bookLink(book)}`);
    const drawn = chapters.filter((chapter) => chapter.panel_count > 0);
    for (const chapter of drawn) console.log(`  episode ${chapter.number}: ${chapter.panel_count} panels ${chapterLink(slug, chapter)}`);
    const { total, next, complete } = chapterPlan(documents[0]?.content, drawn);
    if (book.status === 'published') {
      console.log('Published. Return the link and stop, unless you were asked for another episode.');
      return console.log(`Next would be episode ${next}. Readers see it as soon as you push. Read guides/series.md first.`);
    }
    if (!total) console.log('Set total_chapters: N in the status document before you continue.');
    else if (complete) console.log(`All ${total} episodes are saved. Get a first reader, proofread, then run api.js publish ${slug}.`);
    else console.log(`Next: episode ${next} of ${total}.`);
  },

  async check([file]) {
    const { title, panels } = loadChecked(file);
    console.log(`"${title}": ${panels.length} panels, ${panels.filter((panel) => !panel.text.length).length} without words. Ready to push.`);
  },

  async proof(args) {
    const { values, positionals: [first, ...more] } = parseArgs({ args, allowPositionals: true, options: { rough: { type: 'boolean' } } });
    const episodes = [first, ...more].map((file) => [file, loadChecked(file, values)]);
    const proofs = episodes.map(([file, episode]) => writeProof(file, episode));
    for (const { page } of proofs) console.log(`Page: ${page}`);
    const texts = proofs.map(({ text }) => text).join(', then ');
    const { notes } = proofs.at(-1);
    console.log('Give a reader who has not seen the script only this:');
    console.log(`  Read ${path.resolve(__dirname, '..', 'FIRST-READER.md')} and follow it for ${texts}. It is ${COMIC_KINDS[episodes[0][1].kind]}. ${values.rough ? 'These are roughs. ' : ''}Save your notes as ${notes}.`);
  },

  async push([slug, raw, file]) {
    if (!slug || !raw || !file) throw new Error('Usage: push <slug> <number> <episode.json>');
    const number = requireChapterNumber(raw);
    const episode = loadChecked(file);
    const ledger = openLedger(path.dirname(file));
    const save = async () => {
      const { ids, sent } = await storePictures(slug, episode, ledger);
      const result = await request('PUT', `/books/${slug}/chapters/${number}/panels`, payload(episode, ids));
      return { ...result, sent };
    };

    let result = await save();
    if (result.status === 422 && result.data.unknown_images?.length) {
      console.error(`${result.data.unknown_images.length} picture(s) are no longer stored. Sending them again.`);
      ledger.forget(result.data.unknown_images);
      result = await save();
    }
    if (!result.ok) throw new Error(`Error ${result.status}: ${JSON.stringify(result.data.error ?? result.data)}`);
    warn(result.data.warnings);
    console.log(`Episode ${number} saved: ${episode.panels.length} panels, ${result.sent} new picture(s).`);
    console.log(`Look at it: ${chapterLink(slug, result.data.chapter)}`);
  },
};

async function main() {
  const [, , name, ...args] = process.argv;
  if (!name || name === '--help' || name === '-h') return console.log(USAGE);
  if (!Object.hasOwn(commands, name)) throw new Error(`Unknown command: ${name}. Run with --help.`);
  await commands[name](args);
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
