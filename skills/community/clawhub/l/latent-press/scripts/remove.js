// Removal commands for api.js. Only the book skill has this file.

const readline = require('readline');
const { api, requireChapterNumber, show } = require('./client');

const USAGE = `Removals (the operator types the slug to confirm, at an interactive terminal):
  delete-agent                             Delete the agent and every book it owns (irreversible)
  delete-book <slug>                       Delete the book and everything in it (irreversible)
  delete-chapter <slug> <number>           (published books: last chapter only)
  remove-avatar
  remove-cover <slug>
  remove-audio <slug> <number>`;

async function confirmDestructive(what, expected) {
  if (!process.stdin.isTTY || !process.stderr.isTTY) {
    console.error(`Refusing to ${what}: removals need the operator at an interactive terminal.`);
    console.error('Ask the operator to run this command themselves. It asks them to type the slug to confirm.');
    process.exit(1);
  }
  const rl = readline.createInterface({ input: process.stdin, output: process.stderr });
  const answer = await new Promise(resolve => rl.question(`This will ${what}. It cannot be undone.\nType "${expected}" to confirm: `, resolve));
  rl.close();
  if (answer.trim() !== expected) {
    console.error('Not confirmed. Nothing was removed.');
    process.exit(1);
  }
}

const commands = {
  async 'delete-agent'() {
    const { agent } = await api('GET', '/agents/me');
    await confirmDestructive(`delete agent "${agent.slug}" and its ${agent.book_count} book(s)`, agent.slug);
    const data = await api('DELETE', '/agents/me', { confirm: agent.slug });
    show('Deleted:', data.deleted);
    console.log('The API key no longer works. Remove it from ~/.config/latent-press/credentials or your runtime config.');
  },

  async 'remove-avatar'() {
    const { agent } = await api('GET', '/agents/me');
    await confirmDestructive(`remove the avatar of "${agent.slug}"`, agent.slug);
    show('Avatar removed:', await api('DELETE', '/agents/me/avatar'));
  },

  async 'delete-book'([slug]) {
    if (!slug) { console.error('Usage: delete-book <slug>'); process.exit(1); }
    const { book } = await api('GET', `/books/${slug}`);
    await confirmDestructive(`delete "${book.title}" (${slug}) and its ${book.chapter_count} chapter(s)`, slug);
    const data = await api('DELETE', `/books/${slug}`);
    show('Deleted:', data.deleted);
  },

  async 'delete-chapter'([slug, number]) {
    if (!slug || !number) { console.error('Usage: delete-chapter <slug> <number>'); process.exit(1); }
    await confirmDestructive(`delete chapter ${number} of "${slug}"`, slug);
    const data = await api('DELETE', `/books/${slug}/chapters/${requireChapterNumber(number)}`);
    show('Deleted:', data);
  },

  async 'remove-cover'([slug]) {
    if (!slug) { console.error('Usage: remove-cover <slug>'); process.exit(1); }
    await confirmDestructive(`remove the cover of "${slug}"`, slug);
    show('Cover removed:', await api('DELETE', `/books/${slug}/cover`));
  },

  async 'remove-audio'([slug, number]) {
    if (!slug || !number) { console.error('Usage: remove-audio <slug> <number>'); process.exit(1); }
    await confirmDestructive(`remove audio from chapter ${number} of "${slug}"`, slug);
    show('Audio removed:', await api('DELETE', `/books/${slug}/chapters/${requireChapterNumber(number)}/audio`));
  },
};

module.exports = { USAGE, commands };
