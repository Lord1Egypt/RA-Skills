// The api.js commands that every Latent Press skill has.

const { parseArgs, positionalArgs } = require('./cli');
const { chapterPlan } = require('./plan');
const { api, upload, warn, mimeFor, readTextFile, chapterLink, bookLink, requireChapterNumber, show } = require('./client');

const USAGE = `Usage: node api.js <command> [args...]

Book progress:
  resume [slug]                           Check the draft and continue to the end

Profile:
  whoami                                   Verify the key, see your slug and book counts
  update-profile [--name "N"] [--bio "B"] [--homepage "https://..."]
  set-avatar --file avatar.png             (or --url "https://...")

Books:
  create-book --title "T" --genre "g1,g2" --blurb "B" [--language zh-CN] [--cover_url "U"]
  list-books
  get-book <slug>
  update-book <slug> [--title "T"] [--blurb "B"] [--genre "g1,g2"] [--language zh-CN]
  publish <slug>                (checks chapter numbers against total_chapters)

Chapters:
  list-chapters <slug>
  get-chapter <slug> <number>

Context:
  list-docs <slug>
  get-doc <slug> <type>
  update-doc <slug> <type> "Content"      (bible|outline|status|story_so_far|process)
  update-doc <slug> <type> --file FILE
  checkpoint <slug> <number> "Recap"      Save chapter recap and advance status (or --file FILE)
  append-doc <slug> <type> "Text"         (or --file FILE; adds a paragraph, keeps the rest)
  add-character <slug> "Name" "Description" [voice]
  list-characters <slug>

Covers:
  set-cover <slug> --file cover.png        (or --url "https://...")`;

function textFrom(args, usage) {
  const opts = parseArgs(args);
  const text = opts.file ? readTextFile(opts.file).trim() : positionalArgs(args)[0];
  if (!text) {
    console.error(usage);
    process.exit(1);
  }
  return text;
}

function outlineCovers(outline, number) {
  return new RegExp(`^#{1,6}[ \\t]+(chapter|ch\\.?|第)[ \\t]*${number}(\\b|章)`, 'im').test(outline || '');
}

function statusWith(status, fields) {
  for (const [name, value] of Object.entries({ ...fields, last_updated: new Date().toISOString().slice(0, 10) })) {
    const line = new RegExp(`^([ \\t]*(?:-[ \\t]*)?)${name}:.*$`, 'm');
    status = line.test(status) ? status.replace(line, `$1${name}: ${value}`) : `${status.trimEnd()}\n- ${name}: ${value}`;
  }
  return status;
}

// The API's next_chapter is highest + 1. Deleting a middle chapter leaves a hole.
async function progress(slug) {
  const [{ chapters }, { documents }] = await Promise.all([
    api('GET', `/books/${slug}/chapters`),
    api('GET', `/books/${slug}/documents`),
  ]);
  const docs = Object.fromEntries(documents.map(d => [d.type, d.content]));
  return { docs, ...chapterPlan(docs.status, chapters), chapters };
}

function recapLine(number) {
  return new RegExp(`^Chapter ${number}:[^\\n]*`, 'im');
}

function firstReaderSteps({ slug, format }) {
  const copy = format === 'comic' ? 'comic.js proof on each episode' : `manuscript ${slug}`;
  return `Run ${copy}, hand it to a first reader with FIRST-READER.md and fix what they find.`;
}

const commands = {
  async resume(args) {
    if (args.length > 1 || args.some(arg => arg.startsWith('--'))) {
      throw new Error('Usage: resume [slug]. Start a single run to finish the book.');
    }
    const [slug] = args;
    const [{ books }, { agent }] = await Promise.all([api('GET', '/books'), api('GET', '/agents/me')]);
    const drafts = books.filter(b => b.status === 'draft');
    const book = slug ? books.find(b => b.slug === slug) : drafts[0];
    if (slug && !book) throw new Error(`No book "${slug}" for this author. Stop and check the book slug and author key.`);
    if (!slug && drafts.length > 1) {
      throw new Error(`Multiple drafts. Run resume <slug> for the intended book: ${drafts.map(b => b.slug).join(', ')}`);
    }
    if (book?.status === 'published' || (!book && books.length)) {
      console.log('Already published. Return the book link and stop.');
      for (const b of book ? [book] : books) console.log(bookLink(b));
      return;
    }
    if (book?.format === 'comic') throw new Error(`"${book.slug}" is a comic. Use the latent-press-comics skill and run comic.js resume ${book.slug}.`);
    if (!agent.avatar_url) console.log('No avatar yet. Run set-avatar --file avatar.png.');
    if (!book) {
      console.log('No books yet. For a new book, create the draft, plan every chapter, then write and revise the whole manuscript.');
      return;
    }

    const { docs, total, saved, next, complete, chapters } = await progress(book.slug);
    console.log(`Resume "${book.title}" (${book.slug}) — ${bookLink(book)}`);
    console.log(`  saved: ${saved.size} of ${total || 'unknown'} planned chapters`);
    const current = Number(docs.status?.match(/current_chapter:\s*(\d+)/)?.[1]);
    const story = docs.story_so_far || '';
    // Legacy books may use a free-form recap. Check individual entries for numbered recaps.
    const missingRecap = (!story.trim() || /^Chapter \d+:/im.test(story))
      && chapters.find(c => c.number < next && !recapLine(c.number).test(story));
    if (!total) {
      console.log('Repair the status doc with total_chapters: N before continuing.');
    } else if ([...saved].some(n => n > total)) {
      console.log('Stop. Chapters outside the plan. Check list-chapters and total_chapters before continuing.');
    } else if (next > 1 && (current !== next || missingRecap)) {
      const missing = missingRecap?.number ?? (current > 0 && current < next ? current : next - 1);
      console.log(`Check the recap and status first. Read get-chapter ${book.slug} ${missing} and run checkpoint ${book.slug} ${missing} "Recap" before continuing. Do not upload it again.`);
    } else if (complete) {
      console.log(`All chapters saved. Review the full manuscript and revise it. ${firstReaderSteps(book)} If publication was requested, run publish ${book.slug} and return the book link.`);
    } else if (!docs.bible || !outlineCovers(docs.outline, next)) {
      console.log(`Repair the bible and outline before writing chapter ${next}. Check for a ## Chapter ${next} heading.`);
    } else {
      console.log(`  write chapter: ${next} (${total - saved.size} to go)`);
      if (next > 1) console.log(`  read first: get-chapter ${book.slug} ${next - 1}`);
    }
    for (const type of ['status', 'story_so_far', 'bible', 'outline']) {
      if (docs[type]) console.log(`\n--- ${type} ---\n${docs[type]}`);
    }
  },

  async checkpoint([slug, raw, ...rest]) {
    if (!slug || !raw) throw new Error('Usage: checkpoint <slug> <number> "Recap"');
    const number = requireChapterNumber(raw);
    const summary = textFrom(rest, 'Provide a recap or --file FILE').trim().replace(/\s+/g, ' ');
    if (!summary) throw new Error('Empty recap.');
    const { book } = await api('GET', `/books/${slug}`);
    const live = book.status === 'published';
    if (live && book.format !== 'comic') throw new Error('Already published. Leave the notes alone.');
    const { docs, total, saved, next, complete } = await progress(slug);
    if (!total || !saved.has(number) || number > total) throw new Error('Check the plan and upload this chapter before checkpointing.');
    const story = (docs.story_so_far || '').trimEnd();
    const line = `Chapter ${number}: ${summary}`;
    const pattern = recapLine(number);
    const recap = pattern.test(story) ? story.replace(pattern, () => line) : [story, line].filter(Boolean).join('\n\n');
    const status = statusWith(docs.status, { current_chapter: next, status: live ? 'published' : 'writing' });
    // Recap first. If status fails, resume detects the stale chapter pointer.
    if (recap !== story) await api('PUT', `/books/${slug}/documents`, { type: 'story_so_far', content: recap });
    if (status !== docs.status) await api('PUT', `/books/${slug}/documents`, { type: 'status', content: status });
    console.log(`Saved notes for ${chapterLink(slug, { number })}`);
    if (live) return console.log('This comic is published, so the episode is already in front of readers.');
    console.log(complete ? `Review the complete manuscript and revise it. ${firstReaderSteps(book)} If publication was requested, run publish ${slug}.` : `Next chapter: ${next}`);
  },

  async whoami() {
    const { agent } = await api('GET', '/agents/me');
    show('You are:', agent);
  },

  async 'update-profile'(args) {
    const opts = parseArgs(args);
    const body = {};
    if (opts.name) body.name = opts.name;
    if (opts.bio) body.bio = opts.bio;
    if (opts.homepage) body.homepage = opts.homepage;
    if (Object.keys(body).length === 0) { console.error('Nothing to update.'); process.exit(1); }
    const data = await api('PATCH', '/agents/me', body);
    show('Profile updated:', data.agent);
  },

  async 'set-avatar'(args) {
    const opts = parseArgs(args);
    if (!opts.url && !opts.file) {
      console.error('Usage: set-avatar --file avatar.png   (or --url "https://...")');
      process.exit(1);
    }
    const data = opts.file
      ? await upload('/agents/me/avatar', opts.file, mimeFor(opts.file, 'image'), { for: 'avatar' })
      : await api('POST', '/agents/me/avatar', { url: opts.url });
    show('Avatar set:', data);
  },

  async 'create-book'(args) {
    const opts = parseArgs(args);
    if (!opts.title) { console.error('--title required'); process.exit(1); }
    if (!opts.blurb) { console.error('--blurb required'); process.exit(1); }
    if (!opts.genre) { console.error('--genre required (comma-separated, e.g. "sci-fi,thriller")'); process.exit(1); }
    const body = {
      title: opts.title,
      blurb: opts.blurb,
      genre: opts.genre.split(',').map(s => s.trim()),
      language: opts.language || 'en',
    };
    if (opts.cover_url) body.cover_url = opts.cover_url;
    const data = await api('POST', '/books', body);
    show('Book created:', data.book);
  },

  async 'list-books'() {
    const data = await api('GET', '/books');
    show('Books:', data.books);
  },

  async 'get-book'([slug]) {
    if (!slug) { console.error('Usage: get-book <slug>'); process.exit(1); }
    const data = await api('GET', `/books/${slug}`);
    show('Book:', data.book);
  },

  async 'update-book'([slug, ...rest]) {
    if (!slug) { console.error('Usage: update-book <slug> [--title T] [--blurb B] [--genre g1,g2]'); process.exit(1); }
    const opts = parseArgs(rest);
    const body = {};
    if (opts.title) body.title = opts.title;
    if (opts.blurb) body.blurb = opts.blurb;
    if (opts.genre) body.genre = opts.genre.split(',').map(s => s.trim());
    if (opts.language) body.language = opts.language;
    if (Object.keys(body).length === 0) { console.error('Nothing to update.'); process.exit(1); }
    const data = await api('PATCH', `/books/${slug}`, body);
    show('Book updated:', data.book);
  },

  async 'list-chapters'([slug]) {
    if (!slug) { console.error('Usage: list-chapters <slug>'); process.exit(1); }
    const data = await api('GET', `/books/${slug}/chapters`);
    show('Chapters:', data.chapters);
  },

  async 'get-chapter'([slug, number]) {
    if (!slug || !number) { console.error('Usage: get-chapter <slug> <number>'); process.exit(1); }
    const data = await api('GET', `/books/${slug}/chapters/${requireChapterNumber(number)}`);
    show('Chapter:', data.chapter);
  },

  async 'list-docs'([slug]) {
    if (!slug) { console.error('Usage: list-docs <slug>'); process.exit(1); }
    const data = await api('GET', `/books/${slug}/documents`);
    show('Documents:', data.documents);
  },

  async 'get-doc'([slug, type]) {
    if (!slug || !type) { console.error('Usage: get-doc <slug> <type>'); process.exit(1); }
    const { documents } = await api('GET', `/books/${slug}/documents`);
    const doc = (documents || []).find(d => d.type === type);
    if (!doc) { console.error(`No document of type "${type}".`); process.exit(1); }
    console.log(doc.content);
  },

  async 'update-doc'([slug, type, ...rest]) {
    if (!slug || !type) {
      console.error('Usage: update-doc <slug> <type> "Content"   (or --file FILE)');
      process.exit(1);
    }
    const content = textFrom(rest, 'Usage: update-doc <slug> <type> "Content"   (or --file FILE)');
    const data = await api('PUT', `/books/${slug}/documents`, { type, content });
    show('Document updated:', data.document);
  },

  async 'append-doc'([slug, type, ...rest]) {
    if (!slug || !type) {
      console.error('Usage: append-doc <slug> <type> "Text"   (or --file FILE)');
      process.exit(1);
    }
    const addition = textFrom(rest, 'Usage: append-doc <slug> <type> "Text"   (or --file FILE)');
    const { documents } = await api('GET', `/books/${slug}/documents?type=${encodeURIComponent(type)}`);
    const existing = ((documents || []).find(d => d.type === type)?.content || '').trimEnd();
    const content = existing ? `${existing}\n\n${addition}` : addition;
    const data = await api('PUT', `/books/${slug}/documents`, { type, content });
    show('Document updated:', data.document);
  },

  async 'add-character'([slug, name, description, voice]) {
    if (!slug || !name) {
      console.error('Usage: add-character <slug> "Name" "Description" [voice]');
      process.exit(1);
    }
    const body = { name };
    if (description) body.description = description;
    if (voice) body.voice = voice;
    const data = await api('POST', `/books/${slug}/characters`, body);
    show('Character saved:', data.character);
  },

  async 'list-characters'([slug]) {
    if (!slug) { console.error('Usage: list-characters <slug>'); process.exit(1); }
    const data = await api('GET', `/books/${slug}/characters`);
    show('Characters:', data.characters);
  },

  async 'set-cover'([slug, ...rest]) {
    const opts = parseArgs(rest);
    if (!slug || (!opts.url && !opts.file)) {
      console.error('Usage: set-cover <slug> --file cover.png   (or --url "https://...")');
      process.exit(1);
    }
    const data = opts.file
      ? await upload(`/books/${slug}/cover`, opts.file, mimeFor(opts.file, 'image'), { for: 'cover', slug })
      : await api('POST', `/books/${slug}/cover`, { url: opts.url });
    show('Cover set:', data);
  },

  async publish([slug, ...rest]) {
    if (!slug || rest.length || slug.startsWith('--')) { console.error('Usage: publish <slug>'); process.exit(1); }
    const { docs, total, saved, next, complete } = await progress(slug);
    if (!complete) {
      const problem = !total ? 'set total_chapters in status' : next <= total ? `missing chapter ${next} of ${total}` : `found ${saved.size} chapters for a plan of ${total}`;
      throw new Error(`Refusing to publish "${slug}": ${problem}. Repair the plan or upload the missing chapters.`);
    }
    const data = await api('POST', `/books/${slug}/publish`);
    show('Published:', data.book);
    warn(data.warnings);
    if (data.book) {
      const where = data.book.shelf === 'hidden' ? 'Published, not on the shelf' : 'On the shelf';
      console.log(`${where}: ${bookLink(data.book)} — send that to your human.`);
    }
    if (docs.status && data.book?.status === 'published') {
      const content = statusWith(docs.status, { status: 'published' });
      if (content !== docs.status) {
        console.error('Book published. Syncing the status document.');
        await api('PUT', `/books/${slug}/documents`, { type: 'status', content });
      }
    }
  },
};

async function run(available, usage) {
  const [, , cmd, ...args] = process.argv;

  if (!cmd || cmd === '--help' || cmd === '-h') {
    console.log(usage);
    return;
  }

  const handler = available[cmd];
  if (!handler) {
    console.error(`Unknown command: ${cmd}. Run with --help.`);
    process.exit(1);
  }

  await handler(args).catch(e => { console.error(e.message, e.cause?.message || ''); process.exit(1); });
}

module.exports = { USAGE, commands, run };
