/**
 * Page-level robots directive parsing, shared by the Google and Bing checks.
 *
 * `<meta name="robots">` applies to every crawler, `<meta name="googlebot">`
 * and `<meta name="bingbot">` apply to one bot, and an `X-Robots-Tag` entry may
 * name a bot (`bingbot: nosnippet`). A directive aimed at one bot must not
 * change another bot's verdict, so scope is resolved before a rule reads it.
 */

/** Directive names that take a value or stand alone in robots syntax. */
export const ROBOTS_DIRECTIVES = new Set([
  'noindex', 'nofollow', 'none', 'nosnippet', 'noarchive', 'noimageindex',
  'notranslate', 'indexifembedded', 'noodp', 'noydir',
]);

/**
 * Directive tokens on a page that apply to one bot, in declaration order.
 * @param {object|null} page - A crawled page (`facts` and `headers`).
 * @param {'googlebot'|'bingbot'} bot - Product token whose verdict is wanted.
 * @returns {string[]} lowercase tokens.
 */
export function directivesFor(page, bot) {
  const tokens = [];
  const add = (value) => {
    for (const part of String(value ?? '').toLowerCase().split(/[,\s]+/)) if (part) tokens.push(part);
  };
  const facts = page?.facts ?? {};
  add(facts.robotsMeta);
  add(bot === 'googlebot' ? facts.googlebotMeta : facts.bingbotMeta);

  const header = String(page?.headers?.['x-robots-tag'] ?? '').toLowerCase();
  for (const rawEntry of header.split(',')) {
    const entry = rawEntry.trim();
    if (!entry) continue;
    const colon = entry.indexOf(':');
    if (colon > 0) {
      const scope = entry.slice(0, colon).trim();
      const value = entry.slice(colon + 1).trim();
      const isDirective = ROBOTS_DIRECTIVES.has(scope) || scope.startsWith('max-');
      if (!isDirective) {
        if (scope.includes(bot)) add(value);
        continue;
      }
    }
    add(entry);
  }
  return tokens;
}
