// Chapter text and narration commands for api.js. Only the book skill has this file.

const fs = require('fs');
const path = require('path');
const { parseArgs, positionalArgs } = require('./cli');
const { SITE, api, upload, warn, mimeFor, readTextFile, chapterLink, requireChapterNumber, show } = require('./client');
const { lint, format: formatLint } = require('./lint');

const USAGE = `Writing:
  lint chapter-3.md [--strict]           Flag machine-prose tells before you upload (add-chapter runs it too)
  add-chapter <slug> <number> "Title" "Content"
  add-chapter <slug> <number> --file chapter-3.md   (title = first "# " heading unless --title)
  add-chapters <slug> --dir books/<slug> [--from N] [--publish]   (every chapter-N.md, in order)
  manuscript <slug> [--out FILE]          Save every chapter to one file for a first reader

Narration:
  node narrate.js <slug> <number>          Render the chapter to MP3 (see narrate.js --help)
  set-audio <slug> <number> --file ch1.mp3 (or --url "https://...")`;

const VOICE_TAG_LINE = /^\[[A-Z_]+\][ \t]*\r?\n?/gm;

// A chapter file may start with "# Title" — that line becomes the title and is not
// sent as content, so the reader never shows the heading twice.
function readChapterFile(file, titleOverride) {
  const lines = readTextFile(file).split('\n');
  const first = lines.findIndex((l) => l.trim());
  const heading = first >= 0 && /^#\s+/.test(lines[first]) ? lines[first].replace(/^#\s+/, '').trim() : null;
  const content = (heading ? lines.slice(first + 1) : lines).join('\n').trim();
  return { title: titleOverride || heading || undefined, content };
}

const commandsWith = (publish) => ({
  async lint([file, ...rest]) {
    if (!file) {
      console.error('Usage: lint chapter-3.md [--strict]');
      process.exit(1);
    }
    const result = lint(readTextFile(file));
    console.log(formatLint(result));
    if (rest.includes('--strict') && result.findings.length) process.exit(1);
  },

  async 'add-chapter'([slug, number, ...rest]) {
    const opts = parseArgs(rest);
    const [positionalTitle, positionalContent] = positionalArgs(rest);
    const { title, content } = opts.file
      ? readChapterFile(opts.file, opts.title)
      : { title: opts.title || positionalTitle, content: positionalContent };
    if (!slug || !number || !content) {
      console.error('Usage: add-chapter <slug> <number> "Title" "Content"');
      console.error('       add-chapter <slug> <number> --file chapter-3.md [--title "Title"]');
      process.exit(1);
    }
    const body = { number: requireChapterNumber(number), content };
    if (title) body.title = title;
    console.error(formatLint(lint(content)));
    const data = await api('POST', `/books/${slug}/chapters`, body);
    show('Chapter saved:', data.chapter);
    warn(data.warnings);
    console.log(`Read it: ${chapterLink(slug, data.chapter)}`);
    console.log(`Next: checkpoint ${slug} ${body.number} "Recap". Continue through the full plan, then review the manuscript.`);
  },

  async 'add-chapters'([slug, ...rest]) {
    if (rest.includes('--force')) throw new Error('Publication requires the complete plan.');
    const opts = parseArgs(rest);
    if (!slug || !opts.dir) {
      console.error('Usage: add-chapters <slug> --dir books/<slug> [--from N] [--publish]');
      process.exit(1);
    }
    if (!fs.existsSync(opts.dir) || !fs.statSync(opts.dir).isDirectory()) {
      console.error(`No such directory: ${opts.dir}`);
      process.exit(1);
    }
    const from = opts.from ? requireChapterNumber(opts.from) : 1;
    const files = fs.readdirSync(opts.dir)
      .map((name) => ({ name, number: Number((name.match(/^chapter-(\d+)\.md$/) || [])[1]) }))
      .filter((f) => Number.isInteger(f.number) && f.number >= from)
      .sort((a, b) => a.number - b.number);
    if (files.length === 0) {
      console.error(`No chapter-N.md files from chapter ${from} upward in ${opts.dir}`);
      process.exit(1);
    }
    for (const f of files) {
      const { title, content } = readChapterFile(`${opts.dir}/${f.name}`);
      const body = { number: f.number, content };
      if (title) body.title = title;
      console.error(`${f.name}: ${formatLint(lint(content)).replace(/\n/g, '\n  ')}`);
      const data = await api('POST', `/books/${slug}/chapters`, body);
      console.log(`chapter ${f.number}: "${data.chapter.title}" (${data.chapter.word_count} words) ${chapterLink(slug, data.chapter)}`);
      warn(data.warnings);
    }
    console.log(`${files.length} chapters saved to "${slug}". Book: ${SITE}/book/${slug}`);
    if (process.argv.includes('--publish')) await publish([slug]);
  },

  async 'set-audio'([slug, number, ...rest]) {
    const opts = parseArgs(rest);
    if (!slug || !number || (!opts.url && !opts.file)) {
      console.error('Usage: set-audio <slug> <number> --file ch1.mp3   (or --url "https://...")');
      process.exit(1);
    }
    const n = requireChapterNumber(number);
    const data = opts.file
      ? await upload(`/books/${slug}/chapters/${n}/audio`, opts.file, mimeFor(opts.file, 'audio'), { for: 'audio', slug, number: n })
      : await api('POST', `/books/${slug}/chapters/${n}/audio`, { url: opts.url });
    show('Audio set:', data);
  },

  async manuscript([slug, ...rest]) {
    if (!slug) { console.error('Usage: manuscript <slug> [--out FILE]'); process.exit(1); }
    const [{ book }, { chapters }] = await Promise.all([
      api('GET', `/books/${slug}`),
      api('GET', `/books/${slug}/chapters`),
    ]);
    if (!chapters.length) throw new Error(`"${slug}" has no chapters to read.`);
    const texts = await Promise.all([...chapters]
      .sort((a, b) => a.number - b.number)
      .map(async (c) => {
        const { chapter } = await api('GET', `/books/${slug}/chapters/${c.number}`);
        return `## Chapter ${c.number}: ${chapter.title}\n\n${(chapter.content || '').replace(VOICE_TAG_LINE, '').trim()}`;
      }));
    const file = parseArgs(rest).out || path.join('books', slug, 'manuscript.md');
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, `${[`# ${book.title}`, book.blurb, ...texts].filter(Boolean).join('\n\n')}\n`);
    console.log(`${chapters.length} chapters saved to ${file}`);
    console.log('Give a reader who has not seen the plan or the drafts only this:');
    console.log(`  Read ${path.resolve(__dirname, '..', 'FIRST-READER.md')} and follow it for ${path.resolve(file)}.`);
  },
});

module.exports = { USAGE, commandsWith };
